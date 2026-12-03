"""CTT all-in-one plugin entry point.

A profile that enables this plugin gets a copy of this tree, bytecode cache included. On one
recorded arm that cache was decisive: `__pycache__/ctt_host.cpython-314.pyc` still described a
40180-byte `ctt_host.py` while the source beside it had grown to 44865, and the run behaved like
the older module - the per-turn page reminder and the tool-result note simply never happened-
while every receipt said the loaded tree matched the release. Bytecode that no longer describes
the source beside it is not a cache, it is a different program, so drop it and load what shipped.
"""
from pathlib import Path
import importlib.util
import sys
HERE=Path(__file__).resolve().parent


def _drop_stale_bytecode():
    """Remove a cached module that no longer describes the source beside it."""
    source=HERE/'ctt_host.py'
    if not source.is_file(): return []
    stat=source.stat(); dropped=[]
    for cached in (HERE/'__pycache__').glob('ctt_host.*.pyc'):
        try:
            header=cached.read_bytes()[:16]
        except OSError:
            continue
        if len(header)<16:
            dropped.append(cached); cached.unlink(missing_ok=True); continue
        # PEP 552 header: magic, flags, source mtime, source size
        flags=int.from_bytes(header[4:8],'little')
        mtime=int.from_bytes(header[8:12],'little')
        size=int.from_bytes(header[12:16],'little')
        if flags & 1:  # hash-based pyc carries no source stamp to compare
            continue
        if size!=stat.st_size or mtime!=int(stat.st_mtime):
            try:
                cached.unlink(); dropped.append(cached)
            except OSError:
                pass
    return dropped


DROPPED_BYTECODE=[p.name for p in _drop_stale_bytecode()]

spec=importlib.util.spec_from_file_location('ctt_host_entry',HERE/'ctt_host.py')
host=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=host
spec.loader.exec_module(host)
register=host.register
bootstrap=host.bootstrap
