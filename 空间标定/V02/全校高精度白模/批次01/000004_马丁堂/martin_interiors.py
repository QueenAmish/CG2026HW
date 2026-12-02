"""Floor spaces, actual stair paths and room-specific furniture and equipment."""

import math

import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

from martin_common import (EAVE, L1_FLOOR_DEPTH, SOUTH_DOOR_WIDTH, SOUTH_SILL_Y, WALL, XE, XW, YS, YN, Z,
                           cuboid, eased_box, elliptical_arch, prism, rotated,
                           sphere, tube, turned)
from martin_facades import lion


WEST,EAST = XW+WALL,XE-WALL
FRONT,BACK = YS+WALL,YN-WALL
HALL_LOW,HALL_HIGH = 7.65,9.72
STAIR_W,STAIR_E = -10.63,-5.83
STAIR_IN,STAIR_OUT = -9.42,-7.00
STAIR_LANE_S,STAIR_LANE_N = 3.68,7.28
VOID = box(STAIR_W-.013,FRONT+.19,STAIR_E+.013,STAIR_LANE_N-.003)
LEVELS=tuple(Z)


def room_column(breaks, specs):
    return [(a,b,*s) for a,b,s in zip(breaks[:-1],breaks[1:],specs,strict=True)]


X=(WEST,-18.05,STAIR_W,STAIR_E,5.75,12.40,18.60,EAST)
UP={
    "L1":{
        "south":[("西端接待及侧门","lobby"),("档案和材料工作间","work"),("西楼梯","stairwell"),
                 ("南门厅与石狮","entrance"),("学院接待办公室","office"),("系务办公室","office"),("值班与茶水","service")],
        "north":[("出土材料整理展示","display"),("人类学研讨室","seminar"),("北侧资料室","archive"),
                 ("一楼中厅","L1hall"),("小型工作会谈","seminar"),("教师工作室","office"),("清洁卫生间","service")],
    },
    "L2":{
        "south":[("教师工作室西间","office"),("学生讨论和访谈","seminar"),("西楼梯","stairwell"),
                 ("课前资料与交流","seminar"),("教学助理办公室","office"),("教材及教具管理","archive"),("茶点及备课间","service")],
        "north":[("人类学资料研习","reading"),("教师办公室","office"),("投影课件准备室","work"),
                 ("二楼中厅","L2hall"),("民族志研讨室","seminar"),("考古资料翻阅室","reading"),("楼层维护间","work")],
    },
    "L3":{
        "south":[("研究工作室西端","work"),("组会和田野讨论","seminar"),("西楼梯","stairwell"),
                 ("共同科研讨论间","seminar"),("计算与记录工作室","office"),("编目工作桌间","work"),("器材整理空间","work")],
        "north":[("西侧紧凑陈列保管","archive"),("体质人类学工作间","lab"),("教学托盘准备间","lab"),
                 ("专题资料阅览","reading"),("陈列与教学器件","display"),("办公室","office"),("洗手和小型设备间","service")],
    },
    "B1":{
        "south":[("维护设备与工具","machinery"),("半地下整理工位","work"),("西楼梯","stairwell"),
                 ("集中档案保管","archive"),("工具车与标本托盘","work"),("馆舍后勤保管","archive"),("清洁维护","service")],
        "north":[("备件整理和移运","work"),("旧档案保管","archive"),("施工维护工具房","work"),
                 ("供通风和维护的设备空间","machinery"),("料件和教学储柜","archive"),("建筑条件维护","machinery"),("储物和工作灯空间","work")],
    },
}


def center(parts):
    x0,y0,x1,y1=parts
    return (x0+x1)*.5,(y0+y1)*.5


def attach(hall, key, room, role="furniture", state=None):
    return hall.group(f"interior.{room['id']}.{key}",role,room["source_ids"],state=state or ("photo_estimated" if room["use"]=="L2hall" else "inferred"),
                      level=room["level"],room=room["id"],walk="obstacle")


def at(add,x,y,orientation=0):
    return lambda material,mesh,smooth=False:add(material,rotated(mesh,orientation,x,y),smooth)


