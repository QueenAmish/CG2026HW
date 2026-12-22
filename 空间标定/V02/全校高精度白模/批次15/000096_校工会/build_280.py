"""Evidence-indexed, editable two-storey display model for campus union 280."""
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
from metric_geometry import Builder, Face, MeshBuffer, Port, materials
from lodge_envelope import entrance, foundation, main_roof, walls

LEVEL_STEP = 3.55
SHOW_FIRST_FLOOR_RISE = .86
HALL_Y0=4.10
HALL_Y1=6.04
CORE_X0=14.25
CORE_X1=17.91
STAIR_Y0=6.49
STAIR_YN=9.58
SRC="UN280-BUILD"
SITE="UN280-GROUND"
USE="UN280-USE"
OFFICES=(
    [(.32,5.83,"档案与报账","archive"),(5.95,11.95,"教职工权益咨询","meeting"),(12.08,17.88,"综合办公室","office")],
    [(.32,5.83,"资料整理与工会工作站","office"),(5.95,11.95,"小型工作会议室","meeting"),(12.08,17.88,"活动资料与策划","archive")],
)


def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def put(b,name,q,role,level="",walk=None,room=None,source=SRC):
    return b.emit(name,name,q,role,(source,),"inferred",level,walk,room)


def box(b,name,extents,material,role,level="",walk=None,room=None):
    q=MeshBuffer()
    q.box(*extents,material)
    return put(b,name,q,role,level,walk,room)


def frame_from(ring):
    origin=ring[3]
    dx=ring[2][0]-origin[0]
    dy=ring[2][1]-origin[1]
    L=math.hypot(dx,dy)
    return L,math.dist(origin,ring[0]),{"translation":origin,"u":[dx/L,dy/L],"v":[-dy/L,dx/L]}


def interior_door(b,key,x0,x1,y,z,lv,face_north):
    f=Face((x0,y),(x1,y)) if face_north else Face((x1,y),(x0,y))
    length=f.length
    center=length/2
    a0=center-.58
    a1=center+.58
    wall=f.wall(z,z+LEVEL_STEP,.145,[Port(a0,a1,z,z+2.18)])
    put(b,key+"-hall-wall",wall,"wall",lv,"obstacle")
    trim=MeshBuffer()
    for s in (a0+.017,a1-.071):
        f.band(trim,s,s+.047,z+.006,z+2.183,-.035,.19,"frame")
    f.band(trim,a0,a1,z+2.128,z+2.182,-.035,.191,"frame")
    f.band(trim,a0+.05,a0+.109,z+.025,z+2.11,.17,1.04,"stone_dark")
    f.band(trim,a0+.024,a0+.133,z+.99,z+1.034,.91,.98,"iron")
    put(b,key+"-door-leaf-and-jamb",trim,"door",lv,"obstacle")
    return (x0+x1)/2


def stool(buf,x,y,z,width=.47):
    buf.cushion(x,y,z+.415,z+.48,width,.48,.066,"fabric")
    for dx in (-.169,.169):
        for dy in (-.176,.176):
            buf.tube([(x+dx*1.08,y+dy*1.10,z+.008),(x+dx,y+dy,z+.436)],.020,"iron",8)
    buf.box(x-width*.46,x+width*.46,y-.246,y-.21,z+.57,z+.83,"lining")
    for dx in (-.16,.16):
        buf.tube([(x+dx,y-.172,z+.424),(x+dx,y-.232,z+.80)],.020,"iron",9)


