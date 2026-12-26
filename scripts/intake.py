"""Stage ZIP figures or package checked CSVs. Never run archive contents."""
import csv, json, re, sys, shutil, stat
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

def stage(src, work):
    work.mkdir(exist_ok=False)
    (work/'runs').mkdir()
    jobs=[]
    seen=set()
    with ZipFile(src) as z:
        for item in z.infolist():
            path=Path(item.filename)
            ext=path.suffix.lower().lstrip('.')
            if ext not in ('pdf','jpg','jpeg','png') or any(p.startswith('.') or p=='__MACOSX' for p in path.parts):continue
            if stat.S_ISLNK(item.external_attr>>16):continue
            stem=re.sub(r'[^\w.-]','_',path.stem)[:120] or 'figure'
            name=f'{stem}_{ext}'
            k=1
            while name.casefold() in seen:
                k+=1
                name=f'{stem}_{ext}_{k}'
            seen.add(name.casefold())
            dest=work/f'{len(jobs)+1:04}.{ext}'
            if item.file_size>shutil.disk_usage(work).free:raise ValueError('Insufficient space')
            with z.open(item) as inp, dest.open('xb') as out:shutil.copyfileobj(inp,out)
            jobs.append(dict(input=dest.name,output=name+'.csv'))
    if not jobs:raise ValueError('No supported figures')
    (work/'jobs.json').write_text(json.dumps(jobs,indent=2))
    return len(jobs)

if __name__=='__main__':print(stage(*map(Path,sys.argv[1:])))
