"""Room-by-room teaching layout, editable workstations and continuous circulation."""
from __future__ import annotations

from exterior import EAST_TIER, FLOOR_PLAN, L1, L2, L3, LENGTH, RECESS, WEST_TIER, WING
from geometry import Solid, edge_transform, opening, slab, wall


FLOORS = [L1,L2,L3]
HALL = 12.97
CORRIDOR_S = 11.55
PARTITION = .24
STAIR_V = [8.51,11.56]
WEST_CORE = [.33,6.52]
EAST_CORE = [33.06,39.40]
CORE_AXIS = [("west",WEST_CORE,5.49),("east",EAST_CORE,38.15)]
SERVICES = [
    [("L1.CLEAN","清洁储物",.34,4.06,2.18,"clean"),("L1.SUPPLY","备用电脑和耗材",4.31,9.32,6.85,"supply"),
     ("L1.IT","机房管理",40.05,44.12,41.90,"stock"),("L1.DUTY","教学楼值班",44.37,49.32,47.05,"staff")],
    [("L2.WC1","盥洗与卫生间",.34,4.06,2.19,"wash"),("L2.WC2","卫生间及清洁柜",4.31,9.32,6.88,"wash"),
     ("L2.PREP","上机课程准备",40.05,44.12,41.87,"staff"),("L2.STORE","教学备机和借用",44.37,49.32,46.96,"supply")],
    [],
]


def core_limit(bounds):
    return bounds[1]-1.34


def floor_mesh(b, i, level, z):
    shape=[(.026,EAST_TIER-.014,.019,RECESS-.019)] if i==2 else FLOOR_PLAN
    holes=[]
    if i>0:
        holes=[(pair[0]+.083,core_limit(pair),8.53,11.49) for _,pair,_ in CORE_AXIS]
    b.add(f"INT.{level}.floor",f"{level} · 实体楼板",slab(shape,holes,z-.221,z,"floor"),"floor",level,walk="support",
          sources=("L01","G01","F01","F02"))


def partition_wall(b, cid, name, p, q, bottom, top, thickness, openings, level):
    geometry, local = wall(p,q,bottom,top,thickness,openings,"secondary")
    b.add(cid,name,geometry,"wall",level,walk="obstacle")
    return local


def interior_door(b,cid,profile,bounds,level,toward_lab=True,park_parallel=False):
    a,c,z0,z1=bounds
    frame=Solid()
    t=.071
    frame.transformed_box(a+.008,a+t,-.031,PARTITION+.031,z0,z1-.022,"frame",profile)
    frame.transformed_box(c-t,c-.008,-.031,PARTITION+.031,z0,z1-.022,"frame",profile)
    frame.transformed_box(a+.047,c-.047,-.028,PARTITION+.03,z1-.079,z1-.008,"frame",profile)
    b.add(cid+".frame","门框及内外套口",frame,"door_frame",level,walk="obstacle")
    leaf=Solid()
    mid=a+t+.047
    distance=min(1.17,c-a-.19)
    if park_parallel:
        leaf.transformed_box(a-distance,a+.017,.292,.341,z0+.025,z1-.106,"secondary",profile)
        leaf.transformed_box(a-distance+.084,a-.08,.337,.354,z0+.115,z1-.23,"soffit",profile)
        leaf.beam(profile(a-distance+.133,.355,z0+.875),profile(a-distance+.133,.355,z0+1.021),.015,"rail")
        leaf.beam(profile(a+.017,.267,z0+.19),profile(a+.017,.320,z0+.19),.025,"rail")
        leaf.beam(profile(a+.017,.267,z1-.30),profile(a+.017,.320,z1-.30),.025,"rail")
    else:
        q0,q1=(-distance,0.067) if toward_lab else (.17,.17+distance)
        leaf.transformed_box(mid-.024,mid+.025,q0,q1,z0+.025,z1-.106,"secondary",profile)
        leaf.transformed_box(mid-.025,mid+.034,q0+.085,q1-.082,z0+.12,z1-.22,"soffit",profile)
        grab=q0+.14 if toward_lab else q1-.12
        leaf.beam(profile(mid+.036,grab,z0+.875),profile(mid+.036,grab,z0+1.021),.015,"rail")
    b.add(cid+".leaf","开启的室内实体门扇",leaf,"door",level,walk="obstacle")