def furniture(b,key,lv,kind,a,c,d,e,z,north):
    q=MeshBuffer()
    y=e-1.15 if north else d+1.15
    x=(a+c)/2
    length=min(c-a-.63,3.78 if kind=="meeting" else 2.55)
    xa,xb=x-length/2,x+length/2
    if kind=="archive":
        count=2 if c-a<6.40 else 3
        for i in range(count):
            xx=a+.66+i*1.12
            yy=y
            q.box(xx-.40,xx+.40,yy-.26,yy+.26,z+.018,z+.102,"lining")
            for side in (xx-.42,xx+.39):
                q.box(side,side+.035,yy-.254,yy+.257,z+.06,z+1.98,"post")
            q.box(xx-.41,xx+.43,yy+.22,yy+.254,z+.06,z+1.98,"lining")
            for tier in range(5):
                cut=z+.125+.365*tier
                q.box(xx-.41,xx+.43,yy-.257,yy+.245,cut,cut+.037,"ivory")
                for k in range(3):
                    l=xx-.35+k*.255
                    q.box(l,l+.21,yy-.184,yy+.18,cut+.037,cut+.229,"lining")
                    q.box(l+.038,l+.172,yy-.194,yy-.181,cut+.129,cut+.16,"stone_light")
        q.box(xb-.78,xb+.05,y-.32,y+.35,z+.04,z+.78,"equipment")
    else:
        q.box(xa,xb,y-.41,y+.41,z+.719,z+.789,"stone_light")
        for p in (xa+.069,xb-.125):
            for ys in (y-.335,y+.28):
                q.box(p,p+.055,ys,ys+.056,z+.01,z+.733,"frame")
        q.box(xa+.02,xb-.02,y+.355,y+.384,z+.595,z+.733,"lining")
        if kind=="meeting":
            # Six seats around a real briefing table and a usable clear aisle.
            for dx in (-.89,0,.89):
                stool(q,x+dx,y-.71,z)
                stool(q,x+dx,y+.71,z)
            for dx in (-.81,0,.81):
                q.box(x+dx-.111,x+dx+.111,y-.10,y+.10,z+.79,z+.822,"ivory")
            yy=e-.17 if north else d+.17
            roller=z+2.65
            q.tube([(x-1.11,yy,roller),(x+1.11,yy,roller)],.045,"frame",14)
            q.box(x-1.012,x+1.012,yy-.011,yy+.011,z+1.16,roller-.016,"ivory")
            q.tube([(x-1.033,yy,z+1.16),(x+1.033,yy,z+1.16)],.022,"frame",10)
            wall=e+.028 if north else d-.028
            for p in (x-.87,x+.87):
                q.box(p-.065,p+.065,wall-.045,wall+.045,roller-.096,roller+.098,"frame")
                q.box(p-.032,p+.032,min(yy,wall),max(yy,wall),roller-.006,roller+.048,"post")
        else:
            stool(q,x,y+(.72 if not north else -.72),z)
            q.box(x-.23,x+.23,y-.14,y+.11,z+.793,z+.86,"frame")
            q.box(x-.31,x+.31,y-.071,y+.007,z+.948,z+1.353,"equipment")
            q.box(x-.273,x+.273,y-.077,y+.013,z+.984,z+1.314,"glass_mid")
            q.box(xb-.49,xb-.063,y-.357,y+.351,z+.021,z+.676,"lining")
            for k in range(3):
                q.box(xb-.392,xb-.189,y+.351,y+.372,z+.17+k*.16,z+.195+k*.16,"frame")
    put(b,key+"-editable-furnishings",q,"furniture",lv,"obstacle",key,USE)
    lights=MeshBuffer()
    for xx in (x-1.03,x+1.03):
        yy=(d+e)/2
        lights.box(xx-.54,xx+.54,yy-.123,yy+.123,z+LEVEL_STEP-.435,z+LEVEL_STEP-.38,"light")
        lights.box(xx-.058,xx+.058,yy-.082,yy+.082,z+LEVEL_STEP-.38,z+LEVEL_STEP-.22,"frame")
    put(b,key+"-ceiling-fitting",lights,"lighting",lv)


