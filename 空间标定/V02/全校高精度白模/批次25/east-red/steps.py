"""Measured ground-to-stair joints, floor apertures and single flights.
No terrain is duplicated in an Out or In collection.
"""
from fabric import seq
import numpy as np

def cut(q,side,dimension,limit):
    result=[]
    for s,t in zip(q,q[1:]+q[:1]):
        a=(s[dimension]-limit)*side;b=(t[dimension]-limit)*side
        if a>=0:result.append(s)
        if a*b<0:result.append(s+(t-s)*a/(a-b))
    return result

def foundation(p,d,xa,xb,ya,yb,top,material='ashlar'):
    """Split the bearing plane along the original TIN. The bottom follows it to 2 mm embedment."""
    area=0
    lookup={};verts=[];faces=[]
    def index(pt):
        xyz=tuple(round(float(t),6) for t in pt)
        if xyz not in lookup:
            lookup[xyz]=len(verts);verts.append(pt)
        return lookup[xyz]
    for k in np.flatnonzero((d.min_ground<[xb,yb]).all(1)&(d.max_ground>[xa,ya]).all(1)):
        q=list(d.gtri[k])
        for args in [(1,0,xa),(-1,0,xb),(1,1,ya),(-1,1,yb)]:
            q=cut(q,*args)
        if len(q)<3:continue
        clean=[v for i,v in enumerate(q) if np.linalg.norm(v-q[i-1])>.00004]
        if len(clean)<3:continue
        q=clean;n=len(q)
        ar=sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(q,q[1:]+q[:1]))/2
        if ar<2e-8:continue
        area+=ar
        # Lower faces only. The outside return follows the entire clip boundary.
        lo=[(x,y,z-.002) for x,y,z in q];up=[(x,y,top(x,y)) for x,y,z in q]
        assert min(u[2]-v[2] for u,v in zip(up,lo))>.008,(p.key,up,lo)
        fs=[list(range(n-1,-1,-1)),list(range(n,2*n))]
        for i in range(n):
            j=(i+1)%n
            if any(abs(q[i][ax]-h)<2e-7 and abs(q[j][ax]-h)<2e-7 for ax,h in [(0,xa),(0,xb),(1,ya),(1,yb)]):
                fs.append([i,j,j+n,i+n])
        ids=[index(v) for v in lo+up]
        faces.extend([[ids[j] for j in face] for face in fs])
    p.mesh(verts,faces,material)
    assert abs(area-(xb-xa)*(yb-ya))<.0007,(p.key,area,(xb-xa)*(yb-ya))

def handrail(p,points,kind='iron',balusters=True):
    posts=[];rails=[];staves=[]
    for j,(x,y,z) in enumerate(points):
        step=len(p.v)
        corner=j==0 or j==len(points)-1
        if corner or j%2==0:
            p.rod((x,y,z),(x,y,z+.068),.049,kind,10)
            p.rod((x,y,z+.064),(x,y,z+.914),.026,kind,10)
            p.rod((x,y,z+.856),(x,y,z+.892),.034,'brass',10)
        elif balusters:
            p.rod((x,y,z),(x,y,z+.048),.030,kind,10)
            p.rod((x,y,z+.044),(x,y,z+.91),.014,kind,8)
        posts.append((step,10))
    for j,(a,b) in enumerate(zip(points,points[1:])):
        pair=[]
        for dz,r,m in [( .91,.037,'wood'),(.755,.015,kind),(.181,.015,kind)]:
            if dz<.9:pair.append(len(p.v))
            p.rod((*a[:2],a[2]+dz),(*b[:2],b[2]+dz),r,m,12)
        rails.append(pair)
        if balusters:
            n=max(2,round(np.linalg.norm(np.subtract(a[:2],b[:2]))/.135))
            for i in range(1,n):
                x,y,z=np.add(a,np.subtract(b,a)*i/n)
                staves.append((len(p.v),j))
                p.rod((x,y,z+.181),(x,y,z+.755),.009,kind,8)
                p.rod((x,y,z+.184),(x,y,z+.207),.0145,kind,9)
                p.rod((x,y,z+.728),(x,y,z+.752),.0145,kind,9)
    p.tests=getattr(p,'tests',[])
    p.tests.append(dict(bearings=posts,lower_upper_rail_pairs=rails,stave_indices=staves))

