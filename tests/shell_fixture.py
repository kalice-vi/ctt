"""Resolve the native shell used by real shell-mutation test fixtures."""
import os
from pathlib import Path
import shutil


def native_bash():
    """Avoid Windows's WSL launcher; test with Git's native POSIX shell."""
    if os.name == 'nt':
        git = shutil.which('git')
        if not git:
            raise RuntimeError('Git for Windows is required for shell fixtures')
        executable = Path(git).resolve()
        # Git distributions use cmd/, bin/ or MSYS ucrt64/bin/ launchers.
        for parent in list(executable.parents)[:3]:
            for relative in ('bash.exe', 'bin/bash.exe', 'usr/bin/bash.exe'):
                candidate = parent / relative
                if candidate.is_file():
                    return str(candidate)
        raise RuntimeError('Git for Windows bash.exe was not found beside Git')
    shell = shutil.which('bash')
    if not shell:
        raise RuntimeError('bash is required for shell fixtures')
    return shell
