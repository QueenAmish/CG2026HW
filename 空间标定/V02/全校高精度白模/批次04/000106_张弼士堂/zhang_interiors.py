"""Furnished teaching and administration spaces connected by explicit stair geometry."""

import math

import numpy as np
from shapely.geometry import box
from shapely.ops import unary_union

from zhang_base import (
    FLOORS,WALL_X,WALL_Y,WALL,EAVE,ENTRY_X,STAIRS,STAIR_START,STAIR_END,SHAFT_Y_END,
    ROOMS,PHOTO,beam,rectangle,prism,turned,tube,eased_box,cuboid,
)


SCHEME={
    "B1":{
        "N":[("B1-01","低层资料查阅","archive",-10.78,-5.45),("B1-02","装箱整备","supply",-5.45,-.12),
             ("B1-03","纸媒工作与储藏","archive",-.12,5.20),("B1-04","环境设备","service",5.20,10.78)],
        "S":[("B1-05","研究器材","supply",-10.78,-5.45),("B1-06","文档扫描及整理","office",-5.45,-.12),
             ("B1-07","旧楼实物资料阅览","archive",-.12,5.20),("B1-08","清洁与日常工程","service",5.20,10.78)],
    },
    "L1":{
        "N":[("101","研究生教务与外事","office",-10.78,-5.31),("102","党政办公室","office",-5.31,-.04),
             ("103","学生工作办公室","office",-.04,5.20),("105","本科教务与科研管理","office",5.20,10.78)],
        "S":[("L1-R","来访接洽","reception",-10.78,-5.43),("109","学院办公室 109","office",-5.43,0.0),
             ("111","学院办公室 111","office",0.0,5.63),("L1-M","教研共享洽谈","meeting",5.63,10.78)],
    },
    "L2":{
        "N":[("L2-01","课题工作室","office",-10.78,-5.88),("L2-02","访谈记录","interview",-5.88,-.63),
             ("L2-03","乡土资料整理","archive",-.63,5.0),("L2-04","小组会商","meeting",5.0,10.78)],
        "S":[("L2-05","文本与田野资料","archive",-10.78,-5.56),("L2-06","教研办公室","office",-5.56,.50),
             ("L2-07","录音转写","interview",.50,6.4),("L2-08","设备储备","supply",6.4,10.78)],
    },
    "L3":{
        "N":[("302","302 会议室","meeting",-10.78,-1.19),("L3-02","图像与人类学资料","archive",-1.19,4.8),
             ("L3-03","教研值班与文印","office",4.8,10.78)],
        "S":[("L3-01","教研备课","office",-10.78,-3.21),("305","305 教研与培训厅","seminar",-3.21,10.78)],
    },
}
DOCUMENTED={"101","102","103","105","109","111","302","305"}
CORRIDOR=1.255


