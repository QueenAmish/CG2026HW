"""Five physical floors, two continuous flights per storey and the inferred room plan."""
from data_551 import (FLOORS, FLOOR_HEIGHT, MAIN_PLAN, PLAN, STAIRS, LIFT, CORRIDOR,
                      PROGRAM, SCOPE, TEM, SEM, TARGET, VME, ADDRESS, OLD_LAB, MAIN_ENTRY, NORTH_ENTRY)
from facade_551 import Face, doorway, panel, wall_block
from fitout_551 import furnish
from geometry_551 import MeshBuffer


# Names in public equipment or contact records retain their room numbers.
SOUTH = (
    [(6.92,"101 样品前处理","prep"),(13.60,"102 双球差透射电镜","tem",TEM),
     (20.83,"104 场发射扫描电镜","sem",SEM),(26.32,"分析与制样","prep"),
     (30.56,"样品登记","office"),(36.06,"南门厅","lobby"),
     (42.48,"测试数据处理","data"),(47.88,"会议与用户培训","meeting"),
     (52.55,"试样周转库","store"),(58.66,"仪器运维","lab"),(65.17,"首层卫生间","toilet")],
    [(6.92,"本科力学实验","teaching_lab"),(13.60,"测量和示范","teaching_lab"),
     (20.83,"装备调试","lab"),(26.32,"实验准备","prep"),(32.67,"测试研讨","class"),
     (39.02,"电磁学实验","teaching_lab"),(45.20,"教学交流","meeting"),
     (52.55,"精密器件周转","store"),(58.66,"实验数据室","data"),(65.17,"二层卫生间","toilet")],
    [(6.92,"材料与器件制备","prep"),(13.60,"材料物理实验","lab"),
     (20.83,"凝聚态实验","lab"),(26.32,"计算材料","data"),
     (32.67,"306 材料研究办公","office",ADDRESS),(39.02,"科研资料","archive"),
     (45.20,"材料表征工作台","lab"),(52.55,"研究讨论","meeting"),
     (58.66,"课题办公室","office"),(65.17,"三层卫生间","toilet")],
    [(6.92,"仪器及光学备件","store"),(13.60,"激光测量实验","optic"),
     (20.83,"光电检测","optic"),(26.32,"404 创新实验用途试拟","teaching_lab",OLD_LAB),
     (32.67,"电子仪器实验","teaching_lab"),(39.02,"研究学习室","class"),
     (45.20,"图像数据处理","data"),(52.55,"实验助教办公","office"),
     (58.66,"光学平台准备","prep"),(65.17,"四层卫生间","toilet")],
    [(20.83,"理论与数值计算","data"),(26.32,"小组研讨","meeting"),
     (32.67,"科研阅览","archive"),(39.02,"研究学习室","class"),
     (45.20,"项目工作室","office"),(51.84,"五层卫生间","toilet")],
)

NORTH = (
    [("设备检修","lab"),("器材库","store"),("电镜准备","prep"),("北门厅","lobby"),
     ("物理测试档案","archive"),("表面分析辅助","lab"),("实验服务间","office"),
     ("常温物理实验","lab")],
    [("基础教学实验","teaching_lab"),("实验仪具库","store"),("传感器标定","lab"),
     ("数据处理","data"),("科研档案","archive"),("223 中微子标靶与 VME","target",TARGET,VME),
     ("电子测试","lab"),("科研准备","prep")],
    [("光电器件","lab"),("课题组资料","archive"),("器件表征","lab"),
     ("科研办公室","office"),("样品分析","prep"),("微纳表征","lab"),
     ("室内测试","lab"),("材料仪器间","lab")],
    [("光学教学","optic"),("光机装调","optic"),("电子技术实验","teaching_lab"),
     ("实验教学研讨","class"),("教学资料","archive"),("仪器维修","lab"),
     ("开放实验","teaching_lab"),("器材与样品管理","store")],
    [("",""),("",""),("教师工作室","office"),("高年级研讨","meeting"),
     ("图书资料与写作","archive"),("",""),("",""),("","")],
)


