"""Rebuild the editable metric white model from the frozen 609 work order."""
from pathlib import Path
import gzip
import json
import math
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from envelope_609 import ENTRY_X, L1, L2, TOP, around, bowed_lakeside_window, entry_sign, roof_details
from interior_609 import circulation, define, fit
from metric_geometry import Builder, MeshBuffer, materials
from layout_609 import B1, B2


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def emit(b,key,q,role,group="",level="",source="K609-DESIGN",state="inferred",walk=None):
    return b.emit(key,key,q,role,(source,),state,level,walk,group=group or None)


def slab(b,key,triangles,z,under,role,level="",material="floor"):
    q=MeshBuffer()
    verts=[]
    keys={}
    top=[]
    boundary={}

    def index(p):
        xy=tuple(round(k,8) for k in p)
        if xy not in keys:
            keys[xy]=len(verts)
            verts.append(xy)
        return keys[xy]

    for t in triangles:
        a,c,d=map(index,t)
        x,y,w=verts[a],verts[c],verts[d]
        if (y[0]-x[0])*(w[1]-x[1])-(y[1]-x[1])*(w[0]-x[0])<0:
            c,d=d,c
        for p,q0 in ((a,c),(c,d),(d,a)):
            lookup=tuple(sorted((p,q0)))
            if lookup in boundary:
                del boundary[lookup]
            else:
                boundary[lookup]=(p,q0)
        top.append((a,c,d))
    n=len(verts)
    faces=top+[tuple(i+n for i in reversed(f)) for f in top]
    faces.extend((j,i,i+n,j+n) for i,j in boundary.values())
    q.add([(x,y,h) for h in (z,under) for x,y in verts],faces,material)
    return emit(b,key,q,role,level=level,walk="support" if level else None)


def relief_supports(b):
    base=MeshBuffer()
    for x,y in ((2.14,13.27),(7.10,13.20),(12.08,13.20),(17.05,13.16),(22.10,13.16),
                 (3.6,9.24),(11.62,9.24),(20.23,9.24)):
        base.box(x-.237,x+.237,y-.235,y+.235,11.33,B1-.318,"stone")
        base.box(x-.273,x+.273,y-.257,y+.257,B1-.508,B1-.318,"stone_light")
    base.box(.05,24.45,13.95,14.045,B1-.319,B1-.189,"stone")
    base.box(.26,28.93,.12,7.94,12.12,B1-.32,"mortar")
    base.box(24.38,28.94,7.89,13.60,12.11,B1-.32,"mortar")
    base.box(29.10,56.969,-4.77,28.59,12.53,B1-.32,"mortar")
    emit(b,"bank-raised-deck-and-real-column-supports",base,"foundation",source="K609-LAKE-2026",
         state="observed_tier_display_dims_inferred")
    # A removable bank footing meets the clipped visual lake edge. Its absolute
    # elevation is a display choice; it supplies support rather than inventing piers in midair.
    bank=MeshBuffer()
    stations=((.02,16.17),(5.8,15.98),(11.6,15.78),(17.4,15.57),(23.88,15.48))
    rows=[]
    for x,shore in stations:
        rows.append(((x,8.76,12.55),(x,11.21,11.77),(x,13.64,11.65),
                     (x,shore,11.58),(x,shore,11.16),(x,8.76,11.17)))
    points=[p for row in rows for p in row]
    edges=[]
    for i in range(len(rows)-1):
        edges.extend((6*i+j, 6*i+(j+1)%6, 6*(i+1)+(j+1)%6, 6*(i+1)+j) for j in range(6))
    edges.extend((tuple(reversed(range(6))),tuple(range(len(points)-6,len(points)))))
    bank.add(points,edges,"edge")
    emit(b,"shore-side-continuous-display-bank-under-column-feet",bank,"site_detail",
         source="K609-TERRAIN",state="inferred")