def shelves(g,u,v,z,length=2.4,depth=.46,tall=1.92):
    g.box(u,u+.075,v,v+depth,z,z+tall,"desk")
    g.box(u+length-.075,u+length,v,v+depth,z,z+tall,"desk")
    top_heights=[.09,.64,1.16,1.68] if tall>1.7 else [.08,.44,.75]
    for zz in top_heights:
        g.box(u+.045,u+length-.045,v+.020,v+depth-.016,z+zz,z+zz+.048,"desk")
        for j in range(5):
            uu=u+.15+(length-.285)*j/5
            g.box(uu,uu+.145,v+.06,v+depth-.077,z+zz+.045,z+zz+.237,"case")


def service_furniture(b,cid,typ,u0,u1,z,level):
    ids=[]
    base=Solid()
    if typ=="wash":
        base.box(u0+.31,u0+.93,17.59,18.04,z,z+.76,"soffit")
        base.box(u0+.25,u0+1.62,17.47,18.2,z+.75,z+.84,"desk")
        base.box(u0+.49,u0+.91,17.70,17.94,z+.831,z+.871,"reveal")
        base.beam((u0+.76,18.02,z+.85),(u0+.76,18.02,z+.999),.027,"frame")
        base.box(u0+.32,u0+1.55,18.15,18.178,z+1.06,z+1.78,"glass")
        for v in [19.08,19.88]:
            base.box(u1-.61,u1-.19,v-.23,v+.23,z,z+.425,"soffit")
            base.box(u1-.71,u1-.13,v-.29,v+.29,z+.425,z+.494,"desk")
            base.box(u1-.26,u1-.145,v-.28,v+.28,z+.46,z+.844,"soffit")
        role="equipment"
    elif typ=="staff":
        base.box(u0+.38,u1-.33,18.91,19.62,z+.77,z+.818,"desk")
        for u in (u0+.43,u1-.43):
            base.box(u-.035,u+.035,19.05,19.49,z,z+.78,"rail")
        base.box(u0+.62,u0+1.15,19.28,19.37,z+.86,z+1.23,"screen")
        base.box(u0+.82,u0+.94,19.31,19.35,z+.818,z+.87,"frame")
        base.box(u1-.93,u1-.41,18.16,18.64,z+.46,z+.53,"seat")
        for a in (u1-.89,u1-.44):
            base.box(a-.022,a+.022,18.2,18.59,z,z+.47,"rail")
        role="furniture"
    elif typ=="stock":
        shelves(base,u0+.41,19.39,z, min(u1-u0-.75,2.8),.47)
        base.box(u0+.29,u0+.91,18.21,18.78,z+.014,z+1.32,"case")
        for i in range(6):
            base.box(u0+.42,u0+.86,18.196,18.212,z+.13+i*.171,z+.167+i*.171,"screen")
        role="equipment"
    else:
        shelves(base,u0+.46,19.38,z,min(u1-u0-.74,3.04),.48)
        if typ=="clean":
            base.beam((u0+.85,18.55,z+.15),(u0+1.0,19.04,z+1.36),.019,"rail")
            base.box(u0+.62,u0+1.10,18.46,18.79,z,z+.20,"case")
        role="furniture"
    ids.append(b.add(f"{cid}.fixtures",cid+" · 实体室内设备或陈设",base,role,level,room=cid,walk="obstacle"))
    return ids


