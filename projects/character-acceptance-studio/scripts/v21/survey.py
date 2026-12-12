"""Read the native meshes and fit landmarks before choosing pattern parameters."""
import bpy,json,hashlib
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[2]
def rounded(v):return [round(x,4) for x in v]
def emit(*args):print("MESH21",*args,flush=True)
for asset in ['harbor-courier-review','taiwan-oldman-review']:
 d=R/'assets'/asset/'0.3.0'
 for p in sorted(d.glob('*')):
  if p.is_file() and p.suffix in ('.blend','.glb') or p.name=='skeleton-profile.json':emit('FILE',p.name,hashlib.sha256(p.read_bytes()).hexdigest())
 bpy.ops.wm.open_mainfile(filepath=str(d/(asset+'.blend')))
 rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
 rig.animation_data_clear();rig.location=(0,0,0);rig.rotation_quaternion=(1,0,0,0);rig.data.pose_position='REST';bpy.context.view_layer.update()
 emit(asset,'rig',rig.name,rounded(rig.scale),rounded(rig.rotation_euler))
 for b in rig.data.bones:
  if not b.name.endswith('_r') and not any(x in b.name for x in ('thumb','pinky','ring','index','middle')):emit('B',b.name,rounded(rig.matrix_world@b.head_local),rounded(rig.matrix_world@b.tail_local))
 for o in sorted(bpy.context.scene.objects,key=lambda o:o.name):
  if o.type!='MESH':continue
  v=[o.matrix_world@x.co for x in o.data.vertices]
  if not v:continue
  emit('OBJECT',o.name,len(v),rounded(map(min,zip(*v))),rounded(map(max,zip(*v))),[m.name if m else None for m in o.data.materials],[(m.type,m.show_viewport) for m in o.modifiers],rounded(o.scale),rounded(o.location),[k.name for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else [])
  if o.name in ['LinXi_Anatomy','TrueMPFBBody_oldman','Original_Tailored_Jacket'] or 'tshirt' in o.name.lower():
   for zmm in range(900,1871,20):
    z=zmm*.001;points=[p for p in v if abs(p.z-z)<.011 and abs(p.x)<(.16 if z>1.48 else .235)]
    if points:emit('SLICE',o.name,zmm,len(points),rounded([max(abs(x.x) for x in points),min(x.y for x in points),max(x.y for x in points)]))
 for m in bpy.data.materials:
  if m.users and m.node_tree:
   emit('MAT',m.name,[(rounded(n.inputs['Base Color'].default_value),n.inputs['Base Color'].is_linked) for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'],[(n.image.name,list(n.image.size)) for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image])
