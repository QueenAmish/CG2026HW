"""Metric face, round and rectangular cutouts, and layered moulding primitives."""
from dataclasses import dataclass
from math import ceil, cos, pi, sin, sqrt

from mesh_258 import Face, MeshBuffer


@dataclass(frozen=True)
class Opening:
    a: float
    b: float
    base: float
    spring: float
    rise: float = 0.
    kind: str = "window"

    @property
    def center(self):
        return (self.a+self.b)/2.

    def top(self,s):
        if self.rise == 0.:
            return self.spring
        ratio=(s-self.center)/((self.b-self.a)*.5)
        return self.spring+self.rise*sqrt(max(0.,1.-ratio*ratio))


def facebox(mesh,face,a,b,lo,hi,d0,d1,mat):
    if min(b-a,hi-lo,d1-d0)<.00001:
        return
    xyz=[face.p(s,z,d) for d in (d0,d1)
         for s,z in ((a,lo),(b,lo),(b,hi),(a,hi))]
    mesh.add(xyz,[(0,1,2,3),(7,6,5,4),(4,5,1,0),(5,6,2,1),(6,7,3,2),(7,4,0,3)],mat)


def wall_profile(mesh,face,outline,d0,d1,mat):
    face.prism(mesh,outline,d0,d1,mat)


def mould(mesh,face,a,b,outline,mat):
    mesh.prism(outline,a,b,mat,matrix=lambda d,z,s:face.p(s,z,d))


def cut_wall(face,z0,z1,depth,ports,mat="mortar"):
    mesh=MeshBuffer()
    xs={0.,face.length}
    for p in ports:
        xs.update((p.a,p.b))
        if p.rise>0:
            xs.update(p.a+(p.b-p.a)*(1.-cos(k*pi/28))*.5 for k in range(1,28))
    stations=sorted(s for s in xs if 0 <= s <= face.length)
    for a,b in zip(stations,stations[1:]):
        s=(a+b)*.5
        openings=sorted((port for port in ports if port.a<s<port.b),key=lambda port:port.base)
        lower=(z0,z0)
        for port in openings:
            base=max(z0,port.base)
            if base>min(lower)+.00001:
                wall_profile(mesh,face,[(a,lower[0]),(b,lower[1]),(b,base),(a,base)],0,depth,mat)
            lower=(min(z1,port.top(a)),min(z1,port.top(b)))
        if z1>min(lower)+.00001:
            wall_profile(mesh,face,[(a,lower[0]),(b,lower[1]),(b,z1),(a,z1)],0,depth,mat)
    return mesh


def band_brick(mesh,face,a,b,z0,z1,d0,d1,br=.243,height=.075,exclude=()):
    if b-a<.03 or z1-z0<.02:
        return
    for row in range(ceil((z1-z0)/height)):
        low=z0+row*height+.003
        high=min(z1-.004,z0+(row+1)*height-.003)
        for idx in range(-1,ceil((b-a)/br)+1):
            start=a+idx*br+br*.5*(row%2)
            left,right=max(a+.002,start+.004),min(b-.002,start+br-.004)
            if any(right>op.a-.035 and left<op.b+.035 and high>op.base-.012 and
                   low<max(op.top(max(op.a,min(op.b,u))) for u in (left,right,(left+right)/2))+.032
                   for op in exclude):
                continue
            mat="alt" if (row*3+idx*19)%17<4 else "brick"
            facebox(mesh,face,left,right,low,high,d0,d1,mat)


def arc_runs(mesh,face,center,spring,r_x,r_z,rim,d0,d1,mat,segments=20,seams=.001):
    for j in range(segments):
        p=j*pi/segments+seams
        q=(j+1)*pi/segments-seams
        coords=[(center+(r_x+w)*cos(k),spring+(r_z+w)*sin(k))
                for k,w in ((p,0),(q,0),(q,rim),(p,rim))]
        wall_profile(mesh,face,coords,d0,d1,mat)