def entrance(d):
    foot=d.b['entrance'];n=foot['steps'];pitch=foot['tread'];s=foot['axis']
    r=foot['stair_width']*.5;rr=foot['landing_width']*.5
    start=d.site['entry_local_end'];a=-d.y-foot['landing']
    z=d.z['L1'];z1=foot['starter_z'];rise=(z-z1)/(n-1)
    path=[d.local(v) for v in d.site['road_to_stair']]
    rails=[[],[]]
    for j in range(n-1):
        y=start+j*pitch;v=z1+rise*j;dh=foot.get('initial_crossfall',0)*max(0,(3-j)/3)
        def top(x,t):return v+(x-s)*dh
        def sub(x,t):return top(x,t)-.049
        p=d.piece('entry.'+str(j+1),'stair','out','SITE DESIGN',level='L1',walk='both')
        foundation(p,d,s-r,s+r,y,y+pitch,sub)
        p.slab(s-r,s+r,y,y+pitch,sub,top,'stone')
        p.slab(s-r+.003,s+r-.003,y-.016,y,lambda x,t:top(x,t)-.036,lambda x,t:top(x,t)-.003,'ashlar')
        for i in [0,1]:
            x=s+(1 if i else -1)*(r-.088)
            rails[i].append([x,y+pitch*.42,top(x,y)])
        p.finish(anchor=0 if j==0 else None)
        path.append((s,y+pitch*.46,v))
    p=d.piece('entry.apron','stair','out','SITE DESIGN',level='L1',walk='both')
    foundation(p,d,s-rr,s+rr,a,-d.y,lambda x,y:z-.082)
    p.block(s-rr,s+rr,a,-d.y,z-.082,z,'stone')
    p.block(s-rr-.019,s+rr+.019,a-.017,a,z-.075,z-.006,'ashlar')
    p.finish(2)
    for i,rail in enumerate(rails):
        rail.extend([(rail[-1][0],a+.132,z),(rail[-1][0],-d.y-.157,z)])
        bar=d.piece('entry.iron'+str(i),'railing','out','DESIGN')
        handrail(bar,rail);bar.finish()
    path.extend([(s,a+.149,z),(s,-d.y-.31,z),(s,-d.y+.045,z),(s,-d.y+d.t+.47,z)])
    d.path('road_to_L1','L1',path)
    d.model['site_contacts'].append(dict(id='threshold',xyz=d.world(s,-d.y-.036,z)))
    d.model['site_contacts'].append(dict(id='apron',xyz=d.world(s,a+.149,z)))
    return path

def slab(d,lv,x0,x1,y0,y1,aperture=None):
    z=d.z[lv];p=d.piece('sole.'+lv,'floor','out','DESIGN',level=lv,walk='both')
    def rectangle(a,b,c,e):
        if b-a<.0005 or e-c<.0005:return
        p.block(a,b,c,e,z-.2,z-.027,'ceiling')
        p.block(a,b,c,e,z-.027,z,'floor')
    if aperture is None:rectangle(x0,x1,y0,y1)
    else:
        a,b,c,e=aperture
        assert x0<a<b<x1 and y0<c<e<=y1+.0001
        rectangle(x0,x1,y0,c)
        rectangle(x0,a,c,e);rectangle(b,x1,c,e)
        rectangle(x0,x1,e,y1)
    p.finish(0 if lv=='B1' else -2)