def stairs(h):
    levels=list(FLOORS.items())
    holes=[box(a,STAIR_START,b,SHAFT_Y_END) for a,b in STAIRS.values()]
    for n,(level,z) in enumerate(levels):
        slab=h.group(f"slab.{level}","floor",ROOMS,level=level,walk="support")
        inside=box(-WALL_X+WALL*.70,-WALL_Y+.055,WALL_X-WALL*.72,WALL_Y-WALL*.70)
        surface=inside.difference(unary_union(holes)) if n else inside
        anchor=slab("floor_tile",prism(surface,z-.191,z))
        if n in (0,3):
            h.anchors(anchor,(0,len(h.rows[anchor]["vertices"])-1))
        corridor=h.group(f"corridor.{level}.fittings","equipment",ROOMS,level=level,room=f"{level}-HALL",walk="obstacle")
        ceiling=(levels[n+1][1] if n+1<len(levels) else EAVE)-.24
        if level=="L3":
            finish=h.group("ceiling.L3.flat_soffit","ceiling",ROOMS,level=level)
            rectangle(finish,"plaster",(-WALL_X+WALL,-WALL_Y+WALL,WALL_X-WALL,WALL_Y-WALL),
                      EAVE-.254,EAVE-.141)
        rail=h.group(f"circulation.{level}.guards","railing",ROOMS,level=level,walk="obstacle")
        equipment=h.group(f"circulation.{level}.stairwell","equipment",ROOMS,level=level,room=f"{level}-STAIR")
        for x in np.linspace(-10.1,10.2,8):
            rectangle(corridor,"light",(x-.70,-.27,x+.70,.27),ceiling-.09,ceiling,.027)
        for tag,(a,b) in STAIRS.items():
            middle=(a+b)*.5
            if n:
                for xx in (a+.036,b-.036):
                    rail("metal",tube([(xx,STAIR_START,z+.97),(xx,SHAFT_Y_END,z+.97)],.027,14),True)
                    for y in np.linspace(STAIR_START+.15,SHAFT_Y_END-.11,7):
                        rail("metal",tube([(xx,y,z+.013),(xx,y,z+.979)],.021,12),True)
            rectangle(equipment,"plaster",(middle-.22,5.81,middle+.22,5.99),ceiling-.47,ceiling-.225,.012)
            if n==len(levels)-1:
                continue
            up=levels[n+1][1]
            delta=up-z
            count=math.ceil(delta/2/.167)
            step=(STAIR_END-STAIR_START)/count
            running=h.group(f"stair.{tag}.{level}","stair",ROOMS,level=level,walk="support")
            left=(a+.08,middle-.061)
            right=(middle+.060,b-.08)
            centers=((left[0]+left[1])*.5,(right[0]+right[1])*.5)
            half=z+delta*.5
            path=[(centers[0],-.11,z),(centers[0],.335,z)]
            for index in range(count):
                y=STAIR_START+index*step
                top=z+delta*.5*(index+1)/count
                rectangle(running,"stone",(left[0],y,left[1],y+step),top-.22,top)
                path.append((centers[0],y+step*.5,top))
            rectangle(running,"stone",(a+.075,STAIR_END,b-.074,SHAFT_Y_END+.009),half-.20,half)
            path.extend(((centers[0],4.415,half),(centers[0],4.923,half),(centers[1],4.923,half),(centers[1],4.418,half)))
            for index in range(count):
                y=STAIR_END-index*step
                top=half+delta*.5*(index+1)/count
                rectangle(running,"stone",(right[0],y-step,right[1],y),top-.22,top)
                path.append((centers[1],y-step*.5,top))
            path.extend(((centers[1],.39,up),(centers[1],.04,up)))
            h.path(f"climb_{tag}_{level}_{levels[n+1][0]}",level,path,.23)
            rail("metal",tube([(left[0]+.025,STAIR_START,z+.926),(left[0]+.025,STAIR_END,half+.926),
                                (left[0]+.025,5.31,half+.926)],.027,14),True)
            rail("metal",tube([(right[1]-.025,STAIR_START,up+.926),(right[1]-.025,STAIR_END,half+.926),
                                (right[1]-.025,5.31,half+.926)],.027,14),True)
            for k in range(0,count,3):
                yy=STAIR_START+(k+.5)*step
                za=z+delta*.5*(k+1)/count
                zb=up-delta*.5*k/count
                for x,value in ((left[0]+.025,za),(right[1]-.025,zb)):
                    rail("metal",tube([(x,yy,value),(x,yy,value+.926)],.022,12),True)
        h.path(f"level_{level}_corridor",level,[(x,0,z) for x in (-14.42,-10,-5,0,5,10,13.62)],.245)
        if level=="L1":
            for s in (-1,1):
                datum=s*ENTRY_X
                h.path(f"L1_entry_to_corridor_{s:+d}",level,
                       [(datum,y,z) for y in (-7.12,-5.58,-3.7,-1.61,0.)]+[(s*11.25,0.,z)],.236)
        h.room(f"{level}-HALL",level,"长轴公共通廊","corridor")
        h.room(f"{level}-STAIR",level,"两端竖向交通","stairwell")


def chair(h,key,level,rid,x,y,z,angle):
    add=h.group(key,"furniture",ROOMS,level=level,room=rid,walk="obstacle")
    c,s=math.cos(angle),math.sin(angle)
    def place(material,bounds,lo,hi,edge=.008):
        item=eased_box(*bounds,lo,hi,edge)
        item["vertices"]=[(x+u*c-v*s,y+u*s+v*c,z+w) for u,v,w in item["vertices"]]
        add(material,item)
    place("upholstery",(-.221,-.211,.221,.207),.418,.475,.029)
    place("upholstery",(-.215,.156,.215,.218),.535,.867,.038)
    for u in (-.174,.174):
        for v in (-.162,.162):
            place("metal",(u-.022,v-.022,u+.022,v+.022),0,.427,.008)
        place("metal",(u-.016,.165,u+.016,.20),.417,.664)


