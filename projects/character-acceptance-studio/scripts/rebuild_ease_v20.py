"""Rebuild the selected recorded fit from the fixed mother; output must be a new directory."""
import bpy,os,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'scripts'))
from bootstrap_inputs_v19 import LOCK
from v06.motion_overlay import MotionOverlay
from v20.clearance import add_native,activate,export
OUT=Path(os.environ.get('STUDIO_V20_OUT',str(R/'work/v20-rebuild')))
OUT.mkdir(parents=True,exist_ok=False)
for key,version in [('vivi','0.6.0'),('vita','0.5.0')]:
    fit=json.loads((R/'experiments-v20'/(key+'-fit.json')).read_text())
    base=R/'inputs-v19/library-v18'/('vroid-'+key+'-motion-review')/version
    assert all(hashlib.sha256((base/n).read_bytes()).hexdigest()==sha for n,sha in LOCK['vroid-'+key+'-motion-review/'+version].items())
    bpy.ops.wm.open_mainfile(filepath=str(base/'model.blend'))
    add_native(bpy.data.objects['Body'],{int(i):Vector(d) for i,d in fit['offsets_local_m'].items()})
    activate('Idle');bpy.context.scene.frame_set(0)
    o=MotionOverlay(base/'model.glb');export(o,bpy.data.objects['Body'])
    sha=o.save(OUT/(key+'-ease.glb'))
    assert sha==fit['model_sha256']
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/(key+'-ease.blend')),compress=True)
print('V20_RECORDED_FIT_REBUILD_PASS')
