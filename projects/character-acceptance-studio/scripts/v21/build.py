"""Rebuild the review library in a fresh folder. Never overwrite a mother file."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from roles import CAST,VERSION

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
GLB_CHECK=ROOT.parents[1]/'scripts/blender5/validate_glb.py'
if not GLB_CHECK.exists():GLB_CHECK=HERE/'validate_glb.py'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=ROOT/'library-v21')
    parser.add_argument('--blender',default=os.getenv('BLENDER_BIN','blender'))
    args=parser.parse_args()
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    subprocess.run([args.blender,'-b','--factory-startup','-t','4','--python-exit-code','1','-P',
                    str(HERE/'model.py'),'--','build',str(out)],check=True)
    original=json.loads((ROOT/'assets/registry-v03.json').read_text())['characters']
    result=dict(version=VERSION,art_approved=False,game_ready=False,characters=[])
    for d in CAST:
        aid=d['id']
        dest=out/aid/VERSION/'outputs'
        subprocess.run([sys.executable,str(GLB_CHECK),str(dest)],check=True)
        base=next(c for c in original if c['id']==d['base'])
        c=copy.deepcopy(base)
        model=dest/(aid+'.glb')
        profile=dest/'skeleton-profile.json'
        path='../library-v21/'+str(dest.relative_to(out))+'/'
        c['source']=dict(base['candidate'],id=base['id'],label='原始身形 · '+base['name'])
        c['candidate'].update(id=aid,version=VERSION,label=d['name'],url=path+model.name,
            master=path+aid+'.blend',report=path+'report.json',profile=path+profile.name,
            sha256=sha(model),bytes=model.stat().st_size,profile_sha256=sha(profile))
        c.update(id=aid,name=d['name'],trade=d['trade'],note=d['note'],version=VERSION,
            profile=path+profile.name,profile_sha256=sha(profile),
            provenance={'native':base['provenance'],'input':d['base']+'@0.3.0','edit':'Port Ensemble V21'},
            warnings=['候選外觀與繼承動作需分開驗收','未做布料模擬或完整碰撞測試','手機與美術審核未測'],
            game_ready=False,art_approved=False)
        result['characters'].append(c)
    (out/'catalog.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':main()