def box_floor(builder,index):
    level=f"L{index+1}"
    z=FLOORS[index]
    plan=[(13.66,51.84,5.08,26.20)] if index==4 else [
        (.16,13.60,.08,26.20),(13.60,51.74,5.08,26.30),
        (51.74,52.56,5.08,33.79),(52.56,65.54,-.89,33.80)]
    cuts=[stair.void for stair in STAIRS] if index else []
    cuts.append(LIFT)
    floor=MeshBuffer()
    for x0,x1,y0,y1 in plan:
        xs=sorted({x0,x1,*(x for cut in cuts for x in cut[:2] if x0<x<x1)})
        ys=sorted({y0,y1,*(y for cut in cuts for y in cut[2:] if y0<y<y1)})
        for a,b in zip(xs,xs[1:]):
            for c,d in zip(ys,ys[1:]):
                if any(u<(a+b)/2<v and r<(c+d)/2<s for u,v,r,s in cuts):
                    continue
                floor.box(a,b,c,d,z-.235,z,"floor" if index%2==0 else "floor_alt")
    builder.emit(level+"-floor",level+" usable slab with stair and lift openings",floor,"floor",
                 (PROGRAM,SCOPE),"inferred",level,"both",group="551 | "+level+" partitions")


def place_partition(builder,key,face,z,op,level):
    mesh=panel(face,z,z+3.29,.15,[op] if op else [],"lining")
    builder.emit(key,key,mesh,"wall",(PROGRAM,),"inferred",level,"obstacle",
                 group="551 | "+level+" partitions")


def door_leaf(builder,key,face,op,level):
    z=op.bottom
    trim,leaf=MeshBuffer(),MeshBuffer()
    a,b=op.left,op.right
    for s in (a+.034,b-.034):
        wall_block(trim,face,s-.032,s+.032,z+.006,op.top+.035,-.036,.174,"frame")
    wall_block(trim,face,a,b,op.top-.064,op.top+.041,-.035,.174,"frame")
    wall_block(leaf,face,b-.069,b-.019,z+.016,op.top-.079,.138,min(1.41,b-a+.085),"panelling")
    wall_block(leaf,face,b-.079,b-.012,z+.915,z+.954,min(1.29,b-a),min(1.36,b-a+.062),"frame")
    builder.emit(key+"-jambs",key+" door jamb and header",trim,"door_frame",(PROGRAM,),
                 "inferred",level,"obstacle")
    builder.emit(key+"-hold-open",key+" open door leaf",leaf,"door",(PROGRAM,),
                 "inferred",level,"obstacle")


def create_room(builder,index,tag,room,rect,north,door=None,wide=0,divider=True):
    level=f"L{index+1}"
    z=FLOORS[index]
    name,kind,*docs=room
    key=level+"-"+tag
    x0,x1,y0,y1=rect
    direction=1 if north else -1
    border=y0 if north else y1
    builder.room(key,level,name,"circulation" if kind in {"stair","lift"} else kind,rect,
                 state="documented" if docs and docs[0]!=OLD_LAB else "inferred")
    rec=builder.room_index[key]
    rec["source_ids"]=docs or [PROGRAM]
    rec["location_state"]="inferred"
    if divider:
        face=Face((x1,y0),(x1,y1))
        place_partition(builder,key+"-lateral",face,z,None,level)
    if kind not in {"lobby","lift"}:
        front=Face((x0,border),(x1,border)) if north else Face((x1,border),(x0,border))
        pos=(x0+x1)/2 if door is None else door
        val=(pos-front.center[0])*front.u[0]
        op=doorway(val,wide or (1.48 if kind in {"tem","sem","target"} else 1.17),z,
                   2.37 if kind=="stair" else 2.25)
        place_partition(builder,key+"-hall-wall",front,z,op,level)
        if kind!="stair":
            door_leaf(builder,key+"-door",front,op,level)
            path=[(pos,15.91,z),(pos,border-.29*direction,z),(pos,border+.04*direction,z),
                  (pos,border+.63*direction,z)]
            builder.path(key+"-door-route",level,path,.16)
            rec["door_path_id"]=key+"-door-route"
    if kind not in {"lift","stair"}:
        furnish(builder,key,kind,rect,z,north,level)


