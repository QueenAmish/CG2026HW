"""369's partial floors, gym rooms, doors and independently sampled vertical routes."""
from __future__ import annotations

import math

from gym_exterior import deco_door,handrail,openings_wall,staircase
from gym_mesh import Solid,facade_place,ring_slab
from gym_fitness import build_fitness

P="GYM369-PRELIM"
D="GYM369-DESIGN"
Q="GYM369-ROOMS"

def room_test_data(m):
    for s in m.d["rooms"]:
        if s["id"]=="B1-GYM":
            s["rect"]=[18,-13,35,14]
        if s["id"]=="L3-CONTROL":
            s["rect"]=[24,37.4,34,42.6]
        if s["id"]=="L3-AV":
            s["rect"]=[-34,37.4,-24,42.6]
    return m.d["rooms"]

def wall_with_room_door(m,r,door_side,door_center,ceil):
    x0,y0,x1,y1=r["rect"]
    z=m.z[r["level"].lower()]
    g,doors=Solid(),Solid()
    key=r["id"]
    for side in "SENW":
        is_x=side in "EW"
        length=(y1-y0) if is_x else (x1-x0)
        center=((y0+y1)/2 if is_x else (x0+x1)/2)
        f=facade_place(side,0)
        w=1.50 if r["level"]=="B1" and "LOCK" not in key else 1.18
        u=(y0 if side=="S" else y1 if side=="N" else x0 if side=="W" else x1)
        def place(t,n,q,side=side,u=u,f=f):
            x,y,h=f(t,n,q)
            return (x+u,y,h) if side in "EW" else (x,y+u,h)
        openings=[(door_center,z,z+2.18,w,False)] if door_side==side else []
        wall=openings_wall(center-length/2,center+length/2,z,ceil,openings,place,-.18,.03)
        g.extend(wall)
        if openings:
            deco_door(doors,door_center,z,z+2.18,w,place,passed=True)
    m.create(f"369-{key}-walls",f"{r['name']} 隔墙与门洞","wall",r["level"],g,["wall_inside"],"inferred",
             [P,Q] if r["level"]=="B1" else [P,D],walk="obstacle")
    if doors.faces:
        m.create(f"369-{key}-leave",f"{r['name']} 门框和门扇","door",r["level"],doors,["frame","trim","glass"],
                 "inferred",P)

def spot_table(g,x,y,z,w=1.3,d=.65,h=.75,mat=0):
    g.box(x-w/2,y-d/2,z+h,x+w/2,y+d/2,z+h+.065,mat)
    for xx in (x-w*.425,x+w*.425):
        for yy in (y-d*.40,y+d*.40):
            g.box(xx-.043,yy-.043,z,xx+.043,yy+.043,z+h,1)

def bench(g,x,y,z,width=2,angle=0):
    pieces=[(-width/2,-.26,.445,width/2,.26,.54)]
    for q in (-width*.41,width*.41):
        pieces.append((q-.13,-.19,0,q+.13,.19,.46))
    g.rotated_boxes(pieces,(x,y,z),angle,0)

def rack(g,x,y,z,w=1.80,depth=.48,h=1.78):
    for xx in [x-w*.47,x+w*.47]:
        for yy in [y-depth*.43,y+depth*.43]:
            g.box(xx-.028,yy-.028,z,xx+.028,yy+.028,z+h,1)
    for spacing in [.13,.57,1.07,1.57]:
        if spacing<h-.08:
            g.box(x-w/2,y-depth/2,z+spacing,x+w/2,y+depth/2,z+spacing+.045,0)
            for i in (-1,0,1):
                g.box(x+i*w*.24-.115,y-.13,z+spacing+.045,x+i*w*.24+.115,y+.12,z+spacing+.19,2)

def locker(g,x,y,z,w=3.6):
    for i in range(int(w/.38)):
        a=x-w/2+i*.38
        g.box(a,y-.25,z,a+.363,y+.25,z+1.9,0)
        for h in [.36,1.14]:
            g.box(a+.25,y+.255,z+h,a+.317,y+.276,z+h+.092,1)
            g.box(a+.023,y+.249,z+h-.18,a+.341,y+.259,z+h+.19,2)