def room(b,lv,key,label,kind,a,c,north,z,W):
    d,e=(HALL_Y1+.145,W-.275) if north else (.275,HALL_Y0-.145)
    y=HALL_Y1 if north else HALL_Y0
    b.room(key,lv,label,kind,(a,c,d,e))
    x=interior_door(b,key,a,c,y,z,lv,north)
    if c<17.85:
        box(b,key+"-partition",(c,c+.118,d,e,z,z+LEVEL_STEP),"plaster","wall",lv,"obstacle")
    furniture(b,key,lv,kind,a,c,d,e,z,north)
    b.path(key+"-room-approach",lv,[(x,5.05,z),(x,y,z),(x,y+(.62 if north else -.62),z)],.168)


def floor_slab(b,L,W,z,level):
    q=MeshBuffer()
    if level=="L1":
        q.box(0,L,0,W,z-.32,z,"floor")
    else:
        q.box(0,CORE_X0,0,W,z-.23,z,"floor")
        q.box(CORE_X0,CORE_X1,0,STAIR_Y0-.08,z-.23,z,"floor")
        q.box(CORE_X0,CORE_X1,STAIR_YN+.03,W,z-.23,z,"floor")
        q.box(CORE_X1,L,0,W,z-.23,z,"floor")
    put(b,level+"-floor",q,"floor",level,"support")


def stairs(b,z):
    run=MeshBuffer()
    metal=MeshBuffer()
    mid=(CORE_X0+CORE_X1)/2
    tracks=((CORE_X0+.14,mid-.105),(mid+.105,CORE_X1-.11))
    step=.242
    n=10
    end=STAIR_Y0+n*step
    for i in range(n):
        y=STAIR_Y0+i*step
        for j,(a,c) in enumerate(tracks):
            height=z+LEVEL_STEP*((i+1)/(2*n) if j==0 else 1-i/(2*n))
            run.box(a,c,y,y+step,z-.12 if j==0 else z+LEVEL_STEP*.5-.19,height,"stone_light")
    run.box(CORE_X0+.08,CORE_X1-.07,end,STAIR_YN,z+LEVEL_STEP*.5-.183,z+LEVEL_STEP*.5,"stone_light")
    put(b,"L1-stairs-paired-concrete-flight",run,"stair","L1","support")
    for j,(a,c) in enumerate(tracks):
        rail_x=c-.009 if j==0 else a+.009
        knots=[]
        for i in range(n):
            y=STAIR_Y0+(i+.55)*step
            h=z+LEVEL_STEP*((i+1)/(2*n) if j==0 else 1-i/(2*n))
            knots.append((rail_x,y,h+.88))
            if i%2==0 or i==n-1:
                metal.lathe(rail_x,y,[(h,.037),(h+.045,.033),(h+.89,.028)],"iron",12)
        metal.tube(knots,.03,"frame",12)
    for y in [end+.12,STAIR_YN-.08]:
        for x in (CORE_X0+.12,CORE_X1-.13):
            q=z+LEVEL_STEP*.5
            metal.lathe(x,y,[(q,.038),(q+.88,.024)],"iron",12)
    metal.tube([(CORE_X0+.12,STAIR_YN-.08,z+LEVEL_STEP*.5+.88),(CORE_X1-.13,STAIR_YN-.08,z+LEVEL_STEP*.5+.88)],.03,"frame",12)
    put(b,"L1-stair-steel-railing",metal,"railing","L1","obstacle")
    f,g=((lo+hi)/2 for lo,hi in tracks)
    b.path("stairs-L1-L2","L1",[(f,5.2,z),(f,STAIR_Y0-.19,z)]+
           [(f,STAIR_Y0+(i+.5)*step,z+LEVEL_STEP*(i+1)/(2*n)) for i in range(n)]+
           [(f,end+.315,z+LEVEL_STEP*.5),(g,end+.315,z+LEVEL_STEP*.5)]+
           [(g,STAIR_Y0+(i+.5)*step,z+LEVEL_STEP*(1-i/(2*n))) for i in range(n-1,-1,-1)]+
           [(g,STAIR_Y0-.18,z+LEVEL_STEP),(g,5.2,z+LEVEL_STEP)],.152)


