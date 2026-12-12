"""Build independent native Blender masters from pinned, immutable 0.3.0 inputs."""
import sys
import json
import hashlib
import shutil
from pathlib import Path
import bpy

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
from roles import LOCK,CAST,VERSION,BASE_COMMIT
from forms import fabric
from sculpt import prepare
from wardrobe import dress
from hairstyles import head


def save(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def export(rig,model):
    bpy.ops.object.select_all(action='DESELECT')
    for o in bpy.context.scene.objects:
        if o.type in ('MESH','ARMATURE'):
            o.select_set(True)
    bpy.context.view_layer.objects.active=rig
    result=bpy.ops.export_scene.gltf(filepath=str(model),export_format='GLB',use_selection=True,
        export_animation_mode='NLA_TRACKS',export_nla_strips=True,export_animations=True,
        export_skins=True,export_morph=True)
    assert result=={'FINISHED'} and model.stat().st_size>10000


def make(design,out):
    aid=design['id']
    base=design['base']
    src=ROOT/'assets'/base/'0.3.0'
    mother=src/(base+'.blend')
    inputs=[mother,src/(base+'.glb'),src/'skeleton-profile.json']
    assert tuple(map(sha,inputs))==LOCK[base],('base lock mismatch',base)
    dest=out/aid/VERSION/'outputs'
    dest.mkdir(parents=True)
    print('V21 FIT',aid,flush=True)
    bpy.ops.wm.open_mainfile(filepath=str(mother))
    rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
    state=rig.animation_data
    frame=bpy.context.scene.frame_current
    pose=rig.data.pose_position
    active=state.action
    tracks=[(tr,tr.mute) for tr in state.nla_tracks]
    for tr,_ in tracks:tr.mute=True
    state.action=None
    original=rig.matrix_world.copy()
    # Preserve the MPFB object's 1.01365 scale while authoring in world metres.
    rig.scale=original.to_scale()
    rig.location=(0,0,0)
    rig.rotation_quaternion=(1,0,0,0)
    rig.rotation_euler=(0,0,0)
    rig.data.pose_position='REST'
    bpy.context.view_layer.update()
    palette={k:fabric(k,v,.47 if k in ('hair','strand') else .72) for k,v in design['palette'].items()}
    palette.update(brass=fabric('Brass','dbab64',.35,.38),white=fabric('Sclera','eadac8',.43),
                   graphite=fabric('Ink','211b1c',.31),iris=fabric('Brown','633b22',.35),
                   pocket=fabric('Facing',design['palette']['shell']))
    node=next(n for n in palette['pocket'].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    c=node.inputs['Base Color'].default_value
    for i in range(3):c[i]*=.63
    changes=prepare(design,palette)
    bpy.context.view_layer.update()
    dress(rig,design,palette)
    head(rig,design,palette)
    changes['new_skinned_parts']={o.name:len(o.data.vertices) for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith('Port_')}
    rig.matrix_world=original
    state.action=active
    for tr,mute in tracks:tr.mute=mute
    rig.data.pose_position=pose
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    rig['port_identity']=aid+'@'+VERSION
    rig['native_source']=base+'@0.3.0'
    bpy.context.preferences.filepaths.save_version=0
    shutil.copytree(src/'textures',dest/'textures')
    master=dest/(aid+'.blend')
    model=dest/(aid+'.glb')
    bpy.ops.wm.save_as_mainfile(filepath=str(master),compress=True)
    export(rig,model)
    profile=json.loads(inputs[2].read_text())
    profile.update(id=aid,version=VERSION,adaptation='Local rest-space shape edits on this native rig only. No retargeting.',
                   source_profile_sha256=LOCK[base][2],source_id=base)
    save(dest/'skeleton-profile.json',profile)
    assert tuple(map(sha,inputs))==LOCK[base]
    source=dict(repository='aitest-ai/3dcodeverse-lab',commit=BASE_COMMIT,asset=base,version='0.3.0',
                inputs={p.name:sha(p) for p in inputs},unchanged=True)
    report=dict(character=design,source=source,version=VERSION,blender=bpy.app.version_string,
                master_sha256=sha(master),model_sha256=sha(model),changes=changes,
                review_only=True,art_approved=False,game_ready=False,
                limitations=['Static rest-space tailoring, no cloth solver','Hands, gait and shoes inherited',
                             'No all-frame collision guarantee','No human or physical phone signoff'])
    save(dest/'report.json',report)
    manifest=json.loads((src/'asset_manifest.json').read_text())
    manifest.update(asset_id=aid,version=VERSION,model_file=model.name,source_file=master.name,
                    source=base+'@0.3.0 / V21 original project character design, native motion preserved',
                    sha256=sha(model),master_sha256=sha(master),profile_sha256=sha(dest/'skeleton-profile.json'),
                    art_approved=False,game_ready=False)
    save(dest/'asset_manifest.json',manifest)
    print('V21 MADE',aid,sha(model),model.stat().st_size,flush=True)


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    if args[0]=='build':
        for d in CAST:make(d,Path(args[1]).resolve())
    elif args[0]=='reexport':
        for d in CAST:
            aid=d['id']
            path=Path(args[1]).resolve()/aid/VERSION/'outputs'/(aid+'.blend')
            bpy.ops.wm.open_mainfile(filepath=str(path))
            target=Path(args[2]).resolve()/(aid+'.glb')
            assert not target.exists()
            export(next(o for o in bpy.context.scene.objects if o.type=='ARMATURE'),target)
    else:raise ValueError(args)
