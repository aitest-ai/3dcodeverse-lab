"""Restore the immutable pose-fit experiment; refuse replacement or an unpinned download."""
import hashlib,json,subprocess,zipfile
from pathlib import Path
R=Path(__file__).resolve().parents[1]
ARTIFACT=15384950787
SHA='d5ffe59fd6b5805b8cc730d95de9e3f5b7c25fe8bec8d27d64ae882ed899264a'
LOCK={'vivi':('20b6c272852800b1d85d1646ff084892124c3d56bd7a358dc55c5d1fd5b4736b','58774d9fb3663a29a13c125724b55f5f0ca74462a3566d7a48afffebc183aa22'),'vita':('ae7ca13e26081af247440986a5d487883e87764462111f0e8f8f38b917387913','71fa5366e979f158f59be06dbf5310265112cc6927046fb68ef6e1b16ae81a27')}
def verify():
 for key,(glb,mother) in LOCK.items():
  fit=json.loads((R/'experiments-v20'/(key+'-fit.json')).read_text())
  for suffix,sha in [('glb',glb),('blend',mother)]:
   assert hashlib.sha256((R/'experiments-v20'/(key+'-ease.'+suffix)).read_bytes()).hexdigest()==sha
  assert fit['model_sha256']==glb and fit['mother_sha256']==mother
def main():
 if (R/'experiments-v20/vita-fit.json').exists():verify();return
 archive=R/'work/v20/pose-fit.zip';archive.parent.mkdir(parents=True,exist_ok=True)
 if not archive.exists():
  with archive.open('wb') as out:subprocess.run(['gh','api',f'repos/aitest-ai/3dcodeverse-lab/actions/artifacts/{ARTIFACT}/zip'],stdout=out,check=True)
 assert hashlib.sha256(archive.read_bytes()).hexdigest()==SHA
 with zipfile.ZipFile(archive) as z:
  assert z.testzip() is None
  for name in z.namelist():
   assert not Path(name).is_absolute() and '..' not in Path(name).parts
   if name.endswith('/'):continue
   assert name.startswith(('experiments-v20/','evidence-v20/')),name
   p=R/name;raw=z.read(name);p.parent.mkdir(parents=True,exist_ok=True)
   if p.exists():assert p.read_bytes()==raw,('Refuse overwrite',name)
   else:p.write_bytes(raw)
 verify()
 print('V20_PINNED_FIT_PASS')
if __name__=='__main__':main()