def site(b,L,W,z):
    with gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf8") as f:
        raw=json.load(f)
    native=BVHTree.FromPolygons([Vector(p) for p in raw["vertices"]],raw["faces"])
    def native_z(x,y):
        hit=native.ray_cast(Vector(b.xyz((x,y,47))),Vector((0,0,-1)),70)[0]
        return z-.08 if hit is None else hit.z
    def h(x,y):
        d=math.hypot(max(-x,0,x-L),max(-y,0,y-W))
        u=min(1,d/2.63)
        u=u*u*(3-2*u)
        return (z-.085)*(1-u)+native_z(x,y)*u
    nx,ny=51,43
    xx=[-5+(L+10)*k/nx for k in range(nx+1)]
    yy=[-5+(W+15)*k/ny for k in range(ny+1)]
    mesh=MeshBuffer()
    faces=[]
    for j in range(ny):
        for i in range(nx):
            k=j*(nx+1)+i
            faces.extend([(k,k+1,k+nx+2),(k,k+nx+2,k+nx+1)])
    mesh.add([(x,y,h(x,y)) for y in yy for x in xx],faces,"site",True)
    ground=put(b,"smooth-edged-replacement-site",mesh,"site",walk="support",source=SITE)
    ground=BVHTree.FromPolygons([v.co for v in ground.data.vertices],[tuple(t.vertices) for t in ground.data.polygons])
    down=Vector((0,0,-1))
    def probe(x,y):
        hit=ground.ray_cast(Vector(b.xyz((x,y,47))),down,70)[0]
        if hit is None: raise ValueError((x,y))
        return hit.z
    x = L / 2
    first = z + SHOW_FIRST_FLOOR_RISE
    landing_edge = W + 1.85
    depth = .32
    count = 6
    foot = landing_edge + depth*count
    ground_z = probe(x, foot) + .016
    q = MeshBuffer()
    q.box(x-1.91,x+1.91,W,landing_edge,z-.19,first-.071,"stone")
    q.box(x-1.94,x+1.94,W,landing_edge+.02,first-.071,first,"stone_light")
    tread = []
    for i in range(count):
        y = landing_edge + i*depth
        h = first - (first-ground_z)*(i+1)/(count+1)
        q.box(x-1.28,x+1.28,y,y+depth,z-.25,h,"stone")
        q.box(x-1.31,x+1.31,y,y+depth+.018,h-.065,h,"stone_light")
        for sign in (-1,1):
            ox = x+sign*1.46
            q.box(ox-.16,ox+.16,y,y+depth,z-.21,h+.24,"stone")
            q.box(ox-.181,ox+.181,y,y+depth+.012,h+.18,h+.25,"stone_light")
        tread.append((x,y+depth/2,h))
    put(b,"historic-north-entry-stairs-and-stone-landing",q,"stair","L1","support",source="UN280-ARCHIVE")
    stair=BVHTree.FromPolygons([Vector(b.xyz(p)) for p in q.vertices],q.faces)
    def support(x,y):
        h=stair.ray_cast(Vector(b.xyz((x,y,47))),down,70)[0]
        return h.z if h else probe(x,y)
    stops=[(9.155,16.786,probe(9.155,16.786))]
    for y in (16.45,16.14,15.75,15.25,14.76,14.29,foot+.065):
        stops.append((x,y,support(x,y)))
    stops.extend(reversed(tread))
    for y in (landing_edge-.11,W+.80,W+.16,W-.24,8.74,5.05):
        stops.append((x,y,first))
    b.path("康乐路及有台阶的主入口", "L1",stops,.175)
    points=[("west",-.19,W*.43),("east",L+.19,W*.58),("south",L*.40,-.17),("north",L*.72,W+.17),
            ("north-entry-landing",x,W+.24),("north-entry-bottom",x,foot+.065),
            ("campus-path",9.155,16.786)]
    return [{"id":key,"xyz":b.xyz((a,c,support(a,c)))} for key,a,c in points]


