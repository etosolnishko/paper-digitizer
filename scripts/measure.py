"""Linear calibration and two same-image estimators for separated traces."""
import numpy as np

def axis(pixels, labels, size):
    p,v = (np.asarray(x,dtype=float) for x in (pixels,labels))
    if p.ndim!=1 or v.shape!=p.shape or len(p)<3 or not np.isfinite([p,v]).all():
        raise ValueError("Need three or more finite tick pairs")
    if p[0]<0 or p[-1]>size or not (np.diff(p)>0).all() or not ((np.diff(v)>0).all() or (np.diff(v)<0).all()):
        raise ValueError("Invalid tick order or extent")
    a,b=np.polyfit(v,p,1)
    error=float(np.max(abs(a*v+b-p)))
    if error>1: raise ValueError("Nonlinear or misread ticks")
    return float(a),float(b),error

def bands(q,count,threshold,weighted):
    mask=q>threshold
    edge=np.diff(mask.astype('int8'),axis=1,prepend=0,append=0)
    u,l=np.where(edge==1)
    r=np.where(edge==-1)[1]
    if weighted:
        weights=np.maximum(q,0)**1.5
        c=np.pad(weights.cumsum(1),((0,0),(1,0)))
        m=np.pad((weights*(np.arange(q.shape[1])+.5)).cumsum(1),((0,0),(1,0)))
        pos=(m[u,r]-m[u,l])/(c[u,r]-c[u,l])
    else:
        pos=(l+r)/2
    keep=(r-l<=max(10,q.shape[1]*.05))
    u,pos=u[keep],pos[keep]
    good=np.bincount(u,minlength=len(q))==count
    return np.flatnonzero(good)+.5,pos[good[u]].reshape(-1,count)

def estimate(data,x,degree,radius,skip=0):
    u,pos=data
    near=(abs(u-x)<=radius)&(abs(u-x)>=skip)
    dx=u[near]-x
    if len(dx)<degree+2 or min(abs(dx))>skip+1.6:return None
    mat=np.vander(dx,degree+1)
    fit=np.linalg.lstsq(mat,pos[near],rcond=None)[0]
    return fit[-1],np.max(abs(mat@fit-pos[near]),axis=0)

def measure(im,plan):
    x,y=plan['x'],plan['y']
    labels,values,names=plan['labels'],plan['values'],plan['series']
    if not names or not all(isinstance(k,str) and k.strip() and k!='X' for k in names) or len(set(names))!=len(names):
        raise ValueError("Missing or duplicate series")
    ax=axis(x,labels,im.width)
    a,b,err=axis(y,values,im.height)
    tol=plan['tolerance']
    if not np.isfinite(tol) or tol<=0:raise ValueError("Specify positive tolerance in axis units")
    left,top=int(x[0]),int(y[0])
    img=np.asarray(im.convert('RGB'))[top:int(np.ceil(y[-1])),left:int(np.ceil(x[-1]))]
    q=(255.-img.min(2)).T
    first=bands(q,len(names),30,True)
    second=bands(q,len(names),65,False)
    # Pale traces can fall below a fixed threshold. Retry using
    # separate threshold families, without inspecting the answer.
    fallback={}
    log=[]
    for u,label in zip(x,labels):
        if u in (x[0],x[-1]):
            # Butt caps truncate the outer ink. Fit on the interior side.
            f=estimate(first,u-left,2,10,2)
            g=estimate(second,u-left,2,9,1)
        else:
            f=estimate(first,u-left,2,6)
            g=estimate(second,u-left,1,3)
        retry=f is None or g is None
        if retry:
            if not fallback:
                fallback['a']=[bands(q,len(names),c,True) for c in (20,40,14)]
                fallback['b']=[bands(q,len(names),c,False) for c in (45,25,17)]
            if f is None:
                f=next((z for data in fallback['a'] if (z:=estimate(data,u-left,2,6)) is not None),None)
            if g is None:
                g=next((z for data in fallback['b'] if (z:=estimate(data,u-left,1,4)) is not None),None)
        for i,k in enumerate(names):
            row=dict(x=label,series=k,retry=retry,px=float(u),status='missing',value=None)
            log.append(row)
            if f is None or g is None:continue
            p,r=float(f[0][i]+top),float(g[0][i]+top)
            diff=abs(p-r)
            row.update(primary=p,check=r,delta=diff/abs(a),residual=float(max(f[1][i],g[1][i])))
            if not min(y)<=p<=max(y) or not min(y)<=r<=max(y):row['status']='outside'
            elif row['residual']>1.1:row['status']='unstable'
            elif diff+err>min(.85,tol*abs(a)):row['status']='conflict'
            else:row.update(status='verified',value=(p-b)/a)
    return dict(x_fit=ax,y_fit=[a,b,err],rows=log)

