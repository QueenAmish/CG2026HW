"""Primarily end-cut geometry and swept tubes, also numbered witnesses."""
import math
from mathutils import Vector,Quaternion
from kit536 import Kit,IN
from align536 import write
records=[]
def note(k,first,n,segments,label,start=True,end=True,curve=None):
    ports=[]
    for flag,i in [(start,first),(end,first+n*(segments-1))]:
        if flag:ports.append(dict(target=k.name if flag is True else flag,first=i))
    records.append(dict(component=k.name,first=first,stop=len(k.v),ring=n,sections=segments,
        detail=label,ports=ports,curve=curve))
def export():write('杆件接点索引.json',records)

def grip(k,path,label,start=True,end=True,curve=None):
    # End faces are vertical, even on the rake. Bottom is flat across 54 mm.
    profile=[(-.027,-.034),(.027,-.034),(.031,-.03),(.031,-.017),(.035,-.012),(.037,.003),
             (.036,.018),(.031,.029),(.019,.038),(0.,.041),(-.019,.038),(-.031,.029),
             (-.036,.018),(-.037,.003),(-.035,-.012),(-.031,-.017),(-.031,-.03)]
    rings=[[(x-d*uy,y+d*ux,z+h)for d,h in profile]for x,y,z,ux,uy in path]
    first=len(k.v);k.sweep(rings,'oak')
    note(k,first,len(profile),len(path),label,start,end,curve)
def straight(k,a,b,label,start=True,end=True,margin=.042):
    p=Vector(a);q=Vector(b);d=q-p;span=math.hypot(d.x,d.y);u=d/span
    assert span>2*margin
    steps=math.ceil((span-2*margin)/.315)
    grip(k,[(*(p+u*(margin+i*(span-2*margin)/steps)),u.x,u.y) for i in range(steps+1)],label,start,end)
def rod(k,a,b,r,m,label,n=16,start=True,end=True):
    first=len(k.v);k.tube(a,b,r,m,n);note(k,first,n,2,label,start,end)
def inclined(k,a,b,r,m,label):
    # Round stock is trimmed to the two horizontal plates it meets.
    n=14;first=len(k.v)
    k.sweep([[(x+r*math.cos(j*math.tau/n),y+r*math.sin(j*math.tau/n),z)for j in range(n)]for x,y,z in (a,b)],m,True)
    note(k,first,n,2,label)
def bend(k,pts,r,m,normal,radius,label,bore=0.,start=True,end=True):
    pp=[Vector(p)for p in pts];spine=[pp[0]];arcs=[]
    for a,b,c in zip(pp,pp[1:],pp[2:]):
        u=(b-a).normalized();v=(c-b).normalized();phi=u.angle(v)
        reach=min(radius*math.tan(phi/2),(b-a).length*.46,(c-b).length*.46)
        rr=reach/math.tan(phi/2)
        assert rr>r*1.15,(label,rr,r)
        turn=u.cross(v).normalized();begin=b-u*reach;center=begin+turn.cross(u)*rr
        steps=max(4,math.ceil(phi/math.radians(5.)))
        arcs.append(dict(start=len(spine),stop=len(spine)+steps,radius_m=rr))
        for i in range(steps+1):spine.append(center+Quaternion(turn,phi*i/steps)@(begin-center))
        spine[-1]=b+v*reach
    spine.append(pp[-1]);first=len(k.v)
    k.elbow(spine,r,m,normal,18,bore)
    note(k,first,18,len(spine),label,start,end,dict(arcs=arcs))