def fixtures_for(m,r):
    key,layer=r["id"],r["level"]
    z=m.z[layer.lower()]
    x0,y0,x1,y1=r["rect"]
    cx,cy=(x0+x1)/2,(y0+y1)/2
    g=Solid()
    source=Q if layer=="B1" else P
    kind="furniture"
    if key=="B1-WUSHU" or key=="B1-TAEK":
        for i in range(10):
            for j in range(9):
                x,y=cx-5+i,cy-4.5+j
                g.box(x+.013,y+.013,z,x+.986,y+.987,z+.049,(i+j)%2)
        for j in (-1,0,1):
            x,y=cx+4*j,y1-3.36
            g.bar((x,y,z+.003),(x,y,z+.16),.32,14,1)
            g.bar((x,y,z+.13),(x,y,z+.69),.063,8,1)
            g.bar((x,y,z+.61),(x,y,z+1.68),.20,14,2)
            g.bar((x-.22,y,z+1.0),(x+.22,y,z+1.0),.038,8,0)
        rack(g,x0+2,y0+2,z)
        bench(g,x1-2.6,y0+2,z,2.85)
        kind="equipment"
        source=["GYM369-B1",Q]
    elif key=="B1-DANCE":
        for i in range(32):
            x=cx-8+i*.5
            for j in range(2):
                y=cy-6+6*j+.21*(i%2)
                g.box(x+.014,y,z,x+.488,min(cy+6,y+5.99),z+.020,0)
        for i in range(12):
            t=x0+1.25+i*1.18
            g.box(t,y0+.205,z+.19,t+1.15,y0+.239,z+2.75,2)
            g.bar((t,y0+.22,z+.96),(t,y0+.50,z+.965),.030,6,1)
        g.bar((x0+1.22,y0+.48,z+1.00),(x1-2.26,y0+.48,z+1.00),.052,9,1)
        bench(g,x1-2.3,y1-1.3,z,3.1)
        kind="equipment"
    elif key=="B1-TT":
        for i in (-1,0,1):
            for j in (-1,0,1):
                x,y=cx+i*5.9,cy+j*6.65
                g.box(x-1.37,y-.762,z+.71,x+1.37,y+.762,z+.76,0)
                g.box(x-1.37,y-.025,z+.767,x+1.37,y+.025,z+.785,2)
                g.box(x-.014,y-.84,z+.762,x+.014,y+.84,z+.915,2)
                for k in (-1,1):
                    for l in (-1,1):
                        g.box(x+k*.96-.04,y+l*.49-.044,z,x+k*.96+.04,y+l*.49+.044,z+.718,1)
                    g.bar((x+k*.92,y-.48,z+.35),(x+k*.92,y+.48,z+.35),.028,6,1)
                g.bar((x,y-.842,z+.75),(x,y-.842,z+.932),.023,6,1)
                g.bar((x,y+.842,z+.75),(x,y+.842,z+.932),.023,6,1)
        for y in (cy-9,cy+9):
            g.box(cx-8.5,y-.14,z,cx+8.5,y+.14,z+.073,1)
            for i in (-1,0,1):
                x=cx+4.6*i
                g.box(x-2.2,y-.038,z+.077,x+2.2,y+.038,z+.81,2)
        kind="equipment"
    elif key=="B1-FENCE":
        for j in range(4):
            y=cy-6.0+j*3.7
            g.box(cx-7,y-.81,z,cx+7,y+.81,z+.028,0)
            for xx in [-6.98,-5.03,-2.01,0,2.01,5.03,6.98]:
                g.box(cx+xx-.026,y-.80,z+.030,cx+xx+.025,y+.80,z+.043,2)
            for sign in (-1,1):
                x=cx+sign*7.62
                g.box(x-.26,y-.22,z,x+.26,y+.22,z+.12,1)
                g.bar((x,y,z+.11),(x,y,z+.98),.036,6,1)
                g.box(x-.30,y-.10,z+.95,x+.30,y+.10,z+1.27,2)
                g.ring((x,y-.105,z+1.13),.061,.011,"xz",12,1)
            g.bar((cx-7.65,y+.88,z+.045),(cx+7.65,y+.88,z+.045),.018,5,1)
        rack(g,x1-2.1,y1-1.45,z,2.4)
        bench(g,x0+2.75,y1-1.5,z,3.0)
        source=[Q,"GYM369-FENCING24"]
        kind="equipment"
    elif key=="B1-GYM":
        build_fitness(m,r,z)
        overhead=Solid()
        top=z+3.68
        overhead.box(x0,y0,top,x1,y1,top+.13,0)
        for i in range(3):
            dx=x0+2.2+i*4.5
            overhead.box(dx-.44,y0+.13,top-.68,dx+.44,y1-.12,top-.25,1)
            for j in range(12):
                dy=y0+1.15+j*2.12
                overhead.box(dx-.48,dy-.019,top-.714,dx+.48,dy+.019,top-.256,2)
                overhead.bar((dx,dy,top-.24),(dx,dy,top+.024),.035,6,1)
            overhead.bar((dx+1.05,y0+.12,top-.45),(dx+1.05,y1-.12,top-.45),.096,10,2)
        for j in range(7):
            yy=y0+1.74+j*3.87
            overhead.box(x0+.12,yy-.22,top-.31,x1-.14,yy+.22,top-.05,1)
            for dx in (x0+4.05,x0+9.15,x0+14.10):
                overhead.box(dx-.44,yy-.31,top-.73,dx+.44,yy+.31,top-.62,1)
                overhead.box(dx-.407,yy-.283,top-.749,dx+.407,yy+.284,top-.717,3)
                for a in (-.32,.33):
                    overhead.bar((dx+a,yy,top-.62),(dx+a,yy,top-.23),.022,6,1)
        m.create("369-B1-GYM-visible-services","健身房明装送风、桥架及成排矩形灯具","equipment","B1_CEILING",overhead,
                 ["plinth","structure","metal","line"],"photo_estimated",Q,room=key)
    elif "LOCK" in key or "MED" in key or "WATH" in key:
        locker(g,cx,y0+1.21,z,4.52)
        bench(g,cx,cy,z,2.8)
        if "MED" in key:
            spot_table(g,cx+1.25,cy+2,z,1.78,.69,.79)
            rack(g,cx,y1-1.1,z,2.4)
        if "LOCK" in key:
            for i in range(5):
                xx=x0+1.1+1.62*i
                g.box(xx-.66,y1-1.85,z,xx+.69,y1-.57,z+.16,2)
                g.bar((xx,y1-.45,z+.19),(xx,y1-.45,z+1.90),.042,8,1)
                g.bar((xx,y1-.45,z+1.9),(xx,y1-.86,z+1.90),.040,8,1)
                g.box(xx+.75,y1-2.33,z,xx+.81,y1-.42,z+2.00,0)
    elif "WC" in key or "CLEAN" in key:
        for i in range(3):
            x=x0+.93+i*1.62
            y=y1-.89
            g.box(x-.60,y-1.0,z,x-.54,y+1.05,z+1.98,0)
            g.box(x-.29,y-.49,z+.32,x+.28,y+.14,z+.49,2)
            g.ring((x,y-.17,z+.51),.205,.053,"xy",18,2)
            g.box(x-.23,y+.087,z+.082,x+.235,y+.33,z+.83,2)
        spot_table(g,x1-1.2,y0+1.35,z,1.35,.61,.84,1)
        for i in (-1,1):
            g.ring((x1-1.2+i*.3,y0+1.35,z+.948),.217,.037,"xy",18,2)
    elif "MEP" in key or "CONTROL" in key or "-AV" in key:
        for i in range(4):
            x=x0+1.5+i*1.41
            g.box(x-.54,y1-1.46,z,x+.54,y1-.48,z+(1.9 if "MEP" in key else 1.7),0)
            for j in range(9):
                g.box(x-.43,y1-1.48,z+.35+j*.148,x+.43,y1-1.487,z+.394+j*.148,2)
            g.bar((x,y1-1.22,z+1.4),(x,y1-1.22,z+2.64),.105 if "MEP" in key else .028,9,1)
        if "MEP" not in key:
            spot_table(g,cx,cy,z,3.27,.82,.84)
            for x in [cx-.98,cx,cx+.99]:
                g.box(x-.27,cy+.12,z+.97,x+.27,cy+.19,z+1.34,2)
                bench(g,x,cy-1.1,z,.47)
        kind="equipment"
    elif ("STORE" in key or "STORAGE" in key or "NOPS" in key):
        for i in range(3):
            rack(g,x0+1.65+i*3.29,y1-1.1,z,2.15)
        for i in (-1,0,1):
            x=cx+i*2.55
            g.box(x-.48,cy-.41,z+.12,x+.48,cy+.41,z+.97,0)
            for dx in (-.4,.4):
                g.bar((x+dx,cy-.46,z+.11),(x+dx,cy-.30,z+.11),.112,12,1)
        kind="equipment"
    elif "VIP" in key or "JUDGE" in key or "LOBBY" in key:
        for i in (-1,0,1):
            x=cx+i*1.82
            spot_table(g,x,cy+1.57,z,1.36,.70,.75)
            bench(g,x,cy,z,1.16)
        for x in (x0+1.01,x1-1.02):
            y=cy-1.36
            g.box(x-.39,y-.436,z,x+.39,y+.436,z+.85,0)
            g.box(x-.41,y-.457,z+.85,x+.41,y+.457,z+.923,2)
    if g.faces:
        m.create(f"369-{key}-fitout",f"{r['name']} 实体家具和设施",kind,layer+"_FURN",g,
                 ["floor","metal","seat_low"],"photo_estimated" if key in
                 ("B1-DANCE","B1-TT","B1-GYM","B1-FENCE","B1-WUSHU") else "inferred",source,room=key)

