"""Frozen TIN, restrained entry fit and separately built stone stair and ramp."""
import gzip
import json
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from geometry665 import Mesh
from model665 import FIRST,ENTRY,COURT,HALL_S,HALL_E,P_ENT,P_PLAN,P_SUPPORT


LIMITS=(-11.27,25.86,-29.6,3.38)
Notch_X=11.18
Notch_Y=-19.154
TOE=21.629
STEP=.344
DEPTH_TO_GATE=TOE-3*STEP
ENTRY_WIDTH=(-18.85,-13.12)
RAMP_BOUNDS=(20.55,25.16,-12.63,-11.06)
STAIR_BASE=FIRST-.51


def smoothing(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)


def ray(bvh,xyz):
    loc=bvh.ray_cast(Vector((xyz[0],xyz[1],44)),Vector((0,0,-1)),55)[0]
    if loc is None:
        raise ValueError(f"no support at {xyz[:2]}")
    return loc.z


def surface(builder,root):
    raw=json.loads(gzip.decompress((root/"terrain_input.json.gz").read_bytes()).decode("utf8"))
    frozen=BVHTree.FromPolygons([Vector(v) for v in raw["vertices"]],raw["faces"])
    lim0,lim1,lim2,lim3=LIMITS
    r0,r1,y0,y1=RAMP_BOUNDS
    xs=sorted({*(lim0+(lim1-lim0)*i/106 for i in range(107)),0,DEPTH_TO_GATE,TOE,r0,r1,Notch_X,19.65})
    ys=sorted({*(lim2+(lim3-lim2)*i/94 for i in range(95)),*ENTRY_WIDTH,y0,y1,Notch_Y,ENTRY[1],-14.41,0})
    nx=len(xs)
    points,deltas=[],[]
    for y in ys:
        for x in xs:
            z=ray(frozen,builder.point((x,y,44)))
            entry=smoothing((3.05-abs(x-TOE))/2.65)*smoothing((4.75-abs(y-ENTRY[1]))/2.32)
            margin=smoothing((lim1-x)/.34)*smoothing((y-Notch_Y)/.32) if x>Notch_X else 1
            fixed=(STAIR_BASE-z)*entry*margin
            points.append((x,y,z+fixed))
            deltas.append(fixed)
    faces,tags=[],[]
    for j in range(len(ys)-1):
        for i in range(len(xs)-1):
            x=(xs[i]+xs[i+1])*.5
            y=(ys[j]+ys[j+1])*.5
            if x>Notch_X and y<Notch_Y:
                continue
            k=j*nx+i
            faces.extend(((k,k+1,k+nx+1),(k,k+nx+1,k+nx)))
            tag="road" if x>24.12 or y>2.07 else "paver" if 15.28<x<24.30 and -18.62<y<-10.85 else "ground"
            tags.extend((tag,tag))
    q=Mesh()
    q.add(points,faces,"ground",True)
    q.tags=tags
    obj=builder.add("site-feathered-road-and-665-court-entry",q,"site",source=P_PLAN,walk="support")
    native=BVHTree.FromPolygons([v.co for v in obj.data.vertices],[tuple(p.vertices) for p in obj.data.polygons])
    def grade(x,y):
        return ray(native,builder.point((x,y,44)))
    cut=fill=0.
    for face in faces:
        pa,pb,pc=[points[j] for j in face]
        area=abs((pb[0]-pa[0])*(pc[1]-pa[1])-(pb[1]-pa[1])*(pc[0]-pa[0]))*.5
        delta=sum(deltas[j] for j in face)/3*area
        if delta<0:
            cut-=delta
        else:
            fill+=delta
    profiles=[]
    for label,y in (("entry_axis",ENTRY[1]),("ramp_axis",(y0+y1)/2),("building_north_shoulder",.28)):
        rows=[]
        for j in range(81):
            min_x,max_x=(11.25,25.84)
            x=min_x+(max_x-min_x)*j/80
            world=builder.point((x,y,44))
            rows.append({"x_m":x,"frozen_z_m":ray(frozen,world),"saved_z_m":grade(x,y)})
        profiles.append({"id":label,"local_y_m":y,"samples":rows})
    return grade,{"coordinate_scope":"V01 display quantities","cut_m3":cut,"fill_m3":fill,
                  "min_change_m":min(deltas),"max_change_m":max(deltas),
                  "patch_bounds_local":LIMITS,"southeast_clip_local":[Notch_X,Notch_Y],"profiles":profiles}


