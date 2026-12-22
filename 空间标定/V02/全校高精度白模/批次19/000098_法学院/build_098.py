"""Generate the former Third Dormitory on the signed V01 coordinates."""

import gzip
import json
from math import ceil
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from plan_098 import CORE,E,EAVE,FLOORS,N,PORT,RIDGE,S,TRANSFORM,W,label,world
from metric_geometry import Builder,Face,MeshBuffer,basic_rails,materials
from shell_098 import emit,generate
from rooms_098 import levels


def solid_plates(q,triangles,top,base,material):
    index={}
    points=[]
    top_tri=[]
    edges={}
    for row in triangles:
        ix=[]
        for x,y in row:
            key=(round(x,7),round(y,7))
            if key not in index:
                index[key]=len(points)
                points.append(key)
            ix.append(index[key])
        (ax,ay),(cx,cy),(dx,dy)=[points[i] for i in ix]
        if (cx-ax)*(dy-ay)-(cy-ay)*(dx-ax)<0:
            ix.reverse()
        top_tri.append(tuple(ix))
        for a,c in zip(ix,ix[1:]+ix[:1]):
            edge=tuple(sorted((a,c)))
            if edge in edges:
                edges.pop(edge)
            else:
                edges[edge]=a,c
    length=len(points)
    faces=top_tri+[tuple(i+length for i in reversed(face)) for face in top_tri]
    for a,c in edges.values():
        faces.append((c,a,a+length,c+length))
    q.add([(x,y,z) for z in (top,base) for x,y in points],faces,material)


def site(b,triangles,context):
    with gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf8") as f:
        ground=json.load(f)
    tree=BVHTree.FromPolygons(ground["vertices"],ground["faces"],all_triangles=True)
    direction=Vector((0,0,-1))

    def source(x,y):
        hit=tree.ray_cast(Vector(world(x,y,80)),direction,120)[0]
        return None if hit is None else hit.z

    def ease(f):
        t=max(0,min(1,f))
        return t*t*(3.-2.*t)

    xyz,reference,faces,patches=[],[],[],[]
    vr={}
    approach=FLOORS[1]-.486
    for tri in triangles:
        f=[]
        for xx,yy in tri:
            x,y=round(xx,6),round(yy,6)
            if (x,y) not in vr:
                z=source(x,y)
                if z is not None:
                    soft=ease((5.75-abs(x-PORT))/2.0)*ease((20.6-y)/3.23)*ease((y-10.9)/2.4)
                    h=z+soft*max(-.38,min(.48,approach-z))
                    vr[(x,y)]=len(xyz)
                    xyz.append((x,y,h))
                    reference.append(z)
                else:
                    vr[(x,y)]=None
            f.append(vr[(x,y)])
        if None in f:
            continue
        a,c,d=[xyz[j] for j in f]
        measure=(c[0]-a[0])*(d[1]-a[1])-(c[1]-a[1])*(d[0]-a[0])
        if measure<0:
            f.reverse()
        faces.append(tuple(f))
        patches.append((abs(measure)*.5,sum(xyz[j][2]-reference[j] for j in f)/3))
    local_tree=BVHTree.FromPolygons(xyz,faces,all_triangles=True)

    def current(x,y):
        hit=local_tree.ray_cast(Vector((x,y,80)),direction,110)[0]
        if hit is None:
            raise ValueError(f"site point not supported: {(x,y)}")
        return hit.z

    q=MeshBuffer()
    q.add(xyz,faces,"site",True)
    emit(b,"505-display-terrain-bounded-by-source-and-507",q,"site","LW-ROAD",walk="support")
    stones=MeshBuffer()
    way=[]
    for i in range(13):
        y=13.64+i*.465
        for j in range(11):
            x=PORT-2.34+j*.42
            limits=((x,y),(x+.41,y),(x+.41,y+.452),(x,y+.452))
            stones.add([(a,v,current(a,v)+.012) for a,v in limits],[(0,1,2,3)],"floor_alt" if (i+j)%9 else "walk")
        ym=y+.212
        way.append((PORT+.069,ym,current(PORT+.069,ym)+.012))
    emit(b,"north-approach-cut-stone-with-visible-joints",stones,"site_path","LW-ROAD",walk="support")
    stair=MeshBuffer()
    for a,c,h,w in ((13.182,13.661,FLOORS[1]-.338,1.96),(12.742,13.182,FLOORS[1]-.172,1.84),
                    (12.118,12.742,FLOORS[1],1.79)):
        floor=min(16.19,current(PORT,13.84)-.11)
        stair.box(PORT-w,PORT+w,a,c,floor,h,"stone_light")
        stair.box(PORT-w,PORT+w,c-.045,c+.008,h-.043,h-.006,"stone_dark")
        way.insert(0,(PORT+.069,(a+c)*.5,h))
    emit(b,"north-three-stone-rise-threshold",stair,"stair","LW-FRONT","L1","support")
    route=list(reversed(way))
    route.extend([(PORT+.069,11.68,FLOORS[1]),(PORT+.069,10.65,FLOORS[1])])
    b.path("path along north court into the real gallery portal","L1",route,.18)
    positions=[(5.7,-.12),(35.23,-.11),(-.021,5.64),(41.09,6.11),(7.55,12.66),(34.67,13.17)]
    hits=[(x,y,current(x,y)) for x,y in positions]+[route[10],route[14],route[15]]
    metrics={**context,"cut_m3":-sum(a*min(0,d) for a,d in patches),"fill_m3":sum(a*max(0,d) for a,d in patches),
             "maximum_cut_m":max(h-q[2] for h,q in zip(reference,xyz)),
             "maximum_fill_m":max(q[2]-h for h,q in zip(reference,xyz))}
    sections=[[PORT,y,source(PORT,y),current(PORT,y)] for y in [12.36+j*.33 for j in range(29)]]
    return [{"id":f"505-contact-{i+1:02d}","xyz":b.xyz(p)} for i,p in enumerate(hits)],metrics,sections


