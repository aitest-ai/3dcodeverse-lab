"""Keep the reusable catalog on V18; expose measured V20 candidates only in review."""
import copy,json,hashlib
from pathlib import Path
import sys
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'scripts'))
from v06.motion_overlay import MotionOverlay
from v18.accessors import values
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):
    if p.exists():raise RuntimeError('Refuse overwrite '+str(p))
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
cat=json.loads((R/'library-v19/catalog.json').read_text());entries=[];experiments=[];reports=[]
for base_entry in cat['entries']:
    e=copy.deepcopy(base_entry);key='vivi' if 'vivi' in e['asset_id'] else 'vita'
    entries.append(e)
    fit=json.loads((R/'experiments-v20'/(key+'-fit.json')).read_text())
    glb=R/'experiments-v20'/(key+'-ease.glb');mother=glb.with_suffix('.blend')
    q=copy.deepcopy(e);q.update(id=key+'-cuff-ease-v20',version='v20-review.1',name=key.title()+' · V20 袖口鬆量候選',variant='experiment',status=fit['status'],baseline_id=e['id'],key=key,experiment=True,warning='僅為袖口局部鬆量候選；'+('數值未改善，已拒收。' if fit['status']=='rejected' else '交叉採樣總量略減，但衣料自交增加，仍未通過人工美術。')+'肩腋、身形與原有動作仍待驗收。',model={'url':'../experiments-v20/'+glb.name,'bytes':glb.stat().st_size,'sha256':h(glb)},editable={'path':'experiments-v20/'+mother.name,'sha256':h(mother),'kind':'editable source-derived Blender; additive cuff shape key'},modifications={k:fit[k] for k in ['selected_offset_m','changed_triangles','total_alpha_pair_samples','maximum_alpha_pairs','category_totals','selected_fit_scale','scope','export']})
    q['modifications'].update(scoped_vertices=fit['changed_vertices'],actual_displaced_vertices=sum(any(v!=0 for v in d) for d in fit['offsets_local_m'].values()))
    profile=json.loads((R/e['profile'].removeprefix('../')).read_text());profile.update(version=q['version'],model_sha256=q['model']['sha256'],editable_master_sha256=q['editable']['sha256'],status=q['status'],source_profile_sha256=e['profile_sha256'],fit_record='experiments-v20/'+key+'-fit.json')
    pp=R/'experiments-v20'/(key+'-skeleton-profile.json');write(pp,profile);q.update(profile='../experiments-v20/'+pp.name,profile_sha256=h(pp));experiments.append(q)
    source=MotionOverlay(R/e['model']['url'].removeprefix('../'));tri=[]
    for p in source.doc['meshes'][1]['primitives']:
        ids=[r[0] for r in values(source,p['indices'])]
        tri.extend({'vertices':ids[i:i+3],'material':p['material']} for i in range(0,len(ids),3))
    bookmarks=[]
    for clip in ['Idle','Walk','Run','Start','Stop','TurnLeft','TurnRight']:
        samples=[s for s in fit['samples_60hz'] if s['clip']==clip]
        sample=max(samples,key=lambda s:(s['baseline']['alpha_pairs']-s['candidate']['alpha_pairs'],s['baseline']['alpha_pairs']))
        pairs=sample['baseline']['pairs'] or sample['candidate']['pairs']
        if not pairs:continue
        a,b=pairs[0]
        if tri[a]['material']!=10:a,b=b,a
        bookmarks.append({'id':key+'-'+clip,'clip':clip,'frame':sample['frame'],'time_s':sample['time_s'],'source_parent_pair':[a,b],'source_vertices':[tri[a]['vertices'],tri[b]['vertices']],'trial_vertices':[tri[a]['vertices'],tri[b]['vertices']],'view':'leftHand','baseline_pairs':sample['baseline']['alpha_pairs'],'candidate_pairs':sample['candidate']['alpha_pairs'],'kind':'baseline/candidate alpha-supported crossing sample; not visual approval'})
    reports.append({'key':key,'baseline_sha256':e['model']['sha256'],'trial_sha256':q['model']['sha256'],'sample_count':len(fit['samples_60hz']),'bookmarks':bookmarks,'status':fit['status'],'changed_vertex_ids':[int(i) for i in fit['offsets_local_m']],'summary':q['modifications']})
    write(R/'experiments-v20'/(key+'-manifest.json'),{'schema_version':1,'asset_id':q['id'],'version':q['version'],'model_file':glb.name,'source_file':mother.name,'sha256':q['model']['sha256'],'unit':'meter','clips':[c['name'] for c in e['clips']],'min_animation_count':7,'requirements':{'skins':True,'animated':True,'visual_review':True},'source':e['source_url'],'license_note':'CC0 pixiv; project sleeve shape key; THIRD_PARTY_V20.md','status':q['status'],'art_approved':False,'game_ready':False})
review={'entries':experiments,'diagnostics':{'entries':reports},'catalog_policy':'V20 candidates remain outside reusable catalog until further acceptance'}
write(R/'evidence-v20/inspection.json',review);p=R/'evidence-v20/inspection.json'
write(R/'library-v20/catalog.json',{'schema_version':1,'version':'0.20.0','entries':entries,'root_motion_policy':cat['root_motion_policy'],'inspection':{'url':'../evidence-v20/inspection.json','bytes':p.stat().st_size,'sha256':h(p)},'asset_versions_changed':False,'new_model_accepted':False})
print('V20_REVIEW_CATALOG_FROZEN')
