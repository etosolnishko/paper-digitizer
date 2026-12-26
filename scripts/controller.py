"""Two-phase review. The only release command recomputes the measurements."""
import hashlib,json,sys,csv,datetime,os
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
from measure import measure,marks
import numpy as np

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def encode(obj):
    return json.dumps(obj,sort_keys=True,allow_nan=False,ensure_ascii=False).encode()

def stamp():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def render(src,p):
    if src.suffix.lower()=='.pdf':
        import pypdfium2 as pdf
        with pdf.PdfDocument(src) as d:
            if not 1<=p['page']<=len(d) or not 0<p['scale']<=10:raise ValueError('Bad page or scale')
            im=d[p['page']-1].render(scale=p['scale']).to_pil().copy()
    else:im=ImageOps.exif_transpose(Image.open(src))
    return im.convert('RGB')

def vector_bars(src,p,result):
    import pdfplumber
    specs={s:g for g in p['groups'] if g['type']=='bar' for s in g['series']}
    if not specs:return
    scale=p['scale']
    a,b,err=result['y_fit']
    with pdfplumber.open(src) as d:
        rects=d.pages[p['page']-1].rects
        for row in result['rows']:
            if row['series'] not in specs or row['status']!='verified':continue
            candidates=[r for r in rects if r['fill'] and r['x0']*scale<row['px']<r['x1']*scale and abs(r['bottom']*scale-p['y'][-1])<=1]
            if not candidates:continue
            if len(candidates)!=1:
                row.update(status='ambiguous',value=None);continue
            edge=candidates[0]['top']*scale
            row['vector']=edge
            row['vector_gap_px']=abs(edge-row['primary'])
            # Raster coverage of an edge is quantized to a whole pixel.
            if row['vector_gap_px']>1 or err>p['tolerance']*abs(a) or not min(p['y'])<=edge<=max(p['y']):
                row.update(status='conflict',value=None)
            else:
                row.update(value=(edge-b)/a,method='vector+pixel')

def evaluate(src,p):
    im=render(src,p)
    if p['mode']=='ordered':result=measure(im,p)
    elif p['mode']=='observations':
        from interpret import detect
        result=detect(im,p)
        p['labels']=result['detected']
    elif p['mode']=='curves':
        from curves import curves
        result=curves(src,im,p)
    elif p['mode']=='bars':
        from bars import bars
        result=bars(im,p)
    elif p['mode']=='marks':
        result=marks(im,p)
        if src.suffix.lower()=='.pdf':vector_bars(src,p,result)
    elif p['mode']=='cells':
        from cells import read_cells
        result=read_cells(im,p)
    else:raise ValueError('Unsupported plan')
    names=p['series']
    if not names or len(set(names))!=len(names) or any(not isinstance(k,str) or not k.strip() or k=='X' or k[0] in '=+-@' for k in names):
        raise ValueError('Invalid series')
    expected={(x,k) for x in p['labels'] for k in names}
    rows=result['rows']
    if len(expected)!=len(rows) or expected!={(r['x'],r['series']) for r in rows}:raise ValueError('Incomplete inventory')
    draw=ImageDraw.Draw(im)
    for r in rows:
        if r['status']=='verified':
            if not np.isfinite([r[k] for k in ('value','primary','check','delta')]).all() or r['delta']>p['tolerance']:raise ValueError('Unverified value')
        if 'primary' in r:
            u,v=r['px'],r.get('vector',r['primary'])
            draw.ellipse((u-4,v-4,u+4,v+4),outline='green' if r['status']=='verified' else 'red',width=2)
    code={f:digest(Path(__file__).with_name(f).read_bytes()) for f in ('controller.py','measure.py','cells.py','curves.py','interpret.py','bars.py')}
    result.update(source=digest(src.read_bytes()),plan=p,code=code,pixels=digest(im.tobytes()),expected=len(rows),verified=sum(r['status']=='verified' for r in rows))
    return result,im

def record(folder,event,**data):
    with (folder/'events.jsonl').open('ab') as f:f.write(encode(dict(time=stamp(),event=event,**data))+b'\n')

