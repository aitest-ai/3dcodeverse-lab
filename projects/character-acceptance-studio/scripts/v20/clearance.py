"""Bounded local sleeve ease. No skeleton, skin, topology or source texture edits."""
import bpy,collections
from mathutils import Vector,Matrix
from v05.blender_utils import G
from v18.experimental.body_export import values,accessor
from v17.sleeves import activate as old_activate
KEY='V20_CuffEase'
CLIPS=['Idle','Walk','Run','Start','Stop','TurnLeft','TurnRight']
def activate(clip):
    body=bpy.data.objects['Body']
    old_activate(body,clip)
    if KEY in body.data.shape_keys.key_blocks:
        body.data.shape_keys.key_blocks[KEY].value=1
    for name,action_name in [('Armature',clip),('StudioRootMotion_v05',clip+'_Root')]:
        ob=bpy.data.objects[name]
        for track in ob.animation_data.nla_tracks:track.mute=True
        action=bpy.data.actions[action_name]
        ob.animation_data.action=action
        if action.slots:ob.animation_data.action_slot=action.slots[0]
def directions(body,rig,tris,selected):
    rest=[v.co.copy() for v in body.data.vertices]
    tops={i for t in tris if t['material']==10 for i in t['vertices']}
    core={i for f in selected for i in tris[f]['vertices']}
    assert core<=tops
    welded=collections.defaultdict(set)
    for i in tops:welded[tuple(round(x,7) for x in rest[i])].add(i)
    mask={i:1.0 for i in core}
    for i in list(core):
        for j in welded[tuple(round(x,7) for x in rest[i])]:mask[j]=1.0
    neighbors=collections.defaultdict(set)
    for t in tris:
        if t['material']==10:
            for i in t['vertices']:neighbors[i].update(set(t['vertices'])-{i})
    for i in list(mask):
        for j in neighbors[i]:
            if j not in mask:mask[j]=.35
    # Synchronize UV seam copies. The neighborhood feather is bounded to one ring.
    for i in list(mask):
        for j in welded[tuple(round(x,7) for x in rest[i])]:
            mask[j]=max(mask.get(j,0),mask[i])
    result={}
    for i,w in mask.items():
        side='L' if rest[i].x<0 else 'R'
        e=rig.data.bones['J_Bip_'+side+'_LowerArm'].head_local
        wrist=rig.data.bones['J_Bip_'+side+'_Hand'].head_local
        axis=wrist-e
        radial=rest[i]-e-axis*((rest[i]-e).dot(axis)/axis.length_squared)
        if radial.length>1e-7:result[i]=radial.normalized()*w
    return result
def jacobians(body,rig,ids):
    inv={n:b.matrix_local.inverted() for n,b in rig.data.bones.items()}
    result={}
    for i in ids:
        m=Matrix(((0,0,0),(0,0,0),(0,0,0)))
        for group in body.data.vertices[i].groups:
            name=body.vertex_groups[group.group].name
            if name in inv:m+=(rig.pose.bones[name].matrix@inv[name]).to_3x3()*group.weight
        result[i]=rig.matrix_world.to_3x3()@m@rig.matrix_world.inverted().to_3x3()@body.matrix_world.to_3x3()
    return result
def add_native(body,deltas):
    assert KEY not in body.data.shape_keys.key_blocks
    basis=body.data.shape_keys.key_blocks['Basis']
    key=body.shape_key_add(name=KEY,from_mix=False)
    for i,d in deltas.items():key.data[i].co=basis.data[i].co+d
    key.value=1
    body['v20_status']='experimental, pending geometry and browser review; no automatic promotion'
def export(o,body):
    mesh=o.doc['meshes'][1]
    old_count=len(mesh['primitives'][0]['targets'])
    assert old_count==1 and mesh['extras']['targetNames']==['Run_ElbowSleeveCorrective']
    basis=body.data.shape_keys.key_blocks['Basis']
    key=body.data.shape_keys.key_blocks[KEY]
    delta=[G.to_3x3()@(b.co-a.co) for a,b in zip(basis.data,key.data)]
    positions=[Vector(v) for v in values(o,mesh['primitives'][0]['attributes']['POSITION'])]
    triangles=[tuple(v[0] for v in inds[i:i+3]) for p in mesh['primitives'] for inds in [values(o,p['indices'])] for i in range(0,len(inds),3)]
    def normals(vs):
        sums=[Vector() for _ in vs]
        for a,b,c in triangles:
            n=(vs[b]-vs[a]).cross(vs[c]-vs[a])
            for i in (a,b,c):sums[i]+=n
        return [v.normalized() for v in sums]
    a,b=normals(positions),normals([p+d for p,d in zip(positions,delta)])
    target={'POSITION':accessor(o,[list(d) for d in delta],'VEC3'),'NORMAL':accessor(o,[list(y-x) for x,y in zip(a,b)],'VEC3')}
    for p in mesh['primitives']:p['targets']=p['targets']+[target]
    mesh['weights']=mesh.get('weights',[0])*1+[1]
    mesh['extras']['targetNames']=mesh['extras']['targetNames']+[KEY]
    nodes={i for i,n in enumerate(o.doc['nodes']) if n.get('mesh')==1}
    for node in nodes:
        if 'weights' in o.doc['nodes'][node]:o.doc['nodes'][node]['weights'].append(1)
    changed=[]
    for animation in o.doc['animations']:
        for channel in animation['channels']:
            if channel['target']['path']=='weights' and channel['target']['node'] in nodes:
                sampler=animation['samplers'][channel['sampler']]
                assert sampler.get('interpolation','LINEAR') in ['LINEAR','STEP']
                previous=values(o,sampler['output'])
                sampler['output']=accessor(o,[[x] for row in previous for x in (row[0],1.0)],'SCALAR')
                changed.append(animation['name'])
    return {'key':KEY,'default_weight':1,'expanded_weight_tracks':changed,'original_bone_root_channels':'unchanged','normal_method':'area weighted geometric normal delta; original authored normal bytes retained'}
