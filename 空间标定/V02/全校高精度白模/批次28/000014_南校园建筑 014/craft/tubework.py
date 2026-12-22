"""Solid swept tubes: tangent arcs, parallel-transported section and integral turned profiles.
Every tagged run has a single connected, closed mesh with cap faces only at its two ends.
The saved index records contain indices and labels, never copied coordinates.
"""
import numpy as np
from math import sin,cos,pi,acos,tan,ceil
def unit(a):
    return a/np.linalg.norm(a)
def centerline(points,radius):
    q=np.asarray(points,dtype=float)
    pieces=[];cursor=q[0];start=0.
    def line(a,b):
        nonlocal start
        v=b-a;h=np.linalg.norm(v)
        if h<1.e-8:return
        pieces.append((start,start+h,a,v/h,None,None))
        start+=h
    for j in range(1,len(q)-1):
        u=unit(q[j]-q[j-1]);v=unit(q[j+1]-q[j])
        angle=acos(float(np.clip(u@v,-1,1)))
        if angle<1.e-5:continue
        radius0=radius if np.isscalar(radius) else radius[j-1]
        trim=min(radius0*tan(angle/2),.42*np.linalg.norm(q[j]-q[j-1]),.42*np.linalg.norm(q[j+1]-q[j]))
        r=trim/tan(angle/2)
        side=unit(v-u*(u@v));a=q[j]-u*trim;b=q[j]+v*trim
        line(cursor,a)
        pieces.append((start,start+angle*r,a,u,side,r));start+=angle*r
        cursor=b
    line(cursor,q[-1])
    def pos(s):
        for lo,hi,a,u,n,r in pieces:
            if s>hi+1e-9:continue
            t=s-lo
            if r is None:return a+u*t,u
            th=t/r
            return a+r*(u*sin(th)+n*(1-cos(th))),u*cos(th)+n*sin(th)
        raise ValueError(s)
    return start,pieces,pos
def sweep(p,name,points,radius,mat,*,bend=.06,n=18,profile=None,rounded=False,first_axis=None):
    length,parts,pos=centerline(points,bend)
    if profile is None:
        prof=[(0.,radius,mat),(length,radius,mat)]
        if rounded:
            end=min(radius*.78,length*.09)
            prof=[]
            for t in np.linspace(.068,pi/2,7):
                prof.append((end*(1-cos(t)),radius*sin(t),mat))
            prof[0]=(0,prof[0][1],mat)
            prof.extend([(length-u,r,m) for u,r,m in reversed(prof[:])])
    else:prof=profile(length) if callable(profile) else profile
    ss=np.asarray([z[0] for z in prof]);rr=np.asarray([z[1] for z in prof])
    assert np.all(np.diff(ss)>.000009) and abs(ss[0])<.000001 and abs(ss[-1]-length)<1.e-6,(p.key,name,length,ss)
    raw=list(ss);arcs=[]
    for lo,hi,a,u,side,r in parts:
        if r is None:continue
        assert r>radius*1.02,(name,r,radius)
        n0=max(5,int(ceil((hi-lo)/r*21)))
        raw.extend(np.linspace(lo,hi,n0+1));arcs.append((lo,hi))
    stations=[]
    for t in sorted(raw):
        if not stations or t-stations[-1]>.000009:stations.append(t)
    angles=np.arange(n)*(2*pi/n);sn=np.sin(angles)[:,None];cs=np.cos(angles)[:,None]
    coords=[];faces=[];tags=[];offset=len(p.v)
    ax=None
    for i,s in enumerate(stations):
        center,dir=pos(s)
        if ax is None:ax=np.asarray(first_axis) if first_axis is not None else np.eye(3)[np.argmin(abs(dir))]
        ax=unit(ax-dir*(dir@ax));az=np.cross(dir,ax)
        rad=np.interp(s,ss,rr)
        coords.extend((center+rad*(cs*ax+sn*az)).tolist())
        if i==0:continue
        prev=(i-1)*n;new=i*n
        col=prof[np.searchsorted(ss,(s+stations[i-1])*.5,side='right')-1][2]
        for j in range(n):
            k=(j+1)%n
            faces.append((prev+j,prev+k,new+k,new+j));tags.append(col)
    faces.extend([tuple(range(n-1,-1,-1)),tuple(range(new,new+n))]);tags.extend([prof[0][2],prof[-1][2]])
    p.mesh(coords,faces,mat,True);p.tag[-len(tags):]=tags
    p.smooth[-2:]=[False,False]
    p.tubes=getattr(p,'tubes',[])
    arc_indices=[[min(range(len(stations)),key=lambda j:abs(t-stations[j])) for t in ab] for ab in arcs]
    rec=dict(name=name,first=offset,count=len(stations),n=n,arcs=arc_indices)
    p.tubes.append(rec)
    return rec
def spindle(p,name,a,b,profile,n=18):
    return sweep(p,name,[a,b],profile[0][1],profile[0][2],n=n,profile=profile)
def fitting(p,name,center,direction,half,r0,r1,m,n=16):
    d=unit(np.asarray(direction,dtype=float));c=np.asarray(center)
    return spindle(p,name,c-d*half,c+d*half,[(0,r0,m),(.22*half,r1,m),
        (1.78*half,r1,m),(2*half,r0,m)],n)
