"""Release-time copy of committed canonical frontend JS; never called by API.

Usage: python Backend/scripts/vendor_research_core.py /absolute/frontend/repo
Refuses uncommitted canonical files. Existing backend files change only after all
source reads/hashes succeed; manifest is replaced last (partial copies fail closed).
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

FILES = ('research-rational.js','research-eligibility.js','research-controlled.js','research-execution.js', 'historical-integrity.js', 'manual-replay-indicator.js',
         'integrity-backtest.js', 'research-strategies.js')


def vendor(frontend_root):
    repo = Path(frontend_root).resolve()
    relative = [f'Frontend/manual-replay/{name}' for name in FILES]
    commit = subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD'], text=True).strip()
    dirty = subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain', '--', *relative], text=True)
    if dirty:
        raise ValueError('Commit canonical sources before vendoring')
    contents = {name: (repo / rel).read_bytes() for name, rel in zip(FILES, relative)}
    manifest = {'sourceCommit': commit, 'files': {name: hashlib.sha256(body).hexdigest() for name, body in contents.items()}}
    target = Path(__file__).resolve().parents[1] / 'research_core'
    for name, body in contents.items():
        temp = target / (name + '.pending')
        temp.write_bytes(body)
        temp.replace(target / name)
    pending = target / 'manifest.json.pending'
    pending.write_text(json.dumps(manifest, indent=2) + '\n')
    pending.replace(target / 'manifest.json')
    return manifest


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Pass the canonical frontend repository path')
    print(json.dumps(vendor(sys.argv[1]), indent=2))
