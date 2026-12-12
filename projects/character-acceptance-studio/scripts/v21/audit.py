"""Audit per-role identity, decoded native motion, shape deltas and re-exports."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'scripts/vendor'))
from inspect_glb import GLB,inspect_glb
from roles import VERSION,LOCK,CAST
from pin import pull


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def channels(g,keep):
    result={}
    for a in g.doc['animations']:
        for ch in a['channels']:
            target=ch['target']
            name=g.doc['nodes'][target['node']]['name']
            if name not in keep:continue
            s=a['samplers'][ch['sampler']]
            key=(a['name'],name,target['path'])
            assert key not in result
            result[key]=(s.get('interpolation','LINEAR'),g.accessor(s['input']),g.accessor(s['output']))
    return result


def motions(first,second,names):
    before=channels(first,names)
    after=channels(second,names)
    assert before and before.keys()==after.keys(),list(before.keys()^after.keys())[:4]
    maximum=0.
    for channel,(method,times,values) in before.items():
        i,t,v=after[channel]
        assert method==i and times==t and len(values)==len(v)
        maximum=max(maximum,max((abs(x-y) for a,b in zip(values,v) for x,y in zip(a,b)),default=0))
    assert maximum<3e-6,maximum
    return {'channels':len(before),'max_abs_channel_change':maximum}


def geometry(g):
    result={}
    for node in g.doc['nodes']:
        if 'mesh' not in node:continue
        mesh=g.doc['meshes'][node['mesh']]
        for j,prim in enumerate(mesh['primitives']):
            paths=dict(prim['attributes'])
            if 'indices' in prim:paths['indices']=prim['indices']
            for k,data in enumerate(prim.get('targets',[])):
                paths.update({str(k)+':'+attr:idx for attr,idx in data.items()})
            for attr,idx in paths.items():
                values=g.accessor(idx)
                key=node['name']+'/'+str(j)+'/'+attr
                assert key not in result
                result[key]=hashlib.sha256(repr(values).encode()).hexdigest()
    return result


def check(c,cold):
    aid=c['id']
    spec=c['candidate']
    src=c['source']['id']
    source=ROOT/'assets'/src/'0.3.0'
    location=ROOT/'library-v21'/aid/VERSION/'outputs'
    model=location/(aid+'.glb')
    profile=read(location/'skeleton-profile.json')
    master=location/(aid+'.blend')
    report=read(location/'report.json')
    manifest=read(location/'asset_manifest.json')
    original=source/(src+'.glb')
    assert LOCK[src]==(sha(source/(src+'.blend')),sha(original),sha(source/'skeleton-profile.json'))
    assert c['source']['sha256']==LOCK[src][1]
    assert c['version']==spec['version']==profile['version']==manifest['version']==VERSION
    assert aid==profile['id']==manifest['asset_id']==spec['id']==report['character']['id']
    assert sha(model)==spec['sha256']==manifest['sha256']==report['model_sha256']
    assert sha(master)==report['master_sha256']==manifest['master_sha256']
    assert spec['profile_sha256']==sha(location/'skeleton-profile.json')==c['profile_sha256']
    assert spec['bytes']==model.stat().st_size
    assert not c['art_approved'] and not c['game_ready'] and not manifest['game_ready']
    for key in ('bones','semantic','ratios','reference_pose','root_motion'):
        assert profile.get(key)==read(source/'skeleton-profile.json').get(key)
    textures={p.name:sha(p) for p in (source/'textures').iterdir() if p.is_file()}
    assert textures and textures=={p.name:sha(p) for p in (location/'textures').iterdir() if p.is_file()}
    inspection=inspect_glb(model)
    assert inspection['structural_pass'],inspection['errors'][:4]
    a,b=GLB(original),GLB(model)
    clip_names=sorted(x['name'] for x in b.doc['animations'])
    assert clip_names==sorted(['Idle','Walk','Run','Start','Stop','TurnLeft','TurnRight'])
    names={bone['name'] for bone in profile['bones']}|{profile['animated_root_node']}
    motion=motions(a,b,names)
    body='LinXi_Anatomy' if src.startswith('harbor') else 'TrueMPFBBody_oldman'
    meshes={n['name']:n for n in b.doc['nodes'] if 'mesh' in n}
    for n in ('Port_Hair','Port_Crown','Port_Piping','Port_Neckband','Port_Snaps'):
        if n in meshes:assert 'skin' in meshes[n]
    if src.startswith('harbor'):assert 'Port_Neckband' in meshes and 'Port_Jacket_body' in meshes
    assert 'Port_Snaps' in meshes
    geom=geometry(b)
    old=geometry(a)
    k=body+'/0/POSITION'
    assert geom[k]!=old[k],(aid,'facial geometry unchanged')
    pos={k:v for k,v in geom.items() if k.endswith('/POSITION') and not k.startswith('Port_')}
    changed=[k for k,v in pos.items() if old.get(k)!=v]
    assert len(changed)>=3
    row=dict(asset=aid,version=VERSION,model_sha256=sha(model),master_sha256=sha(master),
             body_positions_sha256=geom[k],modified_position_streams=changed,
             preserved_source_texture_files=textures,structural_pass=True,decoded_motion=motion,
             clips=clip_names,native_bone_count=len(profile['bones']),art_approved=False,game_ready=False)
    if cold:
        path=cold/model.name
        other=GLB(path)
        rebuilt=geometry(other)
        assert geom==rebuilt,(aid,'re-export geometry mismatch',[k for k in geom if geom[k]!=rebuilt.get(k)][:4])
        row['cold_reexport']=dict(geometry_streams_equal=len(geom),motions=motions(b,other,names),
                                  byte_identical=sha(model)==sha(path),sha256=sha(path))
    return row


def test_pin(c):
    with tempfile.TemporaryDirectory() as tmp:
        args=[c['id'],VERSION,c['candidate']['sha256'],Path(tmp)/'test']
        for index,bad in [(0,'missing'),(1,'latest'),(2,'0'*64),(3,None)]:
            modified=args[:]
            if index!=3:modified[index]=bad
            try:pull(*modified,allow_candidate=index!=3)
            except ValueError:pass
            else:raise AssertionError(('unexpected pin success',index))
        lock=pull(*args,allow_candidate=True)
        assert lock['sha256']==args[2]
        try:pull(*args,allow_candidate=True)
        except ValueError:pass
        else:raise AssertionError('accepted overwrite')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--cold',type=Path)
    p.add_argument('--output',type=Path,default=ROOT/'evidence-v21/geometry.json')
    a=p.parse_args()
    roster=read(ROOT/'library-v21/catalog.json')['characters']
    assert [c['id'] for c in roster]==[d['id'] for d in CAST]
    result=[]
    for c in roster:
        r=check(c,a.cold)
        test_pin(c)
        result.append(r)
        print('V21 AUDIT',r['asset'],len(r['modified_position_streams']),r['decoded_motion'],r.get('cold_reexport',{}).get('byte_identical'),flush=True)
    assert len({r['body_positions_sha256'] for r in result})==6
    a.output.parent.mkdir(exist_ok=True,parents=True)
    a.output.write_text(json.dumps(result,indent=2)+'\n')
