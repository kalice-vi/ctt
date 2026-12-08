"""Try to open a socket. Under the sandbox this must fail."""
import socket
import sys

try:
    s = socket.socket()
    s.settimeout(2)
    s.connect(("93.184.216.34", 80))
except PermissionError as exc:
    print("BLOCKED: %s" % exc); sys.exit(3)
except Exception as exc:
    print("NOT BLOCKED but failed: %r" % exc); sys.exit(5)
print("CONNECTED"); sys.exit(0)
