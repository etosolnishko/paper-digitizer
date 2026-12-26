"""Sample color-separated linear-axis traces. Samples need not be observations."""
import numpy as np
import cv2
from measure import axis

def paths(source,p):
    if source.suffix.lower()!='.pdf':return []
    import pymupdf
    out=[]
    with pymupdf.open(source) as doc:
        for d in doc[p['page']-1].get_drawings():
            c=d['color']
            if not c or len(c)!=3 or len(d['items'])<2:continue
            pts=[]
            for item in d['items']:
                if item[0]!='l' or (pts and pts[-1]!=item[1]):break
                if not pts:pts.append(item[1])
                pts.append(item[2])
            else:
                q=np.array([list(pt) for pt in pts])*p['scale']
                if np.all(np.diff(q[:,0])>0):out.append((np.array(c)*255,q))
    return out

def curves(source,im,p):
    xf=axis(p['x'],p['labels'],im.width)
    a,b,e=axis(p['y'],p['values'],im.height)
    tol=float(p['tolerance'])
    if not np.isfinite(tol) or tol<=0:raise ValueError('Tolerance')
    palette=np.asarray([g['rgb'] for g in p['groups']],float)
    if [g['series'] for g in p['groups']]!=[[s] for s in p['series']] or palette.shape!=(len(p['series']),3) or not ((palette>=0)&(palette<=255)).all():raise ValueError('Palette')
    vectors=paths(source,p)
    top=max(0,int(p['y'][0])-5)
    img=np.asarray(im)[top:int(p['y'][-1])+6]
    rows=[]
    for s,c in zip(p['series'],palette):
        distances=sorted(np.linalg.norm(palette-c,axis=1))
        limit=min(60,distances[1]*.47) if len(distances)>1 else 60
        if limit<5:raise ValueError('Indistinguishable colors')
        traces=[q for color,q in vectors if np.linalg.norm(color-c)<3]
        mask=cv2.inRange(img,tuple(c-limit),tuple(c+limit))
        yy,xx=np.nonzero(mask)
        dist=np.linalg.norm(img[yy,xx]-c,axis=1)
        ok=dist<=limit
        xx,yy,dist=xx[ok],yy[ok],dist[ok]
        order=xx.argsort(kind='stable')
        xx,yy,dist=xx[order]+.5,yy[order]+top+.5,dist[order]
        for x,label in zip(p['x'],p['labels']):
            row=dict(x=label,series=s,px=x,status='missing',value=None,method='curve_sample')
            rows.append(row)
            l,r=xx.searchsorted([x-2.5,x+2.5])
            if r-l<3:continue
            u,v,w=xx[l:r]-x,yy[l:r],1-dist[l:r]/limit
            if np.max(np.diff(np.sort(v)))>4 or np.ptp(v)>max(24,abs(a)*tol*6):
                row.update(status='ambiguous');continue
            primary=float(np.average(v,weights=(w+.01)/(1+u*u)))
            core=v[(abs(u)<=1.5)&(w>.35)]
            if len(core)<2:continue
            check=float((core.min()+core.max())/2)
            hits=[q[abs(q[:,0]-x)<.45,1] for q in traces]
            hits=[float(z) for zs in hits for z in zs]
            if traces:
                if len(hits)!=1:
                    row.update(status='no_unique_vertex');continue
                row.update(method='vertex+pixel',raster=primary)
                primary=hits[0]
            gap=max(abs(primary-check),abs(primary-row.get('raster',primary)))
            if not p['y'][0]<=primary<=p['y'][-1]:
                edge=float(np.clip(primary,p['y'][0],p['y'][-1]))
                if abs(primary-edge)>1:continue
                gap+=abs(primary-edge)
                primary=edge
            row.update(primary=primary,check=check,delta=(gap+e)/abs(a))
            if row['delta']<=tol:row.update(status='verified',value=(primary-b)/a)
            else:row.update(status='conflict')
    return dict(rows=rows,x_fit=xf,y_fit=[a,b,e])