def station(b,rid,index,u,v,z,direction,level):
    identity=f"{rid}.ws-{index:03}"
    desk=Solid()
    desk.box(u-.326,u+.326,v-.375,v+.375,z+.703,z+.752,"desk")
    for x in (u-.265,u+.265):
        for y in (v-.303,v+.303):
            desk.box(x-.024,x+.024,y-.025,y+.025,z,z+.726,"frame")
    desk.box(u-.252,u+.252,v-.27,v+.27,z+.748-.065,z+.706,"frame")
    b.add(f"{identity}.desk","教学机位桌",desk,"furniture",level,room=rid,walk="obstacle")
    seat=Solid()
    cx=u-direction*.486
    seat.box(cx-.211,cx+.211,v-.205,v+.205,z+.438,z+.49,"seat")
    back=cx-direction*.182
    seat.box(back-.028,back+.028,v-.199,v+.199,z+.50,z+.872,"seat")
    for x in (cx-.166,cx+.166):
        for y in (v-.169,v+.169):
            seat.beam((x,y,z+.015),(x,y,z+.455),.018,"rail",6)
            seat.box(x-.021,x+.021,y-.021,y+.021,z,z+.025,"reveal")
    for y in (v-.177,v+.177):
        seat.beam((back,y,z+.30),(back,y,z+.837),.016,"rail",6)
    b.add(f"{identity}.chair","教学计算机位椅",seat,"furniture",level,room=rid,walk="obstacle")
    pc=Solid()
    mx=u+direction*.139
    sx=mx-direction*.025
    pc.box(mx-.110,mx+.110,v-.181,v+.181,z+.751,z+.778,"frame")
    pc.box(mx-.034,mx+.034,v-.041,v+.041,z+.775,z+.949,"frame")
    pc.box(mx-.043,mx+.043,v-.273,v+.273,z+.916,z+1.245,"case")
    pc.box(sx-.025,sx+.025,v-.254,v+.254,z+.940,z+1.220,"screen")
    cpu=u+direction*.112
    pc.box(cpu-.135,cpu+.135,v+.138,v+.309,z+.043,z+.468,"case")
    for y in (v+.156,v+.279):
        pc.box(cpu-.089,cpu+.092,y-.015,y+.015,z,z+.051,"frame")
    keyboard=u-direction*.143
    pc.box(keyboard-.067,keyboard+.067,v-.257,v+.092,z+.749,z+.772,"frame")
    for row in range(3):
        x=keyboard-.042+.043*row
        pc.box(x-.011,x+.011,v-.237,v+.078,z+.772,z+.782,"screen")
    pc.box(keyboard-.037,keyboard+.04,v+.213,v+.271,z+.751,z+.77,"seat")
    b.add(f"{identity}.pc","教学终端、屏支架、主机及键鼠",pc,"equipment",level,
          room=rid,walk="obstacle",sources=("F01","F02","F03","F04","L01"))
    return [f"{identity}.desk",f"{identity}.chair",f"{identity}.pc"]


def teaching_front(b,room,level,z):
    rid=f"{level}.{room['id']}"
    u0,u1,v0,v1=room["bounds"]
    face=1 if room["front"]=="east" else -1
    end=u1 if face==1 else u0
    whiteboard=Solid()
    panel=end-face*.044
    whiteboard.box(panel-.039,panel+.039,2.72,8.54,z+.96,z+2.29,"chalk")
    whiteboard.box(panel-.076,panel+.075,2.65,8.59,z+.928,z+.977,"concrete")
    whiteboard.box(panel-.041,panel+.041,3.77,7.35,z+2.258,z+2.367,"frame")
    b.add(f"{rid}.front.board",f"{room['id']} · 书写板、投影幕盒和托边",whiteboard,"equipment",level,room=rid,
          walk="obstacle",sources=("F03","L01"))
    podium=Solid()
    lectern=end-face*1.27
    podium.box(lectern-.32,lectern+.32,4.54,5.64,z,z+.96,"secondary")
    podium.box(lectern-.39,lectern+.375,4.47,5.72,z+.925,z+.987,"desk")
    podium.box(lectern-.043,lectern+.043,4.80,5.21,z+.98,z+1.32,"screen")
    podium.box(lectern-.115,lectern+.115,4.88,5.12,z+.987,z+1.01,"frame")
    b.add(f"{rid}.front.lectern",f"{room['id']} · 教师控制台",podium,"equipment",level,room=rid,
          walk="obstacle",sources=("F03","L01"))
    overhead=Solid()
    ceiling=z+3.19
    overhead.beam((end-face*4.50,5.57,ceiling),(end-face*4.50,5.57,ceiling-.22),.027,"frame")
    overhead.box(end-face*4.50-.148,end-face*4.50+.148,5.38,5.75,
                 ceiling-.29,ceiling-.18,"case")
    for lamp_u in [u0+3.0,u0+(u1-u0)*.43,u0+(u1-u0)*.72,u1-2.7]:
        for lamp_v in (3.26,6.75):
            overhead.box(lamp_u-.71,lamp_u+.71,lamp_v-.14,lamp_v+.14,
                         ceiling-.083,ceiling-.014,"soffit")
    b.add(f"{rid}.front.av",f"{room['id']} · 顶装投影和照明",overhead,"equipment",level,room=rid,
          sources=("F03","L01"))
    return [f"{rid}.front.board",f"{rid}.front.lectern",f"{rid}.front.av"]


