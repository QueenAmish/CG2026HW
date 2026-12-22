"""Readable, didactically enlarged double slit and illuminated demonstration target at the south windows."""
from align536 import *
from instruments536 import asset
from sweep536 import rod
import math
YB=4.212
def milled_head(k,p,n,r,length,mat='brass'):
    # Turned knurled rim and two separate half-heads. The slot is a void.
    from mathutils import Vector
    p=Vector(p);n=Vector(n);u=n.orthogonal().normalized();v=n.cross(u)
    rings=[]
    for d,m in [(0.,.887),(.16,1.),(.76,1.),(.89,.93)]:
        ring=[]
        for i in range(40):
            t=math.tau*i/40
            radius=r*m*(.921 if i%2==0 else 1.)
            ring.append(tuple(p+n*(d*length)+radius*(u*math.cos(t)+v*math.sin(t))))
        rings.append(ring)
    k.sweep(rings,mat)
    for delta in [0.,math.pi]:
        ends=[]
        for d in (.89,1.):
            pts=[]
            for i in range(13):
                angle=delta+.11+(math.pi-.22)*i/12
                pts.append(tuple(p+n*(d*length)+r*.856*(u*math.cos(angle)+v*math.sin(angle))))
            ends.append(pts)
        k.sweep(ends,mat)
def lens(k,x,y,z,r,d,axis='x'):
    from mathutils import Vector
    p=Vector((x,y,z));n=Vector((1,0,0)if axis=='x'else(0,1,0));u=n.orthogonal().normalized();v=n.cross(u)
    profile=[(-1.,.023),(-.94,.315),(-.78,.573),(-.553,.79),(-.26,.989),(-.18,1.),(.18,1.),(.26,.989),(.553,.79),(.78,.573),(.94,.315),(1.,.023)]
    k.sweep([[tuple(p+n*(a*d)+r*b*(u*math.cos(math.tau*i/32)+v*math.sin(math.tau*i/32)))for i in range(32)]for a,b in profile],'lens',True)
def demonstrate(room,z):
    y=YB;beam=z+.456
    k=asset(room,'double_slit.rail')
    for x in (11.059,13.083):
        for s in [-1,1]:
            k.cub(x,y+s*.135,z+.012,.116,.104,.024,'ink')
        k.cub(x,y,z+.043,.158,.392,.038,'tube')
    k.cub(12.068,y,z+.096,2.405,.163,.068,'alloy')
    for s in (-1.,1.):k.cub(12.068,y+s*.055,z+.143,2.396,.039,.026,'tube')
    k.cub(12.068,y-.088,z+.102,2.391,.014,.037,'brass')
    for i in range(116):
        x=10.921+i*.02
        k.cub(x,y-.0959,z+.099,.002,.002,.026 if i%5==0 else .013,'ink')
    k.finish(attrs=dict(guide='east',stage='本栋物理教学陈设推定'))
    def carriage(key,x,up):
        a=asset(room,'double_slit.'+key)
        a.cub(x,y,z+.174,.129,.178,.036,'case')
        for s in (-1.,1.):
            a.cub(x,y+s*.076,z+.143,.128,.011,.026,'brass')
        top=z+(.201 if key=='screen'else .224)
        a.tube((x,y,z+.192),(x,y,top),.046,'alloy',20,.028)
        if key=='screen':
            # The screen panel is thinner than its stem. The forked shoe carries the full end profile.
            a.cub(x,y,up-.003,.069,.173,.006,'steel')
            up-=.006
        rod(a,(x,y,top),(x,y,up),.018,'nickel','slit carrier')
        a.tube((x,y-.073,z+.175),(x,y-.129,z+.175),.013,'brass',16)
        milled_head(a,(x,y-.129,z+.175),(0,-1,0),.024,.029,'oil')
        return a
    u=11.079;k=carriage('illuminator',u,beam-.081)
    k.cub(u,y,beam-.065,.195,.114,.032,'iron')
    k.tube((u-.166,y,beam),(u+.097,y,beam),.068,'tube',28)
    for i in range(7):
        x=u-.138+.023*i;k.ring((x,y,beam),(x+.008,y,beam),.078,.068,'steel',24)
    k.tube((u+.097,y,beam),(u+.209,y,beam),.056,'brass',24,.041)
    k.ring((u+.209,y,beam),(u+.235,y,beam),.048,.021,'ink',24)
    k.tube((u+.209,y,beam),(u+.229,y,beam),.021,'fringe.0',20)
    k.finish()
    # A compact collector in a clamped cell, independent of the enlarged slot mask.
    u=11.421;k=carriage('collector',u,beam-.109)
    k.cub(u,y,beam-.095,.054,.069,.028,'brass')
    k.ring((u-.023,y,beam),(u+.023,y,beam),.083,.067,'brass',32)
    lens(k,u,y,beam,.067,.017)
    for side in (-1,1):
        k.ring((u+side*.023,y,beam),(u+side*.028,y,beam),.078,.066,'oil',32)
    k.finish()
    x=11.836;k=carriage('mask',x,beam-.167)
    k.cub(x,y,beam-.153,.084,.323,.028,'steel')
    for s in [-1,1]:
        k.cub(x,y+s*.151,beam,.055,.022,.279,'brass')
        k.cub(x,y,beam+s*.129,.043,.281,.021,'brass')
    # Two through openings, with a solid strip between them and no graphic plane.
    for l,r in [(-.14,-.024),(-.015,.015),(.024,.14)]:k.box(x-.0007,x+.0007,y+l,y+r,beam-.1185,beam+.1185,'ink')
    for s in (-1,1):
        k.cub(x,y,beam+s*.111,.0014,.048,.015,'ink')
        for t in (-1,1):
            milled_head(k,(x-.0275,y+s*.151,beam+t*.108),(-1,0,0),.0076,.0056,'nickel')
            milled_head(k,(x+.0275,y+s*.151,beam+t*.108),(1,0,0),.0076,.0056,'nickel')
    k.finish(attrs={'didactic_scale':True,'slots':2,'mask_thickness_m':.0014,'opening_width_m':.009,'center_spacing_m':.039})
    x=12.999;k=carriage('screen',x,beam-.236)
    k.cub(x,y,beam,.03,.728,.472,'case')
    for s in (-1.,1.):
        k.cub(x-.011,y+s*.358,beam,.034,.012,.472,'brass')
        k.cub(x-.011,y,beam+s*.231,.034,.705,.01,'brass')
    k.cub(x-.017,y,beam,.004,.699,.447,'display')
    for s in [-1.,1.]:
        for t in [-1.,1.]:
            milled_head(k,(x-.028,y+s*.358,beam+t*.213),(-1,0,0),.0048,.0036,'nickel')
    k.finish()
    k=asset(room,'double_slit.fringes')
    for j in range(-5,6):
        u=y+.061*j
        for n in range(-7,8):
            dim=min(6,round(.72*abs(j)+.57*abs(n)))
            k.cub(x-.01965,u+n*.00319,beam,.0013,.00319,.404,
                  'fringe.'+str(dim))
    k.finish(attrs=dict(pattern='以明暗衰减表达课堂条纹示意，非实际波长及光强标定',bands=11))
