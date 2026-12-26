"""Calibrate numeric X separately from finding colored filled markers."""
import cv2,numpy as np
from measure import axis

def detect(im,p):
    a,b,e=axis(p['y'],p['values'],im.height)
    left,top,right,bottom=p['panel']
    if not (0<=left<right<=im.width and 0<=top<bottom<=im.height):raise ValueError('Panel')
    img=np.asarray(im)[top:bottom,left:right].copy()
    h,w=img.shape[:2]
    gray=cv2.cvtColor(img,cv2.COLOR_RGB2GRAY)
    dark=(gray<90).astype('uint8')
    def segments(horizontal):
        size=max(6,(w if horizontal else h)//7)
        kernel=np.ones((1,size) if horizontal else (size,1),'uint8')
        return cv2.connectedComponentsWithStats(cv2.morphologyEx(dark,cv2.MORPH_OPEN,kernel))[2][1:]
    candidates=[]
    for x,y,dx,dy,_ in segments(False):
        for u,v,du,dv,_ in segments(True):
            if .08*w<x<.9*w and .08*h<y and u-4<=x<=u+du and y-4<=v<=y+dy+4:
                candidates.append([int(u+left),int(y+top),int(u+du+left),int(max(v+dv,y+dy)+top)])
    for x,y,r,s in candidates:
        if not any(l<=x+3 and t<=y+3 and R>=r-3 and B>=s-3 for l,t,R,B in p['exclude']):
            raise ValueError('Review possible inset '+str(candidates))
    for l,t,r,s in p['exclude']:
        img[max(0,t-top):max(0,s-top),max(0,l-left):max(0,r-left)]=255
    if p['kind']=='numeric':
        ax,bx,err=axis(p['ticks'],p['tick_values'],im.width)
    elif p['kind']!='category':raise ValueError('Unsupported X')
    rad=float(p['radius'])
    if rad<2 or not np.isfinite(rad) or not 0<p['tolerance']<float('inf'):raise ValueError('Scale')
    def peaks(cut):
        mask=np.zeros((h,w),'uint8')
        for c in p['colors']:
            rgb=np.array(c,float)
            cut=min(cut,float(max(255-rgb))*.7)
            mask|=cv2.inRange(img,tuple(rgb-cut),tuple(rgb+cut))
        if p.get('shape')=='circle':
            r=round(rad)
            Y,X=np.mgrid[-r:r+1,-r:r+1]
            kernel=((X**2+Y**2)<=r*r).astype('float32')
            coverage=cv2.filter2D(mask.astype('float32')/255,-1,kernel)/kernel.sum()
            # Penalize broad lines and large filled areas outside the disk.
            R=round(1.55*r)
            Y,X=np.mgrid[-R:R+1,-R:R+1]
            ring=((X*X+Y*Y>=(1.15*r)**2)&(X*X+Y*Y<=R*R)).astype('float32')
            surround=cv2.filter2D(mask.astype('float32')/255,-1,ring)/ring.sum()
            score=coverage-.35*surround
            peak=cv2.dilate(score,np.ones((2*r+1,2*r+1),'uint8'))
            return cv2.connectedComponentsWithStats(((score>=peak-.0001)&(coverage>.69)&(score>.58)).astype('uint8'))[3][1:]+[left+.5,top+.5]
        dist=cv2.distanceTransform(mask,cv2.DIST_L2,5)
        k=int(rad)*2+1
        maxima=(dist>=cv2.dilate(dist,np.ones((k,k),'uint8')))&(dist>=.62*rad)&(dist<=1.5*rad)
        return cv2.connectedComponentsWithStats(maxima.astype('uint8'))[3][1:]+[left+.5,top+.5]
    check=peaks(68)
    bins={}
    rejected=[]
    for u,v in peaks(38):
        close=check[np.linalg.norm(check-[u,v],axis=1)<rad*.55]
        if p['kind']=='numeric':
            origin=p.get("origin",0)
            x=origin+round(((u-bx)/ax-origin)/p["step"])*p["step"]
            target=ax*x+bx
            if abs(target-u)>min(rad*.65,abs(ax*p['step'])*.25):rejected.append([u,v]);continue
        else:
            i=int(np.argmin(abs(np.array(p['centers'])-u)))
            x=p['categories'][i]
            if abs(p['centers'][i]-u)>rad*.65:rejected.append([u,v]);continue
        if len(close)!=1 or abs(close[0,0]-u)>rad*.35 or not p.get('extent',p['y'])[0]<=v<=p.get('extent',p['y'])[-1]:
            rejected.append([u,v]);continue
        z=close[0,1]
        bins.setdefault(x,[]).append((v,u,z))
    if not bins:raise ValueError('No stable marker locations')
    labels=sorted(set(bins)|set(p.get('expected_x',[]))) if p['kind']=='numeric' else p['categories']
    names=p['series']
    rows=[]
    for x in labels:
        pts=sorted(bins.get(x,[]))
        if len(pts)>len(names):raise ValueError('Ambiguous extra markers')
        for i,name in enumerate(names):
            row=dict(x=x,series=name,status='missing',value=None)
            rows.append(row)
            if i<len(pts):
                v,u,z=pts[i]
                delta=(abs(v-z)+e)/abs(a)
                row.update(primary=v,px=u,check=z,delta=delta)
                if delta<=p['tolerance']:row.update(status='verified',value=(v-b)/a)
                else:row['status']='conflict'
    return dict(rows=rows,detected=labels,insets=candidates,rejected=rejected,y_fit=[a,b,e])