def table(add,z,w=1.24,d=.64,height=.759, drawers=False):
    w2,d2=w/2,d/2
    add("desk",eased_box(-w2,-d2,w2,d2,z+height-.041,z+height,.014))
    for x in (-w2+.073,w2-.074):
        for y in (-d2+.064,d2-.065):
            add("handrail",eased_box(x-.022,y-.021,x+.022,y+.021,z,z+height-.040,.006))
            add("dark",cuboid(x-.025,y-.024,x+.025,y+.024,z+.001,z+.021))
    for xx in (-w2+.083,w2-.083):
        add("desk",cuboid(xx-.018,-d2+.065,xx+.018,d2-.06,z+height-.13,z+height-.038))
    add("desk",cuboid(-w2+.075,d2-.091,w2-.075,d2-.061,z+height-.112,z+height-.038))
    if drawers:
        add("panel",eased_box(-w2+.088,-d2+.043,-w2+.43,d2-.048,z+.299,z+height-.047,.01))
        for q in np.linspace(z+.35,z+height-.12,3):
            add("handrail",tube([(-w2+.141,-d2+.033,q),(-w2+.331,-d2+.033,q)],.009,9),True)


def chair(add,z, style="lecture"):
    color="seat"
    if style=="office":
        stem=turned(0,0,[(z+.067,.047),(z+.28,.032),(z+.40,.037),(z+.442,.081)],17)
        add("handrail",stem,True)
        for i in range(5):
            ang=i*math.tau/5
            px,py=.238*math.cos(ang),.238*math.sin(ang)
            add("handrail",tube([(0,0,z+.088),(px*.79,py*.79,z+.079),(px,py,z+.042)],.02,11),True)
            add("dark",sphere(px,py,z+.038,.035,.027,.036,13,7),True)
    else:
        for s in (-1,1):
            for e in (-1,1):
                add("handrail",tube([(s*.184,e*.177,z+.005),(s*.17,e*.155,z+.435)],.014,10),True)
    add(color,eased_box(-.216,-.208,.216,.197,z+.419,z+.477,.027))
    for x in (-.165,.165):
        add("handrail",tube([(x,.134,z+.433),(x,.169,z+.629),(x,.184,z+.824)],.013,10),True)
    add(color,eased_box(-.209,.165,.209,.209,z+.632,z+.835,.028))


def shelves(add,z,w=1.38,d=.375,h=1.963,closed=False,archives=False):
    r=w*.5
    add("panel",eased_box(-r,-d/2,r,d/2,z,z+.092,.015))
    add("panel",cuboid(-r,d/2-.017,r,d/2,z+.088,z+h))
    for x in (-r,r-.036):
        add("panel",eased_box(x,-d/2,x+.036,d/2,z+.087,z+h,.007))
    for row in range(5):
        b=z+.094+row*(h-.148)/4
        add("panel",eased_box(-r+.036,-d/2,r-.036,d/2,b,b+.031,.007))
        if row==4 or closed:
            continue
        v=-r+.074
        while v<r-.13:
            step=(.165 if archives else .034+(round(v*1000)%6)*.009)
            right=min(v+step-.006,r-.045)
            if right-v<.013:
                break
            rise=.201 if archives else .141+(round(v*1000)%5)*.025
            add("tag" if round(v*1000)%3==0 else "desk",eased_box(v,-d/2+.035,right,d/2-.034,b+.032,b+.032+rise,.006))
            if archives:
                add("dark",cuboid(v+.047,-d/2+.023,min(v+.10,right-.01),-d/2+.037,b+.119,b+.143))
            v+=step
    if closed:
        for s in (-1,1):
            left= -r+.04 if s==-1 else .017
            right= -.018 if s==-1 else r-.04
            add("panel",eased_box(left,-d/2-.037,right,-d/2+.002,z+.108,z+h-.028,.011))
            x=s*.069
            add("handrail",tube([(x,-d/2-.056,z+.90),(x,-d/2-.097,z+.96),(x,-d/2-.097,z+1.1),(x,-d/2-.056,z+1.14)],.008,11),True)


