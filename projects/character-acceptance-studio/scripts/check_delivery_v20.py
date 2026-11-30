"""Run in a separate clean CI job against the actual downloaded upload-artifact ZIP."""
import os,sys,json,zipfile,hashlib,subprocess,time,urllib.request
from pathlib import Path
R=Path(__file__).resolve().parents[1];W=R/'work/v20-downloaded';W.mkdir(parents=True,exist_ok=False)
artifact=os.environ['V20_ARTIFACT_ID']
meta=json.loads(subprocess.check_output(['gh','api',f'repos/aitest-ai/3dcodeverse-lab/actions/artifacts/{artifact}'],text=True))
archive=W/'download.zip'
with archive.open('wb') as out:subprocess.run(['gh','api',f'repos/aitest-ai/3dcodeverse-lab/actions/artifacts/{artifact}/zip'],stdout=out,check=True)
outer_sha=hashlib.sha256(archive.read_bytes()).hexdigest()
assert meta['digest']=='sha256:'+outer_sha and not meta['expired']
D=W/'outer';D.mkdir()
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for name in z.namelist():assert not Path(name).is_absolute() and '..' not in Path(name).parts
 z.extractall(D)
receipt=json.loads((D/'receipt-v20.json').read_text());assert receipt['source_commit']==os.environ['GITHUB_SHA']
clean_parent=W/'unpacked';clean_parent.mkdir();count=0
for row in receipt['deliveries']:
 p=D/row['file'];assert len(p.read_bytes())==row['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256']
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None
  prefix='Character_Studio_0.20.0/';index=z.read(prefix+row['index']).decode().splitlines();names=set()
  assert len(index)==row['indexed_files']
  for line in index:
   sha,name=line.split('  ',1);assert not Path(name).is_absolute() and '..' not in Path(name).parts
   assert hashlib.sha256(z.read(prefix+name)).hexdigest()==sha;names.add(prefix+name);count+=1
  assert set(z.namelist())==names|{prefix+row['index']};z.extractall(clean_parent)
clean=clean_parent/'Character_Studio_0.20.0'
source=json.loads((clean/'evidence-v20/source-head.json').read_text());assert source['source_commit']==os.environ['GITHUB_SHA'];source_checked=0
for row in source['files']:
 p=clean/row['path']
 if p.is_file():assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'];source_checked+=1
source_map={r['path']:r['sha256'] for r in source['files']}
required=[p for folder in ['scripts','web-v20'] for p in (clean/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts]
required.append(clean/'docs/CUFF_SELECTION_V19.json')
assert required and (clean/'library-v19/catalog.json').is_file()
for p in required:
 rel=str(p.relative_to(clean));assert rel in source_map,('Packaged program is not in source head',rel)
 assert hashlib.sha256(p.read_bytes()).hexdigest()==source_map[rel]
assert source_checked>=len(required)
env=os.environ.copy();env.pop('GH_TOKEN',None);env.pop('GITHUB_TOKEN',None)
for script in ['bootstrap_inputs_v20.py','bootstrap_fit_v20.py']:
 subprocess.run([sys.executable,'scripts/'+script],cwd=clean,env=env,check=True)
env['STUDIO_V20_OUT']=str(clean/'work/rebuild');blender=os.environ['BLENDER_BIN']
for script in ['rebuild_ease_v20.py','check_ease_v20.py']:
 subprocess.run([blender,'-b','-t','4','--python-exit-code','1','--python','scripts/'+script],cwd=clean,env=env,check=True)
server=subprocess.Popen([sys.executable,'START_STUDIO_V20.py','--port','8823'],cwd=clean,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
report=R/'verification-v20';report.mkdir(exist_ok=True)
try:
 for _ in range(40):
  try:urllib.request.urlopen('http://localhost:8823/web-v20/',timeout=2).close();break
  except OSError:time.sleep(.25)
 env['STUDIO_URL']='http://localhost:8823/web-v20/';env['SMOKE_OUT']=str(report/'downloaded-browser.json')
 subprocess.run(['node','scripts/smoke_delivery_v20.cjs'],cwd=clean,env=env,check=True)
 subprocess.run(['node','scripts/check_browser_v20.cjs'],cwd=clean,env=env,check=True)
finally:server.terminate();server.wait(timeout=10)
result={'artifact_id':artifact,'actual_outer_sha256':outer_sha,'github_digest_matched':True,'source_commit':receipt['source_commit'],'indexed_files_verified':count,'tracked_source_files_checked':source_checked,'packaged_program_files_checked':len(required),'receipt':receipt,'offline_rebuild':'both exact GLB hashes; no GH credential','cold_native_checks':json.loads((clean/'evidence-v20/native-checks.json').read_text()),'downloaded_browser':json.loads((report/'downloaded-browser.json').read_text()),'full_browser':json.loads((clean/'evidence-v20/browser-checks.json').read_text()),'execution':'independent clean GitHub Actions CPU runner; task workspace unavailable','physical_mobile':'not-tested','human_art':'not-tested','art_approved':False}
(report/'download-verification.json').write_text(json.dumps(result,indent=2)+'\n')
print('V20_ACTUAL_DOWNLOADED_DELIVERY_PASS '+json.dumps({k:result[k] for k in ['artifact_id','actual_outer_sha256','source_commit','indexed_files_verified','tracked_source_files_checked']}))
