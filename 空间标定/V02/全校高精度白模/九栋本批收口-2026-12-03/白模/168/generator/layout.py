"""Plan register, floor plates, and allocation of suite types."""
from dataclasses import dataclass
import math

from geom import rectangle, contains


class Frame:
    def __init__(self, plan):
        source=plan["coordinates"][0][:-1]
        a,b=max(zip(source,source[1:]+source[:1]),key=lambda e:abs(e[1][0]-e[0][0]))
        dx,dy=b[0]-a[0],b[1]-a[1]
        length=math.hypot(dx,dy)
        s=1 if dx>0 else -1
        self.u=(s*dx/length,s*dy/length)
        self.v=(-self.u[1],self.u[0])
        pts=[(x*self.u[0]+y*self.u[1],x*self.v[0]+y*self.v[1]) for x,y in source]
        self.origin=(min(x for x,y in pts),min(y for x,y in pts))
        self.ring=[(x-self.origin[0],y-self.origin[1]) for x,y in pts]

    def world(self,x,y,z):
        a,b=x+self.origin[0],y+self.origin[1]
        return (a*self.u[0]+b*self.v[0],a*self.u[1]+b*self.v[1],z)

    def local(self,x,y):
        return x*self.u[0]+y*self.u[1]-self.origin[0],x*self.v[0]+y*self.v[1]-self.origin[1]

    def manifest(self):
        return {"origin_xy":self.world(0,0,0)[:2],"u":self.u,"v":self.v}


@dataclass(frozen=True)
class Suite:
    id: str
    beds: int
    bounds: tuple
    # Front faces the corridor and the opposite edge carries a real balcony opening.
    side: str
    balcony: bool=True

    @property
    def width(self):
        x0,y0,x1,y1=self.bounds
        return y1-y0 if self.side in {"east","west"} else x1-x0

    @property
    def depth(self):
        x0,y0,x1,y1=self.bounds
        return x1-x0 if self.side in {"east","west"} else y1-y0

    def place(self,u,v,h):
        x0,y0,x1,y1=self.bounds
        if self.side=="west":
            return x0+v,y1-u,h
        if self.side=="east":
            return x1-v,y0+u,h
        if self.side=="north":
            return x1-u,y1-v,h
        return x0+u,y0+v,h

    def entrance(self,z):
        return self.place(self.width*.59,-.62,z)

    def aperture(self):
        return self.place(self.width*.66,self.depth,0)[:2]

    @property
    def outward(self):
        return {"west":(1,0),"east":(-1,0),"north":(0,-1),"south":(0,1)}[self.side]


@dataclass(frozen=True)
class Profile:
    number: str
    levels: int
    floor: float
    step: float
    entry: tuple
    site_approach: tuple
    cores: tuple
    spine: float
    branches: tuple
    center_end: int
    main_roof: float
    parapet: float

    def z(self,n):
        return self.floor+(n-1)*self.step

    @property
    def source(self):
        return f"D{self.number}"


P168=Profile("168",9,8.21,3.09,(34.89,6.216),(34.89,-9.81),
    ((12.12,13.34,16.58,18.85),(53.02,13.35,57.48,18.86)),
    10.77,(18.72,51.17),7,36.02,.66)

P169=Profile("169",14,8.24,3.10,(24.46,15.609),(24.46,-8.74),
    ((5.13,16.94,9.17,22.58),(39.80,16.96,43.84,22.60)),
    18.51,(10.87,37.51),14,51.64,.76)

PROFILES={a.number:a for a in (P168,P169)}

# Near-orthogonal R001 lines are preserved on the lower plates. These subdivisions
# describe stepped 168 roof levels; the 169 U-shaped outline continues to its roof.
UPPER168=(
  [(10.169,.018),(27.068,.013),(27.081,31.994),(9.222,31.994),
   (9.219,6.220),(10.166,6.220)],
  [(43.505,.005),(60.536,0.),(60.543,6.204),(59.206,6.204),
   (59.210,31.974),(41.758,31.988),(41.747,14.839),(43.501,14.839)],
)
LOW_SHAFTS168=(
    (10.23,25.51,13.12,27.96),
    (55.14,25.41,58.10,27.79)
)
LOW_EW_GALLERY168=(
   [(27.073,6.214),(43.501,6.211),(43.501,14.839),(27.076,14.846)],
   [(0,6.22),(9.219,6.222),(9.218,23.52),(.006,23.524)],
   [(59.206,6.205),(67.06,6.196),(67.066,23.499),(59.206,23.50)],
)


def occupied_plates(P,profile,level):
    if profile.number=="168" and level>profile.center_end:
        return list(UPPER168)
    return [P.frame.ring]


def suite_list(profile,k):
    if profile.number=="168":
        rooms=[
            Suite("WN4",4,(9.54,22.03,17.41,31.62),"east"),
            Suite("WN4R",4,(20.05,21.18,26.72,31.59),"west"),
            Suite("EN4",4,(42.11,21.68,49.81,31.60),"east"),
            Suite("EN2",2,(52.51,24.39,58.86,31.57),"west"),
            Suite("WS2",2,(10.51,.33,17.44,6.43),"east"),
            Suite("WS2R",2,(20.00,.34,26.72,6.83),"west"),
            Suite("ES2",2,(43.85,.34,49.91,7.03),"east"),
            Suite("ES2R",2,(52.58,.32,60.20,6.46),"west"),
        ]
        if k<=profile.center_end:
            rooms.extend((
              Suite("WSH4",4,(.42,13.02,9.11,23.18),"south"),
              Suite("ESH4",4,(59.39,13.01,66.71,23.14),"south"),
            ))
        return rooms
    return [
        Suite("SW5",5,(.39,.39,9.63,12.51),"east"),
        Suite("SW3",3,(12.11,.36,16.67,15.05),"west"),
        Suite("SE5",5,(37.93,.36,48.33,10.11),"west"),
        Suite("SE3",3,(27.29,.35,35.52,8.02),"north"),
        Suite("NW3",3,(.38,20.05,11.22,25.56),"south"),
        Suite("NWC3",3,(11.88,20.05,23.47,25.54),"south"),
        Suite("NEC3",3,(23.60,20.05,35.14,25.54),"south"),
        Suite("NE3",3,(36.02,20.05,48.31,25.54),"south"),
    ]


def lift_boxes(profile):
    if profile.number=="168":
        # Keep each inferred door center and the corridor-side wall line fixed.
        # The procurement schedule gives a 2.20 m clear width and depth for both shafts.
        return ((20.23,13.20,22.43,15.40),(47.55,13.20,49.75,15.40))
    return ((12.88,20.03,15.44,22.64),(33.42,20.02,36.02,22.61))

