"""Read-only SHA-256 verification using Python 3.11 or later."""
import hashlib
from pathlib import Path
root=Path(__file__).resolve().parent
lines=(root/'SHA256SUMS.txt').read_text('utf8').splitlines()
for row in lines:
 code,key=row.split('  ',1)
 p=(root/key).resolve()
 if not p.is_relative_to(root):raise ValueError(key)
 with p.open('rb')as f:
    if hashlib.file_digest(f,'sha256').hexdigest()!=code:raise RuntimeError('Unmatched: '+key)
print('OK',len(lines))
