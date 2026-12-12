"""Bundle the exact v0.21 viewer, eight versioned GLBs and their profiles; no runtime CDN."""
import argparse,base64,json,mimetypes,os,re,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=R/'OPEN_STUDIO_V21.html');a=p.parse_args()
work=R/'work/standalone-v21';work.mkdir(parents=True,exist_ok=True)
source=(R/'web-v21/app.js').read_text().replace("from 'three'",'from '+json.dumps(str(R/'web/vendor/three.module.js'))).replace("from 'three/addons/loaders/GLTFLoader.js'",'from '+json.dumps(str(R/'web/vendor/jsm/loaders/GLTFLoader.js'))).replace("from 'three/addons/controls/OrbitControls.js'",'from '+json.dumps(str(R/'web/vendor/jsm/controls/OrbitControls.js')))
(work/'app.mjs').write_text(source)
binary=os.environ.get('ESBUILD_BIN');command=[binary] if binary else ['npx','--yes','--package','esbuild@0.25.12','esbuild']
subprocess.run([*command,str(work/'app.mjs'),'--bundle','--format=esm','--minify','--alias:three='+str(R/'web/vendor/three.module.js'),'--outfile='+str(work/'bundle.js')],check=True)
registry=json.loads((R/'library-v21/catalog.json').read_text());paths={'../library-v21/catalog.json'}
for c in registry['characters']:
    paths.update([c['profile'],'../evidence-v21/thumbs/'+c['id']+'.jpg',c['candidate']['report']])
    for key in ['source','candidate']:paths.update([c[key]['url'],c[key]['profile']])
files={}
for url in sorted(paths):
    path=(R/'web-v21'/url).resolve();files[url]={'mime':mimetypes.guess_type(path)[0] or 'application/octet-stream','base64':base64.b64encode(path.read_bytes()).decode()}
html=(R/'web-v21/index.html').read_text();html=re.sub(r'<script type="importmap">.*?</script>','',html)
html=html.replace('<link rel="stylesheet" href="style.css">','<style>'+(R/'web-v21/style.css').read_text()+'</style>')
html=html.replace('href="../evidence-v21/', 'href="evidence-v21/').replace('href="../README_V21.md"', 'href="README_V21.md"')
embed=json.dumps({'schema_version':1,'files':files},ensure_ascii=True,separators=(',',':'))
bundle=(work/'bundle.js').read_text().replace('</script','<\\/script')
html=html.replace('<script type="module" src="app.js"></script>','<script>window.STUDIO_EMBED='+embed+';</script><script type="module">'+bundle+'</script>')
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(html,encoding='utf-8');print('Standalone v0.21',a.output.stat().st_size,'bytes;',len(files),'exact resources')
