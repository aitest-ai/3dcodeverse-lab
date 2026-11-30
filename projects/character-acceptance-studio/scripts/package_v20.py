"""Immutable runtime and editable sources, every file indexed by SHA-256."""
import json,hashlib,zipfile
from pathlib import Path
R=Path(__file__).resolve().parents[1];D=R/'deliveries-v20';D.mkdir(exist_ok=True);prefix='Character_Studio_0.20.0'
def files(folder):return [p for p in (R/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='.gitignore']
def make(kind,paths):
 dst=D/(prefix+'_'+kind+'.zip')
 if dst.exists():raise RuntimeError('Immutable ZIP exists '+str(dst))
 rows=[]
 with zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for p in sorted(set(paths)):
   raw=p.read_bytes();rel=str(p.relative_to(R));z.writestr(prefix+'/'+rel,raw);rows.append(hashlib.sha256(raw).hexdigest()+'  '+rel)
  index=kind.upper()+'_FILES_V20.sha256';z.writestr(prefix+'/'+index,'\n'.join(rows)+'\n')
 with zipfile.ZipFile(dst) as z:assert z.testzip() is None
 return {'file':dst.name,'bytes':dst.stat().st_size,'sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),'indexed_files':len(rows),'index':index}
runtime=[];sources=[]
for f in ['library-v20','inputs-v19/library-v18','experiments-v20']:
 for p in files(f):(sources if p.suffix=='.blend' else runtime).append(p)
for f in ['web-v20','web/vendor','web-v04/vendor','evidence-v20','scripts/v05','scripts/v06','scripts/v17','scripts/v18','scripts/v19','scripts/v20']:runtime.extend(files(f))
runtime.extend([R/'docs/CUFF_SELECTION_V19.json',R/'library-v19/catalog.json']);runtime.append(R/'scripts/bootstrap_inputs_v19.py');runtime.extend(p for p in (R/'scripts').glob('*v20*') if p.is_file());runtime.extend([R/'START_STUDIO_V20.py',R/'START_WINDOWS_V20.cmd',R/'README_V20.md',R/'AGENTS.md']);runtime.extend((R/'docs').glob('*V20*'));runtime.extend(R.glob('THIRD_PARTY*.md'))
for key in ['vivi','vita']:
 sources.extend(p for p in files('library-v04/vroid-'+key+'/1.0.0') if p.suffix in ['.blend','.glb'] or 'textures' in p.parts);sources.append(R/'sources-v04/vroid'/(key.title()+'.vrm'));sources.append(R/'sources-v04/license-evidence'/('vroid2.html' if key=='vivi' else 'vroid3.html'))
import subprocess
source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
tracked=subprocess.check_output(['git','ls-files','-z','--',str(R)],cwd=R,text=True).split('\0')
source_rows=[]
for name in tracked:
 if not name:continue
 p=R/name
 if p.is_file():source_rows.append({'path':name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
(R/'evidence-v20/source-head.json').write_text(json.dumps({'source_commit':source_commit,'files':source_rows},indent=2)+'\n')
runtime.append(R/'evidence-v20/source-head.json')
receipt={'source_commit':source_commit,'version':'0.20.0','deliveries':[make('Runtime',runtime),make('Sources',sources)],'usage':'Extract both into the same Character_Studio_0.20.0 folder. Runtime alone supports browser review. Both support offline reconstruction.','asset_versions_changed':False,'experiments_status':'Vivi partial numerical improvement with cloth-self regression; Vita rejected zero-offset fallback; neither accepted','art_approved':False,'game_ready':False};(D/'receipt-v20.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
