"""East approach and south court of Magang Chapel, from old projected surface geometry.
West retaining edge follows the original signed ground. Nothing is shifted after construction.
"""
import math,numpy as np
from fabric import seq
from steps import foundation,handrail
from math import pi,sin,cos

X=12.192;Y=7.426;I=6.369;O=8.756;J=1.53537;K=5.197
H=24.7;H0=20.454;Z=24.573;A=1.078
def base_poly(p,d,poly,top,mat='ashlar'):
    """Exact lower face at all triangle intersections for a convex boundary in plan."""
    poly=np.array(poly,dtype=float)
    if np.sum(poly[:,0]*np.roll(poly[:,1],-1)-poly[:,1]*np.roll(poly[:,0],-1))<0:poly=poly[::-1]
    edges=list(zip(poly,np.roll(poly,-1,axis=0)))
    def where(v,a,b):
        return (b[0]-a[0])*(v[1]-a[1])-(b[1]-a[1])*(v[0]-a[0])
    pts=[];faces=[];indices={}
    def idx(v):
        k=tuple(np.round(v,6))
        if k not in indices:indices[k]=len(pts);pts.append(v)
        return indices[k]
    for row in np.flatnonzero((d.min_ground<poly.max(0)).all(1)&(d.max_ground>poly.min(0)).all(1)):
        shape=list(d.gtri[row])
        for a,b in edges:
            next_ring=[]
            for u,v in zip(shape,shape[1:]+shape[:1]):
                s,t=where(u,a,b),where(v,a,b)
                if s>=0:next_ring.append(u)
                if s*t<0:next_ring.append(u+(v-u)*s/(s-t))
            shape=next_ring
        shape=[v for j,v in enumerate(shape) if np.linalg.norm(v-shape[j-1])>1e-6]
        if len(shape)<3:continue
        n=len(shape)
        low=[idx((u,v,z-.002)) for u,v,z in shape]
        high=[idx((u,v,top(u,v))) for u,v,z in shape]
        faces.extend([low[::-1],high])
        for j in range(n):
            if any(abs(where(shape[j],a,b))<1e-6 and abs(where(shape[j-1],a,b))<1e-6 for a,b in edges):
                faces.append([low[j-1],low[j],high[j],high[j-1]])
    p.mesh(pts,faces,mat)

def steps(d):
    # Two exposed risers follow the curved outline in image 059. The long east path and the
    # short drop at the road side use the same terrace elevations.
    pth=[d.local(v)for v in d.site['road_to_stair']]
    rails=[[],[]]
    for j in range(5):
        q=18.97-.30*j
        v=23.332+j*(24.21-23.332)/5
        slope=-.134*(1-j/5.)
        def face(x,y):return v+(y-A)*slope
        def support(x,y):return face(x,y)-.041
        p=d.piece('outdoor.step.'+str(j+1),'stair','out','CAD PHOTO SITE DESIGN',walk='both')
        foundation(p,d,q-.3,q,A-1.027,A+1.027,support)
        p.slab(q-.3,q,A-1.027,A+1.027,support,face,'stone')
        p.slab(q,q+.014,A-1.023,A+1.023,lambda x,y:face(x,y)-.029,lambda x,y:face(x,y)-.003,'ashlar')
        for side,s in enumerate((-1,1)):
            y=A+s*.95
            rails[side].append([q-.144,y,face(q,y)])
        p.finish(0 if j==0 else None)
        pth.append((q-.15,A,v))
    def tray(x,y):return 24.354-.144*max(0,x-13.578)/(17.47-13.578)
    p=d.piece('entry.paved_approach','stair','out','SITE PHOTO CAD DESIGN',walk='both')
    for lo,hi,w1,w2 in [(X,13.578,2.019,2.019),(13.578,14.56,2.019,1.273),(14.56,17.47,1.273,1.273)]:
        quad=[(lo,A-w1),(hi,A-w2),(hi,A+w2),(lo,A+w1)]
        base_poly(p,d,quad,lambda x,y:tray(x,y)-.044)
        u0=seq(lo,hi,max(1,round((hi-lo)/.30)))
        def edge(v,t):return A+t*(w1+(w2-w1)*(v-lo)/(hi-lo))
        def lay(x0,x1,l,r,dz,tag):
            from fabric import BOX
            ring=[(x,edge(x,t))for x,t in ((x0,l),(x1,l),(x1,r),(x0,r))]
            p.mesh([(x,y,tray(x,y)+dv)for dv in (-.044,dz)for x,y in ring],BOX,tag)
        for j,(x0,x1) in enumerate(zip(u0,u0[1:])):
            sk=seq(-1,1,12 if lo==X else 8)
            for i,(l,r) in enumerate(zip(sk,sk[1:])):
                right=r-.003 if r<.999 else r
                lay(x0,x1-.004,l,right,0,'paver' if (i+3*j)%7 else 'stone')
                if right<r:lay(x0,x1-.004,right,r,-.003,'mortar')
            lay(x1-.004,x1,-1,1,-.003,'mortar')
    p.finish(-2)
    for i,s in enumerate([-1,1]):
        p=d.piece('entry.edge.'+str(i),'railing','out','DESIGN')
        chain=rails[i]
        chain.extend([(17.366,A+s*.95,tray(17.366,A)),
                      (16.286,A+s*1.178,tray(16.286,A)),(15.278,A+s*1.178,tray(15.278,A)),
                      (14.596,A+s*1.178,tray(14.596,A)),(13.586,A+s*1.918,tray(13.586,A))])
        handrail(p,chain,'bronze')
        p.finish()
    # Curved stone step segments share a common circular arc in plan.
    p=d.piece('entry.round_stones','stair','out','PHOTO DETAIL USE DESIGN',walk='both')
    for rad,depth,bottom,top in [(1.793,1.126,24.354,24.527),(1.654,.703,24.527,H)]:
        coords=[]
        radius=(rad*rad+depth*depth)/(2*depth)
        half=math.asin(rad/radius)
        for theta in seq(-half,half,64):
            coords.append((X+depth-radius*(1-math.cos(theta)),A+radius*math.sin(theta)))
        p.extrude(coords,bottom,top,'stone')
        p.extrude([(X+(x-X)*1.016,y)for x,y in coords],top-.034,top-.005,'ashlar')
    p.finish(4)
    p=d.piece('saddle.main','threshold','out','PHOTO USE',walk='both')
    p.extrude([(11.119,A-.913),(X,A-1.65),(X,A+1.65),(11.119,A+.913)],H-.187,H,'stone')
    p.finish(2)
    for x in np.linspace(17.34,13.427,16):pth.append((x,A,tray(x,A)))
    pth.extend([(13.126,A,24.527),(12.688,A,H),(12.324,A,H),(11.802,A,H),(11.269,A,H),(10.46,A,H),(8.713,A,H)])
    d.path('east_to_hall','L1',pth,.242)
    for tag,q in [('road',pth[0]),('round.1',(13.126,A,24.527)),('round.2',(12.587,A,H)),
                  ('threshold',(11.783,A,H)),('terrace',(16.44,A,tray(16.44,A)))]:
        d.model['site_contacts'].append(dict(id=tag,xyz=d.world(*q)))