def desk(add,x,y,z,half_x=.7,half_y=.33):
    rectangle(add,"oak",(x-half_x,y-half_y,x+half_x,y+half_y),z+.715,z+.756,.023)
    for ox in (-half_x+.071,half_x-.071):
        for oy in (-half_y+.052,half_y-.052):
            rectangle(add,"metal",(x+ox-.024,y+oy-.024,x+ox+.024,y+oy+.024),z+.001,z+.718,.008)
    rectangle(add,"oak",(x-half_x+.087,y-half_y+.050,x+half_x-.087,y-half_y+.078),z+.59,z+.713,.011)


def filing(add,x0,y0,x1,y1,z,bookcase=False):
    for a,b in ((x0,x0+.032),(x1-.032,x1)):
        rectangle(add,"oak",(a,y0,b,y1),z,z+1.82,.012)
    for a in (0.,.44,.89,1.34,1.79):
        rectangle(add,"oak",(x0,y0,x1,y1),z+a,z+a+.031,.009)
    rectangle(add,"wall_band",(x0,y0,x1,y0+.029),z,z+1.822)
    for p in range(3):
        shelf=z+.480+.445*p
        bins=max(3,int((x1-x0)/.128))
        if bookcase:
            for j in range(bins):
                u=x0+.050+j*(x1-x0-.09)/bins
                q=.16+.029*((j+p)%5)
                rectangle(add,"paper" if (j+p)%2 else "relief",(u,y0+.053,u+.088,y1-.066),shelf,shelf+q,.007)
        else:
            rectangle(add,"wall_band",(x0+.039,y1-.062,x1-.040,y1-.019),shelf,shelf+.40,.008)
            rectangle(add,"metal",((x0+x1)*.5-.055,y1-.018,(x0+x1)*.5+.055,y1+.001),shelf+.233,shelf+.263,.007)


def monitor(add,x,y,z):
    rectangle(add,"metal",(x-.173,y-.080,x+.172,y+.098),z+.755,z+.780,.020)
    rectangle(add,"metal",(x-.023,y+.041,x+.023,y+.077),z+.774,z+.995,.008)
    rectangle(add,"mullion",(x-.264,y+.027,x+.264,y+.067),z+.938,z+1.239,.012)
    rectangle(add,"display",(x-.240,y+.024,x+.238,y+.027),z+.965,z+1.218)
    rectangle(add,"paper",(x-.241,y-.197,x+.189,y-.044),z+.757,z+.782,.012)


