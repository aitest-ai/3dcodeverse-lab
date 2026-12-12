"""Assemble the portable studio with preserved inputs and a complete SHA-256 index."""
import hashlib
import json
import os
from pathlib import Path
import shutil
from roles import VERSION,LOCK,BASE_COMMIT

ROOT=Path(__file__).resolve().parents[2]
DEST=ROOT/'delivery-v21'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def copy(path):
    src=ROOT/path
    target=DEST/path
    if src.is_dir():
        shutil.copytree(src,target,ignore=shutil.ignore_patterns('__pycache__','*.pyc','*.blend1'))
    else:
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(src,target)


def gallery(cast):
    rows=[]
    for c in cast:
        aid=c['id']
        links=''.join('<a href="'+aid+'/'+file+'.jpg">'+name+'</a>' for file,name in [
            ('face-pair','臉部前後'),('before-after','全身前後'),('front','正面'),('side','側面'),
            ('back','背面'),('profile','側臉'),('chest','領口'),('elbow','肘袖'),('hem','腰臀'),('feet','鞋底')])
        rows.append(f"""<article><h2>{c['name']}　{c['trade']}</h2><p>{c['note']}</p>
        <video controls preload="none" muted playsinline loop poster="{aid}/face-pair.jpg" src="{aid}/motion.mp4"></video>
        <nav>{links}</nav><details><summary>取用識別</summary><code>{aid}　{VERSION}　{c['candidate']['sha256']}</code></details></article>""")
    html="""<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>港町人物誌 · 動態對照</title>
    <style>body{background:#f6f4ec;color:#153d37;font:16px/1.6 system-ui;margin:0 auto;padding:16px;max-width:1140px}
    header,article{margin:24px 0}article{border-radius:18px;background:#fff;padding:clamp(10px,3vw,28px)}
    video,img{width:100%;border-radius:10px;background:#dfe7e4}nav{display:flex;flex-wrap:wrap;gap:12px;margin:18px 0}
    a{color:#184940;font-weight:600}code{overflow-wrap:anywhere}h2{margin:0}summary{cursor:pointer}</style>
    <header><a href="../OPEN_STUDIO_V21.html">開啟 3D 工作室 ↗</a><h1>港町人物誌 · 動態對照</h1>
    <p>播放影片可比較原角正面，以及新角色的正、側、背和局部動作。封面左側為原角，右側為新角色。</p>
    <p>每段影片取自瀏覽器實際渲染。走路 16 格、跑步 12 格，以每秒 8 格播放。此為減速檢查，實際速度請回工作室確認。全部等待人工美術驗收。</p>
    <img src="portraits.jpg" alt="六位人物的同鏡位肖像與全身照"></header>"""+'\n'.join(rows)+'</html>'
    (ROOT/'evidence-v21/index.html').write_text(html,encoding='utf-8')


def package():
    DEST.mkdir(exist_ok=False)
    cast=json.loads((ROOT/'library-v21/catalog.json').read_text())['characters']
    gallery(cast)
    for name in ['web/vendor','web-v21','library-v21','scripts/v21','scripts/vendor/inspect_glb.py',
             'evidence-v21','assets/registry-v03.json','OPEN_STUDIO_V21.html','START_STUDIO_V21.py',
             'THIRD_PARTY_NOTICES.md','README_V21.md','docs/INVENTORY.md','docs/GARMENT_STAGE_V03.md',
             'sources/harbor-v02/assets/licenses','sources/harbor-v02/assets/source-lock.json',
             'sources/harbor-v02/THIRD_PARTY_NOTICES.md','sources/oldman-v29/LICENSE-SOURCE-HEADERS.txt',
             'sources/oldman-v29/original-source-report-v27.json','sources/oldman-v29/provenance.json']:
        copy(name)
    for aid in LOCK:copy('assets/'+aid+'/0.3.0')
    validator=ROOT.parents[1]/'scripts/blender5/validate_glb.py'
    if validator.exists():shutil.copyfile(validator,DEST/'scripts/v21/validate_glb.py')
    rows=[]
    for c in cast:
        item=c['candidate']
        rows.append(dict(id=c['id'],name=c['name'],version=VERSION,sha256=item['sha256'],
                         profile_sha256=c['profile_sha256'],source_id=c['source']['id'],
                         source_version=c['source']['version'],source_sha256=c['source']['sha256']))
    receipt=dict(version=VERSION,revision=os.getenv('GITHUB_SHA','local'),base=BASE_COMMIT,
                 run_id=os.getenv('GITHUB_RUN_ID'),characters=rows,
                 approval=dict(program='see geometry.json and validation.json',browser='see browser.json',
                 offline_blender_images='untested',human_art='untested',phone='untested',game_ready=False),
                 start='OPEN_STUDIO_V21.html')
    (DEST/'receipt-v21.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
    files=sorted(p for p in DEST.rglob('*') if p.is_file())
    (DEST/'FILES.sha256').write_text(''.join(sha(p)+'  '+str(p.relative_to(DEST))+'\n' for p in files))
    print('V21 PACKAGE',len(files)+1,'files',sum(p.stat().st_size for p in files),'bytes')
    print('V21 INDEX',sha(DEST/'FILES.sha256'))


if __name__=='__main__':package()