def main_slabs(m):
    g=Solid()
    g.box(-39.5,-40.,m.z["b1"]-.40,39.5,38.5,m.z["b1"])
    m.create("369-B1-base-slab","负一层结构实体底板","floor","B1",g,["floor"],"inferred",[D,P],
             walk="support",anchors=(4,))
    z=m.z["l1"]
    g=Solid()
    for b in [(-44.8,-47.3,44.8,-18.9),(-44.8,-13.4,44.8,47.3),
              (-44.8,-18.9,24.8,-13.4),(30.6,-18.9,44.8,-13.4)]:
        g.box(b[0],b[1],z-.36,b[2],b[3],z)
    m.create("369-L1-main-slab","首层运动地板下结构、备赛场务及下行梯止口","floor","L1",g,["floor"],
             "inferred",[D,P],walk="support",anchors=(6,))
    z=m.z["l2"]
    g=Solid()
    ring_slab(g,(-40.,-43.75,40.,43.75),(-30.9,-37.8,30.9,35.76),z-.39,z)
    for b in [(-31.4,-34.70,-28.9,32.3),(28.9,-34.70,31.4,32.3),(-27.0,-38,27.,-35.5)]:
        g.box(b[0],b[1],z-.24,b[2],b[3],z)
    m.create("369-L2-ring-concourse","夹层通道和三个坐席区的分流入口","floor","L2",g,
             ["floor"],"inferred",["GYM369-SECTION","GYM369-PANO"],walk="support",anchors=(3,))
    z=m.z["l3"]
    g=Solid()
    for b in [(-40,-32.4,-37.65,37.9),(37.65,-32.4,40,37.9),(-37.65,35.76,-23.5,42.65),
              (23.5,35.76,37.65,42.65),(-33.2,-43.75,33.2,-41.5),
              (-40,-33.2,-36.5,-32.4),(36.5,-33.2,40,-32.4)]:
        g.box(b[0],b[1],z-.25,b[2],b[3],z)
    m.create("369-L3-restricted-platforms","局部上层、后排外缘及设备间通道","floor","L3",g,
             ["floor"],"inferred",["GYM369-OPEN","GYM369-PANO"],walk="support",anchors=(7,))

