"""Two separate OCR passes on fixed cells. Exact agreement only."""
import numpy as np
import re
def numeric(text):
    text=text.strip().replace("−","-")
    if re.fullmatch(r"[-+]?(?:[0-9]+(?:[.][0-9]+)?|[.][0-9]+)",text):
        return float(text)

def read_cells(im,p):
    import cv2
    from rapidocr_onnxruntime import RapidOCR
    reader=RapidOCR(intra_op_num_threads=2,inter_op_num_threads=1).text_rec
    a=np.asarray(im.convert('L'))
    parts=[];rows=[]
    for x,v in zip(p['labels'],p['y'],strict=True):
        for name,u in zip(p['series'],p['x'],strict=True):
            w,h=p['radius']
            if not (0<=u-w<u+w<=im.width and 0<=v-h<v+h<=im.height):raise ValueError('Invalid cell')
            crop=a[v-h:v+h,u-w:u+w]
            # Remove blank margins without using numeric text or a reference.
            yy,xx=np.where(crop<min(115,float(np.median(crop))*.65))
            if len(xx):
                crop=np.pad(crop[yy.min():yy.max()+1,xx.min():xx.max()+1],6,constant_values=int(np.median(crop)))
            parts.append(crop)
            rows.append(dict(x=x,series=name,px=u,primary=v,status='missing',value=None))
    def recognize(crops):
        return reader([cv2.cvtColor(c,cv2.COLOR_GRAY2BGR) for c in crops])[0]
    raw=recognize(parts)
    alt=recognize([cv2.resize(cv2.threshold(c,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)[1],None,fx=1.5,fy=1.5) for c in parts])
    for r,(s,c),(z,d) in zip(rows,raw,alt,strict=True):
        r.update(text=s,repeat=z,scores=[float(c),float(d)],check=r['primary'],delta=0)
        s,z=s.strip(),z.strip()
        if s!=z:r['status']='conflict'
        if min(c,d)>=.90 and numeric(s) is not None and numeric(s)==numeric(z):
            r.update(value=numeric(s),status='verified')
        elif s or z:
            r['status']='conflict'
    return dict(rows=rows)