def monitor(add,z, left=False):
    direction=-1 if left else 1
    add("screen",eased_box(-.228,-.055,.228,.006,z+.20,z+.46,.014))
    add("dark",eased_box(-.247,-.029,.247,.038,z+.168,z+.485,.021))
    add("device",tube([(0,.061,z+.042),(0,.058,z+.224)],.025,13),True)
    add("device",eased_box(-.129,-.01,.129,.145,z+.013,z+.044,.017))
    add("desk",eased_box(-.207,-.312,.205,-.198,z+.012,z+.030,.008))
    for j in range(10):
        x=-.173+j*.038
        for i in range(3):
            y=-.291+i*.029
            add("frame",cuboid(x-.014,y-.010,x+.014,y+.010,z+.030,z+.034))
    add("device",sphere(direction*.27,-.249,z+.025,.033,.049,.018,14,9),True)


def microscope(add,z):
    add("device",eased_box(-.145,-.124,.145,.149,z,z+.042,.025))
    add("device",tube([(0,.100,z+.031),(0,.116,z+.175),(0,.115,z+.307),(0,.068,z+.346),(0,-.018,z+.349)],.038,14),True)
    add("dark",eased_box(-.102,-.094,.102,.074,z+.121,z+.146,.013))
    add("stone",eased_box(-.029,-.068,.027,-.007,z+.147,z+.152,.004))
    add("frame",tube([(0,-.041,z+.163),(0,-.027,z+.288)],.019,15),True)
    for i in (-1,1):
        add("device",tube([(i*.038,-.020,z+.305),(i*.058,-.084,z+.421)],.020,14),True)
    add("handrail",tube([(-.076,.11,z+.213),(.076,.11,z+.213)],.032,14),True)


def document_boards(add,z,x,y,axis="y",w=1.7):
    board=eased_box(x-w/2,y-.030,x+w/2,y+.030,z,z+.99,.012)
    edge=eased_box(x-w/2+.058,y-.042,x+w/2-.058,y-.028,z+.057,z+.937,.013)
    if axis=="x":
        board=rotated(trans(board,-x,-y,0),math.pi/2,x,y)
        edge=rotated(trans(edge,-x,-y,0),math.pi/2,x,y)
    add("dark",board)
    add("screen",edge)


def trans(mesh,dx,dy,dz):
    return {"vertices":[(x+dx,y+dy,z+dz) for x,y,z in mesh["vertices"]],"faces":mesh["faces"]}


def ceiling_lamps(hall, room, top, count=2):
    q=attach(hall,"fluorescent_and_fitting",room,"equipment")
    x0,y0,x1,y1=room["local_bounds_m"]
    cx=(x0+x1)/2
    for y in np.linspace(y0+.74,y1-.74,count):
        l=min((x1-x0)*.52,2.5)*.5
        q("stone",eased_box(cx-l,y-.062,cx+l,y+.061,top-.076,top-.017,.013))
        for yy in (y-.031,y+.033):
            q("screen",tube([(cx-l+.043,yy,top-.079),(cx+l-.041,yy,top-.079)],.016,11),True)