def land(b,g):
    cut=MeshBuffer()
    anchor={}
    points=[]
    faces=[]
    for tri in g["terrain_triangles"]:
        face=[]
        for x,y,z in tri:
            # Transition from frozen land to the photographed raised lake-side sill.
            # This very local landscaping value is separate from the frozen terrain.
            fade=max(0., min((x+.6)/2.1, (25.2-x)/2.3, (y-10.8)/3.3, (19.6-y)/3.1, 1.))
            zz=z-.64*fade
            key=(round(x,5),round(y,5),round(zz,5))
            if key not in anchor:
                anchor[key]=len(points)
                points.append((x,y,zz))
            face.append(anchor[key])
        if len(set(face))==3:
            faces.append(tuple(face))
    cut.add(points,faces,"site",True)
    surface=emit(b,"site-local-display-patch-native-fit",cut,"site","Site",source="K609-TERRAIN",walk="support")
    ground=BVHTree.FromPolygons([surface.matrix_world@v.co for v in surface.data.vertices],
                                [tuple(p.vertices) for p in surface.data.polygons])
    if g["lake_reference_triangles"]:
        preview=MeshBuffer()
        for tri in g["lake_reference_triangles"]:
            preview.add([(a,c,11.57) for a,c in tri],[(0,1,2)],"glass_mid")
        layer=bpy.data.collections.new("Water_Reference_Diagnostic")
        b.scene.collection.children.link(layer)
        layer.hide_render=True
        data=bpy.data.meshes.new("冻结园西湖剪裁 · 试显平面")
        data.from_pydata([b.xyz(p) for p in preview.vertices],[],preview.faces)
        data.materials.append(b.materials["glass_mid"])
        obj=bpy.data.objects.new("园西湖边界 · 试显高程",data)
        layer.objects.link(obj)
        obj["role"]="diagnostic_water_clip"
        obj["source_way"]="way/300917761"
        obj["true_water_level_m"]="unknown"
    down=Vector((0,0,-1))

    def probe(x,y):
        loc=ground.ray_cast(Vector(b.xyz((x,y,37))),down,33)[0]
        if loc is None:
            raise ValueError(f"Local ground not found at {x:.3f} {y:.3f}")
        return loc.z

    # The route follows the measured road axis up to an independently designed apron.
    a,c=next((p,q) for p,q in zip(g["road"],g["road"][1:]) if p[0]<ENTRY_X<q[0])
    y_road=a[1]+(c[1]-a[1])*(ENTRY_X-a[0])/(c[0]-a[0])
    y_start=y_road+1.29
    y_last=-5.03
    origin_h=probe(ENTRY_X,y_start)+.027
    apron=MeshBuffer()
    tread=MeshBuffer()
    treads=35
    lane=[]
    for i in range(treads+1):
      fraction=i/treads
      y=y_start+(y_last-y_start)*fraction
      h=origin_h+(B1-origin_h)*(fraction*fraction*(3-2*fraction))
      lane.append((y,h))
    corners=[(ENTRY_X+side*1.677,y,z) for y,z in lane for side in (-1,1)]
    apron.add(corners,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(treads)],"walk")
    lane_ground=BVHTree.FromPolygons([Vector(b.xyz(a)) for a in apron.vertices],apron.faces)
    for k in range(-2,3):
        x=ENTRY_X+k*.644
        band=[(x,y,z+.003) for y,z in lane]
        tread.tube(band,.006,"edge",6,False)
    for i in range(treads-1):
        y,z=lane[i]
        tread.tube([(ENTRY_X-1.66,y,z+.004),(ENTRY_X+1.66,y,z+.004)],.006,"edge",6,False)
    emit(b,"road-entry-apron-display-grade",apron,"site","Site",source="K609-TERRAIN",walk="support")
    emit(b,"front-apron-real-paving-joints",tread,"site_detail","Site",source="K609-TERRAIN")
    entry=MeshBuffer()
    entry.box(ENTRY_X-3.18,ENTRY_X+3.18,-6.87,-4.88,B1+3.23,B1+3.44,"stone")
    entry.box(ENTRY_X-3.23,ENTRY_X+3.23,-6.94,-4.85,B1+3.39,B1+3.58,"roof")
    entry.box(ENTRY_X-2.48,ENTRY_X+2.48,-6.91,-6.70,B1+3.28,B1+3.55,"stone_light")
    for x in (ENTRY_X-2.51,ENTRY_X+2.51):
        entry.box(x-.174,x+.174,-6.64,-6.31,B1,B1+.144,"stone_dark")
        entry.box(x-.112,x+.112,-6.58,-6.36,B1+.144,B1+3.259,"post")
        entry.box(x-.154,x+.154,-6.616,-6.321,B1+3.16,B1+3.257,"lining")
    for x in (ENTRY_X-1.98,ENTRY_X+1.98):
        entry.circle(x,-6.21,B1+3.186,B1+3.228,.104,"light",22)
    # The entry floor and canopy are distinct walk roles.
    platform=MeshBuffer()
    platform.box(ENTRY_X-3.68,ENTRY_X+3.68,-6.95,-4.52,B1-.289,B1+.003,"floor")
    emit(b,"south-primary-canopy-and-posts",entry,"canopy",level=L1,walk="obstacle")
    emit(b,"south-primary-paved-landing",platform,"threshold",level=L1,walk="support")

    def road_entry_height(x,y):
        if y>-6.927:
            return B1+.003
        point=lane_ground.ray_cast(Vector(b.xyz((x,y,37))),down,33)[0]
        return point.z if point is not None else probe(x,y)

    stops=[(ENTRY_X,y_road,probe(ENTRY_X,y_road))]
    stops.extend((ENTRY_X,y,road_entry_height(ENTRY_X,y)) for y in
                 (y_start+.09,-16.61,-15.02,-13.45,-11.68,-10.147,-8.5,-7.22,-6.77,-5.52))
    stops.extend([(ENTRY_X,-4.52,B1),(ENTRY_X,-2.55,B1),(ENTRY_X,1.34,B1)])
    b.path("public-campus-road-to-ground-floor",L1,stops,.195)
    checks=[{"id":"road-reference","xyz":b.xyz(stops[0])}]
    checks += [{"id":"main-entry-porch","xyz":b.xyz((ENTRY_X,-6.30,B1+.003))}]
    for j,(x,y) in enumerate(((56.85,-5.23),(1.8,-.275),(57.39,11.54),(18.1,14.84),(38.55,29.30))):
        checks.append({"id":f"adjacent-site-support-{j+1}","xyz":b.xyz((x,y,probe(x,y)))})
    return checks


