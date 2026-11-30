"""Build an isolated review, verify native/browser parity, then package exact sources."""
import os,sys,json,subprocess,time,urllib.request,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[1];os.chdir(R)
def run(args):subprocess.run(args,check=True)
def py(name):run([sys.executable,'scripts/'+name])
py('bootstrap_inputs_v20.py');py('bootstrap_fit_v20.py')
run([os.environ['BLENDER_BIN'],'-b','-t','4','--python-exit-code','1','--python','scripts/check_ease_v20.py'])
py('prepare_registry_v20.py')
for key in ['vivi','vita']:
 w=R/'work/v20-structure'/key;w.mkdir(parents=True,exist_ok=False)
 for ext in ['glb','blend']:shutil.copy2(R/'experiments-v20'/(key+'-ease.'+ext),w/(key+'-ease.'+ext))
 shutil.copy2(R/'experiments-v20'/(key+'-manifest.json'),w/'asset_manifest.json')
 run([sys.executable,'scripts/v20/validate_glb.py',str(w)])
 shutil.copy2(w/'validation.json',R/'evidence-v20'/(key+'-structure.json'))
server=subprocess.Popen([sys.executable,'START_STUDIO_V20.py'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
 for _ in range(40):
  try:urllib.request.urlopen('http://localhost:8822/web-v20/',timeout=2).close();break
  except OSError:time.sleep(.25)
 run(['node','scripts/check_browser_v20.cjs'])
 run(['node','scripts/capture_motion_v20.cjs'])
 run(['node','scripts/emit_previews_v20.cjs'])
finally:server.terminate();server.wait(timeout=10)
py('package_v20.py')