def teaching_hall(hall, room, ring):
    x0,y0,x1,y1=room["local_bounds_m"]
    f=Z[room["level"]]
    lecture=room["use"]=="L2hall"
    main=attach(hall,"middle_hall_tables_and_seats",room)
    control=attach(hall,"lecture_setup",room,"equipment")
    layout_y=(y0+1.46,y1-1.46)
    if lecture:
        for x in np.linspace(x0+2.16,x1-2.73,6):
            for y in layout_y:
                table(at(main,x,y,math.pi/2),f,2.23,.552,.765)
                for dy in (-.665,0,.64):
                    chair(at(main,x+.51,y+dy,math.pi/2),f)
        cy=(y0+y1)/2
        frame_low,frame_high=f+1.01,f+3.095
        panel=eased_box(x0+.061,cy-2.12,x0+.102,cy+2.12,frame_low,frame_high,.013)
        control("dark",panel)
        control("screen",eased_box(x0+.098,cy-2.047,x0+.105,cy+2.047,frame_low+.059,frame_high-.063,.006))
        control("handrail",tube([(x0+.139,cy-2.18,frame_high+.04),(x0+.139,cy+2.18,frame_high+.04)],.041,16),True)
        x,y=(x0+x1)/2+.28,cy-.01
        control("device",eased_box(x-.242,y-.19,x+.242,y+.19,ring-.56,ring-.418,.027))
        control("frame",tube([(x,y,ring-.427),(x,y,ring-.08)],.023,13),True)
        control("screen",tube([(x-.268,y+.072,ring-.487),(x-.224,y+.072,ring-.487)],.057,15),True)
        for y in (y0+.30,y1-.30):
            control("dark",eased_box(x0+.122,y-.127,x0+.247,y+.127,f+2.81,f+3.03,.02))
        t=at(main,x0+1.18,y0+.70,math.pi/2)
        table(t,f,1.29,.57,drawers=True)
        monitor(t,f+.765)
        outer=box(x0,y0,x1,y1)
        trim=hall.group(f"interior.{room['id']}.lecture_cornice","detail",("MT-L2",),state="photo_estimated",
                        level=room["level"])
        for style,width,zlo,zhi in (("trim",.139,-.115,-.074),("stone",.202,-.072,-.029),("trim",.246,-.028,-.013)):
            trim(style,prism(outer.difference(outer.buffer(-width,join_style=2)),ring+zlo,ring+zhi))
    else:
        for x in (-3.00,2.83):
            table(at(main,x,y0+1.84,math.pi/2),f,2.47,.78)
            for side in (-1,1):
                for dy in (-.76,0,.76):
                    chair(at(main,x+side*.63,y0+1.84+dy,side*math.pi/2),f)
        table(at(main,x0+1.77,y1-.80),f,1.66,.74,drawers=True)
        control("dark",eased_box(x1-.13,y0+1.73,x1-.071,y0+5.53,f+1.04,f+2.46,.022))
        control("screen",eased_box(x1-.142,y0+1.83,x1-.126,y0+5.426,f+1.11,f+2.38,.007))
        control("device",eased_box(x1-1.21,y0+3.86,x1-.41,y0+4.39,f,f+1.03,.025))
    ceiling_lamps(hall,room,ring,4)


