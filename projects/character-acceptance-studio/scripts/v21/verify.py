"""Re-download the uploaded ZIP; check receipt, all bytes, masters, decoded GLBs, video and offline viewer."""
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZipFile


def run(*args,**kwargs):
    return subprocess.run(list(map(str,args)),check=True,**kwargs)


def sha(path):
    return hashlib.file_digest(path.open('rb'),'sha256').hexdigest()


def check():
    output=Path('verification-v21').resolve()
    output.mkdir(exist_ok=False)
    aid=int(os.environ['ARTIFACT_ID'])
    api="repos/"+os.environ['GITHUB_REPOSITORY']+"/actions/artifacts/"+str(aid)
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp)
        zip_path=base/'actual.zip'
        meta=json.loads(run('gh','api',api,capture_output=True).stdout)
        assert meta['workflow_run']['head_sha']==os.environ['GITHUB_SHA'] and not meta['expired']
        with zip_path.open('wb') as f:
            run('gh','api',api+'/zip',stdout=f)
        digest=sha(zip_path)
        assert 'sha256:'+digest==meta['digest'],(digest,meta['digest'])
        root=base/'studio'
        with ZipFile(zip_path) as archive:
            names=archive.namelist()
            assert len(names)==len(set(names))
            assert all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in names)
            archive.extractall(root)
        os.chdir(root)
        files=[p for p in Path('.').rglob('*') if p.is_file()]
        entries=[line.split('  ',1) for line in Path('FILES.sha256').read_text().splitlines()]
        assert {str(p) for p in files}=={'FILES.sha256'}|{name for _,name in entries}
        for expected,name in entries:assert sha(Path(name))==expected,name
        receipt=json.loads(Path('receipt-v21.json').read_text())
        assert receipt['revision']==os.environ['GITHUB_SHA']
        cold=base/'fresh'
        cold.mkdir()
        # Do not pass any GitHub token into the content test processes.
        os.environ.pop('GH_TOKEN',None)
        os.environ['PYTHONDONTWRITEBYTECODE']='1'
        run(os.environ['BLENDER_BIN'],'-b','--factory-startup','-t','4','--python-exit-code','1',
            '-P','scripts/v21/model.py','--','reexport','library-v21',cold)
        run('python3','scripts/v21/audit.py','--cold',cold,'--output',output/'geometry.json')
        videos={}
        for row in receipt['characters']:
            movie=Path('evidence-v21')/row['id']/'motion.mp4'
            frames=run('ffprobe','-v','error','-select_streams','v:0','-count_frames',
                       '-show_entries','stream=width,height,nb_read_frames','-of','json',movie,capture_output=True)
            data=json.loads(frames.stdout)['streams'][0]
            assert (data['width'],data['height'],int(data['nb_read_frames']))==(1280,558,28)
            videos[row['id']]=data
        run('node','scripts/v21/browser.cjs','--offline',output)
        print('V21 ZIP VERIFIED',aid,digest,len(files))
        (output/'download.json').write_text(json.dumps(dict(artifact_id=aid,digest=digest,
            files=len(files),index_sha256=sha(Path('FILES.sha256')),revision=receipt['revision'],
            roles=receipt['characters'],videos=videos,chromium_offline=True,art_approved=False,
            game_ready=False,physical_phone='untested'),ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':check()