def marks(im,plan):
    """Independent mask thresholds and weighted versus geometric centers."""
    x,y=plan['x'],plan['y']
    ax=axis(x,plan['labels'],im.width)
    a,b,err=axis(y,plan['values'],im.height)
    tol=plan['tolerance']
    rows=[]
    rgb=np.asarray(im.convert('RGB'),float)
    half=plan['half_width']
    lo,hi=int(y[0]),int(y[-1])+1
    if not np.isfinite(tol) or tol<=0 or half<2:raise ValueError('Invalid tolerance or width')
    for spec in plan['groups']:
        names=spec['series']
        for u,label in zip(x,plan['labels']):
            center=u+spec.get('offset',0)
            left,right=round(center-half),round(center+half)
            if left<0 or right>im.width:raise ValueError('Invalid ROI')
            area=rgb[lo:hi,left:right]
            diff=np.linalg.norm(area-np.array(spec['rgb']),axis=2)
            kind=spec['type']
            if kind not in ('bar','point','levels'):raise ValueError('Unknown mark')
            pairs=[]
            for cutoff in (65,110):
                mask=diff<cutoff
                n=mask.sum(1)
                if not n.max():continue
                if kind=='bar':
                    idx=np.flatnonzero(n>half)
                    if len(idx)>1 and np.all(np.diff(idx)==1) and idx[-1]>=len(n)-3:
                        edge=int(idx[0])
                        if edge<1:continue
                        base=np.median(area[max(0,edge-8):max(1,edge-2)],axis=(0,1))
                        vec=np.array(spec['rgb'])-base
                        if np.linalg.norm(vec)<30:continue
                        alpha=np.clip((area[edge-1:edge+1]-base)@vec/(vec@vec),0,1)
                        ink=np.median(alpha,axis=1) if cutoff==65 else np.mean(alpha,axis=1)
                        pairs.append([float(edge+1-ink.sum())])
                    continue
                if kind=='point':
                    # Locate the broad circular body rather than the connecting line.
                    import cv2
                    distances=cv2.distanceTransform(mask.astype('uint8'),cv2.DIST_L2,5)
                    n=distances.max(1)
                    if n.max()<2:continue
                    active=n>=n.max()*.89
                else:active=n>=max(3,half*.42)
                groups=np.flatnonzero(np.diff(np.r_[False,active,False])).reshape(-1,2)
                if len(groups)!=len(names):continue
                pairs.append([float(np.average(np.arange(l,r)+.5,weights=n[l:r])) if cutoff==65 else (l+r)/2 for l,r in groups])
            for i,k in enumerate(names):
                row=dict(x=label,series=k,px=float(center),status='missing',value=None)
                if len(pairs)==2 and all(len(z)==len(names) for z in pairs):
                    p,r=[z[i]+lo for z in pairs]
                    row.update(primary=p,check=r,delta=abs(p-r)/abs(a))
                    if max(p,r)>max(y) or min(p,r)<min(y):row['status']='outside'
                    elif abs(p-r)+err>min(.85,tol*abs(a)):row['status']='conflict'
                    else:row.update(status='verified',value=(p-b)/a)
                rows.append(row)
    return dict(x_fit=ax,y_fit=[a,b,err],rows=rows)