def generic_room(hall,room,top):
    z=Z[room["level"]]
    x0,y0,x1,y1=room["local_bounds_m"]
    cx,cy=center(room["local_bounds_m"])
    use=room["use"]
    add=attach(hall,"fixtures",room)
    north=cy>HALL_HIGH
    far=(y1-.66) if north else (y0+.77)
    angle=0 if north else math.pi
    if use in {"stairwell","circulation"}:
        return
    if use=="entrance":
        lion(hall,f"interior.{room['id']}.west_lion",(-2.27,y0+1.55,z),mirrored=False,room=room["id"])
        lion(hall,f"interior.{room['id']}.east_lion",(2.27,y0+1.55,z),mirrored=True,room=room["id"])
        for s in (-1,1):
            pp=at(add,4.97*s,cy,math.pi*.5*s)
            shelves(pp,z,1.19,.31,1.62,closed=True)
        ceiling_lamps(hall,room,top,3)
        return
    if use in {"L1hall","L2hall"}:
        teaching_hall(hall,room,top)
        return
    if use in {"archive","reading","work","lobby","display","machinery","service","office","lab","seminar"}:
        count=2 if use in {"archive","reading"} or (x1-x0)>7.9 else 1
        ranges=[x1-1.04] if use=="lobby" else np.linspace(x0+1.04,x1-1.01,count)
        for x in ranges:
            shelves(at(add,x,far,angle),z,1.31,.38,1.874 if room["level"]!="B1" else 1.70,
                    closed=use in {"office","lobby","service","lab","machinery"},archives=use in {"archive","lab"})
    if use in {"office","reading","lab","lobby","work","seminar","service"}:
        typ=math.pi/2
        y=cy+(.20 if north else -.16)
        table(at(add,cx+.53,y,typ),z,2.58 if use in {"lab","seminar"} else 1.68,.76,drawers=(use!="seminar"))
        for dy in (-.56,.63) if use in {"seminar","lab","reading"} else (0.,):
            chair(at(add,cx+1.12,y+dy,typ),z,"office" if use in {"office","work","lab"} else "lecture")
        if use in {"lab","office","work","lobby"}:
            equip=attach(hall,"room_devices",room,"equipment")
            monitor(at(equip,cx+.53,y-.21,-math.pi/2),z+.76)
            if use=="lab":
                microscope(at(equip,cx+.52,y+.76,math.pi/2),z+.76)
            if use in {"work","lab"}:
                cart=at(equip,cx-1.13,y+.96)
                for zz in (z+.14,z+.48,z+.813):
                    cart("panel",eased_box(-.245,-.378,.245,.378,zz,zz+.029,.012))
                for u in (-.20,.20):
                    for v in (-.324,.331):
                        cart("handrail",tube([(u,v,z+.081),(u,v,z+.834)],.014,12),True)
                        cart("frame",sphere(u,v,z+.034,.032,.029,.033,12,8),True)
        if use=="seminar":
            for dy in (-.71,.74):
                chair(at(add,cx-.08,y+dy,-typ),z)
            b=attach(hall,"whiteboard",room,"equipment")
            document_boards(b,z+1.07,x0+.082,cy,"x",1.69)
    if use=="display":
        for k in (-1,1):
            x=cx+k*.99
            y=cy+.62
            add("stone",eased_box(x-.60,y-.36,x+.60,y+.36,z,z+.906,.027))
            for dx,dy in [(-.56,-.34),(-.56,.34),(.56,-.34),(.56,.34)]:
                add("frame",cuboid(x+dx-.013,y+dy-.013,x+dx+.013,y+dy+.013,z+.896,z+1.373))
            for dy in (-.34,.34):
                add("frost",cuboid(x-.555,y+dy-.009,x+.555,y+dy+.009,z+.912,z+1.326))
            add("frost",eased_box(x-.567,y-.346,x+.567,y+.346,z+1.321,z+1.349,.009))
            add("stone",turned(x-.1,y,[(z+.904,.069),(z+.972,.085),(z+1.109,.124),(z+1.18,.052),(z+1.219,.068)],26),True)
    if use=="machinery":
        eq=attach(hall,"mechanical_support",room,"equipment")
        stem=cx-1.17,cy+.4
        eq("base",eased_box(stem[0]-.44,stem[1]-.29,stem[0]+.44,stem[1]+.29,z,z+.16,.024))
        for i in range(2):
            x=stem[0]+i*.79
            y=stem[1]
            eq("device",eased_box(x-.29,y-.22,x+.29,y+.22,z+.15,z+1.113,.033))
            eq("dark",tube([(x,y-.214,z+.79),(x,y-.235,z+.79)],.15,24),True)
            for v in np.linspace(-.099,.1,7):
                eq("device",tube([(x-.122,y-.246,z+.79+v),(x+.122,y-.246,z+.79+v)],.0058,8),True)
            eq("handrail",tube([(x,y+.22,z+.89),(x,y+.45,z+1.067),(x,y+.45,z+1.31),(x+.53,y+.45,z+1.31)],.047,16),True)
        shelves(at(add,x0+.80,far,angle),z,1.23,.39,1.698,closed=True)
    if use=="service":
        holder=attach(hall,"wash_counter_and_fittings",room,"equipment")
        x=x0+.87;y=cy+.87
        p=at(holder,x,y)
        p("panel",eased_box(-.435,-.269,.435,.269,z,z+.771,.028))
        top_shape=box(-.47,-.303,.47,.303).difference(Point(.06,0).buffer(.188,quad_segs=24))
        p("trim",prism(top_shape,z+.763,z+.809))
        p("stone",turned(.06,0,[(z+.666,.032),(z+.686,.097),(z+.765,.175),(z+.793,.187),(z+.807,.188)],32),True)
        p("handrail",tube([(.06,.228,z+.801),(.06,.228,z+1.005),(.06,.061,z+1.027),(.06,.06,z+.969)],.014,14),True)
        p("stone",eased_box(-.38,.255,.37,.280,z+1.115,z+1.575,.007))
    if use=="archive":
        shelf2=at(add,x0+.37,cy-math.copysign(.72,cy-8),-math.pi/2)
        shelves(shelf2,z,1.67,.399,1.7,closed=False,archives=True)
        t=at(add,cx+1.09,cy-.08,math.pi/2)
        table(t,z,1.34,.69)
    ceiling_lamps(hall,room,top,2 if x1-x0<8 else 3)


