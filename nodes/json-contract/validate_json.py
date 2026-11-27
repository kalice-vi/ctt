"""Read-only JSON shape check for locally produced files."""
import json
import sys


def check(path, required=()):
    with open(path, encoding='utf-8') as handle:
        data = json.load(handle)
    missing = [key for key in required if key not in data]
    return {'ok': not missing, 'missing': missing, 'type': type(data).__name__}


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit('usage: validate_json.py FILE [KEY ...]')
    print(json.dumps(check(sys.argv[1], sys.argv[2:]), sort_keys=True))