def any_room(h,level,side,spec):
    code,title,kind,x0,x1=spec
    z=FLOORS[level]
    order=list(FLOORS)
    up=FLOORS[order[order.index(level)+1]] if level!="L3" else EAVE
    sign=1 if side=="N" else -1
    y0,y1=sorted((sign*CORRIDOR,sign*(WALL_Y-WALL+.003)))
    hinge=x0+.75
    door=hinge+.575
    useful_h=2.06 if level=="B1" else 2.23
    recorded=code in DOCUMENTED
    source=("ZB-ROOM305",) if code=="305" else ("ZB-ROOM302",) if code=="302" else ROOMS
    interior=h.group(f"interior.{level}.{code}.partitions","wall",source,level=level,walk="obstacle")
    face=sign*CORRIDOR
    profile=box(x0,z,x1,up-.188).difference(box(hinge,z-.006,hinge+1.15,z+useful_h))
    interior("plaster",prism(profile,-.081,.081,"xz",face))
    wainscot=profile.intersection(box(x0,z+.018,x1,z+.111))
    interior("oak",prism(wainscot,-.096,.096,"xz",face))
    if x0==-10.78:
        rectangle(interior,"plaster",(x0-.087,y0,x0+.088,y1),z,up-.189)
    rectangle(interior,"plaster",(x1-.086,y0,x1+.087,y1),z,up-.189)
    doorbits=h.group(f"interior.{level}.{code}.open_door","door",source,level=level,walk="obstacle")
    for a,b in ((hinge-.061,hinge),(hinge+1.15,hinge+1.21)):
        doorbits("oak",prism(box(a,z,b,z+useful_h+.056),-.108,.108,"xz",face))
    doorbits("oak",prism(box(hinge-.061,z+useful_h,hinge+1.21,z+useful_h+.056),-.108,.108,"xz",face))
    ay,by=sorted((face+sign*.04,face+sign*1.072))
    rectangle(doorbits,"oak",(hinge-.024,ay,hinge+.035,by),z+.017,z+useful_h-.055,.012)
    q=face+sign*.91
    doorbits("metal",tube([(hinge+.02,q,z+1.02),(hinge+.10,q,z+1.02)],.017,12),True)
    if recorded:
        h.label(f"label.{code}",code,(hinge+1.35,face-sign*.105,z+1.61),.133,"S" if sign>0 else "N",source,level)
    contents=h.group(f"room.{code}.fixtures","furniture",source,level=level,room=code,walk="obstacle",
                     state="photo_estimated" if code in {"302","305"} else "inferred")
    lamps=h.group(f"room.{code}.fixtures_ceiling","equipment",source,level=level,room=code,state="inferred")
    # Leave a clear strip in each room from the open door to the first furnishing bay.
    middle=(x0+x1)*.5
    far=sign*6.42
    front=sign*3.40
    ceiling=up-.262
    if kind=="seminar":
        seminar(h,level,code,z,up,contents,lamps,x0,x1)
        stops=[(door,0,z),(door,-1.217,z),(door,-2.06,z),(door,-4.34,z),(-.66,-4.34,z),
               (2.15,-4.34,z),(5.61,-4.34,z),(8.54,-4.34,z)]
    elif kind in {"office","service","supply","archive","reception"}:
        for j,x in enumerate((x0+.95,x1-1.035)):
            if kind in {"office","archive","reception"}:
                desk(contents,x,far,z,.66,.35)
                monitor(contents,x,far,z)
                chair(h,f"room.{code}.working_chair.{j}",level,code,x,far-sign*.75,z,math.pi if sign<0 else 0.)
            else:
                bins=sorted((far-.31,far+.31))
                filing(contents,x-.62,bins[0],x+.62,bins[1],z)
                desk(contents,x,sign*4.38,z,.58,.29)
        if kind in {"office","archive","reception"}:
            q=sorted((sign*7.14,sign*7.46))
            filing(contents,middle-.58,q[0],middle+.55,q[1],z,bookcase=kind=="archive")
        else:
            machine=sorted((sign*6.04,sign*5.59))
            rectangle(contents,"metal",(middle-.35,machine[0],middle+.36,machine[1]),z+.006,z+1.09,.036)
            rectangle(contents,"display",(middle-.188,machine[0]-.004,middle+.19,machine[0]+.013),z+.819,z+.977,.012)
        stops=[(door,0,z),(door,face,z),(door,sign*2.31,z),(middle,sign*2.31,z),(middle,front,z)]
    else:
        center_y=sign*4.63
        radius=min((x1-x0)*.273,2.72)
        desk(contents,middle,center_y,z,radius,.67 if code=="302" else .52)
        count=6 if code=="302" else 3
        for s in (-1,1):
            for j,x in enumerate(np.linspace(middle-radius+.29,middle+radius-.29,count)):
                chair(h,f"room.{code}.conference.{s:+}.{j}",level,code,x,center_y+s*.99,z,0 if s<0 else math.pi)
        for x in np.linspace(middle-radius+.37,middle+radius-.37,5):
            rectangle(contents,"paper",(x-.108,center_y-.24,x+.108,center_y-.072),z+.756,z+.775,.007)
        q=sorted((sign*7.16,sign*7.42))
        filing(contents,x0+.25,q[0],x0+1.34,q[1],z,True)
        base=sign*6.81
        y_a,y_b=sorted((base-.079,base+.059))
        rectangle(contents,"mullion",(middle-1.07,y_a,middle+1.07,y_b),z+.953,z+2.162,.018)
        screen_y=base-sign*.081
        rectangle(contents,"display",(middle-1.012,screen_y-.008,middle+1.012,screen_y+.008),z+1.014,z+2.113,.012)
        for offset in (-.64,.64):
            x=middle+offset
            rectangle(contents,"metal",(x-.04,base-.041,x+.04,base+.034),z+.087,z+1.32,.013)
            rectangle(contents,"metal",(x-.115,base-.335,x+.116,base+.274),z,z+.109,.023)
        stops=[(door,0,z),(door,face,z),(door,sign*2.19,z),(middle,sign*2.19,z)]
    if kind!="seminar":
        for c in (sign*3.78, sign*5.78):
            rectangle(lamps,"light",(middle-.74,c-.146,middle+.74,c+.146),ceiling-.084,ceiling,.012)
    h.path(f"room_{code}_entry",level,stops,.179)
    h.room(code,level,title,kind,"documented" if recorded else "inferred")