def portal_wall(hall,name,level,x0,x1,y,top,entries):
    z=Z[level]
    cuts=[]
    frame=hall.group(f"interior.{level}.{name}.doors","door",("MT-L2" if level=="L2" else "MT-ID",),state="inferred",level=level,walk="obstacle")
    for tag,x,width,special in entries:
        xlo,xhi=x-width/2,x+width/2
        if special:
            shape=elliptical_arch(x,width/2,z,z+2.44,.205,47)
            t=z+2.33
            transom=shape.intersection(box(xlo,t,xhi,top))
            frame("frost",prism(transom.buffer(-.021),y-.038,y+.035,"xz"))
            frame("frame",prism(transom.difference(transom.buffer(-.057)),y-.073,y+.065,"xz"))
            for m in np.linspace(xlo+.17,xhi-.17,max(5,round(width/.167))):
                u=box(m-.012,t,m+.012,top).intersection(transom)
                if u.area>0.00001:
                    frame("frame",prism(u,y-.082,y+.063,"xz"))
        else:
            shape=box(xlo,z-.001,xhi,z+2.225)
        cuts.append(shape)
        trace=shape.buffer(.049,quad_segs=6).difference(shape).intersection(box(x0,z,x1,top))
        if trace.area>1e-6:
            frame("frame",prism(trace,y-.112,y+.111,"xz"))
    wall=box(x0,z,x1,top).difference(unary_union(cuts))
    hall.add(f"interior.{level}.{name}.wall","interior",prism(wall,y-.088,y+.088,"xz"),"wall",("MT-ID",),
             state="inferred",level=level,walk="obstacle")


def build_levels(hall):
    tops={"B1":Z["L1"]-.216,"L1":Z["L2"]-.224,"L2":Z["L3"]-.224,"L3":EAVE-.295}
    for level in LEVELS:
        z,top=Z[level],tops[level]
        plan=box(WEST-.008,FRONT-.008,EAST+.008,BACK+.008)
        if level!="B1":
            plan=plan.difference(VOID)
        if level=="L1":
            plan=plan.difference(box(-SOUTH_DOOR_WIDTH/2,SOUTH_SILL_Y[0],SOUTH_DOOR_WIDTH/2,SOUTH_SILL_Y[1]))
        hall.add(f"interior.{level}.volume_slab","floor",prism(plan,z-L1_FLOOR_DEPTH,z),"floor",("MT-SCALE",),state="inferred",level=level,walk="support")
        if level=="L3":
            hall.add("interior.L3.ceiling","interior",cuboid(WEST,FRONT,EAST,BACK,top,top+.117),"ceiling",("MT-ROOF",),state="inferred",level="roof",walk="obstacle")
        if level=="B1":
            hall.anchor(f"interior.{level}.volume_slab",21 if len(hall.rows[f"interior.{level}.volume_slab"]["vertices"])>21 else 2)
        hall.room(level+".PASS",level,"主走廊","corridor",(WEST,HALL_LOW+.088,EAST,HALL_HIGH-.088))
        for side,y in (("south",HALL_LOW),("north",HALL_HIGH)):
            front=side=="south"
            yy0,yy1=(FRONT,HALL_LOW-.09) if front else (HALL_HIGH+.09,BACK)
            rows=room_column(X,UP[level][side]);entries=[]
            for idx,(x0,x1,name,use) in enumerate(rows,1):
                key=f"{level}.{side[0].upper()}{idx:02d}"
                space=(x0+.093,yy0+.057,x1-.093,yy1-.048)
                c=(x0+x1)*.5
                special=(use in {"L2hall","L1hall","entrance"})
                width=1.03 if not special else (2.45 if use=="L2hall" else 2.18)
                if use=="stairwell":
                    width=x1-x0-.09
                if use=="L2hall":
                    c=4.03;width=2.15
                source=("MT-L2", "MT-L2-RECENT") if use=="L2hall" else (("MT-L1","MT-2024F") if use=="L1hall" else
                       (("MT-PRESS","MT-S1") if use=="entrance" else (("MT-L3",) if use=="lab" else (("MT-SCALE","MT-MEM") if level=="B1" else ("MT-ID",)))))
                room=hall.room(key,level,name,use,space,state="documented" if use in {"L2hall","L1hall"} else "inferred",sources=source,entry=(c,y))
                if use!="stairwell":
                    generic_room(hall,room,top)
                entries.append((key,c,width,special))
            portal_wall(hall,side,level,WEST,EAST,y,top,entries)
            for k,x in enumerate(X[1:-1]):
                hall.add(f"interior.{level}.{side}.divider{k}","interior",cuboid(x-.086,yy0,x+.086,yy1,z,top),"wall",("MT-ID",),
                         state="inferred",level=level,walk="obstacle")
        if level=="L3":
            long_west_zone(hall,top)


