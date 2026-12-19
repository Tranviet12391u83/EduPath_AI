import ast
import sys
import hashlib
from pathlib import Path

old = Path(sys.argv[1])
new = Path(sys.argv[2])

source = old.read_text(encoding="utf-8-sig")

before = 'source = original_router.decode("utf-8-sig")'

after = (
    'source = original_router.decode("utf-8-sig")'
    '.replace("\\r\\n", "\\n").replace("\\r", "\\n")'
)

if source.count(before) != 1:
    raise RuntimeError("FAIL - Source anchor not unique")

patched = source.replace(before, after, 1)

ast.parse(patched)

new.write_text(patched, encoding="utf-8")

assert new.read_text(encoding="utf-8") == patched

print("PASS - Original installer found")
print("PASS - Unique patch anchor verified")
print("PASS - CRLF/LF normalization installed")
print("PASS - Python syntax verified")
print("PASS - New installer created")

print(
    "Installer SHA256:",
    hashlib.sha256(new.read_bytes()).hexdigest()
)
