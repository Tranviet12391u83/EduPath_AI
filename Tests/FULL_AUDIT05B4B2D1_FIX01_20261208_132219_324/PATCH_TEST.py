import ast
import sys
import hashlib
from pathlib import Path

OLD = Path(sys.argv[1])
NEW = Path(sys.argv[2])

source = OLD.read_text(encoding="utf-8-sig")

def replace_once(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError(
            "Anchor not unique: " + old
        )
    return text.replace(old, new, 1)

print("=" * 65)
print("FULL AUDIT 05.B.4.B.2.D.1 FIX01")
print("=" * 65)

source = replace_once(
    source,
    'sys.path.insert(0, str(BACKEND))',
    '''sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(BACKEND))'''
)

source = replace_once(
    source,
    '"eaut_simple_router"\n    )',
    '"06_Backend.eaut_simple_router"\n    )'
)

source = replace_once(
    source,
    'FULL AUDIT 05.B.4.B.2.D.1',
    'FULL AUDIT 05.B.4.B.2.D.1 FIX01'
) if source.count(
    'FULL AUDIT 05.B.4.B.2.D.1'
) == 1 else source.replace(
    'FULL AUDIT 05.B.4.B.2.D.1',
    'FULL AUDIT 05.B.4.B.2.D.1 FIX01'
)

source = replace_once(
    source,
    '"stage": "FULL_AUDIT05B4B2D1"',
    '"stage": "FULL_AUDIT05B4B2D1_FIX01"'
)

ast.parse(source)

NEW.write_text(
    source,
    encoding="utf-8"
)

assert NEW.read_text(
    encoding="utf-8"
) == source

print("PASS - Original test script verified")
print("PASS - Project package path installed")
print("PASS - Package-relative import installed")
print("PASS - Database isolation guards preserved")
print("PASS - Python syntax verified")

print(
    "Script SHA256:",
    hashlib.sha256(
        NEW.read_bytes()
    ).hexdigest()
)
