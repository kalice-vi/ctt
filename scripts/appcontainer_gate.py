"""Run a gate inside a Windows AppContainer: no network, no private files, at the OS level.

The seventh reviewer asked for OS-level isolation rather than an in-process audit hook, and named
AppContainer. It turned out to be creatable on this host without administrator rights, so this is the
real thing rather than a claim.

What the container gives, enforced by Windows and not by any code a gate can reach:

  - file access only to directories explicitly granted, which are the workspace and the plugin;
  - **no network**. AppContainer blocks outbound sockets unless the internetClient capability is
    granted, and this grants no capabilities at all;
  - no inherited access to the user's profile, so ~/.ssh, Documents and browser profiles are simply
    not reachable.

The audit-hook runner is kept as `sandboxed_gate.py`. It is the fallback on hosts where the container
cannot be created, and it is honest about being weaker.

Usage:

    python scripts/appcontainer_gate.py <script.py> [args...]
    python scripts/appcontainer_gate.py --allow <dir> [--allow <dir>]... -- <script.py> [args...]

Exit status is the gate's own, so a caller cannot tell the difference between a gate that failed and
a container that refused to start except by the message.
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as w
import json
import os
import subprocess
import sys
from pathlib import Path

CONTAINER = "ctt-gate"

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
userenv = ctypes.WinDLL("userenv.dll", use_last_error=True)


class SID_AND_ATTRIBUTES(ctypes.Structure):
    _fields_ = [("Sid", ctypes.c_void_p), ("Attributes", w.DWORD)]


class SECURITY_CAPABILITIES(ctypes.Structure):
    _fields_ = [("AppContainerSid", ctypes.c_void_p),
                ("Capabilities", ctypes.POINTER(SID_AND_ATTRIBUTES)),
                ("CapabilityCount", w.DWORD), ("Reserved", w.DWORD)]


class STARTUPINFOW(ctypes.Structure):
    _fields_ = [("cb", w.DWORD), ("lpReserved", w.LPWSTR), ("lpDesktop", w.LPWSTR), ("lpTitle", w.LPWSTR),
                ("dwX", w.DWORD), ("dwY", w.DWORD), ("dwXSize", w.DWORD), ("dwYSize", w.DWORD),
                ("dwXCountChars", w.DWORD), ("dwYCountChars", w.DWORD), ("dwFillAttribute", w.DWORD),
                ("dwFlags", w.DWORD), ("wShowWindow", w.WORD), ("cbReserved2", w.WORD),
                ("lpReserved2", ctypes.c_void_p), ("hStdInput", w.HANDLE),
                ("hStdOutput", w.HANDLE), ("hStdError", w.HANDLE)]


class STARTUPINFOEXW(ctypes.Structure):
    _fields_ = [("StartupInfo", STARTUPINFOW), ("lpAttributeList", ctypes.c_void_p)]


class PROCESS_INFORMATION(ctypes.Structure):
    _fields_ = [("hProcess", w.HANDLE), ("hThread", w.HANDLE),
                ("dwProcessId", w.DWORD), ("dwThreadId", w.DWORD)]


class SECURITY_ATTRIBUTES(ctypes.Structure):
    _fields_ = [("nLength", w.DWORD), ("lpSecurityDescriptor", ctypes.c_void_p), ("bInheritHandle", w.BOOL)]


EXTENDED_STARTUPINFO_PRESENT = 0x00080000
CREATE_NO_WINDOW = 0x08000000
HANDLE_FLAG_INHERIT = 0x00000001
STARTF_USESTDHANDLES = 0x00000100
GENERIC_WRITE = 0x40000000
CREATE_ALWAYS = 2
PROC_THREAD_ATTRIBUTE_SECURITY_CAPABILITIES = 0x00020009


def container_sid() -> ctypes.c_void_p | None:
    """Create the container if needed and return its SID."""
    sid = ctypes.c_void_p()
    userenv.CreateAppContainerProfile.argtypes = [
        w.LPCWSTR, w.LPCWSTR, w.LPCWSTR, ctypes.POINTER(SID_AND_ATTRIBUTES), w.DWORD,
        ctypes.POINTER(ctypes.c_void_p)]
    hr = userenv.CreateAppContainerProfile(CONTAINER, CONTAINER, "ctt gate container", None, 0,
                                           ctypes.byref(sid))
    if hr != 0:                                   # already exists, which is the normal case
        userenv.DeriveAppContainerSidFromAppContainerName.argtypes = [w.LPCWSTR, ctypes.POINTER(ctypes.c_void_p)]
        hr = userenv.DeriveAppContainerSidFromAppContainerName(CONTAINER, ctypes.byref(sid))
    return sid if hr == 0 and sid.value else None


def sid_string(sid: ctypes.c_void_p) -> str:
    out = w.LPWSTR()
    advapi32.ConvertSidToStringSidW.argtypes = [ctypes.c_void_p, ctypes.POINTER(w.LPWSTR)]
    advapi32.ConvertSidToStringSidW(sid, ctypes.byref(out))
    return out.value or ""


_SENTINEL = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "hermes" / "cache" / "ctt-container-grant.json"


def _sentinel_read() -> dict:
    try:
        return json.loads(_SENTINEL.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _sentinel_write(data: dict) -> None:
    try:
        _SENTINEL.parent.mkdir(parents=True, exist_ok=True)
        _SENTINEL.write_text(json.dumps(data), encoding="utf-8")
    except Exception:
        pass


def grant(directory: Path, sid: ctypes.c_void_p) -> bool:
    """Read and execute for the container inside `directory`. Windows enforces this, not our code."""
    text = sid_string(sid)
    if not text or not directory.exists():
        return False
    proc = subprocess.run(["icacls", str(directory), "/grant", "*%s:(OI)(CI)RX" % text,
                           "/T", "/C", "/Q"], capture_output=True, text=True)
    return proc.returncode == 0


def run(argv: list[str], cwd: Path, out_path: Path, sid: ctypes.c_void_p) -> tuple[int | None, str]:
    sec = SECURITY_ATTRIBUTES()
    sec.nLength = ctypes.sizeof(sec)
    sec.bInheritHandle = True
    handle = k32.CreateFileW(str(out_path), GENERIC_WRITE, 0x1 | 0x2, ctypes.byref(sec), CREATE_ALWAYS, 0x80, None)
    if handle == -1:
        return None, "CreateFile failed: %d" % ctypes.get_last_error()
    k32.SetHandleInformation(handle, HANDLE_FLAG_INHERIT, HANDLE_FLAG_INHERIT)

    size = ctypes.c_size_t(0)
    k32.InitializeProcThreadAttributeList(None, 1, 0, ctypes.byref(size))
    buffer = ctypes.create_string_buffer(size.value)
    if not k32.InitializeProcThreadAttributeList(buffer, 1, 0, ctypes.byref(size)):
        return None, "InitializeProcThreadAttributeList failed: %d" % ctypes.get_last_error()
    caps = SECURITY_CAPABILITIES()
    caps.AppContainerSid = sid
    caps.Capabilities = None
    caps.CapabilityCount = 0
    if not k32.UpdateProcThreadAttribute(buffer, 0, PROC_THREAD_ATTRIBUTE_SECURITY_CAPABILITIES,
                                         ctypes.byref(caps), ctypes.sizeof(caps), None, None):
        return None, "UpdateProcThreadAttribute failed: %d" % ctypes.get_last_error()

    si = STARTUPINFOEXW()
    si.StartupInfo.cb = ctypes.sizeof(STARTUPINFOEXW)
    si.StartupInfo.dwFlags = STARTF_USESTDHANDLES
    si.StartupInfo.hStdOutput = handle
    si.StartupInfo.hStdError = handle
    si.StartupInfo.hStdInput = None
    si.lpAttributeList = ctypes.cast(buffer, ctypes.c_void_p)
    pi = PROCESS_INFORMATION()
    command = ctypes.create_unicode_buffer(subprocess.list2cmdline(argv))
    if not k32.CreateProcessW(None, command, None, None, True,
                              EXTENDED_STARTUPINFO_PRESENT | CREATE_NO_WINDOW, None, str(cwd),
                              ctypes.byref(si), ctypes.byref(pi)):
        return None, "CreateProcess failed: %d" % ctypes.get_last_error()
    k32.WaitForSingleObject(pi.hProcess, 120000)
    code = w.DWORD()
    k32.GetExitCodeProcess(pi.hProcess, ctypes.byref(code))
    k32.CloseHandle(pi.hProcess); k32.CloseHandle(pi.hThread); k32.CloseHandle(handle)
    return code.value, ""


def main(argv: list[str]) -> int:
    allows: list[Path] = []
    rest = argv[1:]
    while rest and rest[0] == "--allow":
        allows.append(Path(rest[1]))
        rest = rest[2:]
    if rest and rest[0] == "--":
        rest = rest[1:]
    if not rest:
        print("usage: appcontainer_gate.py [--allow DIR]... -- <script.py> [args...]", file=sys.stderr)
        return 127
    work = Path(os.environ.get("CTT_GATE_WORK") or os.getcwd())
    sid = container_sid()
    if sid is None:
        print("container: could not create or derive %r, so the gate was not run. "
              "Set CTT_GATE_CONTAINMENT=audit to fall back to the in-process hook." % CONTAINER,
              file=sys.stderr)
        return 126
    # `sys.executable` on this host is a venv shim that spawns the real interpreter, and that spawn is
    # refused inside the container. The base interpreter is the one that has to be run and the one
    # whose directory has to be readable.
    interpreter = getattr(sys, "_base_executable", sys.executable)
    # The delegation caches are granted because a gate has to resolve a reviewer's delegation id, and
    # that means listing and stat-ing directories the host wrote. They hold reviewer transcripts, not
    # the user's files; the profile trees around them are not granted, so Documents, .ssh and browser
    # profiles stay unreachable. Widening this is the one change that would quietly undo the finding.
    home = Path.home()
    delegation_roots = [
        home / "AppData" / "Local" / "hermes" / "cache" / "delegation",
        home / ".hermes" / "cache" / "delegation",
    ]
    # Granting is idempotent but expensive - an icacls walk of the interpreter tree takes one to two
    # seconds. Doing it on every gate call made the runner slow enough that a container-per-gate was
    # abandoned once already, and slow-plus-flaky is how a security boundary gets switched off. The
    # static roots are granted once and remembered; the workspace is granted every run because it is
    # new every run.
    static_roots = [Path(__file__).resolve().parent.parent, Path(sys.base_prefix), Path(interpreter).parent,
                    *delegation_roots, *allows]
    sentinel = _sentinel_read()
    for directory in static_roots:
        if sentinel.get(str(directory)):
            continue
        if not directory.exists():
            # Nothing to grant. Absence is not a failure: this host has one delegation cache, not two.
            sentinel[str(directory)] = True
            continue
        if grant(directory, sid):
            sentinel[str(directory)] = True
        else:
            print("container: could not grant %s to the container. A gate that cannot read its own "
                  "script must not run; failing instead of falling back." % directory, file=sys.stderr)
            return 126
    _sentinel_write(sentinel)
    if not grant(work, sid):
        print("container: could not grant the workspace %s to the container." % work, file=sys.stderr)
        return 126
    out_path = Path(os.environ.get("CTT_GATE_OUT") or (Path(os.environ.get("TEMP", ".")) / "ctt-gate-out.txt"))
    code, err = run([interpreter, *rest], work, out_path, sid)
    text = out_path.read_text(encoding="utf-8", errors="ignore") if out_path.exists() else ""
    if err:
        print("container: %s" % err, file=sys.stderr)
        return 126
    sys.stdout.write(text)
    return int(code or 0)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
