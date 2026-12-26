"""Two flank estimates reject error bars, disconnected runs and weak contrast."""
import numpy as np
from measure import axis

def bars(im,p):
    a,b,e=axis(p['y'],p['values'],im.height)
    img=np.asarray(im)
    rows=[]
    if not 0<p['tolerance']<float('inf'):raise ValueError('Tolerance')
    base=p['baseline']
    end=p['limit']
    step=1 if end>base else -1
    yy=np.arange(round(base),round(end),step)
    if len(yy)<8 or min(yy)<0 or max(yy)>=im.height:raise ValueError('Range')
    if len(p['labels'])!=len(p['x']) or len(set(p['labels']))!=len(p['labels']):raise ValueError('Labels')
    for j,(x,label) in enumerate(zip(p['x'],p['labels'])):
        for g in p['groups']:
            c=np.array(g['palette'][j] if 'palette' in g else g['rgb'],float)
            center=x+g.get('offset',0)
            width=g['width']
            row=dict(series=g['series'][0],x=label,px=center,status='missing',value=None)
            rows.append(row)
            if width<8 or center-width/2<0 or center+width/2>=im.width:raise ValueError('Width')
            edges=[]
            for side,inner,outer in [(-1,.30,.415),(1,.30,.415),(-1,.16,.26),(1,.16,.26)]:
                if inner==.16 and len(edges)==2:break
                if inner==.16 and side==-1:
                    if width<20:break
                    original=edges
                    edges=[]
                xx=np.unique(np.round(center+side*width*np.linspace(inner,outer,10)).astype(int))
                stripe=img[yy[:,None],xx].astype(float)
                signal=np.median(stripe,axis=1)
                contrast=np.linalg.norm(c-255)
                dist=np.linalg.norm(signal-c,axis=1)
                good=np.where(dist<min(55,max(8,.55*contrast)))[0]
                if len(good)<3 or good[0]>5:continue
                runs=np.array_split(good,np.where(np.diff(good)>max(2,width*.18))[0]+1)
                if any(len(q)>3 for q in runs[1:]):continue
                k=runs[0][-1]
                if k>=len(yy)-2:continue
                edge=yy[k]+(.5+.5*step)
                if p.get('outline'):
                    dark=np.flatnonzero(signal[k+1:k+6].max(1)<155)
                    if not len(dark):continue
                    edge+=step*(dark[-1]+1)/2
                edges.append(float(edge))
            if len(edges)!=2:continue
            if inner==.16 and side==1:
                row['retry']='inner_flanks'
                if original and max(abs(original[0]-edge) for edge in edges)>1:
                    row['status']='conflict'
                    continue
            u,v=edges
            gap=(abs(u-v)+e+.5)/abs(a)
            row.update(primary=u,check=v,delta=gap)
            if gap<=p['tolerance']:
                row.update(value=((u+v)/2-b)/a,status='verified')
            else:row['status']='conflict'
    return dict(rows=rows,y_fit=[a,b,e])
