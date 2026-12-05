import importlib.util,json,hashlib,pathlib
import pytest
spec=importlib.util.spec_from_file_location('seal_research_release',pathlib.Path(__file__).parents[1]/'scripts/seal_research_release.py');M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)

@pytest.fixture
def release(tmp_path):
 root=tmp_path/'app';backend=root/'Backend';backend.mkdir(parents=True);(backend/'research_core').mkdir();(backend/'research_core/a.js').write_text('module.exports = 1;');guard=backend/'services/customer_forex_guard.py';guard.parent.mkdir();guard.write_text('original = True\n');lock=backend/'requirements.production.lock';lock.write_text('pinned-dependency');meta=backend/'requirements.production.metadata.json';meta.write_text('{}')
 manifest={'schema':'flowsignal-certification-source/v1','packaging_source_sha':'a'*40,'files':[{'path':'Backend/services/customer_forex_guard.py','mode':'100644','sha256':M.sha(guard.read_bytes()),'size':guard.stat().st_size}]};mb=M.canonical(manifest);(root/'certification-source-manifest.json').write_bytes(mb)
 expected={'packaging_source_sha':'a'*40,'source_manifest_sha256':M.sha(mb),'dependency_lock_sha256':M.sha(lock.read_bytes()),'dependency_metadata_sha256':M.sha(meta.read_bytes()),'base_image_digest':'sha256:'+'b'*64};(root/'build-record.json').write_bytes(M.canonical(expected));anchor=tmp_path/'anchor/expectations.json';anchor.parent.mkdir();anchor.write_bytes(M.canonical(expected));return root,anchor

def test_seal_updates_only_release_evidence_and_preserves_source(release):
 root,anchor=release;f=root/'Backend/services/customer_forex_guard.py';f.write_text('corrected = True\n');before=f.read_bytes();result=M.seal(root,anchor,'c'*40,'sha256:'+'d'*64);assert f.read_bytes()==before
 record=json.loads((root/'build-record.json').read_bytes());assert record==json.loads(anchor.read_bytes());manifest=json.loads((root/'certification-source-manifest.json').read_bytes());assert record['source_manifest_sha256']==M.sha(M.canonical(manifest));assert manifest['packaging_source_sha']=='c'*40;assert 'Backend/research_core/a.js'in{x['path']for x in manifest['files']};assert not(f.stat().st_mode&0o222);assert result['runtimeStartupInvoked']is False

def test_undeclared_unapproved_python_rejected(release):
 root,anchor=release;(root/'Backend/rogue.py').write_text('unexpected=True')
 with pytest.raises(ValueError,match='Unexpected importable'):M.seal(root,anchor,'c'*40,'sha256:'+'d'*64)

def test_anchor_mismatch_not_repaired_away(release):
 root,anchor=release;(root/'certification-source-manifest.json').write_text('{}')
 with pytest.raises(ValueError,match='Inherited manifest'):M.seal(root,anchor,'c'*40,'sha256:'+'d'*64)

def test_dependency_change_rejected(release):
 root,anchor=release;(root/'Backend/requirements.production.lock').write_text('unapproved-version')
 with pytest.raises(ValueError,match='dependency input'):M.seal(root,anchor,'c'*40,'sha256:'+'d'*64)
