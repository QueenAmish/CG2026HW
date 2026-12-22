"""Build and save the evidence-led Xichang Hall white model."""
import gzip
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))

from envelope_071 import envelope
from interior_071 import build_rooms
from metric_geometry import Builder, MeshBuffer, basic_rails, materials
from settings_071 import EAST_STAIR, ENTRY, FLOORS, PLAN, ROOF, WEST_STAIR, level, put


def slab(b,identifier,triangles,z,under,role,floor=""):
    q=MeshBuffer()
    keys={}
    xy=[]
    deck=[]
    edge={}
    def add(point):
        p=tuple(round(x,7) for x in point)
        if p not in keys:
            keys[p]=len(xy)
            xy.append(p)
        return keys[p]
    for triangle in triangles:
        f=[add(p) for p in triangle]
        (x0,y0),(x1,y1),(x2,y2)=[xy[j] for j in f]
        if (x1-x0)*(y2-y0)-(y1-y0)*(x2-x0)<0:
            f.reverse()
        deck.append(tuple(f))
        for a,c in zip(f,f[1:]+f[:1]):
            key=tuple(sorted((a,c)))
            if key in edge:
                edge.pop(key)
            else:
                edge[key]=(a,c)
    count=len(xy)
    faces=deck+[tuple(x+count for x in reversed(row)) for row in deck]
    faces.extend((c,a,a+count,c+count) for a,c in edge.values())
    q.add([(x,y,h) for h in (z,under) for x,y in xy],faces,
          "floor" if role=="floor" else "roof" if role=="roof" else "stone")
    return put(b,identifier,q,role,"XC-FRAME",floor,"support")