def stair(b,n):
    a,c=FLOORS[n],FLOORS[n+1]
    mid=(a+c)*.5
    x0,x1=17.79,23.10
    y0,y1=4.72,7.391
    span=.786
    count=max(8,ceil((c-a)/.370))
    rise=(c-a)/(2*count)
    run=(x1-x0)/count
    q=MeshBuffer()
    rail=MeshBuffer()
    path=[(17.43,y0,a)]
    for j in range(count):
        x=x0+j*run
        z=a+(j+1)*rise
        q.box(x,x+run,y0-span,y0+span,z-.219,z,"stone_light")
        q.box(x,x+.044,y0-span,y0+span,z-.039,z-.005,"stone_dark")
        path.append((x+run*.54,y0,z))
    q.box(x1,24.102,y0-span,y1+span,mid-.242,mid,"stone_light")
    path.extend([(23.55,y0,mid),(23.55,y1,mid)])
    for j in range(count):
        x=x1-(j+1)*run
        z=mid+(j+1)*rise
        q.box(x,x+run,y1-span,y1+span,z-.209,z,"stone_light")
        q.box(x+run-.047,x+run,y1-span,y1+span,z-.042,z-.006,"stone_dark")
        path.append((x+.46*run,y1,z))
    path.append((17.43,y1,c))
    for y,first,last,low,high in ((y0-span,x0,x1,a,mid),(y1+span,x1,x0,mid,c)):
        for k in range(11):
            t=k/10
            x=first+(last-first)*t
            z=low+(high-low)*t
            rail.tube([(x,y,z+.22),(x,y,z+1.064)],.020,"iron",8)
        rail.tube([(first,y,low+1.058),(last,y,high+1.058)],.041,"panelling",12)
    basic_rails(rail,(24.077,y0-span),(24.077,y1+span),mid,height=1.01,interval=.19)
    key=label(n)+" between "+label(n+1)
    emit(b,key+" stone treads and landings",q,"stair","LW-RM",label(n),"support")
    emit(b,key+" wrought vertical balusters",rail,"railing","LW-RM",label(n),"obstacle")
    b.path(key+" actual stair centreline",label(n+1),path,.14)


def structure(b,data):
    q=MeshBuffer()
    solid_plates(q,data["0"],FLOORS[0]-.206,FLOORS[0]-.59,"stone")
    emit(b,"partly-subgrade-foundation",q,"foundation","LW-ID")
    basement=MeshBuffer()
    outline=((W,S),(E,S),(E,N),(W,N))
    for a,c in zip(outline,outline[1:]+outline[:1]):
        face=Face(a,c)
        face.band(basement,.001,face.length-.001,FLOORS[0]-.35,FLOORS[1]-.013,0,.381,"stone")
        face.band(basement,.006,face.length-.002,FLOORS[1]-.298,FLOORS[1]-.075,-.098,.038,"stone_light")
        for j in range(4):
            h=FLOORS[1]-.705+j*.081
            face.band(basement,.019,face.length-.019,h,h+.012,-.016,-.004,"joint")
    emit(b,"four-wall-footings-and-stone-plinths",basement,"foundation","LW-YALE")
    for n,z in FLOORS.items():
        q=MeshBuffer()
        solid_plates(q,data[str(n)],z,z-.215,"floor")
        emit(b,label(n)+"-structural-deck-and-open-stair-shaft",q,"floor","LW-RM",label(n),"support")
        b.records["levels"].append({"id":label(n),"floor_z_m":z,"state":"inferred"})
        if n<3:
            stair(b,n)
    ceiling=MeshBuffer()
    ceiling.box(W+.08,E-.07,S+.10,N-.41,EAVE-.204,EAVE-.039,"plaster")
    emit(b,"lobby-and-third-level-underside-roof-deck",ceiling,"ceiling","LW-RM","L3")


def main():
    campus=json.loads((ROOT/"campus_input.json").read_text(encoding="utf-8-sig"))
    with gzip.open(ROOT/"plates_098.json.gz","rt",encoding="utf8") as fh:
        plates=json.load(fh)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name="南校园 505 栋 · 岭南附中第三寄宿舍"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.
    b=Builder(scene,campus,{"transformation":TRANSFORM},materials("campus-505"))
    contacts,grade,sections=site(b,plates["site"],plates["context"])
    structure(b,plates)
    generate(b)
    levels(b)
    for key,i in (("north-three-stone-rise-threshold",2),("L3-structural-deck-and-open-stair-shaft",2),
                  ("south-structural-masonry-with-openings",1),("long-hipped-roof-vent-stacks-and-metal-hats",3),
                  ("north-gallery-piers-bases-and-stepped-eaves",4)):
        b.control(key,i)
    output={**{key:campus[key] for key in ("part_id","entity_id","geometry_revision","coordinates")},
            **b.records,"site_contacts":contacts,"collection":"Campus_Model","scene":scene.name,
            "display_name":"505 栋 原岭南大学附中第三寄宿舍（法学院用房）",
            "campus_building_number":"505","frozen_outline":campus["frozen_plan"],
            "display_revision":"LAW505-R01","model_transform":TRANSFORM,"display_roof_ridge_z_m":RIDGE,
            "ground_display_adjustment":grade,"contact_section":sections}
    (ROOT/"model.json").write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)


if __name__=="__main__":
    main()

