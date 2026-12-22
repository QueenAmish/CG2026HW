"""Build the 471 Test Building with the independent split-wing reconstruction."""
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

from interior_269 import build_rooms
from metric_geometry import Builder,Face,MeshBuffer,basic_rails,materials
from plan_269 import CAP,ENTRY,FLOORS,N_ROUTE,STAIR,TOP_FLOORS,TRANSFORM,WING_RECTANGLES,level,world
from shell_269 import build_shell,emit

DOWN=Vector((0,0,-1))


def plates(mesh, triangles, high, low, material):
    values=[]
    index={}
    faces=[]
    edges={}
    for tri in triangles:
        ix=[]
        for x,y in tri:
            xy=(round(x,7),round(y,7))
            if xy not in index:
                index[xy]=len(values)
                values.append(xy)
            ix.append(index[xy])
        a,b,c=[values[i] for i in ix]
        if (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])<0:
            ix.reverse()
        faces.append(tuple(ix))
        for a,b in zip(ix,ix[1:]+ix[:1]):
            edge=tuple(sorted((a,b)))
            if edge in edges:
                edges.pop(edge)
            else:
                edges[edge]=a,b
    length=len(values)
    underside=[tuple(j+length for j in reversed(face)) for face in faces]
    wall=[(b,a,a+length,b+length) for a,b in edges.values()]
    mesh.add([(x,y,z) for z in (high,low) for x,y in values],faces+underside+wall,material)


def surface_tree(vertices,faces):
    return BVHTree.FromPolygons([Vector(v) for v in vertices],faces,all_triangles=True)


def section_height(tree, x,y):
    hit=tree.ray_cast(Vector((x,y,100)),DOWN,130)[0]
    return None if hit is None else hit[2]


