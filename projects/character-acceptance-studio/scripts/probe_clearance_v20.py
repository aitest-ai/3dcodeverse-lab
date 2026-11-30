"""Evaluate actual geometry changes against pinned V18, not V19's rejected subdivision."""
import bpy,sys,json,hashlib,os
from pathlib import Path
from mathutils import Vector,Matrix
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
            cache.append((clip,frame,v,J))
    options=[]
    for amount in [0,.001,.002,.003,.004]:
        samples=[]
        for clip,frame,v,J in cache:
            if frame%2:continue
            posed=list(v)
            for i,d in dirs.items():posed[i]=v[i]+amount*(J[i]@d)
            a=assess(posed,v)
            samples.append({'clip':clip,'frame':frame,**{k:x for k,x in a.items() if k!='pairs'}})
        option={'offset_m':amount,'samples':samples,'total_alpha_pairs':sum(s['alpha_pairs'] for s in samples),'maximum_alpha_pairs':max(s['alpha_pairs'] for s in samples),'flipped_or_60deg_faces':sum(s['flipped_or_60deg_faces'] for s in samples)}
        options.append(option)
    # A separate pose-conditioned inverse-skinning fit. Keep failed radial trials in the report.
    # All corrected positions remain one additive editable local shape key.
    rest=[v.co.copy() for v in body.data.vertices]
    weld={}
    for i in dirs:weld.setdefault(tuple(round(x,7) for x in rest[i]),[]).append(i)
    groups={i:weld[tuple(round(x,7) for x in rest[i])] for i in dirs}
    neighbors={i:set() for i in dirs}
    for t in ts:
        if t['material']==10:
            for i in t['vertices']:
                if i in neighbors:neighbors[i].update(set(t['vertices'])-{i})
    delta={i:Vector() for i in dirs};history=[]
    training=[r for r in cache if r[1]%8==0 or r[1]==round(bpy.data.actions[r[0]].frame_range[1])]
    for iteration in range(12):
        constraints_seen=0
        for clip,frame,v,J in training:
            posed=list(v)
            for i,d in delta.items():posed[i]=v[i]+J[i]@d
            state=assess(posed,v);updates={}
            for a,b in state['pairs']:
                if ts[a]['material']==10 and ts[b]['material']==9:cloth,skin=a,b
                elif ts[b]['material']==10 and ts[a]['material']==9:cloth,skin=b,a
                else:continue
                A,B,C=[posed[i] for i in polys[skin]]
                n=(B-A).cross(C-A).normalized()
                for i in polys[cloth]:
                    if i not in delta:continue
                    signed=(posed[i]-A).dot(n)
                    if signed<.0008:
                        correction=n*min(.0008,.0008-signed)
                        local=J[i].inverted_safe()@correction
                        updates.setdefault(min(groups[i]),[]).append(local)
            for representative,ds in updates.items():
                step=sum(ds,Vector())/len(ds)*.55
                if step.length>.0006:step*=.0006/step.length
                d=delta[representative]+step
                if d.length>.008:d*=.008/d.length
                for i in groups[representative]:delta[i]=d.copy()
                constraints_seen+=len(ds)
        smooth={i:delta[i]*.8+sum((delta.get(j,Vector()) for j in neighbors[i]),Vector())*(.2/max(1,len(neighbors[i]))) for i in delta}
        for ids in weld.values():
            d=sum((smooth[i] for i in ids),Vector())/len(ids)
            for i in ids:delta[i]=d.copy()
        history.append({'iteration':iteration,'constraints':constraints_seen,'max_offset_m':max(d.length for d in delta.values())})
        print('V20_FIT',key,json.dumps(history[-1]),flush=True)
        if not constraints_seen:break
    fitted={i:d.copy() for i,d in delta.items()}
    scales=[]
    for scale in [0,.25,.5,.75,1]:
        total=worst=flips=0
        for clip,frame,v,J in cache:
            if frame%2:continue
            posed=list(v)
            for i,d in fitted.items():posed[i]=v[i]+J[i]@(d*scale)
            check=assess(posed,v);total+=check['alpha_pairs'];worst=max(worst,check['alpha_pairs']);flips+=check['flipped_or_60deg_faces']
        scales.append({'scale':scale,'total_alpha_pairs':total,'maximum_alpha_pairs':worst,'flipped_or_60deg_faces':flips})
    safe=[x for x in scales if not x['flipped_or_60deg_faces'] and x['maximum_alpha_pairs']<=scales[0]['maximum_alpha_pairs']]
    selected_scale=min(safe,key=lambda x:(x['total_alpha_pairs'],x['maximum_alpha_pairs'],x['scale']))
    delta={i:d*selected_scale['scale'] for i,d in fitted.items()}
    details=[];cold={}
    def categories(pairs):
        out={'cloth_skin':0,'cloth_self':0,'other':0}
        for a,b in pairs:
            kinds=sorted([ts[a]['material'],ts[b]['material']])
            name='cloth_skin' if kinds==[9,10] else 'cloth_self' if kinds==[10,10] else 'other'
            out[name]+=1
        return out
    for clip,frame,v,J in cache:
        posed=list(v)
        for i,d in delta.items():posed[i]=v[i]+J[i]@d
        a,b=assess(v,v),assess(posed,v)
        a['categories']=categories(a['pairs']);b['categories']=categories(b['pairs'])
        details.append({'clip':clip,'frame':frame,'time_s':frame/60,'baseline':a,'candidate':b,'new_pairs':sorted(set(map(tuple,b['pairs']))-set(map(tuple,a['pairs'])))})
    amount=max(d.length for d in delta.values())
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
    result={'key':key,'status':verdict,'art_approved':False,'game_ready':False,'baseline_version':version,'baseline_sha256':hashlib.sha256((base/'model.glb').read_bytes()).hexdigest(),'model_sha256':sha,'mother_sha256':hashlib.sha256(mother.read_bytes()).hexdigest(),'selected_offset_m':amount,'fit_method':'pose-conditioned inverse native skinning; 0.8mm skin plane margin; 8mm local cap','fit_history':history,'scale_trials_30hz':scales,'selected_fit_scale':selected_scale['scale'],'changed_vertices':len(delta),'changed_triangles':len(changed),'original_vertex_count':len(body.data.vertices),'scope':'Changed sleeve faces vs Body; alpha supported crossings, not penetration depth, visibility or full solid collision. Source topology and skin unchanged.','total_alpha_pair_samples':totals,'maximum_alpha_pairs':maximum,'options_30hz':options,'samples_60hz':details,'offsets_local_m':{str(i):list(d) for i,d in delta.items()},'category_totals':{name:{kind:sum(d[name]['categories'][kind] for d in details) for kind in ['cloth_skin','cloth_self','other']} for name in ['baseline','candidate']},'export':meta,'blender':bpy.app.version_string}
    write(OUT/(key+'-fit.json'),result);write(E/(key+'-cold.json'),cold);rows.append({k:v for k,v in result.items() if k not in ['options_30hz','samples_60hz','offsets_local_m']})
    print('V20_RESULT',json.dumps(rows[-1]),flush=True)
    write(E/'probe-summary.json',{'entries':rows,'execution':'GitHub Actions CPU Blender; task workspace unavailable','human_art':'not-tested'})
    del cache
print('V20_PROBE_COMPLETE')
