"""Restore exact V19 delivery without replacing its V18 inputs or failed trials."""
import hashlib,io,json,subprocess,zipfile
from pathlib import Path
R=Path(__file__).resolve().parents[1]
ARTIFACT=13912785772
SHA='3abfac50486e91e0f20ebb7f8606d896b9608ae78eb4b989f66635e860256846'
def main():
    marker=R/'work/v20/input-receipt.json'
    if marker.exists() or ((R/'inputs-v19/library-v18/catalog.json').exists() and (R/'sources-v04/vroid/Vita.vrm').exists()):
        from bootstrap_inputs_v19 import verify
        verify()
        return
    archive=R/'work/v20/v19-source.zip'
    archive.parent.mkdir(parents=True,exist_ok=True)
    if not archive.exists():
        with archive.open('wb') as f:
            subprocess.run(['gh','api',f'repos/aitest-ai/3dcodeverse-lab/actions/artifacts/{ARTIFACT}/zip'],stdout=f,check=True)
    assert hashlib.sha256(archive.read_bytes()).hexdigest()==SHA
    checked=0
    with zipfile.ZipFile(archive) as outer:
        receipt=json.loads(outer.read('receipt-v19.json'))
        for row in receipt['deliveries']:
            raw=outer.read(row['file'])
            assert len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256']
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                prefix='Character_Studio_0.19.0/'
                for line in z.read(prefix+row['index']).decode().splitlines():
                    sha,name=line.split('  ',1)
                    assert not Path(name).is_absolute() and '..' not in Path(name).parts
                    data=z.read(prefix+name)
                    assert hashlib.sha256(data).hexdigest()==sha
                    checked+=1
                    if not name.startswith(('inputs-v19/','library-v04/','sources-v04/','library-v19/','evidence-v19/','experiments-v19/')):
                        continue
                    target=R/name
                    target.parent.mkdir(parents=True,exist_ok=True)
                    if target.exists():
                        assert target.read_bytes()==data,('Refuse overwrite',name)
                    else:
                        target.write_bytes(data)
    from bootstrap_inputs_v19 import verify
    verify()
    marker.write_text(json.dumps({'artifact_id':ARTIFACT,'outer_sha256':SHA,'indexed_files_verified':checked},indent=2)+'\n')
if __name__=='__main__':
    main()