def room_layout(builder,index):
    z=FLOORS[index]
    level=f"L{index+1}"
    if index==4:
        inner_s,inner_e=13.99,51.70
    else:
        inner_s,inner_e=.44,65.17
    x=inner_s
    for i,item in enumerate(SOUTH[index]):
        next_x=min(item[0],inner_e)
        floor_end=5.53
        if next_x<=13.60:
            floor_end=.43
        elif x>=52.55:
            floor_end=-.61
        create_room(builder,index,f"room-S{i+1:02d}",item[1:],(x,next_x,floor_end,CORRIDOR[0]),
                    False,divider=i<len(SOUTH[index])-1)
        x=next_x
    north_y = CORRIDOR[1]
    upper=25.89
    start=13.99 if index==4 else .44
    n=NORTH[index]
    if index<4:
        create_room(builder,index,"room-N01",n[0],(start,6.62,north_y,upper),True)
        create_room(builder,index,"room-N02",n[1],(6.62,13.99,north_y,upper),True)
    for tag,stair,x0,x1 in (("stair-west",STAIRS[0],13.99,20.0),("stair-east",STAIRS[1],44.82,50.71)):
        create_room(builder,index,tag,(("西" if tag.endswith("west") else "东")+"楼梯间","stair"),
                    (x0,x1,north_y,upper),True,stair.door,3.58)
    create_room(builder,index,"room-N03",n[2],(20.0,29.65,north_y,upper),True)
    create_room(builder,index,"room-N04",n[3],(29.65,35.96,north_y,upper),True)
    create_room(builder,index,"lift",("客梯与竖井","lift"),(35.96,40.15,north_y,upper),True)
    create_room(builder,index,"room-N05",n[4],(40.15,44.82,north_y,upper),True)
    if index<4:
        rect=(50.71,52.16,north_y,25.89)
        builder.room(level+"-east-turn",level,"东侧楼梯端厅","circulation",rect,state="inferred")
        place_partition(builder,level+"-east-narrow-return",Face((52.16,north_y),(52.16,26.28)),z,None,level)
        create_room(builder,index,"room-N06",n[5],(52.16,55.78,north_y,33.47),True)
        create_room(builder,index,"room-N07",n[6],(55.78,60.37,north_y,33.47),True)
        create_room(builder,index,"room-N08",n[7],(60.37,65.17,north_y,33.47),True,divider=False)
    builder.room(level+"-corridor",level,"东西走廊","circulation",
                 (inner_s,inner_e,*CORRIDOR),state="inferred")
    walk=MeshBuffer()
    for x in (inner_s+.81,(inner_s+inner_e)/2,inner_e-.84):
        walk.box(x-.43,x+.43,15.82,16.21,z+3.18,z+3.26,"light")
    builder.emit(level+"-corridor-fixtures",level+" corridor strip luminaires",walk,"light_fixture",
                 (PROGRAM,),"inferred",level)
    builder.path(level+"-corridor",level,[(inner_s+.38,15.91,z),(MAIN_ENTRY,15.91,z),
                                        (inner_e-.32,15.91,z)],.24)