def stairs(b):
    s, rail = MeshBuffer(),MeshBuffer()
    low, wide=50.94,53.40
    spacing=.3645
    y0=9.34
    y1=y0+10*spacing
    height=B2-B1
    runs=[(50.07,51.81),(52.52,54.28)]
    for i in range(10):
        y=y0+i*spacing
        for j,(a,c) in enumerate(runs):
            top=B1+height*((i+1)/20 if j==0 else 1-i/20)
            s.box(a,c,y,y+spacing,top-.178,top,"floor")
            s.box(a-.009,c+.008,y-.019,y+.040,top-.038,top+.004,"stone_light")
            x=c-.033 if j==0 else a+.033
            if i%2==0 or i==9:
                rail.tube([(x,y+.20,top),(x,y+.20,top+.927)],.025,"iron",10)
            if i:
                prev=B1+height*(i/20 if j==0 else 1-(i-1)/20)
                rail.tube([(x,y-.165,prev+.927),(x,y+.20,top+.927)],.031,"frame",10)
    mid=B1+height*.5
    s.box(50.07,54.28,y1,15.04,mid-.20,mid,"floor")
    for x in (50.07,54.24):
        rail.tube([(x,y1+.14,mid),(x,y1+.14,mid+.928)],.026,"iron",10)
        rail.tube([(x,14.92,mid),(x,14.92,mid+.928)],.026,"iron",10)
        rail.tube([(x,y1+.14,mid+.928),(x,14.92,mid+.928)],.034,"frame",10)
    rail.tube([(50.070,14.92,mid+.932),(54.24,14.92,mid+.932)],.033,"frame",10)
    emit(b,"paired-interior-stair-and-landings",s,"stair",level=L1,walk="support")
    emit(b,"stair-handrail-posts-and-end-returns",rail,"railing",level=L1,walk="obstacle")
    points=[(low,7.22,B1),(low,y0-.088,B1)]
    points.extend((low,y0+(i+.55)*spacing,B1+height*(i+1)/20) for i in range(10))
    points.extend([(low,y1+.45,mid),(wide,y1+.45,mid)])
    points.extend((wide,y0+(i+.55)*spacing,B1+height*(1-i/20)) for i in range(9,-1,-1))
    points.extend([(wide,y0-.14,B2),(wide,7.57,B2),(51.2,7.57,B2)])
    b.path("paired-flight-open-to-both-levels",L1,points,.154)
    b.path("ground-hall-to-interior-stair",L1,[(ENTRY_X,6.64,B1),(49.11,7.22,B1),(low,7.22,B1)],.17)


def create():
    campus=read(ROOT/"campus_input.json")
    with gzip.open(ROOT/"geometry_609.json.gz","rt",encoding="utf8") as f:
        g=json.load(f)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.name="南校园 · 609 栋康乐园餐厅"
    sc.unit_settings.system="METRIC"
    sc.unit_settings.scale_length=1
    b=Builder(sc,campus,{"transformation":g["frame"]},materials())
    this_site=land(b,g)
    relief_supports(b)
    for name,profile,value,label in (("floor-L1",0,B1,L1),("floor-L2",1,B2,L2)):
        slab(b,name,g["slabs"][profile],value,value-.319,"floor",label)
        b.records["levels"].append({"id":label,"floor_z_m":value,"state":"inferred"})
    slab(b,"roof-deck-with-two-dining-wings",g["slabs"][0],TOP,TOP-.206,"roof",material="roof")
    around(b,g["ring"])
    bowed_lakeside_window(b)
    roof_details(b,g["ring"])
    entry_sign(b)
    define(b)
    fit(b)
    circulation(b)
    stairs(b)
    for key,n in (("floor-L1",0),("floor-L2",3),("roof-deck-with-two-dining-wings",3),
                  ("lake-visible-ac-cassettes-grilles-and-wall-lines",1)):
        b.control(key,n)
    m={**{n:campus[n] for n in ("part_id","entity_id","geometry_revision","coordinates")},
       **b.records,"collection":"Campus_Model","scene":sc.name,"name":"康乐园餐厅","display_name":"609 栋康乐园餐厅",
       "site_contacts":this_site,"display_revision":"B16-K609-R01",
       "frozen_plan":campus["frozen_plan"],"model_transform":g["frame"],
       "building_plan_area_m2":g["frozen_plan_area_m2"],
       "undercroft_local_mask_m2":g["undercroft_mask_m2"],
       "existing_west_wing_floors_documented":2,
       "scope":"两层显示模型与可辨临水基部，实际台地高程及现代加装电梯与整体高度待核实。"}
    (ROOT/"model.json").write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)


if __name__=="__main__":
    create()
