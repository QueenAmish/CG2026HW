"""Construct the 425 campus model from evidence geometry and frozen terrain."""
import gzip
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))

from metric_geometry import Builder,MeshBuffer,basic_rails,materials
from plan_173 import CORRIDOR,E,EAST,FLOORS,MAIN,N,STAIRS,TRANSFORM,level,world
from plan_173 import boundary_y
from interior_173 import build_program
from roof_173 import build_roof
from skin_173 import emit,exterior,span_shell
from solid_decks_173 import plates,section_height,surface_tree


def add_approach(b,packet):
    data=packet["site"]
    raw=json.load(gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf8"))
    site=surface_tree(data["vertices"],data["faces"])
    ref=surface_tree(raw["vertices"],raw["faces"])
    q=MeshBuffer()
    q.add(data["vertices"],data["faces"],"site",True)
    emit(b,"425 display site trimmed at agreed courtyard seam",q,"site","V01/校园显示地形","documented",walk="support")

    def freeze(x,y):
        return section_height(ref,*world(x,y,0)[:2])

    def height(x,y):
        local=section_height(site,x,y)
        return freeze(x,y) if local is None else local

    plinth=MeshBuffer()
    f1=FLOORS[1]
    for side,face in span_shell((0,0,E,N)).items():
        parts=math.ceil(face.length/.75)
        for i in range(parts):
            a,c=face.length*i/parts,face.length*(i+1)/parts
            if side=="north" and (a<E-MAIN+3.02 and c>E-MAIN-3.02): continue
            if side=="east" and a<EAST+1.18 and c>EAST-1.18: continue
            pos=[face.p(x,0,-.083)[:2] for x in (a,c)]
            h=[min(f1-.080,height(*v)-.075) for v in pos]
            face.prism(plinth,[(a,h[0]),(c,h[1]),(c,f1+.112),(a,f1+.112)],-.103,.062,"stone")
            face.band(plinth,a,c,f1+.081,f1+.157,-.147,.03,"stone_light")
    emit(b,"425 folded masonry plinth with independent stone cap",plinth,"foundation","S425-ANGLE","photo_estimated")

    steps=MeshBuffer()
    path=[]
    north=23.78
    base=height(MAIN,north+.07)+.008
    for i in range(9):
        outer=north-.31*i
        inner=outer-.31 if i<8 else N-.105
        h=base+(i+1)*(f1-base)/9
        half=5.86-.025*i
        steps.box(MAIN-half,MAIN+half,inner,outer,base-.45,h,"stone_light")
        steps.box(MAIN-half,MAIN+half,outer-.065,outer+.031,h-.047,h-.012,"stone_dark")
        path.append((MAIN,(outer+inner)/2,h))
    for xa in (MAIN-5.57,MAIN+5.57):
        steps.box(xa-.095,xa+.095,N-.11,N+2.91,base-.410,f1+.101,"stone")
    emit(b,"425 north nine connected stone treads and full-width landing",steps,"stair","S425-FRONT","photo_estimated",1,"support")

    paving=MeshBuffer()
    axis=[]
    seam=boundary_y(MAIN)
    for i in range(23):
        y=23.84+i*(seam-23.94)/23
        y1=min(seam-.027,y+.52)
        if y1<=y: continue
        for j in range(13):
            x=MAIN-3.42+j*.512
            coord=[(x,y),(x+.503,y),(x+.503,y1),(x,y1)]
            paving.add([(x,y,height(x,y)+.012) for x,y in coord],[(0,1,2,3)],"walk" if (i+j)%6 else "floor_alt")
        yy=(y+y1)/2
        axis.append((MAIN,yy,height(MAIN,yy)+.012))
    emit(b,"425 independent stone paving approaching from 427 courtyard",paving,"site_path","S425-YARD",walk="support")
    route=list(reversed(axis[::2]))+path+[(MAIN,18.79,f1),(MAIN,17.40,f1),(MAIN,14.36,f1),(MAIN,CORRIDOR,f1)]
    b.path("425 from shared courtyard over north treads through open portal","L1",route,.205)

    q=MeshBuffer()
    east=57.83
    h0=height(east+.12,EAST)
    cross=[]
    for i in range(8):
        high=h0+(i+1)*(f1-h0)/8
        x0=east-i*.239
        x1=x0-.239 if i<7 else E-.105
        width=(2.72 if i==7 else 1.72)
        q.box(x1,x0,EAST-width,EAST+width,h0-.37,high,"stone")
        q.box(x0-.045,x0+.015,EAST-width,EAST+width,high-.028,high-.004,"stone_dark")
        cross.append(((x0+x1)/2,EAST,high))
    q.box(E-.11,E+1.99,EAST-2.67,EAST+2.67,h0-.54,f1,"stone_light")
    emit(b,"425 east entry solid stair and separate side apron",q,"stair","S425-FENCE",n=1,walk="support")
    toe=(58.21,EAST,height(58.21,EAST))
    b.path("425 east route under shallow tiled portal","L1",[toe,*cross,(E+.42,EAST,f1),(E-.38,EAST,f1),
                (51.79,EAST,f1),(51.79,CORRIDOR,f1)],.16)
    pts=[(-.25,5.32),(-.30,17.37),(17.81,-.19),(37.24,-.21),(54.73,-.32),
         (55.31,4.38),(55.26,17.26),(48.46,N+.34),(8.88,N+.37),(MAIN,27.59),
         (MAIN,boundary_y(MAIN)-.147)]
    contact=[(x,y,height(x,y)) for x,y in pts]+path[:2]+path[-2:]+[cross[0],cross[-1]]
    zcut=0.
    zfill=0.
    ds=[xyz[2]-raw for xyz,raw in zip(data["vertices"],data["reference"])]
    for i,j,k in data["faces"]:
        a,c,d=[data["vertices"][ind] for ind in (i,j,k)]
        area=abs((c[0]-a[0])*(d[1]-a[1])-(c[1]-a[1])*(d[0]-a[0]))*.5
        delta=(ds[i]+ds[j]+ds[k])/3
        zcut-=area*min(0.,delta)
        zfill+=area*max(0.,delta)
    section=[[MAIN,y,freeze(MAIN,y),height(MAIN,y)] for j in range(31) for y in [N+j*.60]]
    return ([{"id":f"425 actual site contact {i+1}","xyz":b.xyz(v)} for i,v in enumerate(contact)],
            route,cross,section,{"cut_m3":zcut,"fill_m3":zfill,"maximum_display_fill_m":max(ds)})


def stair(b,kind,n):
    xa,xb,ya,yb,axes,xstart=STAIRS[kind]
    a,c,y0,y1=axes
    z0,z1=FLOORS[n],FLOORS[n+1]
    middle=(z0+z1)*.5
    count=math.ceil((z1-z0)/.366)
    rise=(z1-z0)/(count*2)
    step=(c-a)/count
    width=.71
    q,rails=MeshBuffer(),MeshBuffer()
    path=[(xstart,y0,z0)]
    for j in range(count):
        x=a+j*step
        h=z0+(j+1)*rise
        q.box(x,x+step,y0-width,y0+width,h-.219,h,"stone_light")
        q.box(x+.01,x+.042,y0-width,y0+width,h-.038,h-.007,"stone_dark")
        path.append((x+step*.53,y0,h))
    land=(c+xb-.04)*.5
    q.box(c,xb-.034,y0-width,y1+width,middle-.23,middle,"stone_light")
    path.extend([(land,y0,middle),(land,y1,middle)])
    for j in range(count):
        x=c-(j+1)*step
        h=middle+(j+1)*rise
        q.box(x,x+step,y1-width,y1+width,h-.213,h,"stone")
        path.append((x+step*.48,y1,h))
    path.append((xstart,y1,z1))
    for y,start,end,bot,top in ((y0-width,a,c,z0,middle),(y1+width,c,a,middle,z1)):
        for j in range(15):
            t=j/14
            x=start+(end-start)*t
            h=bot+(top-bot)*t
            rails.tube([(x,y,h+.184),(x,y,h+1.047)],.018,"metal",9)
        rails.tube([(start,y,bot+1.04),(end,y,top+1.04)],.031,"lining",10)
    basic_rails(rails,(xb-.07,y0-width),(xb-.07,y1+width),middle,1.0,.143)
    key=f"425-{kind}-{level(n)}-{level(n+1)}"
    emit(b,key+" treads and full landing",q,"stair",n=n,walk="support")
    emit(b,key+" side rail",rails,"railing",n=n,walk="obstacle")
    guard=MeshBuffer()
    for a0,c0 in (((xa+.045,ya-.032),(xb+.048,ya-.032)),
                  ((xb+.048,ya-.032),(xb+.048,yb+.041)),
                  ((xb+.048,yb+.041),(xa+.045,yb+.041))):
        basic_rails(guard,a0,c0,z1,.98,.174)
    emit(b,key+" upper opening guards",guard,"railing",n=n+1,walk="obstacle")
    b.path(key+" verified stair path",level(n+1),path,.14)


def main():
    with gzip.open(ROOT/"construction_173.json.gz","rt",encoding="utf8") as f:
        packet=json.load(f)
    campus=json.loads((ROOT/"campus_input.json").read_text(encoding="utf8"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name="中山大学南校园 425 栋曾宪梓堂南院"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.
    b=Builder(scene,campus,{"transformation":TRANSFORM},materials("425 display"))
    contacts,entrance,east,section,grades=add_approach(b,packet)
    for n,z in FLOORS.items():
        deck=MeshBuffer()
        key=level(n)+"-425-slab-with-in-place-stair-opening"
        plates(deck,packet["slabs"][str(n)],z,z-.205,"floor")
        emit(b,key,deck,"floor","S425-FENCE",n=n,walk="support")
        b.control(key,2)
        b.records["levels"].append({"id":level(n),"floor_z_m":z,"state":"inferred"})
        if n<6: stair(b,"centre",n)
        if n<5: stair(b,"west",n)
    exterior(b)
    build_roof(b)
    build_program(b)
    b.control("425-thick-open-portal-returns-and-lintel",2)
    clean={key:campus[key] for key in ("part_id","entity_id","geometry_revision","coordinates")}
    clean.update(b.records)
    clean.update(site_contacts=contacts,collection="Campus_Model",scene=scene.name,display_name="425 栋 曾宪梓堂南院",
                 display_revision="425-S02",selected_period="2022–2024 exterior with evidenced original access conditions and inferred interior",
                 model_transform=TRANSFORM,site_section=section,grading=grades,original_horizontal=campus["frozen_plan"],
                 entry_path_dual={"north":entrance,"east":east})
    (ROOT/"model.json").write_text(json.dumps(clean,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)


if __name__=="__main__":
    main()