def create():
    campus=read(ROOT/"campus_input.json")
    L,W,t=frame_from(campus["frozen_plan"]["coordinates"][0])
    ground=campus["display_ground_contact_range_m"][0]
    z0=ground+SHOW_FIRST_FLOOR_RISE
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.name="南校园 · 280 栋麻金墨屋二号／校工会"
    sc.unit_settings.system="METRIC"
    sc.unit_settings.scale_length=1.
    b=Builder(sc,campus,{"transformation":t},materials())
    contacts=site(b,L,W,ground)
    foundation(b,L,W,z0,ground)
    for i in range(2):
        level=f"L{i+1}"
        z=z0+LEVEL_STEP*i
        b.records["levels"].append({"id":level,"floor_z_m":z,"state":"inferred"})
        floor_slab(b,L,W,z,level)
        walls(b,L,W,z,LEVEL_STEP,level)
        for n,(a,c,label,kind) in enumerate(OFFICES[i],1):
            room(b,level,f"{level}-S{n}",label,kind,a,c,False,z,W)
        for n,(a,c,label,kind) in enumerate([
               (.32,5.40,"会员服务柜台" if i==0 else "资料阅览与备勤","office" if i==0 else "archive"),
               (10.64,14.10,"工会事务工作间" if i==0 else "文化活动联络室","office")
        ],1):
            room(b,level,f"{level}-N{n}",label,kind,a,c,True,z,W)
        if i==1:
            room(b,level,"L2-N3","读书交流空间","meeting",5.55,10.51,True,z,W)
        else:
            # Keep the entry vestibule clear, but give it a staffed counter and information shelves.
            b.room("L1-foyer",level,"工会门厅与服务台","office",(5.55,10.51,HALL_Y1,W-.26))
            q=MeshBuffer()
            q.box(5.86,7.28,7.14,7.81,z+.036,z+.98,"lining")
            q.box(5.83,7.31,7.11,7.86,z+.984,z+1.038,"stone_light")
            q.box(6.08,6.45,7.39,7.52,z+1.04,z+1.12,"post")
            q.box(5.99,6.51,7.43,7.51,z+1.12,z+1.39,"glass_mid")
            put(b,"information-counter",q,"furniture",level,"obstacle","L1-foyer",USE)
        b.path(level+"-east-west-hall",level,[(.80,5.05,z),(L-.82,5.05,z)],.18)
        b.room(level+"-hall",level,"东西向内廊","circulation",(.29,L-.29,HALL_Y0,HALL_Y1))
    stairs(b,z0)
    entrance(b,L,W,z0,LEVEL_STEP)
    main_roof(b,L,W,z0,LEVEL_STEP)
    for a,i in (("L1-floor",0),("historic-double-eaves-hip-and-gable-roof",3),("L2-floor",11),
                ("north-central-porch-tile-and-fascia",1)):
        b.control(a,min(i,len(b.initial_vertices[a])-1))
    data={**{n:campus[n] for n in ("part_id","entity_id","geometry_revision","coordinates")},
          **b.records,"scene":sc.name,"collection":"Campus_Model","name":"280 栋麻金墨屋二号／校工会","display_name":"280 栋麻金墨屋二号",
          "display_revision":"UN280-20261203-02","site_contacts":contacts,"model_transform":t,
          "local_size_m":[L,W],"floor_first_display_m":z0,"surrounding_ground_display_m":ground,
          "source_road":"way/301016547","frozen_plan":campus["frozen_plan"],
          "height_design_m":SHOW_FIRST_FLOOR_RISE+2*LEVEL_STEP+2.72+.865,"physical_storeys_confirmed":None,"north_entrance_state":"inferred"}
    (ROOT/"model.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)


if __name__=="__main__":
    create()