def labs(b, i, z, level):
    lab_records=b.plan["levels"][i]["labs"]
    for room in lab_records:
        u0,u1,v0,v1=room["bounds"]
        rid=f"{level}.{room['id']}"
        face=1 if room["front"]=="east" else -1
        rows=room["model_seats"]//8
        fixtures=[]
        for row in range(rows):
            u=u1-2.66-1.40*row if face==1 else u0+2.66+1.40*row
            for column,v in enumerate([1.42,2.26,3.10,3.94,5.33,6.17,7.01,7.85],1):
                fixtures.extend(station(b,rid,row*8+column,u,v,z,face,level))
        fixtures.extend(teaching_front(b,room,level,z))
        b.rooms.append({"id":rid,"level":level,"name":room["label"],"use":"computer_teaching_lab",
                        "state":"documented","room_number_source_ids":["F01","F02"],
                        "furniture_and_layout_state":"inferred","layout_uv_bounds":room["bounds"],
                        "exam_group_reference":room["exam_observed_group"],
                        "candidate_workstations":room["model_seats"],"fixture_ids":fixtures})
        entry=room["room_doors_u"][0]
        b.trace(f"hall-to-{rid}",level,[(38.15,HALL,z),(entry,HALL,z),(entry,11.20,z),(entry,9.16,z)])
        b.probe(f"{rid} 门洞",(entry,12.20,z+1.11),(0,-1,0),1.20,False,["wall","door"])
        b.probe(f"{rid} 真实工位桌",(u,7.85,z+.81),(0,0,-1),.088,True,["furniture"],.036,.082)


def build_partitions(b,i,z,level):
    cap=FLOORS[i+1]-.223 if i<2 else 27.144
    rooms=b.plan["levels"][i]["labs"]
    hall_domain=(.316,49.324 if i<2 else EAST_TIER-.318)
    if i==0:
        hall_domain=(.316,46.36)
    cuts=[]
    for lab in rooms:
        cuts.extend((c,1.47,f'{level}.{lab["id"]}.entry-{j+1}') for j,c in enumerate(lab["room_doors_u"]))
    cuts.extend((station,1.32,f'{level}.stair-{key}.entry') for key,_,station in CORE_AXIS)
    boxes=[(opening(c-hall_domain[0],w,z,z+2.30),key) for c,w,key in cuts]
    axis_s=partition_wall(b,f"INT.{level}.south-hall","机房与走廊分隔",
                          (hall_domain[0],CORRIDOR_S),(hall_domain[1],CORRIDOR_S),
                          z,cap,PARTITION,[r[0] for r in boxes],level)
    for bounds,cid in boxes:
        interior_door(b,cid,axis_s,bounds,level,park_parallel=".stair-" in cid)
    west,east=rooms
    divider=west["bounds"][1]
    b.block(f"INT.{level}.divider","本层两教学机房独立防火分隔",
            (divider,east["bounds"][0],.316,11.55,z,cap),"secondary","wall",level,walk="obstacle")
    for name,(a,q),door in CORE_AXIS:
        insert_a=a+.015 if name=="west" else a
        b.block(f"INT.{level}.{name}.stair.south-wall","梯段与机房间实体墙",
                (insert_a,q,8.31,8.52,z,cap),"secondary","wall",level,walk="obstacle")
        if name=="east":
            b.block(f"INT.{level}.{name}.stair.west-wall","楼梯间西分隔墙",
                    (a-.211,a,8.51,11.55,z,cap),"secondary","wall",level,walk="obstacle")
        u_east=q-.013 if i==2 and name=="east" else q+.206
        b.block(f"INT.{level}.{name}.stair.east-wall","楼梯间东分隔墙",
                (q-.013 if u_east>q else q-.113,u_east,8.51,11.55,z,cap),
                "secondary","wall",level,walk="obstacle")
    if i==0:
        b.block("INT.L1.entry.nook-west","东门厅西隔墙",
                (46.28,46.51,6.06,11.55,z,cap),"secondary","wall",level,walk="obstacle")
        b.block("INT.L1.entry.nook-south","东门厅南隔墙",
                (46.51,49.325,5.98,6.17,z,cap),"secondary","wall",level,walk="obstacle")
        b.rooms.append({"id":"L1.VEST","level":"L1","name":"东入口候选门厅","use":"circulation","state":"inferred","fixture_ids":[]})
    if i<2:
        for left,right,side in [(0.316,WEST_TIER-.316,"west"),(EAST_TIER+.316,LENGTH-.316,"east")]:
            raw=[(opening(room[4]-left,1.07,z,z+2.21),room[0]) for room in SERVICES[i] if left<room[4]<right]
            svc=partition_wall(b,f"INT.{level}.{side}.services-hall","端翼内廊和附属空间",
                               (left,14.236),(right,14.236),z,cap,PARTITION,[x[0] for x in raw],level)
            for bounds,cid in raw:
                interior_door(b,cid+".entry",svc,bounds,level,False)
        for k,(cid,name,x0,x1,door,typ) in enumerate(SERVICES[i]):
            ids=service_furniture(b,cid,typ,x0,x1,z,level)
            b.rooms.append({"id":cid,"level":level,"name":name,"use":"support_room","state":"inferred","fixture_ids":ids})
            b.trace(f"hall-to-{cid}",level,[(38.15,HALL,z),(door,HALL,z),(door,15.45,z),(door,16.43,z)])
            if k in (0,2):
                b.block(cid+".divider","端翼附属空间实体分隔",
                        (x1,x1+.25,14.48,WING-.318,z,cap),"secondary","wall",level,walk="obstacle")


