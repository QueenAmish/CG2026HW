"""Build the evidence-constrained high-detail white model of SYSU's Kaifeng guest house."""

import gzip
import math
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from metric_geometry import Builder, MeshBuffer, basic_rails, materials
from plan_049 import CORE_STATIONS, ENTRY, LEVELS, ROOF, TRANSFORM, axis_u, label, shell
from shell_049 import generate as skin
from layout_049 import emit, generate as interior


def triangulated(q,triangles,high,low,material):
    vertices=[]
    lookup={}
    caps=[]
    edges={}
    for triangle in triangles:
        ids=[]
        for xy in triangle:
            xy=tuple(round(value,6) for value in xy)
            if xy not in lookup:
                lookup[xy]=len(vertices)
                vertices.append(xy)
            ids.append(lookup[xy])
        a,b,c=[vertices[i] for i in ids]
        if (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])<0:
            ids.reverse()
        caps.append(tuple(ids))
        for i,k in zip(ids,ids[1:]+ids[:1]):
            key=tuple(sorted((i,k)))
            if key in edges:
                edges.pop(key)
            else:
                edges[key]=i,k
    count=len(vertices)
    faces=caps+[tuple(j+count for j in f[::-1]) for f in caps]
    faces.extend((k,i,i+count,k+count) for i,k in edges.values())
    q.add([(x,y,z) for z in (high,low) for x,y in vertices],faces,material)


def contact_ground(b,triangles):
    with gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf8") as fh:
        data=json.load(fh)
    src=BVHTree.FromPolygons(data["vertices"],data["faces"],all_triangles=True)
    q=MeshBuffer()
    lookup={}
    vertices,faces,amounts,historical=[],[],[],[]
    sky=Vector((0,0,-1))
    front=LEVELS[1]-.255

    def sample(x,y):
        pos=src.ray_cast(Vector(b.xyz((x,y,120))),sky,200)[0]
        return None if pos is None else pos.z

    def smoothstep(value):
        v=max(0.,min(value,1.))
        return v*v*(3.-2.*v)

    def insert(point):
        x,y=(round(p,6) for p in point)
        key=x,y
        if key in lookup:
            return lookup[key]
        real=sample(x,y)
        if real is None:
            lookup[key]=None
            return None
        influence=smoothstep((35.-x)/10.6)*smoothstep((x-19.8)/1.07)*smoothstep((17.-abs(y-ENTRY))/9.2)
        local=real+influence*max(-.72,min(.72,front-real))
        index=len(vertices)
        lookup[key]=index
        vertices.append((x,y,local))
        historical.append(real)
        return index

    for triangle in triangles:
        face=[insert(p) for p in triangle]
        if any(p is None for p in face):
            continue
        a,c,d=[vertices[i] for i in face]
        determinant=(c[0]-a[0])*(d[1]-a[1])-(c[1]-a[1])*(d[0]-a[0])
        if determinant<0:
            face.reverse()
        diff=(sum(vertices[i][2]-historical[i] for i in face)/3)
        amounts.append((abs(determinant)*.5,diff))
        faces.append(tuple(face))
    q.add(vertices,faces,"site",True)
    emit(b,"local-frozen-land-display-contact-and-entry-transition",q,"site","HG-ROOF",walk="support")
    site=BVHTree.FromPolygons(vertices,faces,all_triangles=True)

    def height(x,y):
        loc=site.ray_cast(Vector((x,y,120)),sky,200)[0]
        if loc is None:
            raise ValueError(f"ground route outside display terrain {(x,y)}")
        return loc.z

    paving=MeshBuffer()
    used=[]
    path_y=ENTRY
    for j in range(20):
        x0=24.05+j*.48
        x1=x0+.469
        for k in range(15):
            v=path_y-5.43+k*.72
            plan=[(x0,v),(x1,v),(x1,v+.711),(x0,v+.711)]
            coords=[(a,c,height(a,c)+.013) for a,c in plan]
            paving.add(coords,[(0,1,2,3)],"floor_alt" if (j+2*k)%5==0 else "walk")
        u=(x0+x1)*.5
        used.append((u,path_y+.10,height(u,path_y+.10)+.013))
    entry=MeshBuffer()
    step_levels=[(23.38,24.055,front+.067),(22.69,23.38,front+.142),(20.83,22.69,LEVELS[1])]
    for a,c,z in step_levels:
        entry.box(a,c,path_y-5.01,path_y+5.06,min(height(24.18,path_y)-.097,2.0),z,"stone_light")
        entry.box(c-.061,c-.002,path_y-5.011,path_y+5.058,z-.044,z-.006,"stone_dark")
    emit(b,"entry-gridded-stone-paving",paving,"site_path","entry",walk="support")
    emit(b,"east-door-granite-steps-and-lintel-platform",entry,"stair","entry",1,"support")
    q=MeshBuffer()
    for x,y,length in ((21.35,ENTRY-8.65,4.12),(21.35,ENTRY+9.7,4.47),(21.35,ENTRY+14.5,3.10)):
        bottom=height(x,y)-.085
        q.box(x-.22,x+.62,y-length*.5,y+length*.5,bottom,bottom+.34,"stone")
        q.box(x-.27,x+.68,y-length*.5-.04,y+length*.5+.04,bottom+.341,bottom+.417,"stone_light")
    emit(b,"entrance-planter-plinths-and-wall-footing",q,"detail","entry")
    route=[*reversed(used)]+[((a+c)*.5,ENTRY+.10,z) for a,c,z in step_levels]
    route.extend([(19.82,ENTRY+.10,LEVELS[1]),(axis_u(ENTRY),ENTRY+.10,LEVELS[1])])
    b.path("lakeside paving and entrance to main lobby","L1",route,.17)
    references=[(21.18,16.5),(21.35,102.0),(-21.40,108.0),(-.51,1.35),(1.1,121.16),(29.1,8.7),
                (34.36,110.0)]
    contacts=[(x,y,height(x,y)) for x,y in references]+[route[20],route[22]]
    difference={"cut_m3":-sum(a*min(0,d) for a,d in amounts),"fill_m3":sum(a*max(0,d) for a,d in amounts),
                "maximum_cut_m":max(h-v[2] for h,v in zip(historical,vertices)),
                "maximum_fill_m":max(v[2]-h for h,v in zip(historical,vertices))}
    section=[[x,ENTRY,sample(x,ENTRY),height(x,ENTRY)] for x in [21.4+i*.46 for i in range(30)]]
    return [{"id":f"site-{i:02d}","xyz":b.xyz(p)} for i,p in enumerate(contacts)],difference,section


