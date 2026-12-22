"""Solid steps, ramps and connected vertical circulation for the 389 model."""

from math import ceil

from forms_389 import FACE_SIDES


def treads(body, nosing, x0, x1, y0, y1, z0, top, n, base=None):
    stride=(y1-y0)/n
    rise=(top-z0)/n
    locations=[]
    for i in range(n):
        y=y0+i*stride
        q=y+stride
        z=z0+rise*(i+1)
        a,b=sorted((y,q))
        if base is None:
            lower=z-.29-rise
            h0,h1=(lower,lower+rise) if stride>0 else (lower+rise,lower)
            body.push([(x0,a,h0),(x1,a,h0),(x1,b,h1),(x0,b,h1),
                       (x0,a,z),(x1,a,z),(x1,b,z),(x0,b,z)],FACE_SIDES)
        else:
            body.box(x0,x1,a,b,base,z)
        off=(.024,.085) if stride>0 else (-.085,-.024)
        nosing.box(x0+.024,x1-.024,y+off[0],y+off[1],z+.001,z+.007)
        locations.append(((x0+x1)/2,(a+b)/2,z))
    return locations


def railing(rails, plates, x, y0,y1,z0,z1, pitch=.93, top=.99, base=.0, infill=2):
    span=y1-y0
    count=max(2,ceil(abs(span)/pitch))
    for i in range(count+1):
        t=i/count
        y,z=y0+t*span,z0+t*(z1-z0)
        rails.tube((x,y,z+base+.011),(x,y,z+top),.022,12)
        plates.chamfer_box(x-.055,x+.055,y-.055,y+.055,z+base-.016,z+base+.013,corner=.012)
        for dx in (-.035,.035):
            plates.tube((x+dx,y,z+base+.010),(x+dx,y,z+base+.022),.007,8)
    for lower in ([top,.62,.31] if infill==2 else [top,.56]):
        rails.tube((x,y0-.065,z0+lower),(x,y1+.065,z1+lower),.027 if lower==top else .015,12)


def gradient(body,x0,x1,y0,y1,z0,z1,base):
    a,b=sorted((y0,y1))
    zl,zr=(z0,z1) if a==y0 else (z1,z0)
    bot=(base,base) if isinstance(base,(float,int)) else base
    body.push([(x0,a,bot[0]),(x1,a,bot[0]),(x1,b,bot[1]),(x0,b,bot[1]),
               (x0,a,zl),(x1,a,zl),(x1,b,zr),(x0,b,zr)],FACE_SIDES)


def landing_rail(rails, plates, y, a, b, z):
    for i in range(1+ceil((b-a)/.85)):
        x=a+i*(b-a)/ceil((b-a)/.85)
        rails.tube((x,y,z),(x,y,z+.99),.022,12)
        plates.chamfer_box(x-.043,x+.043,y-.045,y+.045,z-.01,z+.021,corner=.009)
    for h in (.31,.62,.99):
        rails.tube((a,y,z+h),(b,y,z+h),.027 if h==.99 else .014,12)


