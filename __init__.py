"""CTT all-in-one plugin entry point."""
from pathlib import Path
import importlib.util
import sys
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('ctt_host_entry',HERE/'ctt_host.py')
host=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=host
spec.loader.exec_module(host)
register=host.register
bootstrap=host.bootstrap