def stairs(b,n,core,j):
    z,high=LEVELS[n],LEVELS[n+1]
    middle=(z+high)*.5
    center=axis_u(core)
    a,c=center-3.79,center-1.99
    start,end=core-2.30,core+1.52
    width=.747
    rises=max(8,math.ceil((high-z)/.379))
    run=(end-start)/rises
    dz=(high-z)/2/rises
    q=MeshBuffer()
    rail=MeshBuffer()
    route=[(a,start-.30,z)]
    for i in range(rises):
        y=start+i*run
        height=z+(i+1)*dz
        q.box(a-width,a+width,y,y+run,height-.196,height,"stone")
        route.append((a,y+.48*run,height))
    q.box(a-width,c+width,end,core+2.42,middle-.24,middle,"stone")
    route.extend([(a,end+.39,middle),(c,end+.39,middle)])
    for i in range(rises):
        y=end-(i+1)*run
        height=middle+(i+1)*dz
        q.box(c-width,c+width,y,y+run,height-.196,height,"stone")
        route.append((c,y+.53*run,height))
    route.append((c,start-.31,high))
    for x,low,top,start_pos,end_pos in ((a-width,z,middle,start,end),(c+width,middle,high,end,start)):
        for i in range(5):
            t=i/4
            y=start_pos+(end_pos-start_pos)*t
            h=low+(top-low)*t
            rail.tube([(x,y,h+.25),(x,y,h+.988)],.031,"metal",10)
        rail.tube([(x,start_pos,low+.989),(x,end_pos,top+.989)],.039,"frame",12)
    basic_rails(rail,(a-width,core+2.397),(c+width,core+2.397),middle)
    key=f"{label(n)}-{label(n+1)}-{j}-switchback"
    emit(b,key+"-individual-treads-and-platform",q,"stair","pending",n,"support")
    emit(b,key+"-guardrail",rail,"railing","pending",n,"obstacle")
    b.path(key,label(n+1),route,.15)