def flight(d,key,x0,x1,start,end,level_z,dz,n,lv):
    """n rises, n-1 goings, upper landing built separately."""
    sign=1 if end>start else -1
    p=d.piece(key,'stair','in','DESIGN',level=lv,walk='both')
    y=seq(start,end,n-1)
    pitch=abs(y[1]-y[0])
    rise=dz/n
    path=[]
    for j,(a,b) in enumerate(zip(y,y[1:])):
        u,v=sorted((a,b));z=level_z+rise*(j+1)
        p.block(x0,x1,u,v,z-rise,z-.035,'wall')
        p.block(x0,x1,u,v,z-.035,z,'oak')
        aa,bb=sorted((a-sign*.022,a))
        p.block(x0,x1,aa,bb,z-.029,z-.003,'wood')
        path.append(((x0+x1)*.5,(a+b)*.5,z))
    # Sloped continuous soffit under the stepped top.
    toe=start+sign*pitch*.01
    z0=level_z
    precast=[(toe,z0),(end,z0+rise*(n-1)),(end,z0+rise*(n-1)-.107),(toe,z0-.107)]
    p.extrude(precast,x0+.026,x1-.026,'ceiling','yz')
    p.finish()
    rail=d.piece(key+'.rails','railing','in','DESIGN',level=lv)
    for x in [x0+.052,x1-.052]:
        pts=[(x,yy,z) for _,yy,z in path]
        handrail(rail,pts)
        rail.beam((x,start,z0-.031),(x,end,z0+rise*(n-1)-.031),.083,.159,'wood')
    rail.finish()
    return path

def half_turn(d,lower,upper,x,side_width,ys,mid,back,n,first):
    """Inside a specific, pre-cut stairwell. Flights rise in opposite directions."""
    za=d.z[lower];zb=d.z[upper];hm=(zb-za)/2
    v=side_width/2;side=-1 if first=='west' else 1
    left=(x-v+.019,x-.058);right=(x+.058,x+v-.019)
    a,b=(left,right) if side<0 else (right,left)
    p=d.piece('landing.'+lower,'floor','in','DESIGN',level=lower,walk='both')
    p.block(x-v,x+v,mid,back,za+hm-.18,za+hm-.03,'wall')
    p.block(x-v,x+v,mid,back,za+hm-.03,za+hm,'oak')
    p.finish()
    first_run=flight(d,'flight.'+lower+'.A',*a,ys,mid,za,hm,n,lower)
    second_run=flight(d,'flight.'+lower+'.B',*b,mid,ys,za+hm,hm,n,lower)
    x1=first_run[0][0];x2=second_run[0][0]
    route=[(x1,ys-.146,za),*first_run,(x1,mid+.151,za+hm),(x1,(mid+back)*.5,za+hm),
           (x2,(mid+back)*.5,za+hm),(x2,mid+.151,za+hm), *second_run,(x2,ys-.146,zb)]
    p=d.piece('landing.'+lower+'.finish','railing','in','DESIGN',level=lower)
    for i,xx in enumerate((x-v+.071,x+v-.071)):
        high=za+hm+.91
        p.rod((xx,mid,za+hm),(xx,mid,high),.025,'iron')
        p.rod((xx,mid,high),(xx,back-.078,high),.036,'wood')
        p.rod((xx,back-.078,za+hm),(xx,back-.078,high),.025,'iron')
    p.rod((x-v+.068,back-.078,za+hm+.91),(x+v-.068,back-.078,za+hm+.91),.036,'wood')
    p.finish()
    if upper=='L2' or d.z[upper]==max(d.z.values()):
        p=d.piece('guard.top','railing','in','DESIGN',level=upper)
        handrail(p,[(a[0]+.03,ys-.068,zb),(a[1]-.03,ys-.068,zb)])
        p.finish()
    if lower=='B1':
        p=d.piece('guard.bottom','railing','in','DESIGN',level=lower)
        handrail(p,[(b[0]+.03,ys-.078,za),(b[1]-.03,ys-.078,za)])
        p.finish()
    return route