def entry_steps(builder,grade):
    z=FIRST
    x,y,g=ENTRY
    a,b=ENTRY_WIDTH
    stairs=Mesh()
    treads=[]
    for i in range(3):
        xe=TOE-i*STEP
        xw=xe-STEP
        height=STAIR_BASE+(i+1)*.170
        stairs.box(xw,xe,a,b,STAIR_BASE-.32,height,"stone")
        stairs.box(xe-.049,xe-.012,a+.028,b-.028,height-.019,height-.007,"stone_light")
        treads.append(((xw+xe)*.50,y,height))
    stairs.box(g,DEPTH_TO_GATE,a,b,STAIR_BASE-.25,z,"stone")
    builder.add("L1-entrance-three-solid-stair-treads-and-apron",stairs,"stair","L1",P_ENT,"photo_estimated","both")
    ramp=Mesh()
    x0,x1,y0,y1=RAMP_BOUNDS
    tail=grade(x1+.004,(y0+y1)*.5)+.018
    pts=[(x1,y0,tail),(x1,y1,tail),(x0,y1,z),(x0,y0,z)]
    ramp.add([*pts,*[(x,y,k-.158) for x,y,k in pts]],
             [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],"walk")
    ramp.box(g,x0,y0-.09,y1+.08,z-.147,z,"stone")
    ramp.box(g,DEPTH_TO_GATE,b-.081,y0+.035,z-.167,z,"stone")
    builder.add("L1-east-accessible-ramp-and-flat-return",ramp,"site","L1",P_ENT,"photo_estimated","both")
    rails=Mesh()
    for yl in (y0+.061,y1-.046):
        points=[]
        for i in range(6):
            fraction=i/5
            xx=x0+(x1-x0)*fraction
            zz=z+(tail-z)*fraction
            rails.tube([(xx,yl,zz),(xx,yl,zz+.827)],.025,"steel",10)
            points.append((xx,yl,zz+.843))
        rails.tube(points,.033,"steel",12)
    builder.add("L1-small-diameter-ramp-handrails-and-feet",rails,"guard","L1",P_ENT,"photo_estimated","obstacle")
    for name,target in (("road-to-three-stone-steps",False),("road-to-accessible-ramp",True)):
        end=[(20.29,y,z),(19.48,y,z),(x,y,z),(x,-13.72,z),(x,HALL_S,z),(HALL_E,HALL_S,z)]
        if not target:
            lead=[(a,y,grade(a,y)) for a in (25.28,24.46,23.57,22.81,22.12,TOE+.095)]
            route=lead+treads+[(20.39,y,z),*end]
        else:
            ry=(y0+y1)*.50
            support=[(x1+.24,ry,grade(x1+.24,ry)),(x1+.016,ry,grade(x1+.016,ry))]
            support.extend((x0+(x1-x0)*f,ry,z+(tail-z)*f) for f in (.98,.83,.64,.41,.17,.024))
            route=support+[(20.39,ry,z),(20.39,-13.00,z),(20.39,-14.16,z),*end]
        builder.path("L1-"+name,"L1",route,.19)
    cases=[
        ("north-west-wall",-1.62,-1.10,False),("north-at-street",10.64,.19,False),
        ("outer-east-wall",19.70,-5.40,False),("outer-west-wing",-7.26,-20.49,False),
        ("west-chamfer",-4.97,-4.76,False),("south-wing",-3.68,-27.59,False),
        ("gate-low-step",TOE+.095,y,False),("gate-threshold",g+.018,y,True),
        ("ramp-toe",x1+.012,(y0+y1)/2,False),("at-courtyard",10.84,-7.14,True),
    ]
    return [{"id":k,"xyz":builder.point((x,y,z if floor else grade(x,y)))} for k,x,y,floor in cases]


def courtyard(builder):
    z=FIRST
    a,b,c,d=COURT
    garden=Mesh()
    for x,y in ((a+.88,c+.93),(b-.92,d-1.0)):
        garden.plate(x,y,1.36,1.15,z,z+.418,.16,"stone")
        garden.plate(x,y,1.10,.90,z+.403,z+.435,.137,"ground")
        # The round ceramic containers are based on the entrance view. Their individual outlines are inferred.
        for j in range(3):
            angle=2*math.pi*j/3
            xx,yy=x+math.cos(angle)*.283,y+math.sin(angle)*.209
            garden.plate(xx,yy,.21,.21,z+.435,z+.574,.102,"cover")
            garden.plate(xx,yy,.235,.235,z+.561,z+.596,.113,"panel")
    builder.add("L1-courtyard-planter-benches-and-terracotta-containers",garden,"site_fixture","L1",P_SUPPORT)
    builder.path("L1-open-courtyard-entry","L1",[(10.84,HALL_S,z),(10.84,-9.70,z),(10.84,-7.11,z),
                                            (10.84,-5.58,z)],.21)
