"""Conservative source matching. No nearest-value lookup."""
from pathlib import Path
import json,hashlib,re,csv,math,itertools,sys,unicodedata
def norm(x):
    return ' '.join(unicodedata.normalize('NFKC',str(x)).casefold().split())
def sheets(f):
    if f.suffix.lower()=='.xlsx':
        import openpyxl
        w=openpyxl.load_workbook(f,read_only=True,data_only=True)
        try:
            for s in w.worksheets:
                yield s.title,[list(r[:200]) for r in itertools.islice(s.values,5000)]
        finally:w.close()
    else:
        with f.open(encoding='utf-8-sig') as t:
            yield '',list(itertools.islice(csv.reader(t,delimiter='\t' if f.suffix=='.tsv' else ','),5000))
def number(x):
    try:
        v=float(x)
        return v if math.isfinite(v) else None
    except (ValueError,TypeError):return None
def match(folder,p):
    meta=json.loads((folder/'manifest.json').read_text())
    spec=p.get('table',{})
    fig=str(spec.get('figure',''))
    panel=norm(spec.get('panel',''))
    if not fig.isdigit() or not panel.isalpha():return dict(status='review',reason='Supply figure and panel')
    if p.get('doi') and norm(p['doi'])!=norm(meta['doi']):raise ValueError('DOI mismatch')
    wanted=p.get('expected_x') or p.get('labels') or p.get('categories',[])
    candidates=[];matches=[];errors=[]
    def tag(s):
        return bool(re.search(r'(?<![a-z0-9])(?:fig(?:ure)?[ ._-]*)?0*'+fig+r'[ ._-]*'+re.escape(panel)+r'(?![a-z0-9])',norm(s)))
    def key(x):
        return number(x) if number(x)!=None else norm(x)
    for item in meta['files']:
        f=folder/item['file']
        if not item.get('sha256'):continue
        if f.parent!=folder or hashlib.sha256(f.read_bytes()).hexdigest()!=item['sha256']:raise ValueError('Source changed')
        m=re.search(r'-fig(\d+)-',f.name)
        if m and int(m[1])!=int(fig):continue
        try:
            for title,rows in sheets(f):
                anchors=[(i,j) for i,row in enumerate(rows) for j,v in enumerate(row) if isinstance(v,str) and tag(v)]
                exact=tag(title) or bool(anchors) or (m and norm(title)==panel)
                if not exact and not m:continue
                candidate=dict(file=f.name,sheet=title,panel=bool(exact),anchors=anchors[:12])
                candidates.append(candidate)
                if not exact or not wanted or not spec.get('x_header') or not spec.get('units'):continue
                headers=[norm(spec['x_header'])]+[norm(spec.get('headers',{}).get(s,s)) for s in p['series']]
                if len(set(headers))!=len(headers):continue
                for i,row in enumerate(rows):
                    h=list(map(norm,row))
                    if not all(h.count(v)==1 for v in headers):continue
                    if not (tag(title) or (m and norm(title)==panel) or any(0<=i-u<=4 for u,_ in anchors)):continue
                    context=' '.join(norm(v) for r in rows[max(0,i-3):i+1] for v in r if v is not None)
                    if not all(norm(unit) in context.split() for unit in spec['units']):continue
                    cols=[h.index(v) for v in headers]
                    data={}
                    for r in rows[i+1:]:
                        if len(r)<=max(cols) or not norm(r[cols[0]] or '') and r[cols[0]]!=0:break
                        k=key(r[cols[0]])
                        vals=[number(r[j]) for j in cols[1:]]
                        if k in data or None in vals:data={};break
                        data[k]=vals
                    if len(data)==len(wanted) and set(data)==set(map(key,wanted)):
                        matches.append(dict(**candidate,header_row=i+1,columns=cols,rows=[[x,*data[key(x)]] for x in wanted]))
        except Exception as e:errors.append(str(e))
    direct=len(matches)==1 and not errors and not any('error' in f for f in meta['files'])
    panels=[c for c in candidates if c['panel']]
    return dict(status='direct' if direct else 'panel' if len(panels)==1 and not errors else 'review',doi=meta['doi'],candidates=candidates,errors=errors,selected=matches[0] if direct else panels[0] if len(panels)==1 else None)
def export(folder,p,out):
    result=match(folder,p)
    (out/'match.json').write_text(json.dumps(result,indent=2))
    if result['status']=='direct':
        with (out/'coordinates.csv').open('x',newline='') as f:
            w=csv.writer(f);w.writerow(['X',*p['series']]);w.writerows(result['selected']['rows'])
    return result['status']
if __name__=='__main__':
    out=Path(sys.argv[3]);out.mkdir()
    print(export(Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_text()),out))
