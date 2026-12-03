# Syncing a change into the plugin copies

`shutil.copy2` keeps the source mtime. If a `__pycache__` entry is newer than the copied file,
Python loads the cached bytecode and the change never reaches the process - the run then behaves
like the old code while every copy on disk looks correct. That cost three rounds of measuring a
stale sentence.

After copying, clear the caches and stamp the mtimes:

    for c in copies:
        for pc in c.rglob('__pycache__'): shutil.rmtree(pc, ignore_errors=True)
        for f in c.glob('*.py'): os.utime(f, None)

Verify by importing, not by reading the file:

    python -c "import sys; sys.path.insert(0,r'<copy>'); import ctt_runtime; print(ctt_runtime.open_page_note('w','p','h')[:80])"
