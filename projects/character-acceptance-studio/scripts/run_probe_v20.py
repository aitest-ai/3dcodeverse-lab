import os,subprocess,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];os.chdir(R)
subprocess.run([sys.executable,'scripts/bootstrap_inputs_v20.py'],check=True)
subprocess.run([os.environ['BLENDER_BIN'],'-b','-t','4','--python-exit-code','1','--python','scripts/probe_clearance_v20.py'],check=True)