def site(b):
    with gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf8") as fh:
        src=json.load(fh)
    tri=BVHTree.FromPolygons(src["vertices"],src["faces"],all_triangles=True)
    surface=MeshBuffer()
    metrics={"cut_m3":0.0,"fill_m3":0.0,"maximum_cut_m":0.0,"maximum_fill_m":0.0}
    lower,upper=(-11,-29),(73,27)
    nx,ny=112,80
    dx,dy=(upper[0]-lower[0])/nx,(upper[1]-lower[1])/ny
    verts,faces=[],[]
    volume=[]

    def blend(q):
        t=max(0,min(1,q))
        return t*t*(3-2*t)

    def ground(x,y):
        a,c,h=b.xyz((x,y,100))
        hit,_,_,_=tri.ray_cast(Vector((a,c,h)),Vector((0,0,-1)),180)
        return hit.z if hit is not None else None

    front_z=FLOORS[0]-.56
    for j in range(ny+1):
        for i in range(nx+1):
            x,y=lower[0]+i*dx,lower[1]+j*dy
            h=ground(x,y)
            if h is None:
                verts.append(None)
                continue
            w=min(blend((x-3.5)/5.3),blend((46.5-x)/2.8),blend((y+23.6)/5.1),blend((3.0-y)/3.1))
            z=h+w*(front_z-h)
            verts.append((x,y,z))
            volume.append(z-h)
    for j in range(ny):
        for i in range(nx):
            k=j*(nx+1)+i
            faces.extend(face for face in ((k,k+1,k+nx+2),(k,k+nx+2,k+nx+1))
                         if all(verts[v] is not None for v in face))
    used=sorted({v for face in faces for v in face})
    remap={v:i for i,v in enumerate(used)}
    verts=[verts[v] for v in used]
    faces=[tuple(remap[v] for v in face) for face in faces]
    surface.add(verts,faces,"site", True)
    metrics.update(cut_m3=-dx*dy*sum(min(0,h) for h in volume),fill_m3=dx*dy*sum(max(0,h) for h in volume),
                   maximum_cut_m=-min(volume),maximum_fill_m=max(volume))
    put(b,"site-terrain-and-xichang-court-transition",surface,"site","XC-FRAME",walk="support")

    support=BVHTree.FromPolygons(verts,faces,all_triangles=True)
    def current(x,y):
        h,_,_,_=support.ray_cast(Vector((x,y,100)),Vector((0,0,-1)),180)
        return h.z
    sections={}
    for id,start,end in (("main_gate",(ENTRY,-19),(ENTRY,1.3)),("lower_return",(44.4,-21),(44.4,8.8))):
        line=[(start[0]+j*(end[0]-start[0])/32,start[1]+j*(end[1]-start[1])/32) for j in range(33)]
        sections[id]=[[x,y,ground(x,y),current(x,y)] for x,y in line]

    blocks=MeshBuffer()
    for i in range(23):
        for j in range(10):
            x,y=13.8+1.36*i,-17.31+1.29*j
            footprint=[(x+.008,y+.009),(x+1.351,y+.009),(x+1.351,y+1.279),(x+.008,y+1.279)]
            face=[(a,c,current(a,c)+.006) for a,c in footprint]
            blocks.add(face+[(a,c,h-.038) for a,c,h in face],[(0,1,2,3),(4,7,6,5),
                       (0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],"floor_alt" if (i+j)%6==0 else "walk")
    put(b,"forecourt-stone-paving-and-drained-joints",blocks,"site_path","XC-ENTRY",walk="support",
         status="photo_estimated")

    paving=MeshBuffer()
    route=[]
    for j in range(25):
        y=-18.18+j*.600
        strip=[]
        for x in (ENTRY-1.61,ENTRY,ENTRY+1.61):
            strip.append((x,y,current(x,y)+.013))
        route.append(strip[1])
        if j>0:
            row=(previous[0],previous[1],previous[2],*strip)
            paving.add(row,[(0,1,4),(0,4,3),(1,2,5),(1,5,4)],"walk")
        previous=strip
    put(b,"approach-path-to-the-main-door",paving,"site_path","XC-ENTRY",walk="support")
    step=MeshBuffer()
    for a,c,z in [(-3.70,-3.16,FLOORS[0]-.42),(-3.16,-2.64,FLOORS[0]-.28),
                  (-2.64,-2.13,FLOORS[0]-.14),(-2.13,.74,FLOORS[0])]:
        step.box(ENTRY-5.89,ENTRY+5.89,a,c,front_z-.081,z,"stone")
        step.box(ENTRY-5.90,ENTRY+5.90,a+.003,a+.037,z-.047,z-.003,"stone_dark")
        route.append((ENTRY,(a+c)*.50,z))
    put(b,"courtyard-broad-stone-treads-and-landing",step,"site_stair","XC-ENTRY",walk="support")
    contacts=[{"id":f"site-check-{i+1}","xyz":b.xyz(v)} for i,v in enumerate(
             [route[0],route[13],route[25],route[27],route[28],(4.4,-1.25,current(4.4,-1.25)),
              (45.22,-21.17,current(45.22,-21.17)),(32.3,-16.6,current(32.3,-16.6))])]
    return metrics,sections,route,contacts


def stair_flight(b,key,core,index):
    z,top=FLOORS[index:index+2]
    x1,x2=core["x0"]+1.45,core["x1"]-1.23
    ya,yc=core["y0"]+1.49,core["y0"]+3.99
    width=.896
    rises=13 if index==0 else 10
    us=(x2-x1)/rises
    dz=(top-z)/(2*rises)
    stairs, rails=MeshBuffer(),MeshBuffer()
    route=[(x1-.255,ya,z)]
    for j in range(rises):
        x=x1+j*us
        h=z+(j+1)*dz
        stairs.box(x,x+us,ya-width,ya+width,h-.196,h,"stone")
        route.append((x+us*.52,ya,h))
    mid=(top+z)*.5
    stairs.box(x2,core["x1"]-.067,ya-width,yc+width,mid-.267,mid,"stone")
    route.extend([(x2+.48,ya,mid),(x2+.48,yc,mid)])
    for j in range(rises):
        x=x2-(j+1)*us
        h=mid+(j+1)*dz
        stairs.box(x,x+us,yc-width,yc+width,h-.195,h,"stone")
        route.append((x+us*.42,yc,h))
    route.append((x1-.255,yc,top))
    for x,y1,y2,z0,z1 in ((x1,ya-width,ya-width,z,mid),(x2,yc+width,yc+width,mid,top)):
        x_end=x2 if x==x1 else x1
        for t in (0,.25,.5,.75,1):
            k=x+(x_end-x)*t
            hk=z0+(z1-z0)*t
            rails.tube([(k,y1,hk+.176),(k,y1,hk+1.045)],.027,"metal",10)
        rails.tube([(x,y1,z0+1.031),(x_end,y1,z1+1.031)],.039,"post",12)
    basic_rails(rails,(core["x1"]-.10,ya-width),(core["x1"]-.10,yc+width),mid)
    put(b,key+"-cast-treads-and-midlanding",stairs,"stair","XC-INF",level(index),"support")
    put(b,key+"-edge-guards",rails,"railing","XC-INF",level(index),"obstacle")
    b.path(key+" stair-route",level(index+1),route,.171)
    return route


def circulation(b,route):
    ground=[*route,(ENTRY,1.22,FLOORS[0]),(ENTRY,3.67,FLOORS[0]),(ENTRY,9.43,FLOORS[0])]
    b.path("road to south main lobby","L1",ground,.22)
    for i,z in enumerate(FLOORS):
        x=16.30 if i==0 else 2.62
        xend=52.79 if i<7 else 22.18
        b.path(f"{level(i)} long-wing passage",level(i),[(x,9.43,z),(xend,9.43,z)],.20)
        if i<7:
            b.path(f"{level(i)} wing return passage",level(i),[(52.79,9.43,z),(52.79,-17.64,z)],.18)
        if 0<i<7:
            b.path(f"{level(i)} route to corner gallery",level(i),[(43.71,9.43,z),(43.71,4.62,z),
                   (43.71,1.43,z)],.15)
        for label,core,yturn in (("west",WEST_STAIR,9.43),("south",EAST_STAIR,-17.64)):
            x=core["x0"]+1.195
            y=core["y0"]+1.49
            yt=core["y0"]+3.99
            if i<7:
                stair_flight(b,f"{label}-{level(i)}-{level(i+1)}",core,i)
            stations=[(x,yturn,z),(x,y,z),(x,yt,z)]
            b.path(f"{level(i)} {label} core apron",level(i),stations,.13)


def main():
    campus=json.loads((ROOT/"campus_input.json").read_text(encoding="utf8"))
    slab_geo=json.loads(gzip.decompress((ROOT/"floorplates_071.json.gz").read_bytes()))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.name="南校园 · 269 栋锡昌堂"
    sc.unit_settings.system="METRIC"
    sc.unit_settings.scale_length=1
    b=Builder(sc,campus,{"transformation":PLAN["transform"]},materials("269"))
    metrics,sections,route,contacts=site(b)
    slab(b,"foundation-below-xichang-main-wings",slab_geo["shell"],FLOORS[0]-.21,
         FLOORS[0]-1.32,"foundation",level(0))
    slab(b,"roof-flat-L-plan-deck",slab_geo["shell"],ROOF,ROOF-.239,"roof")
    for i,z in enumerate(FLOORS):
        slab(b,level(i)+" floor and gallery slab",slab_geo["shell" if i==0 else "upper"],
             z,z-.212,"floor",level(i))
        b.records["levels"].append({"id":level(i),"floor_z_m":z,"state":"inferred"})
    envelope(b)
    build_rooms(b)
    circulation(b,route)
    for identifier,j in (("foundation-below-xichang-main-wings",0),("roof-flat-L-plan-deck",2),
                         ("L2 floor and gallery slab",0),("portal-stone-piers-and-lintel",3),
                         ("two-roof-cores-and-louvres",4)):
        b.control(identifier,j)
    values={**{name:campus[name] for name in ("part_id","entity_id","geometry_revision","coordinates")},
            **b.records,"collection":"Campus_Model","scene":sc.name,"display_name":"269 栋锡昌堂",
            "site_contacts":contacts,"display_revision":PLAN["revision"],"model_transform":PLAN["transform"],
            "frozen_plan":campus["frozen_plan"],"building_plan_area_m2":slab_geo["area"],
            "display_roof_z_m":ROOF,"site_sections":{"measurements":sections,"estimated_cut_fill":metrics}}
    (ROOT/"model.json").write_text(json.dumps(values,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"), compress=True)


if __name__=="__main__":
    main()