def inner_connectors(m):
    B,L1,L2,L3=(m.z[k] for k in ("b1","l1","l2","l3"))
    sb,rr=Solid(),Solid()
    # L1 to B1 dog-leg. Adjacent flights occupy a rectangular opening wholly north of the lower corridor wall.
    first=staircase(sb,25.07,26.83,-14.2,-17.06,B,B+2.20,13)
    sb.box(25.07,-18.60,B+1.87,30.23,-17.06,B+2.20)
    second=staircase(sb,28.47,30.23,-17.06,-13.40,B+2.20,L1,13,base=B+.15)
    for a in ((25.12,25.12,first),(30.17,30.17,second)):
        points=a[2]
        handrail(rr,[(a[0],points[0][1],points[0][2]),(a[1],points[-1][1],points[-1][2])],.96,.79)
    m.create("369-B1-interior-stair","L1 至 B1 双跑混凝土梯与折返平台","stair","B1",sb,["plinth"],"inferred",P,
             walk="support",anchors=(1,))
    m.create("369-B1-stair-guard","负一层楼梯与洞边扶手","railing","B1",rr,["metal"],"inferred",P,walk="obstacle")
    # Exterior ground connection to L1, then into the vertical core.
    into_core=[(44.65,0,L1),(35.1,0,L1),(32.1,-6,L1),(28.5,-9.55,L1),(28.9,-12.15,L1),(29.35,-12.96,L1)]
    landing=[(p[0],p[1],p[2]) for p in second[::-1]]
    lower_entry=[(29.35,-17.62,B+2.20),(28.20,-18.01,B+2.20),(25.95,-17.62,B+2.20)]
    descending=list(reversed(first))
    passage=[(25.95,-13.77,B),(23.97,-13.79,B),(23.87,-16.15,B),(16.5,-16.18,B),(0.,-16.5,B),(-27.2,-16.7,B),(-27.2,-20.3,B)]
    m.b1_path=m.east_path+into_core+landing+lower_entry+descending+passage

    # The two dedicated spectator cores continue in independent corner locations.
    m.l3_end=[]
    for sign,side in ((1,"E"),(-1,"W")):
        sx=lambda a: sign*a
        g,h=Solid(),Solid()
        x0,x1=sorted((sx(34.0),sx(35.6)))
        a=staircase(g,x0,x1,-42.1,-38.0,L2,L2+(L3-L2)*.5,13,base=L2-.22)
        g.box(min(sx(34.),sx(39.7)),-38.0,L2+1.90,max(sx(34.),sx(39.7)),-35.90,L2+(L3-L2)*.5)
        x0,x1=sorted((sx(38.0),sx(39.70)))
        b=staircase(g,x0,x1,-35.90,-32.49,L2+(L3-L2)*.5,L3,13,base=L2+.36)
        g.box(x0,-32.49,L3-.24,x1,-31.9,L3)
        handrail(h,[(sx(34.03),-42.1,L2),(sx(34.03),-38.,L2+(L3-L2)*.5),
                    (sx(34.03),-35.9,L2+(L3-L2)*.5)],.98,.83)
        handrail(h,[(sx(39.66),-35.9,L2+(L3-L2)*.5),(sx(39.66),-32.49,L3)],.99,.81)
        m.create(f"369-{side}-L2-L3-core","观众夹层到看台后排的实体梯","stair","L3",g,["plinth"],
                 "inferred",["GYM369-PANO",P],walk="support")
        m.create(f"369-{side}-upper-core-hand-rail","转台、上层落台及扶手","railing","L3",h,["metal"],
                 "inferred",["GYM369-PANO",P],walk="obstacle")
        if sign==1:
            mid=L2+(L3-L2)*.5
            m.l3_end=[(0,-42.62,L2),(27,-42.7,L2),(34.80,-42.14,L2)]+a+[
                     (34.8,-37.26,mid),(38.85,-37.07,mid),(38.85,-36.18,mid)]+b+[
                     (38.85,-30.80,L3),(38.85,-15,L3),(38.84,14.6,L3),(38.65,35.80,L3),
                     (36.65,36.22,L3),(36.55,39.6,L3),(33.7,39.98,L3)]

