"""Wooden grips, fitted end cuts, turned supports and circular-bend service pipes of house 324."""
import math
from mathutils import Vector,Quaternion
from cad import Kit,IN
from position import F2,UP,write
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
def post(k,x,y,z,rail):
    # A square joinery land, moulded lower shoe and chamfered top, all on one axis.
    k.box(x-.049,x+.049,y-.049,y+.049,z,z+.057,'case')
    k.box(x-.045,x+.045,y-.045,y+.045,z+.057,z+.168,'oak')
    k.box(x-.042,x+.042,y-.042,y+.042,z+.168,rail+.073,'case')
    k.box(x-.049,x+.049,y-.049,y+.049,rail+.073,rail+.098,'oak')
    rings=[[(x+dx*r,y+dy*r,h) for dx,dy in [(-1,-1),(1,-1),(1,1),(-1,1)]]
           for h,r in [(rail+.098,.046),(rail+.112,.046),(rail+.132,.033)]]
    k.sweep(rings,'case')
    k.tube((x,y,rail+.132),(x,y,rail+.163),.028,'beech',16,.017)
def vertical(k,x,y,z,gripz,slope=0.,target=True,short=False):
    # The top block is cut to the actual pitch of the matching flat underside.
    if short:base=z
    else:
        k.cub(x,y,z+.069,.044,.044,.138,'case')
        base=gripz-.142
        pat=[(0,.02),(.071,.021),(.123,.014),(.353,.016),(.461,.022),(.52,.023),(.614,.016),(.835,.012),(.955,.018),(1.,.018)]
        rr=[[(x+math.cos(i*math.tau/12)*r,y+math.sin(i*math.tau/12)*r,z+.138+t*(base-z-.138))for i in range(12)]for t,r in pat]
        k.sweep(rr,'case',True)
    first=len(k.v)
    rings=[[(x+dx,y+dy,h+dx*p)for dx,dy in [(-.019,-.019),(.019,-.019),(.019,.019),(-.019,.019)]]
           for h,p in [(base,0.),(gripz-.034,slope)]]
    k.sweep(rings,'case')
    note(k,first,4,2,'bevelled baluster'if slope else 'square baluster',False,target)
def level(k,aa,bb,floor,h,n,start=True,end=True):
    straight(k,(*aa,h),(*bb,h),'level tenon',start,end)
    for i in range(1,n):
        x=aa[0]+(bb[0]-aa[0])*i/n;y=aa[1]+(bb[1]-aa[1])*i/n
        vertical(k,x,y,floor,h)
def rails(R,H,U,M):
    # The return is one bent moulding from the starting post to the upper post.
    a=U+.5*R;b=M-.5*R;s=H/R
    f=.899;low=H+f;high=19*H+f;yl=2.798;yu=2.999;radius=(yu-yl)/2
    turn=Kit('stair.wreath','rail',IN,refs=('DESIGN',))
    path=[]
    for i in range(8):
        d=.042+i*(b-a-.042)/8
        path.append((a+d,yl,low+s*d,1.,0.))
    count=42
    for j in range(count+1):
        t=j/count;angle=math.pi*t
        hz=9*H+f+2*H*(3*t*t-2*t*t*t)+s*math.pi*radius*(2*t*t*t-3*t*t+t)
        path.append((b+radius*math.sin(angle),yl+radius*(1-math.cos(angle)),hz,math.cos(angle),math.sin(angle)))
    for i in reversed(range(8)):
        d=.042+i*(b-a-.042)/8
        path.append((a+d,yu,high-s*d,-1.,0.))
    grip(turn,path,'continuous half-turn','banister.up','banister.back',dict(first=8,last=count+8,plan_radius=radius))
    turn.finish()
    for key,sgn,y,cy,base in [('up',1,1.718,yl,0.),('back',-1,4.163,yu,10*H)]:
        k=Kit('banister.'+key,'rail',IN,refs=('DESIGN',))
        x0,x1=(a,b)if sgn>0 else(b,a)
        z0=base+H+f;z1=base+9*H+f
        for xx,zz in [(x0,z0),(x1,z1)]:
            post(k,xx,y,zz-f,10*H+.917 if sgn>0 and xx==b else zz)
        straight(k,(x0,y,z0),(x1,y,z1),'raking outer tenon')
        post(k,a,cy,H if sgn>0 else 19*H,low if sgn>0 else F2+.993)
        vertical(k,b-.076,cy,base+(9 if sgn>0 else 1)*H,
            (z1 if sgn>0 else z0)-sgn*.076*s,sgn*s,'stair.wreath')
        for j in range(1,8):
            for off in (-.057,.057):
                x=x0+sgn*j*R+off;z=base+(j+1)*H
                for yy,target in [(y,True),(cy,'stair.wreath')]:
                    vertical(k,x,yy,z,z+f+off*sgn*s,sgn*s,target)
        k.finish()
    landing=Kit('return.guard','rail',IN,refs=('DESIGN',))
    post(landing,6.996,1.718,10*H,10*H+.917)
    # First baluster is above the landing, beyond the last riser.
    straight(landing,(b,1.718,10*H+.917),(6.996,1.718,10*H+.917),'half landing shoulder','banister.up')
    for j in range(13):vertical(landing,M+.057+j*.125,1.718,10*H,10*H+.917)
    landing.finish()
    guard=Kit('guard.atrium','rail',IN,refs=('DESIGN',))
    p=(2.688,yu);q=(2.688,1.571);r=(6.996,1.571);h=F2+.993
    for xx,yy in [p,q,r]:post(guard,xx,yy,F2,h)
    level(guard,(a,yu),p,F2,h,1,'banister.back')
    level(guard,p,q,F2,h,11);level(guard,q,r,F2,h,33)
    guard.finish()
    west=Kit('wing.grabrail','rail',IN,refs=('DESIGN',))
    for y in [-.038,1.629]:
        for x,z in [(-7.54,0.),(-8.956,UP)]:post(west,x,y,z,z+.92)
        straight(west,(-7.54,y,.92),(-8.956,y,UP+.92),'west four-step tenon')
    west.finish()

def gallery(k):
    y=-4.295;h=4.443
    for x in (-6.906,-4.76,-2.37,0.,2.37,4.76,6.906):
        vertical(k,x,y,4.155,h,short=True)
        k.cub(x,y,4.176,.066,.072,.042,'oak')
    for sign in (-1.,1.):
        k.box(sign*7.032,sign*7.055,y-.061,y+.061,h-.069,h+.069,'iron')
        k.box(sign*7.012,sign*7.032,y-.049,y+.049,h-.05,h+.053,'brass')
    straight(k,(-7.012,y,h),(7.012,y,h),'gallery wall sockets',margin=0.)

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
