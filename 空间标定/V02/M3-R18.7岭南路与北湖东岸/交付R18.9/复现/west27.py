from sector27 import *
import math,random
import shapely as sh
from shapely.geometry import Point,Polygon,LineString,shape
from math import cos,sin,pi,tau

# Faces already in the scene are the only source for window and subframe coordinates.
raw=np.load(r17/'工作/精修/显示计算/原位远景量体.npz')
def extract(k):
 t=forms[k];v=raw[k+'v'].astype(float);f=raw[k+'f'];mi=raw[k+'m'];slots=t['slots']
 labels=np.array([m.startswith('mirror')for m in slots])
 ids=np.flatnonzero(labels[mi]);assert len(ids)==6*t['hints'],k
 polys=f[ids[2::6]]
 w=v[polys]
 uv=w[:,1]-w[:,0];z=w[:,2]-w[:,1]
 width=np.linalg.norm(uv[:,:2],axis=1);corners=np.where((width>.48)&(z[:,2]>.45))[0]
 pts=[]
 for face,a,L in zip(w[corners],uv[corners],width[corners]):
    # Only the outer face of each thin glass box. Resolve it by distance to the signed footprint.
    p=.5*(face[0]+face[1]);u=a[:2]/L
    outside=np.array([u[1],-u[0]])
    pts.append((p,u,outside,L,face[2,2]-face[0,2]))
 b=shape(bodies[k]['shape'])
 rows=[];seen=set()
 for p,u,n,L,H in pts:
    faceid=ids[2+len(rows)*6]
    part=next(z for z in t['face_starts']if z['first_face']<=faceid<z['last_face'])
    i=int(part['label'].split(' · ')[0][2:])
    line=LineString(t['side_counts'][i]['edge'])
    assert abs(line.distance(Point(*p[:2]))-.047)<.002,(k,i,p)
    a=np.array(t['side_counts'][i]['edge'][0])
    rows.append(dict(k=k,side=i,along=round(float(np.linalg.norm(p[:2]-a)),3),pt=p.tolist(),u=u.tolist(),n=n.tolist(),length=float(L),H=float(H)))
 for r in rows:
    h=t['tops']['shaped_eave']
    z0=min(d['pt'][2]for d in rows)-.82
    r['level']=int((r['pt'][2]-z0)*t['level_rhythm']/(h-z0))
 assert len(set(r['level']for r in rows))==t['level_rhythm'],k
 for i in range(len(t['side_counts'])):
    for j in set(r['level']for r in rows):
        for bay,r in enumerate(sorted([q for q in rows if q['side']==i and q['level']==j],key=lambda q:q['along'])):r['bay']=bay
 return rows
if __name__=='__main__':
 groups={}
 for k in focus:
    if k=='000133':continue
    d=extract(k);groups[k]=d
    print(k,len(d),forms[k]['hints'],len(set(r['level']for r in d)),forms[k]['level_rhythm'],flush=True)
 write(TEMP/'windows.json.gz',groups)