def room_geometry(m):
    main_slabs(m)
    inner_connectors(m)
    for r in room_test_data(m):
        k,lv=r["id"],r["level"]
        if "STANDS" in k or k=="L1-ARENA":
            continue
        a,b,c,d=r["rect"]
        x,y=(a+c)/2,(b+d)/2
        if lv=="B1":
            side="N" if d<-18.5 else "S"
            door=-27.2 if k=="B1-WUSHU" else x
        elif k=="L1-NOPS":
            side="S";door=x
        elif k=="L1-STORE":
            side="N";door=x
        elif k=="L2-LOBBY":
            side=None;door=x
        else:
            side="E" if lv=="L3" and a>0 else "W" if lv=="L3" else ("W" if a>0 else "E")
            door=y
        if side is not None:
            height=3.67 if lv=="B1" else 3.30 if lv=="L1" else 3.05
            wall_with_room_door(m,r,side,door,m.z[lv.lower()]+height)
        fixtures_for(m,r)
    # The east strip is a physical passage from B1 cross-corridor to the rear service spaces.
    room_data=[
        ("B1-E-CORRIDOR","B1","东侧楼梯和贯通横廊"),
        ("L1-E-ENTRY","L1","东入口至主馆"),
        ("L2-SPECTATOR-RING","L2","南门厅至室内观众分流环廊"),
        ("L3-UPPER-WALK","L3","东侧后排观众通道"),
    ]
    for lv in ["B1","L1","L2","L3"]:
        source={"B1":["GYM369-B1"],"L1":["GYM369-DESIGN","GYM369-L1"],"L2":["GYM369-SECTION","GYM369-PANO"],
                "L3":["GYM369-OPEN","GYM369-PANO"]}[lv]
        facts="inferred"
        item={"id":lv,"floor_z_m":m.z[lv.lower()],"state":facts,"source_ids":source}
        if lv=="L2":
            item["documented_relative_to_L1_m"]=6.0
        m.levels.append(item)
    m.circulation=room_data