def court(d):
    # The historic U has a paved court. This platform is structural, and belongs to the
    # individual chapel. Its outside stone face descends to the uncut slope.
    for key,u,v,y0,y1 in [('inner',-I,I,-K,J),('outer',-O,O,-Y,-K)]:
        p=d.piece('courtyard.'+key,'platform','out','COURT SITE DESIGN',walk='both')
        foundation(p,d,u,v,y0,y1,lambda x,y:Z-.056,'base')
        p.block(u,v,y0,y1,Z-.056,Z-.024,'mortar')
        rows=max(1,round((y1-y0)/.446))
        chain=seq(y0,y1,rows)
        for q in chain:p.block(u,v,max(y0,q-.0015),min(y1,q+.0015),Z-.024,Z-.003,'mortar')
        for j,(bot,top)in enumerate(zip(chain,chain[1:])):
            panels=seq(u,v,max(2,round((v-u)/(.652 if j%2 else .68))))
            for q in panels:p.block(max(u,q-.0015),min(v,q+.0015),bot+.0015,top-.0015,Z-.024,Z-.003,'mortar')
            for nr,(x0,x1) in enumerate(zip(panels,panels[1:])):
                p.block(x0+.0015,x1-.0015,bot+.0015,top-.0015,Z-.024,Z,
                        'paver' if (j+nr)%4 else 'stone')
        p.finish(0)
    # A course of coping stones follows the outer edge. At the uphill end the terrace is
    # almost flush. Behind the solid edge the parent landscape can restore the grass slope.
    p=d.piece('courtyard.south_return','retaining','out','SITE DESIGN')
    for i,(x1,x2)in enumerate(zip(seq(-O,O,26),seq(-O,O,26)[1:])):
        n=max(0,int((Z-min(d.terrain(x1,-Y-.017),d.terrain(x2,-Y-.017)))/.268))
        for j in range(n):
            p.block(x1+.003,x2-.003,-Y-.018,-Y,Z-(j+1)*.268+.005,Z-j*.268-.003,'ashlar' if j%4 else 'flint')
    p.block(-O,O,-Y-.026,-Y+.135,Z,Z+.063,'stone')
    p.finish()
    # Stone supports for the four inner doorways, with two outer-wing service thresholds.
    for k,x in enumerate([-5.385,5.385]):
        p=d.piece('court.door.'+str(k),'threshold','out','COURT DESIGN',walk='both')
        p.block(x-.567,x+.567,J,J+.356,H,H+.007,'paver');p.finish()
    for k,u in enumerate([-8.756,8.756]):
        s=-1 if k==0 else 1
        p=d.piece('court.utility.'+str(k),'threshold','out','COURT DESIGN',walk='both')
        p.block(min(u,u+s*.356),max(u,u+s*.356),-6.824,-5.822,H,H+.007,'stone');p.finish()
    p=d.piece('threshold.court','threshold','out','PHOTO COURT DESIGN',walk='both')
    p.block(I,I+.356,-.281,1.521,H,H+.007,'stone');p.finish()
    d.path('hall_to_court','L1',[(8.713,A,H),(7.64,.636,H),(6.871,.624,H),
         (6.497,.624,H),(6.218,.624,Z),(5.751,.332,Z),(5.511,-.311,Z),(3.202,-.183,Z),(0,-1.027,Z)])
    for k,x in enumerate([-5.385,5.385]):
        d.path('north_court_'+str(k),'L1',[(0,-1.027,Z),(x,-.512,Z),(x,J-.177,Z),(x,J+.172,H),(x,J+.881,H)])
    for k,s in enumerate([-1,1]):
        d.path('utility_'+str(k),'L1',[(0,-1.027,Z),(s*4.619,-4.018,Z),(s*5.648,-6.325,Z),
                (s*8.556,-6.324,Z),(s*8.914,-6.324,H),(s*9.835,-6.324,H)])
    d.model['site_contacts'].append(dict(id='interior_court',xyz=d.world(0,-1.027,Z)))
