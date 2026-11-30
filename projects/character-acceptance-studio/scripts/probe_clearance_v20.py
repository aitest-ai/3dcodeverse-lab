"""Evaluate actual geometry changes against pinned V18, not V19's rejected subdivision."""
import bpy,sys,json,hashlib,os
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'scripts'))
from v06.motion_overlay import MotionOverlay
from v06.collision import crossings
from v05.blender_utils import vertices
from v19.visibility import triangles,alpha_bounds,SurfaceAlpha
from v20.clearance import directions,jacobians,activate,add_native,export,CLIPS
from bootstrap_inputs_v19 import LOCK
OUT=R/'experiments-v20';OUT.mkdir(exist_ok=True)
E=R/'evidence-v20';E.mkdir(exist_ok=True)
def write(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
rows=[]
for key,version in [('vivi','0.6.0'),('vita','0.5.0')]:
    base=R/'inputs-v19/library-v18'/('vroid-'+key+'-motion-review')/version
    assert all(hashlib.sha256((base/n).read_bytes()).hexdigest()==sha for n,sha in LOCK['vroid-'+key+'-motion-review/'+version].items())
    bpy.ops.wm.open_mainfile(filepath=str(base/'model.blend'))
    body=bpy.data.objects['Body'];rig=bpy.data.objects['Armature']
    before=MotionOverlay(base/'model.glb');ts=triangles(before);polys=[t['vertices'] for t in ts]
    selected=next(r['source_faces'] for r in json.loads((R/'docs/CUFF_SELECTION_V19.json').read_text())['entries'] if r['key']==key)
    dirs=directions(body,rig,ts,selected)
    changed=[i for i,t in enumerate(polys) if any(v in dirs for v in t)]
    bounds=alpha_bounds(before);surface=SurfaceAlpha(before)
    visible=[i for i,b in enumerate(bounds) if b['potentially_visible']]
    changed_visible=[i for i in changed if bounds[i]['potentially_visible']]
    def assess(v,reference):
        raw=crossings(v,[polys[i] for i in changed],polys)
        pairs={tuple(sorted((changed[a],b))) for a,b in raw}
        supported={p for p in pairs if bounds[p[0]]['potentially_visible'] and bounds[p[1]]['potentially_visible'] and surface.crossing_visible(v,*p)}
        flips=0
        for i in changed_visible:
            a,b,c=[v[j] for j in polys[i]];A,B,C=[reference[j] for j in polys[i]]
            flips+=int((b-a).cross(c-a).normalized().dot((B-A).cross(C-A).normalized())<.5)
        return {'raw_pairs':len(pairs),'alpha_pairs':len(supported),'flipped_or_60deg_faces':flips,'pairs':sorted(supported)}
    # Every source frame is retained. Probe each other frame at 30Hz; selected trial is then checked at 60Hz.
    cache=[]
    for clip in CLIPS:
        activate(clip)
        for frame in range(round(bpy.data.actions[clip].frame_range[1])+1):
            bpy.context.scene.frame_set(frame);v=vertices(body);J=jacobians(body,rig,dirs)
            world={i:J[i]@d for i,d in dirs.items()}
            cache.append((clip,frame,v,world))
    options=[]
    for amount in [0,.001,.002,.003,.004]:
        samples=[]
        for clip,frame,v,world in cache:
            if frame%2:continue
            posed=list(v)
            for i,d in world.items():posed[i]=v[i]+amount*d
            a=assess(posed,v)
            samples.append({'clip':clip,'frame':frame,**{k:x for k,x in a.items() if k!='pairs'}})
        option={'offset_m':amount,'samples':samples,'total_alpha_pairs':sum(s['alpha_pairs'] for s in samples),'maximum_alpha_pairs':max(s['alpha_pairs'] for s in samples),'flipped_or_60deg_faces':sum(s['flipped_or_60deg_faces'] for s in samples)}
        options.append(option);print('V20_PROBE',key,json.dumps({k:v for k,v in option.items() if k!='samples'}),flush=True)
    eligible=[o for o in options[1:] if not o['flipped_or_60deg_faces']]
    chosen=min(eligible,key=lambda o:(o['total_alpha_pairs'],o['maximum_alpha_pairs'],o['offset_m'])) if eligible else options[0]
    amount=chosen['offset_m'];details=[];cold={}
    for clip,frame,v,world in cache:
        posed=list(v)
        for i,d in world.items():posed[i]=v[i]+amount*d
        a,b=assess(v,v),assess(posed,v)
        details.append({'clip':clip,'frame':frame,'time_s':frame/60,'baseline':a,'candidate':b,'new_pairs':sorted(set(map(tuple,b['pairs']))-set(map(tuple,a['pairs'])))})
    delta={i:d*amount for i,d in dirs.items()}
    add_native(body,delta)
    for clip in CLIPS:
        activate(clip);bpy.context.scene.frame_set(18)
        cold[clip]={o.name:[[v.x,v.z,-v.y] for v in vertices(o)] for o in bpy.data.objects if o.type=='MESH' and o.name!='Icosphere'}
    activate('Idle');bpy.context.scene.frame_set(0)
    glb=OUT/(key+'-ease.glb');mother=OUT/(key+'-ease.blend')
    assert not glb.exists() and not mother.exists()
    overlay=MotionOverlay(base/'model.glb');meta=export(overlay,body);sha=overlay.save(glb);bpy.ops.wm.save_as_mainfile(filepath=str(mother),compress=True)
    totals={name:sum(d[name]['alpha_pairs'] for d in details) for name in ['baseline','candidate']}
    maximum={name:max(d[name]['alpha_pairs'] for d in details) for name in ['baseline','candidate']}
    verdict='numerical-improvement-only' if amount>0 and totals['candidate']<totals['baseline'] and maximum['candidate']<=maximum['baseline'] and not any(d['candidate']['flipped_or_60deg_faces'] for d in details) else 'rejected'
    result={'key':key,'status':verdict,'art_approved':False,'game_ready':False,'baseline_version':version,'baseline_sha256':hashlib.sha256((base/'model.glb').read_bytes()).hexdigest(),'model_sha256':sha,'mother_sha256':hashlib.sha256(mother.read_bytes()).hexdigest(),'selected_offset_m':amount,'changed_vertices':len(delta),'changed_triangles':len(changed),'original_vertex_count':len(body.data.vertices),'scope':'Changed sleeve faces vs Body; alpha supported crossings, not penetration depth, visibility or full solid collision. Source topology and skin unchanged.','total_alpha_pair_samples':totals,'maximum_alpha_pairs':maximum,'options_30hz':options,'samples_60hz':details,'offsets_local_m':{str(i):list(d) for i,d in delta.items()},'export':meta,'blender':bpy.app.version_string}
    write(OUT/(key+'-fit.json'),result);write(E/(key+'-cold.json'),cold);rows.append({k:v for k,v in result.items() if k not in ['options_30hz','samples_60hz','offsets_local_m']})
    print('V20_RESULT',json.dumps(rows[-1]),flush=True)
    write(E/'probe-summary.json',{'entries':rows,'execution':'GitHub Actions CPU Blender; task workspace unavailable','human_art':'not-tested'})
    del cache
print('V20_PROBE_COMPLETE')