def seminar(h,level,code,z,up,contents,lamps,x0,x1):
    center=-4.35
    screen_x=x1-.21
    y0,y1=-7.389,-1.344
    backing=h.group("lecture.305.front_joinery","equipment",("ZB-ROOM305",),level=level,room=code,state="photo_estimated",walk="obstacle")
    pad_y=center-.15
    rectangle(backing,"oak",(screen_x-.091,y0+.084,screen_x+.039,y1-.089),z+.12,z+3.31,.018)
    for q in np.arange(y0+.133,y1-.082,.097):
        rectangle(backing,"wall_band",(screen_x-.123,q-.012,screen_x-.087,q+.012),z+.129,z+3.31,.003)
    rectangle(backing,"mullion",(screen_x-.156,pad_y-1.395,screen_x-.112,pad_y+1.395),z+.836,z+2.579,.022)
    rectangle(backing,"display",(screen_x-.159,pad_y-1.326,screen_x-.155,pad_y+1.326),z+.902,z+2.511)
    desk(contents,9.70,-2.093,z,.53,.43)
    monitor(contents,9.76,-2.09,z)
    rectangle(contents,"oak",(9.38,-6.9,10.15,-6.32),z+.008,z+1.12,.030)
    contents("metal",tube([(9.74,-6.61,z+1.12),(9.72,-6.61,z+1.32),(9.56,-6.59,z+1.43)],.018,13),True)
    for row,x in enumerate(np.linspace(.02,7.23,6)):
        for col,y in enumerate((-5.86,-2.96)):
            desk(contents,x,y,z,.405,.932)
            for idx,offset in enumerate((-.423,.422)):
                chair(h,f"room.305.seat.{row}.{col}.{idx}",level,code,x-.720,y+offset,z,-math.pi/2)
                rectangle(contents,"paper",(x-.18,y+offset-.116,x+.095,y+offset+.116),z+.755,z+.772,.007)
    tile=h.group("lecture.305.checkerboard","floor",("ZB-ROOM305",),level=level,room=code,state="photo_estimated",walk="support")
    # Join thin individual courses on the underlying structural slab, with shallow joints.
    step=.336
    for i,x in enumerate(np.arange(x0+.11,x1-.16,step)):
        for j,y in enumerate(np.arange(y0+.025,y1-.043,step)):
            tile(("floor_tile","terrazzo")[(i+j)%2],cuboid(x+.002,y+.002,min(x+step-.002,x1-.069),min(y+step-.002,y1-.026),z,z+.0035))
    shell=h.group("lecture.305.soffit_beams","equipment",("ZB-ROOM305",),level=level,room=code,state="photo_estimated")
    for x in np.linspace(x0+.48,x1-.32,7):
        rectangle(shell,"plaster",(x-.119,y0,x+.119,y1),up-.62,up-.165,.012)
    for x in np.linspace(x0+1.10,x1-.71,7):
        for y in (-5.99,-2.58):
            rectangle(lamps,"light",(x-.42,y-.126,x+.42,y+.126),up-.409,up-.321,.015)
    asides=h.group("lecture.305.retracted_curtains","equipment",("ZB-ROOM305",),level=level,room=code,state="photo_estimated")
    for x in (-2.47,.23,2.80,5.46,8.03):
        for a in np.linspace(x-.165,x+.142,12):
            q=y0+.085+(1+math.cos((a-x)*62))*.014
            asides("fabric",tube([(a,q,z+.69),(a,q+.004,up-.441)],.018,9),True)
        asides("metal",tube([(x-.256,y0+.108,up-.41),(x+.252,y0+.108,up-.41)],.018,10),True)
    h.inventory["305"]={"modeled_movable_seats":24,"actual_capacity":None,"source":"ZB-ROOM305"}


def furnish(h):
    stairs(h)
    for level,layout in SCHEME.items():
        for side,rows in layout.items():
            for row in rows:
                any_room(h,level,side,row)
