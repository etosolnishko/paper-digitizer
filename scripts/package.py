"""Only package CSVs for which a current release event exists."""
from controller import Path,sys,json,digest,record
from zipfile import ZipFile,ZIP_DEFLATED
def package(root,dest):
    files={}
    for job in json.loads((root/'jobs.json').read_text()):
        name=job['output']
        if Path(name).name!=name or name in files or not name.endswith('.csv'):raise ValueError('Bad name')
        directory=root/'runs'/Path(name).stem
        raw=(directory/'coordinates.csv').read_bytes()
        events=[json.loads(x) for x in (directory/'events.jsonl').read_text().splitlines()]
        if events[-1]['event']!='released' or events[-1]['sha256']!=digest(raw):raise ValueError('Unreleased CSV')
        results=(directory/'measurements.json').read_bytes()
        if digest(results)!=events[-1]['review']['digest'] or digest((root/job['input']).read_bytes())!=json.loads(results)['source']:
            raise ValueError('Input changed')
        files[name]=raw
    if not files:raise ValueError('No inputs')
    with ZipFile(dest,'x',ZIP_DEFLATED) as z:
        for name,raw in files.items():z.writestr(name,raw)
    record(root,'packaged',files=list(files),sha256=digest(dest.read_bytes()))
if __name__=='__main__':package(*map(Path,sys.argv[1:]))