def make_rung(mesh,x0,x1,y0,y1,z0,z1,up):
    # A full concrete step has physical top, riser and sloping thickness under each flight.
    floor0=z0-.225+(0 if up else .174)
    floor1=z0-.225+(.174 if up else 0)
    pts=[(x0,y0,floor0),(x1,y0,floor0),(x1,y1,floor1),(x0,y1,floor1),
         (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    mesh.add(pts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],"stone_light")
    edge=y0 if up else y1
    mesh.box(x0+.014,x1-.014,edge-.014,edge+.017,z1-.027,z1-.004,"stone_dark")


def stair_flight(builder,index,stair):
    z,upper=FLOORS[index:index+2]
    level=f"L{index+1}"
    next_level=f"L{index+2}"
    d=(upper-z)/20
    left,right=stair.centers
    flight,rails=MeshBuffer(),MeshBuffer()
    front,pace,back=19.19,.302,22.21
    mid=z+10*d
    a=[(left,15.89,z),(left,17.62,z),(left,front-.16,z)]
    b=[]
    for k in range(10):
        y0=front+k*pace
        y1=front+(k+1)*pace
        h=z+(k+1)*d
        make_rung(flight,left-.818,left+.818,y0,y1,h-d,h,True)
        a.append((left,(y0+y1)/2,h))
    flight.box(stair.x0,stair.x1,back,24.195,mid-.22,mid,"stone")
    for k in range(10):
        y0=back-(k+1)*pace
        y1=back-k*pace
        h=mid+(k+1)*d
        make_rung(flight,right-.818,right+.818,y0,y1,h-d,h,False)
        b.append((right,(y0+y1)/2,h))
    first=[*(a), (left,22.91,mid),(right,22.91,mid),*b,
           (right,19.05,upper),(right,17.62,upper),(right,15.91,upper)]
    flight.box(stair.x0,stair.x1,18.91,19.23,upper-.233,upper,"stone_light")
    for x,reverse in ((left-.795,False),(left+.795,False),(right-.795,True),(right+.795,True)):
        row=[]
        for i in range(10):
            y=front+pace*(i+.43) if not reverse else back-pace*(i+.43)
            h=(mid if reverse else z)+d*(i+1)
            row.append((x,y,h+.91))
            rails.tube([(x,y,h+.012),(x,y,h+.91)],.018,"iron",n=8)
        rails.tube(row,.034,"frame",n=10)
    for x in (stair.x0+.10,stair.x1-.10):
        rails.tube([(x,22.21,mid+.91),(x,24.10,mid+.91)],.033,"frame",n=10)
        for y in (22.35,22.89,23.47,24.02):
            rails.tube([(x,y,mid),(x,y,mid+.91)],.021,"iron",n=8)
    rails.tube([(stair.x0+.1,24.10,mid+.91),(stair.x1-.1,24.10,mid+.91)],.033,"frame",n=10)
    for i in range(12):
        x=stair.x0+.16+i*(stair.x1-stair.x0-.32)/11
        rails.tube([(x,24.10,mid+.02),(x,24.10,mid+.91)],.017,"iron",n=8)
    key=level+"-"+stair.tag
    builder.emit(key+"-concrete",key+" two solid flights and half landing",flight,
                 "stair",(PROGRAM,),"inferred",level,"support",group="551 | Stairs and lift")
    builder.emit(key+"-rails",key+" sloped handrails and landing guards",rails,
                 "railing",(PROGRAM,),"inferred",level,"obstacle",group="551 | Stairs and lift")
    builder.path(key+"-to-"+next_level,next_level,first,.19)


def elevator(builder,index):
    z=FLOORS[index]
    level=f"L{index+1}"
    a,b,c,d=LIFT
    frame,car=MeshBuffer(),MeshBuffer()
    for x in (a,b):
        frame.box(x-.105,x+.105,c,d,z,z+3.26,"lining")
    frame.box(a,b,d-.14,d+.14,z,z+3.27,"lining")
    frame.box(a,b,c-.15,c+.09,z+2.36,z+3.27,"lining")
    for s,t in ((a,a+.65),(b-.65,b)):
        frame.box(s,t,c-.15,c+.09,z,z+2.39,"stone")
    for s,t in ((a+.64,(a+b)/2-.012),((a+b)/2+.012,b-.64)):
        frame.box(s,t,c-.027,c+.045,z+.045,z+2.34,"equipment")
    frame.box(b-.50,b-.36,c-.169,c-.147,z+.935,z+1.21,"frame")
    if index==0:
        car.box(a+.24,b-.24,c+.15,d-.23,z-.12,z+.001,"stone")
        car.box(a+.21,a+.31,c+.14,d-.23,z,z+2.33,"equipment")
        car.box(b-.31,b-.21,c+.14,d-.23,z,z+2.33,"equipment")
        car.box(a+.21,b-.21,d-.34,d-.23,z,z+2.33,"equipment")
        car.box(a+.21,b-.21,c+.14,d-.23,z+2.27,z+2.38,"stone_light")
        builder.emit(level+"-lift-cabin",level+" parked cab and sill",car,
                     "equipment",(SCOPE,PROGRAM),"inferred",level)
    builder.emit(level+"-lift-core",level+" elevator shaft walls and landing doors",frame,
                 "wall",(SCOPE,PROGRAM),"inferred",level,"obstacle",group="551 | Stairs and lift")


def interiors(builder):
    for index,z in enumerate(FLOORS):
        level=f"L{index+1}"
        builder.records["levels"].append(
            {"id":level,"floor_z_m":z,"state":"photo_estimated","use_state":"inferred",
             "wing_extent":"main-only" if index==4 else "main-plus-four-storey-wings"})
        box_floor(builder,index)
        room_layout(builder,index)
        elevator(builder,index)
        if index<4:
            for stair in STAIRS:
                stair_flight(builder,index,stair)