def structure(b,data):
    q=MeshBuffer()
    triangulated(q,data["0"],LEVELS[0]-.24,-.145,"stone")
    emit(b,"lower-structure-of-subgrade-floor",q,"foundation","pending")
    q=MeshBuffer()
    base=shell(1)
    for a,c in zip(base,base[1:]+base[:1]):
        from metric_geometry import Face
        face=Face(a,c)
        face.band(q,0,face.length,.42,LEVELS[1],0,.323,"stone")
        face.band(q,.012,face.length-.012,3.77,4.14,-.081,.325,"stone_light")
    emit(b,"subgrade-and-podium-footing",q,"foundation","entry")
    for n,z in LEVELS.items():
        q=MeshBuffer()
        triangulated(q,data[str(n)],z,z-.226,"floor")
        emit(b,label(n)+"-structural-floor",q,"floor","pending",n,"support")
        b.records["levels"].append({"id":label(n),"floor_z_m":z,"state":"inferred"})
        for j,v in enumerate(CORE_STATIONS):
            if n<15:
                stairs(b,n,v,j)
            x=axis_u(v)
            h=v-2.64
            b.path(label(n)+f" core {j+1} transfer platform",label(n),
                   [(axis_u(h),h,z),(x-1.99,h,z),(x-3.79,h,z)],.135)
    q=MeshBuffer()
    triangulated(q,data["roof"],ROOF,ROOF-.23,"roof")
    emit(b,"exposed-roof-deck",q,"roof","roof")
    rail=MeshBuffer()
    v0,v1=61.23,75.53
    deck=MeshBuffer()
    curve=[(12.28+1.44*math.sin(i*math.pi/24),v0+(v1-v0)*i/24) for i in range(25)]
    z=LEVELS[2]
    q=MeshBuffer()
    for (ux,v),(xx,vv) in zip(curve,curve[1:]):
        deck.prism([(ux-.51,v),(ux+.033,v),(xx+.033,vv),(xx-.51,vv)],z-.36,z-.227,"stone_light")
        rail.box(ux-.018,ux+.018,v-.023,v+.023,z,z+1.082,"frame")
        rail.add([(ux+.006,v,z+.071),(xx+.006,vv,z+.071),(xx+.006,vv,z+1.016),(ux+.006,v,z+1.016)],
                 [(0,1,2,3)],"glass_light")
    rail.tube([(x,y,z+1.045) for x,y in curve],.036,"metal",10)
    for v in (v0,v1):
        # Cap just the portion away from the lake-height wall, where the slab meets the notch.
        basic_rails(q,(12.35,v),(16.35,v),z,height=1.04,interval=.268)
    emit(b,"upper-lobby-bowed-deck-edge-and-diffuser",deck,"detail","lobby",2)
    emit(b,"upper-lobby-glass-edge-along-curve",rail,"railing","lobby",2,"obstacle")
    emit(b,"upper-lobby-short-protective-returns",q,"railing","lobby",2,"obstacle")


def main():
    base=json.loads((ROOT/"campus_input.json").read_text(encoding="utf-8-sig"))
    with gzip.open(ROOT/"plates_049.json.gz","rt",encoding="utf8") as fh:
        plates=json.load(fh)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.name="中山大学南校园 · 中大学人馆"
    sc.unit_settings.system="METRIC"
    sc.unit_settings.scale_length=1.
    b=Builder(sc,base,{"transformation":TRANSFORM},materials("SYSU Kaifeng"))
    contacts,difference,section=contact_ground(b,plates["ground"])
    structure(b,plates)
    skin(b)
    interior(b)
    for key,i in (("L1-structural-floor",0),("L9-structural-floor",2),("exposed-roof-deck",1),
                  ("east-door-granite-steps-and-lintel-platform",2),("north-crown-and-screened-long-mechanical-windows",1)):
        b.control(key,i)
    room_count=sum(info["use"]=="guest_room" for info in b.records["rooms"])
    assert room_count==316
    output={**{k:base[k] for k in ("part_id","entity_id","geometry_revision","coordinates")},
            **b.records,"scene":sc.name,"collection":"Campus_Model","site_contacts":contacts,
            "display_name":"中大学人馆（中大科技文化交流中心）","state":"evidence_constrained_display",
            "model_transform":TRANSFORM,"east_contact_section":section,"terrain_cut_fill_display":difference,
            "program_room_count_inferred":room_count,"roof_platform_display_z_m":ROOF,
            "geometry_frozen_plan":base["frozen_plan"],"display_revision":"KAIFENG-049-R01"}
    (ROOT/"model.json").write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)


if __name__=="__main__":
    main()