def long_west_zone(hall,top):
    # Three intervals within a two-metre deep candidate strip on the west wing's long side.
    zz=Z["L3"]
    x0,x1=WEST+.22,WEST+20.22
    y0,y1=BACK-2.28,BACK-.185
    existing=[room for room in hall.rooms if room["level"]=="L3" and room["use"] in {"lab","archive"} and room["id"].split('.')[1].startswith('N') and room["local_bounds_m"][0]<x1]
    for r in existing:
        r["historical_program_note"]="西翼条状用房为2×20 m的设计对应，贴边与分段待核。"
    for i,x in enumerate(np.linspace(x0+.92,x1-.87,9)):
        cell=next((r for r in existing if r["local_bounds_m"][0]<x<r["local_bounds_m"][2]),None)
        if not cell:
            continue
        bx0,_,bx1,_=cell["local_bounds_m"]
        x=max(bx0+.69,min(bx1-.69,x))
        if i<3:
            rack=attach(hall,"historic_west_archive_sequence",cell)
            shelves(at(rack,x,y1-.22),zz,1.30,.37,1.82,archives=True)
        else:
            tb=attach(hall,"historic_west_scientific_sequence",cell)
            table(at(tb,x,y1-.53),zz,1.30,.66)
            eq=attach(hall,"west_science_optics",cell,"equipment")
            if i%2==0:
                microscope(at(eq,x,y1-.51),zz+.76)
            else:
                a=at(eq,x,y1-.49)
                a("frame",eased_box(-.247,-.141,.247,.141,zz+.755,zz+.794,.013))
                a("device",tube([(-.188,.099,zz+.797),(-.188,.099,zz+1.243),(.168,.099,zz+1.243),(.168,.099,zz+.81)],.022,12),True)
                a("device",eased_box(-.065,.044,.099,.135,zz+1.056,zz+1.223,.014))
                a("handrail",tube([(.012,.064,zz+1.073),(.012,-.031,zz+1.007)],.028,13),True)


