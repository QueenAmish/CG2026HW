"""Roof primitives. Control sections, stations, tile colour and ridge shape stay local to a building."""
from math import cos,sin,pi,sqrt
from fabric import seq

def vault(p,a,b,r,m,n=7):
    """Solid half-round pan cap along a segment, in metric XYZ."""
    from mathutils import Vector
    a=Vector(a);b=Vector(b);axis=(b-a).normalized()
    left=Vector((0,0,1)).cross(axis);left.normalize()
    top=axis.cross(left)
    pts=[tuple(pt+left*(r*cos(t))+top*(r*sin(t))) for pt in (a,b) for t in seq(0,pi,n)]
    k=n+1;faces=[tuple(range(k-1,-1,-1)),tuple(range(k,k*2))]
    faces.extend((j,(j+1)%k,(j+1)%k+k,j+k) for j in range(k))
    p.mesh(pts,faces,m)
    p.smooth[-k:-1]=[True]*(k-1)

def drip(p,pt,normal,r=.066,mat='glaze'):
    x,y,z=pt;u,v=normal
    def pos(k):return x+u*k,y+v*k,z
    p.rod(pos(-.055),pos(.015),r,mat,12)
    p.rod(pos(.015),pos(.025),r*.72,'ridge',12)
    p.rod(pos(.025),pos(.032),r*.29,mat,9)
    tx,ty=v,-u
    triangle=[(x+tx*s+u*a,y+ty*s+v*a,z+b) for a in (-.037,.004)
              for s,b in [(-r*.75,-r*.34),(r*.75,-r*.34),(0,-r*1.48)]]
    p.mesh(triangle,[(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)],mat)

def tile_lane(p,pts,ends,material='slate',rad=.051,lip='glaze'):
    """Rib axes go from ridge to fascia."""
    for a,b in zip(pts,pts[1:]):vault(p,a,b,rad,material,6)
    drip(p,pts[-1],ends,rad*1.3,lip)

def edge_support(d,key,at,angle,end,spaces,z,source='DESIGN'):
    p=d.piece(key,'eave_bracket','out',source,at=at,ang=angle)
    for x in spaces:
        p.block(x-.065,x+.065,-.076,-.009,z-.57,z-.024,'wood')
        p.block(x-.085,x+.085,-end,-.034,z-.085,z+.015,'wood')
        p.beam((x,-.052,z-.476),(x,-end+.058,z-.067),.082,.083,'wood')
        p.block(x-.079,x+.079,-.094,-.016,z-.55,z-.506,'iron')
        p.rod((x,-.103,z-.525),(x,-.094,z-.525),.017,'brass',8)
    p.finish()

def cloud_ridge(d,key,x0,x1,z,steps,profile,r=.118,finish='ridge'):
    p=d.piece(key,'ridge','out','AIR DESIGN')
    for a,b in zip(steps,steps[1:]):
        v=z+profile(a);u=z+profile(b)
        p.slab(a,b,-r*.96,r*.96,lambda x,y:z+profile(x)-.105,
               lambda x,y:z+profile(x)+.045,'flint')
        pa=(a,0,v+.044);pb=(b,0,u+.044)
        vault(p,pa,pb,r,finish,10)
        t=(b-a)*.052
        vault(p,(a,0,v+.044),(a+t,0,v+.044+t*(u-v)/(b-a)),r+.009,'glaze',9)
    for i,x in enumerate((x0,x1)):
        sign=1 if i else -1
        p.rod((x,0,z+profile(x)+.035),(x+sign*.078,0,z+profile(x)+.035),
              r*1.08,'glaze',14)
        p.rod((x+sign*.078,0,z+profile(x)+.035),(x+sign*.096,0,z+profile(x)+.035),
              r*.61,'ridge',12)
    p.finish(-2)
