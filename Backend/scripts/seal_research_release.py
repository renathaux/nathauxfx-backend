"""Build-time immutable overlay evidence; never called by application startup.

Preserves the verifier and all source bytes. No database, broker or recovery
imports. Resealing is not permission to acquire production execution authority.
"""
import argparse,hashlib,json,os,pathlib,re,stat

def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
ALLOWED_CHANGED={
 'Backend/services/research_runner.py',
 'Backend/research_core/runner.cjs','Backend/research_core/manifest.json',
 'Backend/research_core/research-execution.js',
 'Backend/closed_market_bootstrap.py','Backend/routes/settings.py',
 'Backend/services/customer_forex_guard.py','Backend/services/strategy_simulator.py',
 'Backend/routes/strategy_simulator.py',
}
ALLOWED_NEW={
 'Backend/research_only_bootstrap.py','Backend/services/research_chart_reader.py',
 'Backend/services/ctrader_historical_decoder.py','Backend/services/research_runner.py',
 'Backend/routes/research.py','Backend/services/chart_transport_errors.py',
}

def seal(root,anchor,commit,base):
 root=pathlib.Path(root);anchor=pathlib.Path(anchor)
 if not re.fullmatch('[0-9a-f]{40}',commit)or not re.fullmatch('sha256:[0-9a-f]{64}',base):raise ValueError('Invalid immutable release identity')
 expected=json.loads(anchor.read_bytes());old_bytes=(root/'certification-source-manifest.json').read_bytes()
 if sha(old_bytes)!=expected['source_manifest_sha256']:raise ValueError('Inherited manifest does not match anchor')
 record=json.loads((root/'build-record.json').read_bytes())
 if any(record.get(k)!=v for k,v in expected.items()):raise ValueError('Inherited record differs from anchor')
 old=json.loads(old_bytes);entries={x['path']:x for x in old['files']};changed=[];new=[]
 for name,item in entries.items():
  path=root/name
  if path.is_symlink()or not path.is_file():raise ValueError('Declared source missing or symlink')
  b=path.read_bytes()
  if sha(b)!=item['sha256']or len(b)!=item['size']:
   if name not in ALLOWED_CHANGED:raise ValueError('Unexpected changed source: '+name)
   changed.append(name)
 for path in root.rglob('*'):
  rel=path.relative_to(root).as_posix()
  if '.git'in path.relative_to(root).parts:continue
  if path.is_symlink():raise ValueError('Symlink in sealed source')
  if path.is_file()and path.suffix.lower()in{'.py','.pyc','.pyo','.so','.pyd','.pth','.zip'}and rel not in entries:
   if rel not in ALLOWED_NEW:raise ValueError('Unexpected importable source: '+rel)
   new.append(rel);entries[rel]={'path':rel,'mode':'100644'}
 # Canonical research modules/manifest are release inputs as well as Python code.
 for path in (root/'Backend/research_core').iterdir():
  if path.is_file()and path.suffix in{'.js','.cjs','.json'}:
   rel=path.relative_to(root).as_posix();entries.setdefault(rel,{'path':rel,'mode':'100644'})
 for path in (root/'Backend/research_data').glob('*'):
  if path.is_file()and path.suffix in{'.data','.json'}:
   rel=path.relative_to(root).as_posix();entries.setdefault(rel,{'path':rel,'mode':'100644'})
 for rel,item in entries.items():
  b=(root/rel).read_bytes();item.update(size=len(b),sha256=sha(b));os.chmod(root/rel,0o555 if item['mode']=='100755'else 0o444)
 manifest={'schema':'flowsignal-certification-source/v1','packaging_source_sha':commit,'files':[entries[k]for k in sorted(entries)]};mb=canonical(manifest)
 updated={**expected,'packaging_source_sha':commit,'source_manifest_sha256':sha(mb),'base_image_digest':base}
 for p,b in [(root/'certification-source-manifest.json',mb),(root/'build-record.json',canonical(updated)),(anchor,canonical(updated))]:
  p.write_bytes(b);p.chmod(0o444)
 for rel,key in [('Backend/requirements.production.lock','dependency_lock_sha256'),('Backend/requirements.production.metadata.json','dependency_metadata_sha256')]:
  path=root/rel
  if sha(path.read_bytes())!=updated[key]:raise ValueError('Certified dependency input changed')
  path.chmod(0o444)
 for directory in sorted((p for p in root.rglob('*')if p.is_dir()and '.git'not in p.relative_to(root).parts),key=lambda p:len(p.parts),reverse=True):directory.chmod(0o555)
 root.chmod(0o555);anchor.parent.chmod(0o555)
 return {'packagingSource':commit,'sourceManifestSha256':sha(mb),'declaredFiles':len(entries),'changedDeclaredFiles':sorted(changed),'newPythonInputs':sorted(new),'verifierChanged':False,'certifiedDependenciesChanged':False,'runtimeStartupInvoked':False,'productionRecoveryAdmission':'NOT_GRANTED'}

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--anchor',required=True);p.add_argument('--commit',required=True);p.add_argument('--base',required=True);a=p.parse_args();print(json.dumps(seal(a.root,a.anchor,a.commit,a.base),sort_keys=True))
