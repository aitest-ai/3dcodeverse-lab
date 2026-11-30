"""Cold native export, exact source-channel preservation and geometric bounds."""
import bpy,copy,json,sys,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'scripts'))
from v06.motion_overlay import MotionOverlay
from v18.experimental.body_export import values
from v20.clearance import KEY,export,activate,CLIPS
from v05.blender_utils import vertices
W=R/'work/v20-qa';W.mkdir(parents=True,exist_ok=True)
rows=[]
for key,version in [('vivi','0.6.0'),('vita','0.5.0')]:
    base=R/'inputs-v19/library-v18'/('vroid-'+key+'-motion-review')/version
    fit=json.loads((R/'experiments-v20'/(key+'-fit.json')).read_text())
    a=MotionOverlay(base/'model.glb');b=MotionOverlay(R/'experiments-v20'/(key+'-ease.glb'))
    assert b.binary[:len(a.binary)]==a.binary
    for prop in ['nodes','skins','materials','images','textures','samplers','extensions','scenes']:
        assert a.doc.get(prop)==b.doc.get(prop),prop
    for i in [0,2]:assert a.doc['meshes'][i]==b.doc['meshes'][i]
    for before,after in zip(a.doc['meshes'][1]['primitives'],b.doc['meshes'][1]['primitives']):
        assert {k:v for k,v in before.items() if k!='targets'}=={k:v for k,v in after.items() if k!='targets'}
        assert before['targets']==after['targets'][:-1]
    A=copy.deepcopy(a.doc['animations']);B=copy.deepcopy(b.doc['animations'])
    for aa,bb in zip(A,B):
        assert aa['name']==bb['name'] and aa['channels']==bb['channels']
        for ch in aa['channels']:
            sa=aa['samplers'][ch['sampler']];sb=bb['samplers'][ch['sampler']]
            if ch['target']['path']=='weights' and a.doc['nodes'][ch['target']['node']].get('mesh')==1:
                original=values(a,sa['output']);expanded=values(b,sb['output'])
                assert original==expanded[::2] and all(v==(1.0,) for v in expanded[1::2])
                sb['output']=sa['output']
        assert aa==bb
    pos=values(b,b.doc['meshes'][1]['primitives'][0]['targets'][-1]['POSITION'])
    assert max(sum(x*x for x in p)**.5 for p in pos)<=.008001
    changed={i for i,p in enumerate(pos) if any(x!=0 for x in p)}
    skin={i for p in a.doc['meshes'][1]['primitives'] if p['material']!=10 for row in values(a,p['indices']) for i in row}
    assert not changed&skin,'Clothing fit touched skin/shoes/other material'
    mother=R/'experiments-v20'/(key+'-ease.blend')
    assert hashlib.sha256(mother.read_bytes()).hexdigest()==fit['mother_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(mother))
    out=MotionOverlay(base/'model.glb');export(out,bpy.data.objects['Body'])
    assert out.save(W/(key+'-cold.glb'))==fit['model_sha256']
    cold={}
    for clip in CLIPS:
        activate(clip);bpy.context.scene.frame_set(18)
        cold[clip]={o.name:[[v.x,v.z,-v.y] for v in vertices(o)] for o in bpy.data.objects if o.type=='MESH' and o.name!='Icosphere'}
    (R/'evidence-v20'/(key+'-cold.json')).write_text(json.dumps(cold)+'\n')
    rows.append({'key':key,'cold_reexport_exact':True,'original_binary_prefix_exact':True,'source_geometry_rigs_weights_uv_textures_exact':True,'original_bone_root_animation_outputs_exact':True,'only_added_morph':'V20_CuffEase; Body weight channel expanded','maximum_delta_m':max(sum(x*x for x in p)**.5 for p in pos),'skin_and_other_material_vertices_unchanged':True})
(R/'evidence-v20/native-checks.json').write_text(json.dumps({'entries':rows,'offline_art_render':'not-tested','human_art':'not-tested'},indent=2)+'\n')
print('V20_NATIVE_AND_SOURCE_PRESERVATION_PASS')
