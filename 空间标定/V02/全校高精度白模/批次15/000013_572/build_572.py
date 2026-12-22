"""Rebuild the editable 572 white model against frozen V01 campus coordinates."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from geometry_572 import Mesh, Opening, Wall, materials
from fitout_572 import furnish
from site_572 import build_site

FROZEN="B572-FROZEN"
ROOF="B572-ROOF"
PORCH="B572-PORCH"
VIDEO_SOUTH="B572-D21"
VIDEO_ROOF="B572-D23"
VIDEO_NORTH="B572-D24"
NUMBERS="B572-NUMBERS"
DESIGN="B572-FITOUT"
FIRST=13.970
PITCH=3.120
WIDTH=44.665
BACK=20.40
COURT=10.184
WEST=11.03
EAST=34.62
SOUTH_W=.20
SOUTH_E=-.475
HALL_START=13.45
HALL_END=15.67
HALL=14.63
DOORS=(19.03,26.60)
PORCH_LEFT=18.06
PORCH_RIGHT=27.61
PORCH_BACK=11.94
ENTRY=22.76
CORE_S=8.90
CORE_N=HALL_START
CORES=((6.65,10.09),(34.72,38.16))
OUTLINE=[(0.,BACK),(0.,SOUTH_W),(WEST,SOUTH_W),(WEST,COURT),(EAST,COURT),
         (EAST,SOUTH_E),(WIDTH,SOUTH_E),(WIDTH,BACK)]
WALL_DEPTH=.29
FACADE_DATA=(
    ("west",(2.25,5.35,8.45,11.46,14.63,17.80),1.73),
    ("west-end",(2.04,5.49,8.96),1.81),
    ("court-west",(1.66,4.60,7.82),1.54),
    ("court-front",(2.39,5.03,8.20,11.69,15.13,17.97,21.33),1.70),
    ("court-east",(1.92,5.17,8.44),1.61),
    ("east-end",(1.84,5.03,8.23),1.80),
    ("east",(2.21,5.40,8.64,11.64,14.68,18.10),1.69),
    ("north",tuple(2.04+3.12*i for i in range(14)),1.82),
)


def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def alignment(campus):
    ring=campus["frozen_plan"]["coordinates"][0]
    a,b=ring[0],ring[-2]
    length=math.dist(a,b)
    ux,uy=(b[0]-a[0])/length,(b[1]-a[1])/length
    vx,vy=-uy,ux
    return {"u":[ux,uy],"v":[vx,vy],"translation":[a[0]-BACK*vx,a[1]-BACK*vy]}


class Model:
    def __init__(self,scene,campus,frame):
        self.scene=scene
        self.campus=campus
        self.frame=frame
        self.mat=materials()
        self.root=bpy.data.collections.new("Campus_Model")
        scene.collection.children.link(self.root)
        self.groups={}
        self.meshes={}
        self.design_points={}
        self.rooms={}
        self.paths=[]
        self.levels=[]
        self.controls=[]

    def world(self,local):
        x,y,z=local
        u,v,a=(self.frame[key] for key in ("u","v","translation"))
        return (a[0]+x*u[0]+y*v[0],a[1]+x*u[1]+y*v[1],z)

    def group(self,name):
        if name not in self.groups:
            self.groups[name]=bpy.data.collections.new(name)
            self.root.children.link(self.groups[name])
        return self.groups[name]

    def emit(self,key,buffer,role,level="",source=DESIGN,state="inferred",walk=None,room=None,group=None):
        if key in self.meshes or not buffer.faces:
            raise ValueError(f"missing or duplicate geometry: {key}")
        world=[self.world(vertex) for vertex in buffer.vertices]
        self.design_points[key]=world[:8]
        mesh=bpy.data.meshes.new(key)
        mesh.from_pydata(world,[],buffer.faces)
        palette={}
        for tag in dict.fromkeys(buffer.tags):
            palette[tag]=len(mesh.materials)
            mesh.materials.append(self.mat[tag])
        for face,tag,smooth in zip(mesh.polygons,buffer.tags,buffer.smooth,strict=True):
            face.material_index=palette[tag]
            face.use_smooth=smooth
        mesh.update()
        obj=bpy.data.objects.new(key,mesh)
        self.group(group or (level+" · 572" if level else "572 · 建筑外构造")).objects.link(obj)
        obj["component_id"]=key
        for field in ("part_id","entity_id","geometry_revision"):
            obj[field]=self.campus[field]
        obj["role"]=role
        obj["model_level"]=level
        obj["evidence_state"]=state
        obj["source_ids_json"]=json.dumps([source] if isinstance(source,str) else source,ensure_ascii=False)
        if walk:
            obj["walk_role"]=walk
        if room:
            obj["room_id"]=room
            self.rooms[room]["fixture_ids"].append(key)
        self.meshes[key]=obj
        return obj

    def box(self,key,bounds,material,role,level="",source=DESIGN,state="inferred",walk=None,room=None):
        solid=Mesh()
        solid.box(*bounds,material)
        return self.emit(key,solid,role,level,source,state,walk,room)

    def room(self,key,level,name,use,style,bounds,access,state="inferred"):
        self.rooms[key]={"id":key,"level":level,"name":name,"use":use,"style":style,
                         "bounds":bounds,"access":access,"state":state,"fixture_ids":[]}
        return self.rooms[key]

    def path(self,name,level,stations,radius=.17):
        self.paths.append({"id":name,"level":level,"points":[self.world(v) for v in stations],
                           "clearance_m":radius})

    def control(self,key,index):
        self.controls.append({"component_id":key,"vertex_index":index,
                              "expected_xyz":self.design_points[key][index]})


def panel_wall(model,key,face,z,level,apertures,source=DESIGN,state="inferred",depth=WALL_DEPTH,
               short_windows_are_observed=False):
    model.emit(key,face.body(z,z+PITCH,depth,apertures),"wall",level,source,state,"obstacle")
    for j,item in enumerate(apertures,1):
        if item.door:
            portal(model,key+f"-door-{j:02d}",face,item,level,source,state,depth)
        else:
            observed=short_windows_are_observed and item.end-item.start<.65
            window(model,key+f"-window-{j:02d}",face,item,level,
                   VIDEO_NORTH if observed else source,"photo_estimated" if observed else state)


def window(model,key,face,port,level,source,state):
    a,b,low,high=port.start,port.end,port.bottom,port.top
    q=Mesh()
    for x in (a,a+(b-a)*.50,b-.047):
        face.box(q,x,x+.047,low,high,.043,.097,"frame")
    for h in (low,low+(high-low)*.68,high-.042):
        face.box(q,a+.047,b-.047,h,h+.042,.045,.100,"frame")
    face.box(q,a-.081,b+.081,low-.085,low-.010,-.118,.264,"stone_light")
    face.box(q,a-.065,b+.065,high+.028,high+.075,-.059,.019,"stone_light")
    model.emit(key+"-frame-and-reveals",q,"window_frame",level,source,state,"obstacle")
    pane=Mesh()
    face.box(pane,a+.047,b-.047,low+.042,high-.042,.064,.077,"glass")
    model.emit(key+"-pane",pane,"window",level,source,state,"obstacle")
    if level!="L1":
        return
    grill=Mesh()
    grille_bays=6 if b-a>.85 else 4
    for i in range(1,grille_bays):
        x=a+(b-a)*i/grille_bays
        face.pipe(grill,[(x,low+.052),(x,high-.057)],-.027,.010)
    for h in (low+.28,high-.34):
        face.pipe(grill,[(a+.033,h),(b-.033,h)],-.027,.011)
    if source==PORCH and b-a>.85:
        for x in (a+(b-a)*.25,a+(b-a)*.75):
            for floor,head in ((low+.080,low+.638),(low+.689,high-.071)):
                radius=.098
                bottom=[(x+radius*math.cos(math.pi+j*math.pi/5),
                         floor+radius+radius*math.sin(math.pi+j*math.pi/5)) for j in range(6)]
                top=[(x+radius*math.cos(j*math.pi/5),
                      head-radius+radius*math.sin(j*math.pi/5)) for j in range(6)]
                face.pipe(grill,[*bottom,*top,bottom[0]],-.048,.010)
    model.emit(key+"-security-grille",grill,"window_grille",level,source,state,"obstacle")


def portal(model,key,face,port,level,source,state,depth=.14,reverse=False):
    a,b,z,head=port.start,port.end,port.bottom,port.top
    q=Mesh()
    for x0,x1 in ((a,a+.043),(b-.043,b)):
        face.box(q,x0,x1,z+.007,head,-.024,depth+.045,"frame")
    face.box(q,a+.043,b-.043,head-.047,head,-.025,depth+.045,"frame")
    model.emit(key+"-jamb",q,"door_frame",level,source,state,"obstacle")
    parked=Mesh()
    leaf=b-a-.09
    d0,d1=(-leaf+.01,-.003) if reverse else (depth,depth+leaf)
    h0,h1=z+.028,head-.053
    if source==PORCH:
        for low,high in ((d0,d0+.053),(d1-.053,d1)):
            face.box(parked,a+.042,a+.086,h0,h1,low,high,"frame")
        for height,thickness in ((h0,.083),(h0+.49,.049),(h1-.067,.067)):
            face.box(parked,a+.042,a+.086,height,height+thickness,d0+.053,d1-.053,"frame")
        for j in range(1,13):
            xx=d0+.07+(d1-d0-.14)*j/13
            face.box(parked,a+.054,a+.066,h0+.528,h1-.055,xx-.007,xx+.007,"steel")
        for j in range(1,16):
            h=h0+.54+(h1-h0-.61)*j/16
            face.box(parked,a+.049,a+.063,h,h+.012,d0+.063,d1-.063,"steel")
        face.box(parked,a+.057,a+.068,h0+.095,h0+.49,d0+.053,d1-.053,"cover")
    else:
        face.box(parked,a+.042,a+.086,h0,h1,d0,d1,"frame")
        face.box(parked,a+.028,a+.044,h0+.64,h0+1.012,d0+.061,d1-.061,"wood")
    edge=d0+.11 if reverse else d1-.11
    face.box(parked,a+.016,a+.106,z+.964,z+1.019,edge-.030,edge+.033,"steel")
    model.emit(key+"-parked-leaf",parked,"door",level,source,state,"obstacle")


def facade_openings(centers,width,z,base=.84,top=2.54):
    return [Opening(c-width/2,c+width/2,z+base,z+top) for c in centers]


def facades(model,level,z):
    corners=[1,1,1,-1,-1,1,1,1]
    for i,(key,centers,width) in enumerate(FACADE_DATA):
        a,b=OUTLINE[i],OUTLINE[(i+1)%len(OUTLINE)]
        label=level+"-"+key
        if key=="court-front" and level=="L1":
            porch_facade(model,z)
            continue
        if key=="east-end" and level=="L2":
            centers=(2.10,7.88)
            width=2.01
        face=Wall(a,b,(corners[i],corners[(i+1)%len(OUTLINE)]))
        openings=facade_openings(centers,width,z,.94 if "court" in key else .87,2.58)
        north_small=key=="north" and level!="L1"
        if north_small:
            openings=facade_openings((1.27,1.98),.48,z,1.73,2.12)+openings[1:]
        panel_wall(model,label,face,z,level,openings,short_windows_are_observed=north_small)
        belt=Mesh()
        face.box(belt,0,face.length,z+2.995,z+3.069,-.043,.006,"stone_light",True)
        if level=="L1":
            face.box(belt,0,face.length,z+.081,z+.246,-.039,.006,"cover",True)
        model.emit(label+"-concrete-spandrel-rail",belt,"facade_trim",level)
        if z==FIRST:
            sill=Mesh()
            face.box(sill,0,face.length,z-.226,z+.038,-.037,.010,"plinth",True)
            model.emit(label+"-plinth-cap",sill,"facade_trim",level)
        if north_small:
            terminal=Mesh()
            face.box(terminal,2.93,3.23,z+.21,z+2.995,-.040,.011,"cover")
            model.emit(label+"-terminal-edge-pier",terminal,"facade_trim",level,VIDEO_NORTH,"photo_estimated")
        if key=="court-front" and level!="L1":
            pier=Mesh()
            for low,high in zip(centers,centers[1:]):
                middle=(low+high)/2
                face.box(pier,middle-.100,middle+.100,z+.263,z+2.989,-.058,.009,"wall")
            model.emit(label+"-upper-fenestration-piers",pier,"facade_trim",level,VIDEO_SOUTH,"photo_estimated")


def make_flower_screen(mesh,a,b,z):
    left,right=a+.21,b-.36
    base=z+.058
    height=.407
    mesh.box(a,left,COURT-.043,COURT+.174,z-.012,z+.540,"stone")
    mesh.box(right,b,COURT-.043,COURT+.174,z-.012,z+.540,"stone")
    mesh.box(left,right,COURT-.043,COURT+.177,base+height,z+.540,"stone")
    mesh.box(left,right,COURT-.043,COURT+.177,z-.014,base,"stone")
    count=max(3,round((right-left)/.228))
    width=(right-left)/count
    rowheight=height/2
    for col in range(count):
        x0=left+col*width
        x1=x0+width
        for row in range(2):
            z0=base+row*rowheight
            z1=z0+rowheight
            middle=(x0+x1)/2
            h=(z0+z1)/2
            depth0,depth1=COURT+.004,COURT+.119
            for frame in ((x0,x0+.023,z0,z1),(x1-.023,x1,z0,z1),
                          (x0+.023,x1-.023,z0,z0+.023),(x0+.023,x1-.023,z1-.023,z1)):
                lo,hi,lower,upper=frame
                mesh.box(lo,hi,depth0,depth1,lower,upper,"revetment")
            ring=[]
            for j in range(32):
                angle=j*math.tau/32
                rho=.336+.057*math.cos(4*angle)
                ring.append((middle+width*rho*math.cos(angle),h+rowheight*rho*math.sin(angle)))
            inner=[(middle+(u-middle)*.684,h+(v-h)*.684) for u,v in ring]
            for j,u in enumerate(ring):
                k=(j+1)%len(ring)
                mesh.prism([u,ring[k],inner[k],inner[j]],depth0,depth1,"revetment",
                           lambda x,height,y:(x,y,height),flipped=True)
            for x,y in ((middle,z0),(middle,z1),(x0,h),(x1,h)):
                dx,dy=x-middle,y-h
                mesh.box(-.011,.011,0,1,depth0,depth1,"revetment",
                         lambda w,along,d:(middle+along*dx+w*dy*4.4,d,h+along*dy-w*dx*4.4),flipped=True)


def porch_device(mesh,pier_face,z,angle,upper):
    base=Vector((pier_face,COURT+.214,z))
    arm=base+Vector((.165,.008,.017))
    tail=arm+Vector((.038,0,.046))
    direction=Vector(angle).normalized()
    right=Vector((0,0,1)).cross(direction).normalized()
    up=direction.cross(right).normalized()
    def shell(x,y,d):
        return tail+x*right+y*up+d*direction
    length=.172 if upper else .231
    breadth=.052 if upper else .057
    mesh.box(pier_face-.013,pier_face+.029,base.y-.051,base.y+.052,z-.043,z+.045,"panel")
    mesh.tube([base,arm,tail],.017,"steel",10)
    mesh.box(-breadth,breadth,-.041,.044,0,length,"panel",shell)
    for a,b in ((-breadth,-breadth+.011),(breadth-.012,breadth)):
        mesh.box(a,b,-.043,.050,length-.017,length+.037,"cover",shell)
    mesh.box(-breadth,breadth,.041,.053,length-.021,length+.054,"cover",shell)
    mesh.box(-breadth+.012,breadth-.012,-.029,.031,length-.003,length+.003,"frame",shell)
    mesh.tube([shell(0,.001,length+.001),shell(0,.001,length+.007)],.024,"steel",12)
    for oy in (-.035,.035):
        mesh.tube([(pier_face+.030,base.y+oy,z-.026),(pier_face+.038,base.y+oy,z-.026)],.007,"steel",8)


def porch_facade(model,z):
    for key,a,b,centers in (("left",WEST,PORCH_LEFT,(13.61,16.79)),
                            ("right",PORCH_RIGHT,EAST,(29.91,32.53))):
        face=Wall((a,COURT),(b,COURT),(-1,1) if key=="left" else (1,-1))
        ports=facade_openings([x-a for x in centers],1.74,z,.94,2.57)
        panel_wall(model,"L1-court-face-"+key,face,z,"L1",ports)
    for key,a,b in (("left",(PORCH_LEFT,COURT),(PORCH_LEFT,PORCH_BACK)),
                    ("right",(PORCH_RIGHT,PORCH_BACK),(PORCH_RIGHT,COURT))):
        panel_wall(model,"L1-porch-return-"+key,Wall(a,b),z,"L1",[],PORCH,"photo_estimated")
    back=Wall((PORCH_LEFT,PORCH_BACK),(PORCH_RIGHT,PORCH_BACK))
    ports=facade_openings([21.90-PORCH_LEFT,23.62-PORCH_LEFT],1.12,z,.80,2.36)
    ports+=facade_openings([20.14-PORCH_LEFT,25.49-PORCH_LEFT],.64,z,.84,2.35)
    ports += [Opening(x-PORCH_LEFT-.61,x-PORCH_LEFT+.61,z,z+2.29,True) for x in DOORS]
    panel_wall(model,"L1-porch-recessed-doors-and-windows",back,z,"L1",ports,PORCH,"photo_estimated")
    beam=Mesh()
    beam.box(PORCH_LEFT-.035,PORCH_RIGHT+.035,COURT-.158,COURT+.515,z+2.682,z+PITCH,"stone")
    beam.box(PORCH_LEFT,PORCH_RIGHT,COURT+.50,PORCH_BACK+.044,z+2.789,z+PITCH-.005,"wall")
    beam.box(PORCH_LEFT-.033,PORCH_RIGHT+.031,COURT-.161,COURT-.087,z+2.675,z+2.701,"cover")
    model.emit("L1-porch-full-depth-beam-and-soffit",beam,"beam","L1",PORCH,"photo_estimated","obstacle")
    for j,x in enumerate((20.91,24.63),1):
        pier=Mesh()
        a,b=x-.369,x+.369
        y0,y1=COURT-.126,COURT+.540
        chamfer=.014
        shape=[(a+chamfer,y0),(b-chamfer,y0),(b,y0+chamfer),(b,y1),(a,y1),(a,y0+chamfer)]
        pier.prism(shape,z,z+2.691,"stone")
        pier.box(a-.012,b+.012,y0-.009,y1+.014,z-.047,z+.039,"stone")
        model.emit(f"L1-porch-pier-{j}",pier,"column","L1",PORCH,"photo_estimated","obstacle")
        markers=Mesh()
        for k in range(2 if j==1 else 1):
            h=z+(1.48 if j==1 else 1.70)+k*.335
            plate_width=.536 if j==1 else .597
            markers.box(x-plate_width/2,x+plate_width/2,y0-.028,y0+.001,h,h+.305,"panel")
            for d in (-plate_width/2+.027,plate_width/2-.027):
                for y in (h+.024,h+.278):
                    markers.tube([(x+d,y0-.035,y),(x+d,y0-.019,y)],.008,"steel",8)
        model.emit(f"L1-photo-plaques-{j}",markers,"signage","L1",PORCH,"photo_estimated")
    low=Mesh()
    for a,b in ((PORCH_LEFT,20.56),(24.98,PORCH_RIGHT)):
        low.box(a-.018,b+.011,COURT-.080,COURT+.229,z+.536,z+.652,"stone_light")
        make_flower_screen(low,a,b,z)
    model.emit("L1-porch-masonry-and-perforated-flanks",low,"guard","L1",PORCH,"photo_estimated","obstacle")
    cables=Mesh()
    for j,d in enumerate((.294,.350,.398)):
        start,end=PORCH_LEFT+.10,PORCH_RIGHT-.17
        cables.tube([(start,PORCH_BACK-.032,z+2.39+d),
                     (end,PORCH_BACK-.032,z+2.39+d)],.009,"steel",8)
        for x in (19.1,21.2,23.02,25.16,26.93):
            cable_z=z+2.39+d
            cables.box(x-.024,x+.024,PORCH_BACK-.052,PORCH_BACK+.006,cable_z-.014,cable_z+.015,"cover")
    for x in (22.54,22.75):
        cables.tube([(x,PORCH_BACK-.03,z+2.739),(x,PORCH_BACK-.030,z+2.28)],.010,"steel",8)
    cables.box(22.483,22.837,PORCH_BACK-.029,PORCH_BACK+.009,z+2.08,z+2.41,"wall")
    cables.box(22.636,22.774,PORCH_BACK-.093,PORCH_BACK-.020,z+2.381,z+2.543,"frame")
    for x in (22.561,22.746):
        a=Vector((x,PORCH_BACK-.044,z+2.105))
        b=Vector((x,PORCH_BACK-.097,z+2.067))
        cables.tube([a,b],.044,"panel",12)
        cables.tube([b,(x,PORCH_BACK-.101,z+2.049)],.027,"steel",12)
    for x in (20.91,24.63):
        cables.plate(x,COURT+.32,.21,.19,z+2.544,z+2.602,.017,"panel")
    model.emit("L1-porch-lighting-and-conduit",cables,"equipment","L1",PORCH,"photo_estimated")
    cameras=Mesh()
    porch_device(cameras,20.91+.369,z+2.506,(.42,-.31,-.02),True)
    porch_device(cameras,20.91+.369,z+2.249,(.36,-.19,-.45),False)
    model.emit("L1-porch-two-pictured-camera-housings-and-brackets",cameras,"equipment","L1",PORCH,"photo_estimated")


def partition(model,key,a,b,level,z,door=None,depth=.134,reverse=False,stair_enclosure=False):
    face=Wall(a,b)
    ports=[] if door is None else [Opening(door[0]-door[1]/2,door[0]+door[1]/2,z,z+2.173,True)]
    if stair_enclosure:
        top=z+PITCH-(.108 if level=="L3" else .004)
    else:
        top=z+PITCH-.219
    model.emit(key,face.body(z,top,depth,ports),"wall",level,DESIGN,"inferred","obstacle")
    if ports:
        portal(model,key+"-opening",face,ports[0],level,DESIGN,"inferred",depth,reverse)


NORTH_BOUND=(.29,7.74,15.32,22.97,30.27,37.72,WIDTH-.29)
NORTH_ROOMS=(
    (("学生咨询室","office"),("教学行政","office"),("资料阅览","reading"),
     ("学生讨论室","seminar"),("师生交流厅","lounge"),("会议资料室","store")),
    (("学术研讨室","seminar"),("导师工作室","office"),("人文阅览室","reading"),
     ("课程教研室","office"),("教学协作室","seminar"),("课程档案室","store")),
    (("导师工作室","office"),("人文工作坊","studio"),("共享阅览","reading"),
     ("学术交流室","seminar"),("学生协作室","lounge"),("教研办公室","office")),
)
SOUTH_ROOMS=(
    (("接待与咨询","reading"),("教学行政辅室","office")),
    (("交流阅读","reading"),("学术茶歇","lounge")),
    (("资料阅览","reading"),("讨论备课室","office")),
)
WING_ROOMS=(
    (("110","110 会议室","meeting","documented"),("east","首层通识研讨室","seminar","inferred")),
    (("west","项目课工作室","studio","inferred"),("205","205 会议室","meeting","documented")),
    (("west","小班研讨与写作","seminar","inferred"),("306-1","306-1 教研活动室","studio","documented")),
)


def rooms_on_level(model,i,level,z):
    model.room(level+"-hall",level,"主走廊","circulation",None,(1,43,HALL_START,HALL_END),None)
    model.path(level+"-continuous-hall",level,[(.90,HALL,z),(43.75,HALL,z)],.23)
    for j,(a,b) in enumerate(zip(NORTH_BOUND,NORTH_BOUND[1:])):
        key=level+f"-north-room-{j+1:02d}"
        label,style=NORTH_ROOMS[i][j]
        bounds=(a+.134,b,HALL_END+.134,BACK-WALL_DEPTH)
        room=model.room(key,level,label,style,style,bounds,"south")
        cx=(a+b)/2+.18
        partition(model,key+"-hall-wall",(a,HALL_END),(b,HALL_END),level,z,(cx-a,1.055))
        if j:
            partition(model,key+"-end-wall",(a,HALL_END+.134),(a,BACK-WALL_DEPTH),level,z)
        furnish(model,room,z)
        model.path(key+"-doorway",level,[(cx,HALL,z),(cx,HALL_END+.76,z)])
    spans=[(WEST+.29,PORCH_LEFT),(PORCH_RIGHT,EAST-.29)]
    if i:
        spans.insert(1,(PORCH_LEFT,PORCH_RIGHT))
    for j,(a,b) in enumerate(spans):
        key=level+f"-court-room-{j+1:02d}"
        label,style=("学生交流与读书会","lounge") if i and j==1 else SOUTH_ROOMS[i][0 if j==0 else 1]
        room=model.room(key,level,label,style,style,(a+.14,b-.04,COURT+WALL_DEPTH,HALL_START),"north")
        cx=(a+b)/2-.17
        partition(model,key+"-hall-wall",(a,HALL_START-.134),(b,HALL_START-.134),level,z,(cx-a,1.045),reverse=True)
        for k,x in enumerate((a,b) if i!=0 and j==1 else ()):
            partition(model,key+f"-rim-{k}",(x,COURT+WALL_DEPTH),(x,HALL_START-.134),level,z)
        if j in (0,len(spans)-1):
            x=a if j==0 else b
            partition(model,key+"-end-partition",(x,COURT+WALL_DEPTH),(x,HALL_START),level,z)
        if i==0:
            x=b if j==0 else a
            partition(model,key+"-vestibule-partition",(x,PORCH_BACK+.17),(x,HALL_START),level,z)
        furnish(model,room,z)
        model.path(key+"-doorway",level,[(cx,HALL,z),(cx,HALL_START-.79,z)])
    if i==0:
        model.room("L1-porch-vestibule",level,"南院入口通廊","circulation",None,
                   (PORCH_LEFT,PORCH_RIGHT,PORCH_BACK,HALL_START),None)
    for j,(core,(number,label,style,state)) in enumerate(zip(CORES,WING_ROOMS[i])):
        left=j==0
        x0,x1=(.29,WEST-.29) if left else (EAST+.12,WIDTH-.29)
        south=(SOUTH_W if left else SOUTH_E)+WALL_DEPTH
        outer_divider=4.81 if left else 40.04
        wing_x=5.65 if left else 39.15
        side="west" if left else "east"
        key=level+"-"+number if state=="documented" else level+"-"+side+"-wing"
        room=model.room(key,level,label,style,style,(x0,x1,south,CORE_S),"north",state)
        if state=="documented":
            room["observed_room_number"]=number
            room["position_state"]="inferred"
            room["reference_ids"]=[NUMBERS]
        partition(model,key+"-wing-door-wall",(x0,CORE_S),(x1,CORE_S),level,z,(wing_x-x0,1.08),
                  reverse=True,stair_enclosure=True)
        furnish(model,room,z)
        model.path(key+"-wing-room-access",level,[(wing_x,HALL,z),(wing_x,CORE_S-.74,z)],.17)
        service=level+"-"+side+"-service"
        outer0,outer1=(x0,outer_divider) if left else (outer_divider+.134,x1)
        is_wc=(j+i)%2==0 or i==2
        style="washroom" if is_wc else "store"
        bounds=(outer0,outer1,CORE_S+.134,HALL_START-.13)
        facility=model.room(service,level,"盥洗间" if is_wc else "储藏与后勤",style,style,bounds,"east" if left else "west")
        partition(model,service+"-divider",(outer_divider,CORE_S+.134),(outer_divider,HALL_START),level,z,
                  (11.06-CORE_S-.134,1.01),reverse=not left)
        partition(model,service+"-hall-end",(outer0,HALL_START-.134),(outer1,HALL_START-.134),level,z)
        furnish(model,facility,z)
        target=outer_divider+(-.72 if left else .76)
        model.path(service+"-doorway",level,[(wing_x,HALL,z),(wing_x,11.06,z),(target,11.06,z)],.16)
        model.room(level+"-"+side+"-stair",level,("西" if left else "东")+"楼梯间","stairwell",None,
                   (*core,CORE_S,CORE_N),None)
        for k,x in enumerate(core):
            partition(model,level+"-"+side+f"-stair-wall-{k}",(x,CORE_S+.134),(x,CORE_N),level,z,
                      depth=.12,stair_enclosure=True)


def slab(model,level,z,cut=False):
    solid=Mesh()
    if not cut:
        solid.prism(OUTLINE,z-.218,z,"floor")
    else:
        ycuts=(SOUTH_E,SOUTH_W,CORE_S,COURT,CORE_N,BACK)
        for a,b in zip(ycuts,ycuts[1:]):
            spans=[(EAST,WIDTH)] if a<SOUTH_W else [(0,WEST),(EAST,WIDTH)] if a<COURT else [(0,WIDTH)]
            if a>=CORE_S and a<CORE_N:
                for lo,hi in CORES:
                    spans=[fragment for x0,x1 in spans for fragment in ((x0,min(x1,lo)),(max(x0,hi),x1))
                           if fragment[1]-fragment[0]>1e-6]
            for x0,x1 in spans:
                solid.box(x0,x1,a,b,z-.218,z,"floor")
    return model.emit(level+"-concrete-slab",solid,"floor",level,(FROZEN,NUMBERS),"inferred","both")


def stairs(model,level,i,z,core,j):
    name=f"{level}-to-L{i+2}-"+("west" if j==0 else "east")+"-stairs"
    lo,hi=core
    gap=.162
    width=(hi-lo-gap)/2
    run=.31
    riser=PITCH/20
    turn=CORE_N-10*run
    q=Mesh()
    platform=Mesh()
    platform.box(lo,hi,CORE_S,turn,z+10*riser-.183,z+10*riser,"floor")
    model.emit(name+"-landing",platform,"stair",level,DESIGN,"inferred","both")
    path=[(lo+width/2,HALL,z),(lo+width/2,CORE_N+.13,z)]
    for flight in range(2):
        xa=lo if not flight else lo+width+gap
        xb=xa+width
        if flight==0:
            bottom_start,top_start=z+10*riser-.42,z+10*riser-.213
            bottom_end,top_end=z-.243,z-.064
        else:
            bottom_start,top_start=z+10*riser-.243,z+10*riser-.064
            bottom_end,top_end=z+PITCH-.42,z+PITCH-.213
        q.prism([(turn,bottom_start),(CORE_N,bottom_end),(CORE_N,top_end),(turn,top_start)],
                xa+.028,xb-.028,"stone_light",lambda y,h,x:(x,y,h))
        for k in range(10):
            y=CORE_N-(k+1)*run if not flight else turn+k*run
            height=z+(1+k+10*flight)*riser
            q.box(xa,xb,y,y+run,height-.206,height,"floor")
            lip_y=y if flight else y+run-.037
            q.box(xa+.028,xb-.028,lip_y+.001,lip_y+.026,height-.023,height-.006,"tile")
            path.append(((xa+xb)/2,y+run*.50,height))
        if not flight:
            path.extend(((lo+width/2,turn-.51,z+10*riser),(lo+width+gap+width/2,turn-.51,z+10*riser)))
    model.emit(name+"-solid-treads",q,"stair",level,DESIGN,"inferred","both")
    path.extend(((hi-width/2,CORE_N+.12,z+PITCH),(hi-width/2,HALL,z+PITCH)))
    model.path(name+f"-access",f"L{i+2}",path,.19)
    rail=Mesh()
    for flight,x in ((0,lo+width-.029),(1,lo+width+gap+.029)):
        high=z+(1+10*flight)*riser
        low_edge=CORE_N-run/2 if flight==0 else turn+run/2
        direction=-1 if flight==0 else 1
        points=[(x,low_edge+direction*k*run,high+k*riser) for k in range(10)]
        for y0,h0 in [(yy,hh) for _,yy,hh in points]:
            rail.tube([(x,y0,h0+.015),(x,y0,h0+.94)],.020,"steel",8)
        rail.tube([(xx,yy,hh+.952) for xx,yy,hh in points],.035,"frame",12)
        rail.tube([(xx,yy,hh+.40) for xx,yy,hh in points],.014,"steel",8)
    model.emit(name+"-handrails",rail,"guard",level,DESIGN,"inferred","obstacle")


def offset_ring(ring,distance):
    out=[]
    for i,(x,y) in enumerate(ring):
        a,b=ring[i-1],ring[(i+1)%len(ring)]
        d0=math.dist((x,y),a)
        d1=math.dist((x,y),b)
        out.append((x+distance*((y-a[1])/d0+(b[1]-y)/d1),
                    y-distance*((x-a[0])/d0+(b[0]-x)/d1)))
    return out


def finish_roof(model):
    top=FIRST+3*PITCH
    q=Mesh()
    q.prism(offset_ring(OUTLINE,.095),top-.237,top,"roof")
    model.emit("roof-continuous-flat-deck",q,"roof","ROOF",(ROOF,VIDEO_ROOF),"photo_estimated","both")
    outer=offset_ring(OUTLINE,.074)
    for i,(a,b) in enumerate(zip(outer,outer[1:]+outer[:1])):
        face=Wall(a,b,(1 if i not in (3,4) else -1,1 if (i+1)%8 not in (3,4) else -1))
        edge=Mesh()
        face.box(edge,0,face.length,top-.088,top+.588,0,.181,"stone_light",True)
        face.box(edge,0,face.length,top+.586,top+.665,-.047,.216,"stone",True)
        face.box(edge,0,face.length,top+.537,top+.569,-.018,.207,"seam",True)
        model.emit(f"roof-parapet-and-coping-{i+1:02d}",edge,"parapet","ROOF",(ROOF,VIDEO_ROOF),"photo_estimated","obstacle")
    trace=Mesh()
    trace.box(4.56,40.80,12.22,12.395,top,top+.061,"stone_light")
    trace.box(6.04,40.14,12.503,12.602,top,top+.018,"seam")
    trace.box(4.56,4.738,10.07,12.22,top,top+.056,"stone_light")
    trace.box(39.89,40.066,10.64,12.22,top,top+.051,"stone_light")
    model.emit("roof-long-pale-physical-ridge-and-returns",trace,"roof_trim","ROOF",
               (VIDEO_ROOF,VIDEO_SOUTH),"photo_estimated")
    endcap=Mesh()
    endcap.box(.108,.688,9.70,13.88,top,top+.51,"cover")
    endcap.box(.074,.714,9.65,13.93,top+.50,top+.567,"stone_light")
    endcap.box(WIDTH-.557,WIDTH-.105,2.38,7.61,top,top+.425,"cover")
    endcap.box(WIDTH-.593,WIDTH-.071,2.34,7.65,top+.414,top+.475,"stone_light")
    model.emit("roof-visible-end-projections",endcap,"roof_trim","ROOF",VIDEO_ROOF,"photo_estimated")
    shelf=Mesh()
    shelf.plate(6.81,5.14,1.25,1.42,top,top+.083,.049,"stone_light")
    shelf.plate(6.81,5.14,.59,.55,top+.078,top+.24,.039,"panel")
    shelf.plate(6.80,5.16,.68,.67,top+.236,top+.298,.026,"stone_light")
    shelf.plate(17.37,17.62,.68,.52,top,top+.098,.038,"stone_light")
    shelf.plate(17.40,17.64,.38,.33,top+.094,top+.209,.035,"panel")
    model.emit("roof-photographed-small-light-projections",shelf,"roof_equipment","ROOF",(VIDEO_ROOF,VIDEO_SOUTH),
               "photo_estimated")
    services=Mesh()
    for x,y in ((2.74,17.20),(42.38,16.88),(9.62,1.19),(35.44,.68)):
        services.plate(x,y,.29,.32,top+.001,top+.014,.034,"frame")
        for j in range(5):
            services.box(x-.107+.043*j,x-.092+.043*j,y-.108,y+.108,top+.013,top+.023,"steel")
    model.emit("roof-inferred-drain-outlets",services,"equipment","ROOF",DESIGN)


def set_view(scene,model):
    target=Vector(model.world((22.1,9.6,17.48)))
    eye=Vector(model.world((68,-52,50)))
    bpy.context.view_layer.update()
    for screen in bpy.data.screens:
        for space in (area.spaces.active for area in screen.areas if area.type=="VIEW_3D"):
            space.clip_end=1200
            space.shading.color_type="MATERIAL"
            space.region_3d.view_location=target
            space.region_3d.view_rotation=(target-eye).to_track_quat("-Z","Y")
            space.region_3d.view_distance=77
    scene["purpose"]="南校园 572 栋三层白模和南院地形接合"


def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--output",type=Path,default=ROOT)
    cfg=arg.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    output=cfg.output.resolve()
    output.mkdir(parents=True,exist_ok=True)
    campus=json.loads((ROOT/"campus_input.json").read_text(encoding="utf-8"))
    bpy.ops.wm.read_factory_settings(use_empty=False)
    scene=bpy.context.scene
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for collection in list(scene.collection.children):
        bpy.data.collections.remove(collection)
    scene.name="572 南校园"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1
    scene["world_coordinates"]="EPSG:32649, V01, EGM2008, metre"
    model=Model(scene,campus,alignment(campus))
    foundation=Mesh()
    foundation.prism(OUTLINE,FIRST-1.63,FIRST-.218,"plinth")
    model.emit("foundation-perimeter-and-plinth",foundation,"foundation","L1",FROZEN,"inferred")
    for i in range(3):
        level=f"L{i+1}"
        z=FIRST+i*PITCH
        model.levels.append({"id":level,"floor_z_m":z,"state":"inferred","tier_state":"documented",
                             "source_ids":[NUMBERS],"level_scope":"房号证实层位，显示标高为拟合"})
        slab(model,level,z,cut=bool(i))
        facades(model,level,z)
        rooms_on_level(model,i,level,z)
        if i<2:
            for j,core in enumerate(CORES):
                stairs(model,level,i,z,core,j)
    finish_roof(model)
    contacts,grades=build_site(model,ROOT,FIRST,ENTRY,COURT,DOORS,PORCH_BACK,HALL)
    for key,index in (("L1-concrete-slab",0),("L2-north",3),("L3-east-end",2),
                      ("roof-continuous-flat-deck",5),("L1-porch-pier-2",0)):
        model.control(key,index)
    set_view(scene,model)
    frozen_ids={key:campus[key] for key in ("part_id","entity_id","geometry_revision")}
    model_json={**frozen_ids,"scene":scene.name,"collection":model.root.name,
                "public_name":"南校园572栋","display_geometry_version":"572-photo-fit-R01",
                "coordinate_frame":campus["coordinates"],"transform":model.frame,
                "local_outline":OUTLINE,"world_outline":[model.world((x,y,FIRST))[:2] for x,y in OUTLINE],
                "levels":model.levels,"rooms":list(model.rooms.values()),"paths":model.paths,"site_contacts":contacts,
                "control_points":model.controls,"roof_deck_display_z_m":FIRST+3*PITCH,
                "roof_parapet_display_z_m":FIRST+3*PITCH+.665,
                "top_components":dict(Counter(obj["role"] for obj in model.meshes.values()))}
    write(output/"model.json",model_json)
    write(output/"显示场地与剖面.json",grades)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(output/"model.blend"),compress=True)


if __name__=="__main__":
    main()
