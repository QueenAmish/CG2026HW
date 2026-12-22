"""保存后可抽检的 162 栋三处楼梯、走廊端及屋顶检修通行。"""
from dataclasses import dataclass
import math

from geo162 import LEVELS, ROOF, DRAFT, PLAN, MeshParts

@dataclass(frozen=True)
class Stair:
    name: str
    axis: str
    along0: float
    cross0: float
    cross1: float
    run: float
    landing: float = 1.32
    approach: float = 1.20

    def point(self,t,q,z):
        return (t,q,z) if self.axis=="u" else (q,t,z)

    def box(self,parts,t,T,q,Q,low,high,mat):
        parts.transform_boxes((t,T),q,Q,low,high,self.axis,mat)

    def slot(self):
        t0=self.along0+self.approach
        t1=t0+self.run+self.landing
        if self.axis=="u":
            return (t0,self.cross0,t1,self.cross1)
        return (self.cross0,t0,self.cross1,t1)

    def entrance(self,z):
        return self.point(self.along0+.53,(self.cross0+self.cross1)/2,z)

W=Stair("WEST","v",2.16,-42.91,-39.25,3.82,1.23,1.26)
E=Stair("EAST","u",31.14,3.46,7.02,3.78,1.28,1.15)
C=Stair("CENTRAL","u",6.84,-5.43,-1.76,3.78,1.28,1.15)
BC=Stair("CENTRAL","u",6.84,-5.43,-1.76,5.44,1.37,1.15)
STAIRS=(W,C,E)
WEST_OUTSIDE_Y=(9.6,11.1)

def slab_holes(level):
    if level=="L1":
        return [BC.slot()]
    if level=="RF":
        return [W.slot()]
    return [s.slot() for s in STAIRS]

def stair(b,s,from_id,to_id,z,Z,primary=False):
    bottom=MeshParts()
    rails=MeshParts()
    here=s.along0+s.approach
    far=here+s.run
    end=far+s.landing
    mid=(s.cross0+s.cross1)/2
    qa,qb=s.cross0+.12,mid-.115
    qc,qd=mid+.115,s.cross1-.12
    ca,cb=(qa+qb)/2,(qc+qd)/2
    rises=2*math.ceil((Z-z)/.354)
    half=rises//2
    rise=(Z-z)/rises
    going=s.run/half
    for step in range(half):
        lo=here+step*going
        hi=lo+going
        h=z+(step+1)*rise
        s.box(bottom,lo,hi,qa,qb,h-rise-.19,h,"stone")
        s.box(bottom,lo-.020,lo+.012,qa,qb,h-.026,h,"stone")
        hi=far-step*going
        lo=hi-going
        h2=z+(half+step+1)*rise
        s.box(bottom,lo,hi,qc,qd,h2-rise-.19,h2,"stone")
        s.box(bottom,hi-.012,hi+.020,qc,qd,h2-.026,h2,"stone")
    landing_z=z+half*rise
    s.box(bottom,far,end,s.cross0+.03,s.cross1-.03,landing_z-.235,landing_z,"stone")
    s.box(bottom,here-.18,here,qc,qd,Z-.20,Z,"stone")
    if s.axis=="u":
        bottom.ramp(here,qa,far,qb,z-.17,landing_z-.12,.195,"concrete",axis="u")
        bottom.ramp(here,qc,far,qd,Z-.12,landing_z-.17,.195,"concrete",axis="u")
    else:
        bottom.ramp(qa,here,qb,far,z-.17,landing_z-.12,.195,"concrete")
        bottom.ramp(qc,here,qd,far,Z-.12,landing_z-.17,.195,"concrete")
    band=f"ST-{s.name}-{from_id}-{to_id}"
    b.new(band+"-TREADS",bottom,"stair",from_id if from_id!="RF" else "ROOF",
          sources=(PLAN,DRAFT),walk="support")
    for q,q2,up in ((qa,qb,True),(qc,qd,False)):
        for qv in (q+.055,q2-.055):
            low,high=(z,landing_z) if up else (Z,landing_z)
            rails.cylinder(s.point(here,qv,low+.97),s.point(far,qv,high+.97),.036,"rail",12)
            rails.cylinder(s.point(here,qv,low+.49),s.point(far,qv,high+.49),.021,"rail",9)
            for j in range(6):
                f=j/5
                t=here+s.run*f
                h=low+(high-low)*f
                rails.cylinder(s.point(t,qv,h),s.point(t,qv,h+.97),.026,"rail",10)
    for q in (s.cross0+.10,s.cross1-.10):
        rails.cylinder(s.point(far,q,landing_z+.97),s.point(end-.12,q,landing_z+.97),.036,"rail")
    rails.cylinder(s.point(end-.12,s.cross0+.10,landing_z+.97),
                   s.point(end-.12,s.cross1-.10,landing_z+.97),.036,"rail")
    for j in range(7):
        q=s.cross0+.12+(s.cross1-s.cross0-.24)*j/6
        rails.cylinder(s.point(end-.115,q,landing_z),s.point(end-.115,q,landing_z+.97),.025,"rail",8)
    b.new(band+"-GUARDS",rails,"rail",from_id,sources=(PLAN,DRAFT),walk="obstacle")
    a=s.along0+.57
    approach=[s.point(a,cb,z),s.point(a,ca,z)]
    first=[s.point(here+(j+.50)*going,ca,z+(j+1)*rise) for j in range(half)]
    landing=[s.point(far+.54,ca,landing_z),s.point(far+.54,cb,landing_z)]
    second=[s.point(far-(j+.5)*going,cb,z+(j+half+1)*rise) for j in range(half)]
    arrival=[s.point(a,cb,Z)]
    b.path(band,to_id,approach+first+landing+second+arrival,.16,kind="built_stair",
           start_level=from_id,stair=s.name,primary=primary,rises=rises)
    if from_id=="B1":
        b.path("B1-CENTRAL-PEDESTRIAN","B1",[s.point(a,ca,z),s.point(a-.75,ca,z),
               (4.2,-4.55,z),(2.0,-5.8,z)],.17,kind="basement_walkway")
    return (band,rises,round(rise,4))

def build_stairs(b):
    installed=[]
    installed.append(stair(b,BC,"B1","L1",LEVELS["B1"],LEVELS["L1"],True))
    for i in range(1,13):
        start,end=f"L{i}",f"L{i+1}"
        for s in STAIRS:
            installed.append(stair(b,s,start,end,LEVELS[start],LEVELS[end],s.name=="CENTRAL"))
    installed.append(stair(b,W,"L13","RF",LEVELS["L13"],ROOF,True))
    b.metrics["stair_transitions"]=[{"id":ident,"rises":rises,"actual_riser_height_m":rise}
                                    for ident,rises,rise in installed]
