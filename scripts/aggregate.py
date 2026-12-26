"""Apply an explicit statistical design to uniquely identified source columns."""
import csv,json,sys,hashlib,statistics as st,math
from pathlib import Path
from collections import defaultdict
from matching import norm,number,sheets

def compute(rows,p):
    spec=p['calculation']
    if not spec['evidence'].strip():raise ValueError('Missing methods evidence')
    xs=p.get('expected_x') or p.get('categories') or p['labels']
    if not xs or len(set(map(norm,xs)))!=len(xs):raise ValueError('Ambiguous X')
    stat=spec['stat']
    funcs={'mean':st.mean,'median':st.median,'sd':st.stdev,'sem':lambda x:st.stdev(x)/math.sqrt(len(x)),'proportion':st.mean}
    if stat not in funcs:raise ValueError('Unsupported statistic')
    groups=defaultdict(lambda:defaultdict(list))
    missing=0
    columns=spec.get('columns',{})
    fields=spec.get('where',{})
    who=spec.get('subject')
    series=spec.get('series_field')
    if columns and len(p['series'])!=1:raise ValueError('One series per wide design')
    if not series and len(p['series'])>1:raise ValueError('Missing group field')
    required=list(fields)+[c for c in (who,series) if c]+(list(columns.values()) if columns else [spec['x'],spec['value']])
    headers=[]
    for i,row in enumerate(rows):
        h=list(map(norm,row))
        if all(h.count(norm(k))==1 for k in required):headers.append((i,h))
    if len(headers)!=1:raise ValueError('No unique header')
    i,h=headers[0]
    def match(a,b):
        return norm(a)==norm(b) or (number(a)!=None and number(a)==number(b))
    for idx,row in enumerate(rows[i+1:],i+2):
        if all(v in (None,'') for v in row):continue
        def get(k):return row[h.index(norm(k))]
        if not all(match(get(k),v) for k,v in fields.items()):continue
        if who and get(who) in (None,''):raise ValueError('Missing subject')
        for s in p['series']:
            if series and not match(get(series),spec.get('groups',{}).get(s,s)):continue
            for x in xs:
                if not columns and not match(get(spec['x']),spec.get('levels',{}).get(str(x),x)):continue
                val=get(columns[str(x)] if columns else spec['value'])
                if val in (None,'') or val in spec.get('missing',[]):missing+=1;continue
                y=number(val)
                if y is None or (stat=='proportion' and y not in (0,1)):raise ValueError('Unexpected data')
                groups[x,s][get(who) if who else idx].append(y)
    out=[];audit=[]
    for x in xs:
        line=[x]
        for s in p['series']:
            g=groups[x,s]
            if not g:raise ValueError('Missing cell')
            if not spec.get('within') and any(len(vals)>1 for vals in g.values()):raise ValueError('Specify within-subject aggregation')
            values=[funcs[spec.get('within','mean')](vals) for vals in g.values()]
            estimate=funcs[stat](values)*spec.get('scale',1)
            if not math.isfinite(estimate):raise ValueError('Nonfinite estimate')
            line.append(estimate)
            audit.append(dict(x=x,series=s,n=len(g),observations=sum(map(len,g.values()))))
        out.append(line)
    return dict(rows=out,counts=audit,missing=missing,header=i+1)

def aggregate(folder,p,out):
    meta=json.loads((folder/'manifest.json').read_text())
    if norm(meta['doi'])!=norm(p['doi']):raise ValueError('DOI mismatch')
    spec=p['calculation'];candidates=[];errors=[]
    for item in meta['files']:
        if spec.get('file') and spec['file']!=item['file']:continue
        f=folder/item['file']
        if f.parent!=folder or not item.get('sha256') or hashlib.sha256(f.read_bytes()).hexdigest()!=item['sha256']:raise ValueError('Invalid source')
        if f.suffix.lower()=='.xlsx':
            import openpyxl
            wb=openpyxl.load_workbook(f,read_only=True,data_only=True)
            tables=((s.title,list(s.values)) for s in wb if not spec.get('sheet') or norm(s.title)==norm(spec['sheet']))
        else:
            with f.open(encoding='utf-8-sig') as stream:tables=[('',list(csv.reader(stream,delimiter='\t' if f.suffix.lower()=='.tsv' else ',')))]
        for title,rows in tables:
            try:candidates.append(dict(file=f.name,sha256=item['sha256'],sheet=title,**compute(rows,p)))
            except (ValueError,KeyError,IndexError) as e:errors.append([f.name,title,str(e)])
        if f.suffix.lower()=='.xlsx':wb.close()
    record=dict(doi=p['doi'],design=spec,candidates=candidates,errors=errors)
    (out/'aggregation.json').write_text(json.dumps(record,indent=2))
    if len(candidates)!=1:return 'review'
    with (out/'coordinates.csv').open('x',newline='') as stream:
        w=csv.writer(stream);w.writerow(['X',*p['series']]);w.writerows(candidates[0]['rows'])
    return 'calculated'
if __name__=='__main__':
    dest=Path(sys.argv[3]);dest.mkdir()
    print(aggregate(Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_text()),dest))