def start(src,plan,folder):
    folder.mkdir()
    record(folder,'start',source=digest(src.read_bytes()),plan=digest(plan.read_bytes()))
    try:
        result,im=evaluate(src,json.loads(plan.read_text()))
        im.save(folder/'overlay.png')
        raw=encode(result)
        (folder/'measurements.json').write_bytes(raw)
        token=digest(raw)
        record(folder,'measured',digest=token,expected=result['expected'],verified=result['verified'])
        return token
    except Exception as e:
        record(folder,'failed',reason=str(e));raise

def release(src,folder,review):
    try:
        raw=(folder/'measurements.json').read_bytes()
        data=json.loads(raw)
        if str(review)=='auto':
            plan=data['plan']
            stable=plan['mode']=='bars' or (plan['mode']=='observations' and plan.get('shape')=='circle' and plan.get('expected_x')==data.get('detected') and not data.get('rejected') and not data.get('insets'))
            # Budget one pixel for tick placement and half a pixel for edge quantization.
            stable=stable and not any(r.get('retry') for r in data['rows'])
            if stable:
                scale,_,residual=data['y_fit']
                margin=abs(scale)*plan['tolerance']-residual
                stable=margin>=1.5 and all(r.get('delta',float('inf'))*abs(scale)+1<=abs(scale)*plan['tolerance'] for r in data['rows'])
            if not stable or data['verified']!=data['expected'] or not data['expected']:
                raise ValueError('Resolve disputed panel')
            note=dict(digest=digest(raw),reviewer='Python',approve=True,axes='linear calibration',legend='supplied plan',completeness='all cells',overlay='numeric checks only')
        else:
            note=json.loads(review.read_text())
            if data['plan']['mode']=='bars' and (note.get('review_type')!='AI' or not note.get('sampling_evidence')):raise ValueError('Review disputed panel')
        if note['digest']!=digest(raw):raise ValueError('Stale review')
        for k in ('reviewer','axes','legend','completeness','overlay'):
            if not isinstance(note[k],str) or not note[k].strip():raise ValueError('Missing review evidence')
        events=[json.loads(line) for line in (folder/'events.jsonl').read_text().splitlines()]
        if len(events)<2 or events[0]['event']!='start' or events[1].get('digest')!=digest(raw):
            raise ValueError('Missing measurement record')
        p=json.loads(raw)['plan']
        if str(review)!='auto' and p['mode'] in ('curves','observations') and (note.get('review_type')!='AI' or not note.get('model') or not note.get('sampling_evidence')):raise ValueError('Need AI review and sampling evidence')
        result,im=evaluate(src,p)
        if encode(result)!=raw or digest(Image.open(folder/'overlay.png').convert('RGB').tobytes())!=result['pixels']:raise ValueError('Changed inputs or measurements')
        if note.get('approve') is not True:raise ValueError('Not approved')
        cells={(r['x'],r['series']):r['value'] if r['status']=='verified' else None for r in result['rows']}
        for x,k in note.get('hold',[]):
            if (x,k) not in cells:raise ValueError('Unknown key')
            cells[x,k]=None
        gaps=[dict(x=r['x'],series=r['series'],reason='review_hold' if r['status']=='verified' else r['status'])
              for r in result['rows'] if cells[r['x'],r['series']] is None]
        if gaps:
            print('Unresolved cells:',encode(gaps).decode(),file=sys.stderr)
            record(folder,'unresolved',cells=gaps)
        n=sum(v is not None for v in cells.values())
        if not n:raise ValueError('No verified values')
        target=folder/'coordinates.csv'
        with target.open('x',newline='',encoding='utf-8') as f:
            w=csv.writer(f);w.writerow(['X',*p['series']])
            for x in p['labels']:w.writerow([x,*[cells[x,k] for k in p['series']]])
        record(folder,'released',review=note,emitted=n,held=len(cells)-n,sha256=digest(target.read_bytes()))
    except Exception as e:
        record(folder,'blocked',reason=str(e));raise

if __name__=='__main__':
    args=list(map(Path,sys.argv[2:]))
    if sys.argv[1]=='measure':print(start(*args))
    elif sys.argv[1]=='release':release(*args)
    else:raise SystemExit('Expected measure or release')