def tread_flights(hall,zi,zf,lower):
    high=zi+(zf-zi)*.5
    n1=max(7,round((high-zi)/.175))
    n2=max(7,round((zf-high)/.175))
    run=STAIR_LANE_N-STAIR_LANE_S
    a=hall.group(f"interior.{lower}.stairs.upward","stair",("MT-SCALE","MT-L2"),state="inferred",level=lower,walk="support")
    rail=hall.group(f"interior.{lower}.stairs.stanchions","handrail",("MT-ID",),state="inferred",level=lower,walk="obstacle")
    route=[(STAIR_IN,8.30,zi),(STAIR_IN,STAIR_LANE_N+.06,zi)]
    for x,back,count,lo,top in ((STAIR_IN,True,n1,zi,high),(STAIR_OUT,False,n2,high,zf)):
        width=1.60
        anchors=[]
        for i in range(count):
            left=STAIR_LANE_N-(i+1)*run/count if back else STAIR_LANE_S+i*run/count
            right=left+run/count
            current=lo+(top-lo)*(i+1)/count
            a("stone",cuboid(x-width/2,left,x+width/2,right,current-.147,current))
            tread_front=right-.014 if back else left+.014
            a("trim",tube([(x-width/2+.014,tread_front,current-.018),(x+width/2-.015,tread_front,current-.018)],.012,10),True)
            route.append((x,(left+right)*.5,current))
            if i%2==0 or i==count-1:
                anchors.append(((left+right)*.5,current))
        for s in (-1,1):
            v=x+s*(width/2-.062)
            for y,h in anchors:
                rail("handrail",tube([(v,y,h+.015),(v,y,h+.925)],.016,10),True)
                rail("stone",turned(v,y,[(h,.034),(h+.019,.032)],12),True)
            rail("handrail",tube([(v,y,h+.925) for y,h in anchors],.036,13),True)
            rail("handrail",tube([(v,y,h+.434) for y,h in anchors],.014,10),True)
        low_y,high_y=STAIR_LANE_S,STAIR_LANE_N
        lk,lk2=(top-.18,lo-.16) if back else (lo-.16,top-.17)
        profile=Polygon(((low_y,lk-.15),(high_y,lk2-.15),(high_y,lk2+.018),(low_y,lk+.018)))
        a("base",prism(profile,x-width*.429,x+width*.427,"yz"))
        if back:
            a("stone",cuboid(STAIR_W+.087,FRONT+.237,STAIR_E-.088,STAIR_LANE_S,high-.202,high))
            route.extend([(STAIR_IN,3.28,high),(STAIR_OUT,3.28,high)])
            y=FRONT+.33
            for x1 in np.linspace(STAIR_IN-.61,STAIR_OUT+.68,7):
                rail("handrail",tube([(x1,y,high),(x1,y,high+.939)],.015,10),True)
            rail("handrail",tube([(STAIR_IN-.70,y,high+.94),(STAIR_OUT+.78,y,high+.94)],.034,11),True)
    route.extend([(STAIR_OUT,7.44,zf),(STAIR_OUT,8.31,zf)])
    return route


def routing(hall, porches):
    hall.path("south_forecourt_to_L1", "L1", [*porches["south_main"].route,
                                              (0,YS+.189,Z["L1"]),(0,YS+.89,Z["L1"]),(0,4.29,Z["L1"]),(0,8.36,Z["L1"]),
                                              (0,9.15,Z["L1"]),(0,10.12,Z["L1"]),(0,11.13,Z["L1"])])
    hall.path("north_steps_to_first_floor", "L1", [*porches["north_main"].route,
                                                    (0,YN-.189,Z["L1"]),(0,YN-.73,Z["L1"]),(0,YN-2.14,Z["L1"])],clearance=.19)
    hall.path("southwest_side_to_corridor", "L1", [*porches["west_side"].route,
                                                     (-23.75,YS+.19,Z["L1"]),(-23.60,2.36,Z["L1"]),(-23.57,3.25,Z["L1"])],clearance=.145)
    hall.path("first_floor_central_to_stair", "L1",[(0,8.39,Z["L1"]),(STAIR_IN,8.39,Z["L1"]),(STAIR_IN,8.30,Z["L1"])])
    for a,b in zip(LEVELS,LEVELS[1:]):
        rs=tread_flights(hall,Z[a],Z[b],a)
        if a=="B1":
            hall.path("L1_to_basement_service", "B1", list(reversed(rs)), clearance=.18)
        else:
            hall.path(f"{a}_to_{b}_western_stair",b,rs,clearance=.19)
    hall.path("second_floor_middle_hall", "L2", [(STAIR_OUT,8.31,Z["L2"]),(STAIR_OUT,9.02,Z["L2"]),
                                                  (4.03,9.02,Z["L2"]),(4.03,9.68,Z["L2"]),(4.03,10.31,Z["L2"])])
    research=(X[0]+X[1])*.5
    hall.path("third_floor_research_corridor", "L3", [(STAIR_OUT,8.31,Z["L3"]),(STAIR_OUT,8.88,Z["L3"]),
                                                       (research,8.88,Z["L3"]),(research,10.04,Z["L3"])],clearance=.20)
    for room in hall.rooms:
        root=f"interior.{room['id']}."
        room["fixture_ids"]=[key for key,row in hall.rows.items() if key.startswith(root) and row["room"]==room["id"]]