def routes(m):
    z1,z2=m.z["l1"],m.z["l2"]
    inside=[(0,-46.4,z2),(0,-44.05,z2),(0,-43.50,z2),(0,-42.65,z2)]
    # The southern fan stays clear of the ticket stands, then leads into the east vomitory.
    l2=m.south_path+inside+[(18.2,-42.6,z2),(29.5,-41.2,z2),(31.10,-37.3,z2),(31.08,-34.4,z2),
                           (31.09,-23.1,z2),(30.15,-23.10,z2)]
    m.path("south_public_to_gallery","L2",l2,.22,"South school square main stair, actual treads and east-side access")
    m.path("south_public_to_upper","L3",m.south_path+inside+m.l3_end,.20,
           "Public south entrance, corner stair and the east partial top tier")
    into=[(44.49,0,z1),(41.0,0,z1),(37.72,0,z1),(29.2,0,z1),(24.1,0,z1),(19.0,0,z1)]
    m.path("east_vip_accessible_to_main","L1",m.east_path+into,.22,"East grade route and continuous sports level")
    west=[(-44.59,0,z1),(-41.0,0,z1),(-34.68,0,z1),(-29.6,0,z1),(-23.29,0,z1),(-19.0,0,z1)]
    m.path("west_athletes_to_main","L1",m.west_path+west,.22,"West sidewalk, entry and player-level connection")
    m.path("north_service_to_storage_passage","L1",m.north_path+[(0,46.5,z1),(0,43.31,z1),
                 (19.,43.21,z1),(20.4,41.55,z1),(20.4,37.1,z1)],.20,"North campus path and service approach around back of the arena")
    m.path("east_entrance_to_b1_wushu","B1",m.b1_path,.19,"L1 east entry stair to B1 martial-arts room")
    m.site_contact("south_platform_threshold",(0,-47.29,z2),"south stair upper contact")
    m.site_contact("east_platform_threshold",(44.65,0,z1),"east accessible entrance landing")
    m.site_contact("west_platform_threshold",(-44.65,0,z1),"west athletes' entrance landing")

def room_manifest(m):
    for r in m.d["rooms"]:
        state=r["state"]
        key=r["id"]
        if "STANDS" in key:
            source=["GYM369-PANO","GYM369-FIXED"]
            use="assembly"
        elif key=="L1-ARENA":
            source=["GYM369-SECTION","GYM369-PANO"]
            use="sports"
        else:
            sport_rooms={"B1-WUSHU","B1-DANCE","B1-TAEK","B1-TT","B1-FENCE","B1-GYM"}
            use="sports" if r["level"]=="B1" and key in sport_rooms else "support"
            source=[Q,P] if state!="inferred" else [P]
        m.rooms.append({"id":key,"level":r["level"],"name":r["name"],"state":state,"use":use,
                        "location_state":"inferred","source_ids":source,"fixture_ids":m.fixture_ids.get(key,[])})
    for key,lv,name in m.circulation:
        m.rooms.append({"id":key,"level":lv,"name":name,"state":"inferred","use":"circulation","fixture_ids":[]})