def site_and_steps(b,packet):
    data=packet["site"]
    q=MeshBuffer()
    q.add(data["vertices"],data["faces"],"site",True)
    emit(b,"471 bounded display site",q,"site","V01/校园显示地形",walk="support")
    site=surface_tree(data["vertices"],data["faces"])
    raw=json.load(gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf8"))
    ref=surface_tree(raw["vertices"],raw["faces"])

    def source(x,y):
        q=world(x,y,0)
        return section_height(ref,*q[:2])

    def height(x,y):
        local=section_height(site,x,y)
        return source(x,y) if local is None else local

    ped=MeshBuffer()
    for j in range(7):
        for i in range(58):
            x=-6.75+i*.745
            y=21.96+j*.517
            xy=[(x,y),(x+.737,y),(x+.737,y+.507),(x,y+.507)]
            ped.add([(xx,yy,height(xx,yy)+.014) for xx,yy in xy],[(0,1,2,3)],"floor_alt" if (i+2*j)%11 else "walk")
    for i in range(12):
        for j in range(9):
            x=ENTRY+(i-5.88)*.43
            y=25.57+j*.247
            xy=[(x,y),(x+.424,y),(x+.424,y+.241),(x,y+.241)]
            ped.add([(xx,yy,height(xx,yy)+.014) for xx,yy in xy],[(0,1,2,3)],"stone_light")
    emit(b,"471 stone approach with separately edged paving",ped,"site_path","T471-CAD",walk="support")

    f=FLOORS[1]
    first=27.69
    base=height(ENTRY,first-.05)+.015
    q=MeshBuffer()
    treads=[]
    for i, edge in enumerate((-0.04,.41,.83,1.23)):
        y=first+edge
        end=first+[.41,.83,1.23,3.415][i]
        z=base+(i+1)*(f-base)/4
        widths=(3.46,3.38,3.30,3.23)
        x=widths[i]
        q.box(ENTRY-x,ENTRY+x,y,end,min(15.86,base-.16),z,"stone_light")
        q.box(ENTRY-x,ENTRY+x,y-.018,y+.029,z-.043,z-.003,"stone_dark")
        treads.append((ENTRY,(y+end)/2,z))
    emit(b,"471 connected granite entry treads and deep porch landing",q,"stair","T471-DOOR","photo_estimated",1,"support")

    route=[]
    for x in (-5.61,.28,6.26,12.05,17.66,23.26,29.43,ENTRY):
        y=23.786
        route.append((x,y,height(x,y)+.014))
    for y in (24.45,25.22,26.11,27.04,27.57):
        route.append((ENTRY,y,height(ENTRY,y)+.014))
    route.extend(treads)
    route.extend([(ENTRY,30.94,f),(ENTRY,32.62,f),(ENTRY,35.81,f),(ENTRY,N_ROUTE,f)])
    b.path("L1 approach from west and through the courtyard entrance", "L1", route,.22)

    feet=MeshBuffer()
    for a,c in packet["facades"]["1"]:
        face=Face(a,c)
        intervals=ceil(face.length/.65)
        is_entry=abs(a[1]-31.052)<.02 and abs(c[1]-31.052)<.02 and min(a[0],c[0])<ENTRY<max(a[0],c[0])
        gap=abs(ENTRY-a[0]) if is_entry else -19
        for i in range(intervals):
            l=face.length*i/intervals
            r=face.length*(i+1)/intervals
            if is_entry and r>gap-2.70 and l<gap+2.70: continue
            # A separate formed plinth takes up the difference below the horizontal finished slab.
            outer=[face.p(t,0,-.065) for t in (l,r)]
            lower=[min(f-.072,(height(*p[:2]) or source(*p[:2]) or f)-.061) for p in outer]
            face.prism(feet,[(l,lower[0]),(r,lower[1]),(r,f+.032),(l,f+.032)],-.067,.107,"stone")
    emit(b,"471 continuous grade-dependent building plinth",feet,"foundation","V01/校园显示地形")

    points=((-3.62,7.72),(-3.61,16.15),(8.32,-.45),(36.44,-.45),(50.14,12.3),(51.96,31.0),
            (57.65,39.1),(51.04,47.47),(21.83,47.51),(-.63,38.71),(22.83,30.64),(21.15,17.62))
    contacts=[(x,y,height(x,y)) for x,y in points]
    contacts.extend(treads)
    section=[]
    for j in range(21):
        x=ENTRY
        y=22.1+j*.43
        section.append([x,y,source(x,y),height(x,y)])
    adjust=[]
    for (x,y,z),orig in zip(data["vertices"],data["reference"]):
        adjust.append(z-orig)
    cut=fill=0.
    for i,j,k in data["faces"]:
        a,c,d=[data["vertices"][m] for m in (i,j,k)]
        area=abs((c[0]-a[0])*(d[1]-a[1])-(c[1]-a[1])*(d[0]-a[0]))*.5
        delta=(adjust[i]+adjust[j]+adjust[k])/3
        cut-=area*min(0.,delta)
        fill+=area*max(0.,delta)
    metrics=dict(display_cut_m3=cut,display_fill_m3=fill,maximum_display_cut_m=-min(adjust),maximum_display_fill_m=max(adjust))
    return ([{"id":f"471-physical-site-contact-{i+1:02d}","xyz":b.xyz(t)} for i,t in enumerate(contacts)],
            section,metrics)


def stairs(b,key,n):
    xmin,xmax,ymin,ymax,axes,start=STAIR[key]
    x0,x1,y0,y1=axes
    z0,z1=FLOORS[n],FLOORS[n+1]
    mid=(z0+z1)*.5
    half=.732
    runs=ceil((z1-z0)/.363)
    step=(z1-z0)/(2*runs)
    stride=(x1-x0)/runs
    q=MeshBuffer()
    rail=MeshBuffer()
    coords=[(start,y0,z0)]
    for j in range(runs):
        xa=x0+j*stride
        z=z0+(j+1)*step
        q.box(xa,xa+stride,y0-half,y0+half,z-.193,z,"stone_light")
        q.box(xa+.019,xa+.043,y0-half,y0+half,z-.029,z-.004,"stone_dark")
        coords.append((xa+.51*stride,y0,z))
    q.box(x1,xmax-.052,y0-half,y1+half,mid-.212,mid,"stone_light")
    middle=(x1+xmax-.052)*.5
    coords.extend([(middle,y0,mid),(middle,y1,mid)])
    for j in range(runs):
        xa=x1-(j+1)*stride
        z=mid+(j+1)*step
        q.box(xa,xa+stride,y1-half,y1+half,z-.193,z,"stone_light")
        q.box(xa+stride-.042,xa+stride-.013,y1-half,y1+half,z-.031,z-.006,"stone_dark")
        coords.append((xa+.49*stride,y1,z))
    coords.append((start,y1,z1))
    for y,first,last,low,high in ((y0-half,x0,x1,z0,mid),(y1+half,x1,x0,mid,z1)):
        for i in range(15):
            j=i/14
            x=first+(last-first)*j
            z=low+(high-low)*j
            rail.tube([(x,y,z+.16),(x,y,z+1.04)],.017,"iron",10)
        rail.tube([(first,y,low+1.039),(last,y,high+1.039)],.031,"frame",10)
    basic_rails(rail,(xmax-.068,y0-half),(xmax-.068,y1+half),mid,1.01,.155)
    name=f"471-{key}-{level(n)}-{level(n+1)}"
    emit(b,name+" actual stairs",q,"stair","T471-FAB",n=n,walk="support")
    emit(b,name+" balusters and landing returns",rail,"railing","T471-FAB",n=n,walk="obstacle")
    b.path(name+" walkable treads",level(n+1),coords,.17)
    guard=MeshBuffer()
    for a,c in (((xmin+.039,ymin-.042),(xmax+.043,ymin-.042)),
                ((xmax+.043,ymin-.041),(xmax+.043,ymax+.042)),
                ((xmax+.043,ymax+.042),(xmin+.039,ymax+.042))):
        basic_rails(guard,a,c,z1,height=.99,interval=.173)
    emit(b,name+" upper deck hole guards",guard,"railing","T471-FAB",n=n+1,walk="obstacle")


def build_roofs(b, packet):
    for zone,recs in packet["roofs"].items():
        top=TOP_FLOORS[zone]
        z=FLOORS.get(top+1,CAP)
        deck=MeshBuffer()
        plates(deck,recs["plan"],z,z-.222,"roof")
        emit(b,"471-"+zone+" separate flat roof slab",deck,"roof","T471-AIR","photo_estimated",top)
        q=MeshBuffer()
        for a,c in recs["edge"]:
            face=Face(a,c)
            face.band(q,.011,face.length-.013,z-.144,z+.658,-.069,.182,"stone")
            face.band(q,0,face.length,z+.624,z+.714,-.116,.228,"stone_light")
            face.band(q,.019,face.length-.016,z-.058,z+.019,-.103,.208,"stone_dark")
            for n in range(1,ceil(face.length/2)):
                x=n*face.length/ceil(face.length/2)
                face.band(q,x-.011,x+.011,z+.002,z+.628,-.074,-.066,"joint")
        emit(b,"471-"+zone+" folded parapets and copings",q,"roof_detail","T471-AIR","photo_estimated",top)
        q=MeshBuffer()
        if zone=="south":
            entries=((4.71,5.72,27.30,10.18,.49),(33.06,3.64,47.14,13.01,.85))
        elif zone=="north_high":
            entries=((29.79,32.71,36.99,43.97,.91),(36.95,38.46,55.46,43.64,.47))
        elif zone=="north_low":
            entries=((4.60,36.62,11.48,43.44,.245),(15.66,39.17,22.76,44.79,.343))
        else:
            entries=((41.46,20.18,46.71,28.12,.23),)
        for a,c,d,e,h in entries:
            q.box(a,d,c,e,z-.016,z+h,"roof")
            q.box(a-.135,d+.136,c-.128,e+.129,z+h-.049,z+h+.085,"stone_light")
            for j in range(2):
                x=a+(d-a)*(.29+j*.46)
                q.circle(x,c+.62,z+h+.045,z+h+.334,.154,"frame",18)
                q.circle(x,c+.62,z+h+.303,z+h+.372,.206,"metal",20)
        emit(b,"471-"+zone+" raised surface and roof service units",q,"roof_equipment","T471-AIR","photo_estimated",top)


def main():
    campus=json.loads((ROOT/"campus_input.json").read_text(encoding="utf-8-sig"))
    with gzip.open(ROOT/"derived_269.json.gz","rt",encoding="utf8") as f:
        packet=json.load(f)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name="南校园 471 栋测试大楼"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.
    b=Builder(scene,campus,{"transformation":TRANSFORM},materials("campus-471"))
    contacts,sections,grade=site_and_steps(b,packet)
    for n,z in FLOORS.items():
        q=MeshBuffer()
        plates(q,packet["slabs"][str(n)],z,z-.215,"floor")
        key=f"471-{level(n)} structural deck with real stair openings"
        emit(b,key,q,"floor","T471-CAD",n=n,walk="support")
        b.control(key,1)
        b.records["levels"].append({"id":level(n),"floor_z_m":z,"state":"inferred"})
        if n<6:
            stairs(b,"south",n)
        if n<5:
            stairs(b,"north",n)
    build_shell(b,packet)
    build_roofs(b,packet)
    build_rooms(b)
    b.control("471-court-entry-safety-glass-with-open-paired-leaves",3)
    clean={key:campus[key] for key in ("part_id","entity_id","geometry_revision","coordinates")}
    clean.update(b.records)
    clean.update(site_contacts=contacts,collection="Campus_Model",scene=scene.name,display_name="471 栋 测试大楼",
                 campus_building_number="471",frozen_outline=campus["frozen_plan"],display_revision="IARC471-R01",
                 model_transform=TRANSFORM,site_section=sections,contact_grade=grade,outline_comparison=packet["shape"])
    (ROOT/"model.json").write_text(json.dumps(clean,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)


if __name__=="__main__":
    main()
