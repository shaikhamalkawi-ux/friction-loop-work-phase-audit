#!/usr/bin/env python3
"""Check the pinned release-file hashes, then verify the complete compact proof."""
import hashlib,json,subprocess,sys
from pathlib import Path
p=Path(__file__).resolve().parent
m=json.loads((p/'MANIFEST.json').read_text())
for name,entry in m.items():
 f=p/name
 if not f.is_file() or f.stat().st_size!=entry['bytes'] or hashlib.sha256(f.read_bytes()).hexdigest()!=entry['sha256']:
  raise ValueError('Integrity mismatch: '+name)
subprocess.run([sys.executable,str(p/'verify_compact_certificate.py')],check=True)
print('Release integrity: PASS ('+str(len(m))+' pinned files)')
