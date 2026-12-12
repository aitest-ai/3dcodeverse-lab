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
  emit('OBJECT',o.name,len(v),len(o.data.polygons))
  if o.name in ('TrueMPFBBody_oldman','LinXi_Anatomy','Original_Tapered_Trousers','TrueMPFBBody_oldman.high-poly','OpenSourceCloth_oldman_toigo_wool_pants','TrueMPFBBody_oldman.shoes03','Original_Tailored_Jacket','Merged_Shirt_oat_canvas','Merged_Hair_chestnut','Merged_Hair_soft_copper','Eyes','OpenSourceCloth_oldman_toigo_basic_tucked_t-shirt'):
   links=[set() for _ in v]
   for edge in o.data.edges:
    i,j=edge.vertices;links[i].add(j);links[j].add(i)
   seen=set();islands=[]
   for i in range(len(v)):
    if i in seen:continue
    todo=[i];seen.add(i);island=[]
    while todo:
     j=todo.pop();island.append(v[j])
     for a in links[j]-seen:todo.append(a);seen.add(a)
    islands.append(island)
   emit('PART',o.name,len(islands),[(len(isle),rounded(map(min,zip(*isle))),rounded(map(max,zip(*isle)))) for isle in sorted(islands,key=len,reverse=True)[:14]])
   if 'pants' in o.name or 'Trousers' in o.name:
    for z in [x/100 for x in range(10,103,4)]:
     pts=[p for p in v if p.x>=0 and abs(p.z-z)<.022]
     if pts:emit('LEG',o.name,round(z,2),rounded(map(min,zip(*pts)))[:2],rounded(map(max,zip(*pts)))[:2])
   if o.name=='TrueMPFBBody_oldman':
    emit('BODY',len(o.data.polygons),len(o.data.shape_keys.key_blocks),len([p for p in o.data.polygons if .25<p.center.z<.65]))
   if 'high-poly' in o.name or 'shoes03' in o.name:
    for mat in o.data.materials:
     emit('LINK',mat.name,[(n.from_node.name,n.from_socket.name,n.to_node.name,n.to_socket.name) for n in mat.node_tree.links])
  if o.name in ['LinXi_Anatomy','TrueMPFBBody_oldman','Original_Tailored_Jacket'] or 'tshirt' in o.name.lower():
   for zmm in range(900,1871,20):
    z=zmm*.001;points=[p for p in v if abs(p.z-z)<.011 and abs(p.x)<(.16 if z>1.48 else .235)]
    if points:emit('SLICE',o.name,zmm,len(points),rounded([max(abs(x.x) for x in points),min(x.y for x in points),max(x.y for x in points)]))
 for m in bpy.data.materials:
  if m.users and m.node_tree:
   emit('MAT',m.name,[(rounded(n.inputs['Base Color'].default_value),n.inputs['Base Color'].is_linked) for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'],[(n.image.name,list(n.image.size)) for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image])