def model_stair(b,name,bounds,door_u,i):
    z0,z1=FLOORS[i],FLOORS[i+1]
    zh=(z0+z1)*.5
    level=f"L{i+1}"
    next_level=f"L{i+2}"
    low,right=bounds[0]+.083,core_limit(bounds)
    tread=.278
    steps=11
    run=tread*steps
    left=right-run
    vn0,vn1=10.096,11.435
    vs0,vs1=8.606,9.949
    north=(vn0+vn1)/2
    south=(vs0+vs1)/2
    primary=right+.41
    base=f"INT.{level}.stair.{name}"
    flight_points=[]
    for ascent,yl,yh,a,bz,direction in [
        ("lower",vn0,vn1,z0,zh,-1.0),("upper",vs0,vs1,zh,z1,1.0)
    ]:
        entry=right if direction<0 else left
        for j in range(steps):
            ua,ub=sorted((entry+direction*j*tread,entry+direction*(j+1)*tread))
            top=a+(bz-a)*(j+1)/steps
            b.block(f"{base}.{ascent}.step-{j+1:02}",f"{name}楼梯 {ascent}踏步 {j+1:02}",
                    (ua,ub,yl,yh,top-.202,top),"concrete","stair",level,
                    walk="support",sources=("F01","L01"))
            flight_points.append(((ua+ub)*.5,(yl+yh)*.5,top))
        underside=Solid()
        for y in [yl+.13,yh-.13]:
            underside.beam((entry,y,a-.17),(entry+direction*run,y,bz-.13),.089,"concrete",8)
        b.add(f"{base}.{ascent}.stringers","踏板下双梯梁",underside,"stair_stringer",level,sources=("L01",))
        rail=Solid()
        k=yl+.019 if ascent=="lower" else yh-.019
        rail.beam((entry,k,a+.945),(entry+direction*run,k,bz+.945),.026,"rail",8)
        for j in [1,4,7,10]:
            s=(j-.5)*tread
            u=entry+direction*s
            top=a+(bz-a)*j/steps
            rr=a+.945+(bz-a)*s/run
            rail.beam((u,k,top-.019),(u,k,rr),.022,"rail",8)
        b.add(f"{base}.{ascent}.rail","楼梯连续扶手与立杆",rail,"handrail",level,walk="obstacle")
    b.block(base+".middle","换向中平台",(low,left,8.61,11.453,zh-.23,zh),"concrete","stair",level,
            walk="support")
    switch=[(left-.43,north,zh),(left-.43,10.02,zh),(left-.43,south,zh)]
    path=[(door_u,HALL,z0),(door_u,11.38,z0),(primary,north,z0)]
    path.extend(flight_points[:steps])
    path.extend(switch)
    path.extend(flight_points[steps:])
    path.extend([(primary,south,z1),(primary,north,z1),(door_u,11.41,z1),(door_u,HALL,z1)])
    b.trace(f"{name}-stair-{level}-to-{next_level}",next_level,path,clearance=.22)
    b.rooms.append({"id":base,"level":level,"name":f"{name} 楼梯间","use":"stairwell","state":"inferred","fixture_ids":[]})


def build_interior(b):
    for i,z in enumerate(FLOORS):
        level=f"L{i+1}"
        floor_mesh(b,i,level,z)
        build_partitions(b,i,z,level)
        labs(b,i,z,level)
        if i<2:
            for key,bounds,door_u in CORE_AXIS:
                model_stair(b,key,bounds,door_u,i)

