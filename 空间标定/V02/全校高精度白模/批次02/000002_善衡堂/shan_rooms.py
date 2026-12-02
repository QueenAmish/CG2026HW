"""Two independently navigable wings, room assignments and source-driven fixtures."""

import math

import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from shan_common import (DOOR_Y, DOOR_ZONE_E, DOOR_ZONE_W, ENTRY_Y, FLOORS,
                         FOOTPRINTS, F_ROOF, NORTH, N_ROOF, SERVICE, SLAB, SOUTH, S_ROOF, SW_ROOF,
                         cuboid, eased_box, poly, prism, tube, turned)
from shan_furniture import (at, av_cart, bench, chair, computer, desk, lectern, oval_table,
                            pendant, screen, shelves, utility)

N_STAIR=(-36.80,27.96,-31.44,34.48)
S_STAIR=(-5.63,1.68,-.376,8.26)
N_AISLE=35.24
S_AISLE=5.90
S_GALLERY=(4.58,8.20)
N_LIFT=(-36.78,36.53,-34.40,39.32)
ENTRY_BRANCH=-28.55
FOYER_VOID_FRONT=-35.55
FOYER_RISER_END=-27.22
FOYER_FLIGHT_Y=22.85


def room_fixture(model,room,name,asset,xyz,angle=0.,kind="furniture",state=None,**meta):
    group=model.fixture(name,room,asset,role=kind,state=state,**meta)
    return at(group,*xyz,angle)


def opening_wall(model,key,axis,where,start,end,z,top,doors,level,refs):
    openings=[box(c-width/2,z-.006,c+width/2,z+2.22) for c,width in doors]
    remaining=poly(box(start,z,end,top).difference(unary_union(openings)))
    model.add(key,"wall",prism(remaining,-.083,.083,axis,where),"wall",refs,
              level=level,walk="obstacle")
    jamb=model.group(key+".doors","door",refs,level=level,walk="obstacle")
    for cut in openings:
        a,b,c,d=cut.bounds
        frame=cut.buffer(.053,join_style=2).difference(cut).difference(box(a,b-.055,c,b+.012))
        jamb("frame",prism(frame,-.101,.101,axis,where))
        for low,high in ((a-.021,a+.011),(c-.011,c+.021)):
            jamb("stone",prism(box(low,z,high,d+.025),-.107,.109,axis,where))


def stair_plan(bounds):
    x0,y0,x1,y1=bounds
    # North end is supported by the remaining slab and has a full circulation landing.
    high=y1-1.16
    run_start=y0+1.31
    return high,run_start,box(x0+.08,y0+.06,x1-.079,high)


def plates(model):
    for i,(level,z) in enumerate(FLOORS.items()):
        for tag,levels in (("N",6),("S",5),("SW",2),("F",2)):
            if i>=levels:
                continue
            area=FOOTPRINTS[tag]
            refs=("SH-GIS","SH-HIST","SH-DRONE")
            if tag=="N":
                area=area.difference(box(*N_LIFT))
                if i:
                    area=area.difference(stair_plan(N_STAIR)[2])
            if tag=="S" and i:
                area=area.difference(stair_plan(S_STAIR)[2])
            if tag=="F":
                area=area.difference(FOOTPRINTS["SW"]).intersection(box(FOYER_VOID_FRONT,8.53,-26.16,27.55))
                if i:
                    wings=box(-35.54,8.53,-26.13,13.78).union(box(-35.54,24.64,-26.13,27.56))
                    wings=wings.union(box(FOYER_RISER_END,13.78,-26.15,24.64))
                    area=area.intersection(wings)
                else:
                    for s in (DOOR_ZONE_W,DOOR_ZONE_E):
                        area=area.difference(box(s[0],DOOR_Y[0],s[1],DOOR_Y[1]))
                refs=("SH-WEST","SH-ORAL","SH-LOBBY")
            model.add(f"floor.{tag}.{level}","floor",prism(poly(area),z-SLAB,z),"floor",refs,
                      level=level,walk="support")
    model.anchor("floor.N.L5",5)
    model.anchor("floor.S.L3",6)


def stone_stair(model,tag,bounds):
    x0,y0,x1,y1=bounds
    high,low,_=stair_plan(bounds)
    minus=x0+(x1-x0)*.277
    plus=x0+(x1-x0)*.734
    width=1.55
    refs=("SH-LIFT","SH-ORAL","SH-WEST")
    lvl=list(FLOORS)
    if tag=="S":
        lvl=lvl[:5]
    for a,b in zip(lvl,lvl[1:]):
        za,zb=FLOORS[a],FLOORS[b]
        mid=(za+zb)*.50
        ta=max(9,round((mid-za)/.174))
        tb=max(9,round((zb-mid)/.174))
        work=model.group(f"stairs.{tag}.{a}","stair",refs,level=a,walk="support")
        rails=model.group(f"stairs.{tag}.{a}.rails","handrail",refs,level=a,walk="obstacle")
        path=[(minus,high+.55,za),(minus,high+.025,za)]
        for x,decreasing,steps,z0,z1 in ((minus,True,ta,za,mid),(plus,False,tb,mid,zb)):
            run=(high-low)/steps
            guides=[]
            for i in range(steps):
                yy=high-(i+1)*run if decreasing else low+i*run
                zz=z0+(i+1)*(z1-z0)/steps
                work("stone",cuboid(x-width/2,yy,x+width/2,yy+run,zz-.183,zz))
                ng=yy if decreasing else yy+run
                work("stone_dark",cuboid(x-width/2+.008,ng-.012,x+width/2-.008,ng+.012,zz-.024,zz-.008))
                path.append((x,yy+run*.5,zz))
                if i%2==0 or i==steps-1:
                    guides.append((yy+run*.5,zz))
            base0,base1=(z1-.28,z0-.22) if decreasing else (z0-.24,z1-.27)
            profile=Polygon(((low,base0-.118),(high,base1-.118),(high,base1+.105),(low,base0+.105)))
            work("stone_dark",prism(profile,x-width*.421,x+width*.421,"yz"))
            for sign in (-1,1):
                lx=x+sign*(width/2-.057)
                for yy,zz in guides:
                    rails("metal",tube([(lx,yy,zz+.008),(lx,yy,zz+.904)],.014,8))
                rails("metal",tube([(lx,yy,zz+.904) for yy,zz in guides],.029,12),True)
                rails("metal",tube([(lx,yy,zz+.466) for yy,zz in guides],.012,8),True)
            if decreasing:
                work("stone",cuboid(x0+.07,y0+.083,x1-.064,low,mid-.205,mid))
                path.extend([(minus,low-.53,mid),(plus,low-.53,mid)])
                for x in np.linspace(minus-.65,plus+.65,9):
                    rails("metal",tube([(x,y0+.167,mid),(x,y0+.167,mid+.925)],.014,9),True)
                rails("metal",tube([(minus-.69,y0+.167,mid+.923),(plus+.69,y0+.167,mid+.923)],.028,12),True)
        path.extend([(plus,high+.06,zb),(plus,high+.59,zb)])
        if tag=="N":
            p0,p1=N_AISLE,N_AISLE
            path=[(minus,p0,za),*path,(plus,p1,zb)]
        else:
            path=[(-6.01,7.69,za),(minus,7.69,za),*path,(plus,7.7,zb),(-5.86,7.7,zb)]
        model.path(f"{tag}_{a}_to_{b}",b,path,.175)


def elevator(model):
    x0,y0,x1,y1=N_LIFT
    refs=("SH-LIFT",)
    a=model.group("lift.structural_shaft","wall",refs,walk="obstacle")
    a("wall",cuboid(x0-.095,y0,x0+.08,y1,FLOORS["L1"]-.61,N_ROOF-.14))
    a("wall",cuboid(x1-.075,y0,x1+.094,y1,FLOORS["L1"]-.61,N_ROOF-.14))
    a("wall",cuboid(x0,y1-.082,x1,y1+.082,FLOORS["L1"]-.61,N_ROOF-.14))
    for floor,z in FLOORS.items():
        a=model.group(f"lift.{floor}.sliding_doors","equipment",refs,level=floor,walk="obstacle")
        a("panel",cuboid(x0,y0-.073,x1,y0+.075,z,z+2.62))
        middle=(x0+x1)*.50
        for j in (-1,1):
            x=middle+j*.298
            a("metal",eased_box(x-.288,y0-.094,x+.288,y0-.058,z+.023,z+2.19,.016))
        a("frame",eased_box(x1-.408,y0-.102,x1-.291,y0-.083,z+.929,z+1.254,.011))
        for h in (1.014,1.145):
            a("metal",eased_box(x1-.380,y0-.119,x1-.327,y0-.084,z+h,z+h+.046,.007))
    a=model.group("lift.car_and_mechanics","equipment",refs,walk="obstacle")
    a("metal",cuboid(x0+.208,y0+.31,x1-.20,y1-.207,FLOORS["L1"]-.148,FLOORS["L1"]))
    for x in (x0+.189,x1-.188):
        a("metal",cuboid(x-.027,y1-.32,x+.032,y1-.237,FLOORS["L1"]-.18,N_ROOF-.40))


N_PROGRAM = [
    (("接待用资料","office"),("行政服务","office"),("面谈等候","discuss"),("网络资料保管","archive"),
     ("项目协调","office"),("值班维护","utility"),("交流资料角","reading")),
    (("专业学位教务","office"),("N216","office"),("N218","office"),("教务档案","archive"),
     ("案例教学会议","classroom"),("职业咨询","discuss"),("信息支持","office")),
    (("案例讨论","classroom"),("教授办公","office"),("小组信息工作","computer"),("课程教具储存","archive"),
     ("研讨教室","classroom"),("导师访谈","discuss"),("资料工作间","office")),
    (("办公支持","office"),("教研小组","discuss"),("学位材料档案","archive"),("N419","office"),
     ("师生小组课","classroom"),("资料计量","office"),("教研设备","computer")),
    (("通用行为实验","computer"),("教学数据工作","computer"),("案例指导","classroom"),("研究资料室","reading"),
     ("计算工位","computer"),("例会室","discuss"),("档案归整","archive")),
    (("研究阅览","reading"),("安静办公室","office"),("公共资料与设备","archive"),("课题组研讨","discuss"),
     ("研究工作台","office"),("小组研修","classroom"),("层间设施","utility")),
]
S_UPPER={
    "L3":(("案例培训","classroom"),("共享工位","computer"),("政策研讨","discuss"),("研究档案","archive")),
    "L4":(("S412","meeting_large"),("自贸研究工位","office"),("访谈室","discuss"),("资料整理","archive")),
    "L5":(("S502","meeting_small"),("联合办公室","office"),("研究阅览","reading"),("服务间","utility")),
}
NAMED={
    "S109":("椭圆桌会议室",("SH-ROOMLIST","SH-FORUM")),
    "S131":("党校讲学厅",("SH-ROOMLIST","SH-R131","SH-2019-R131")),
    "S135":("原 MBA 办公联系点",("SH-S1OFFICES","SH-N2")),
    "S137":("原 MBA 职业联系点",("SH-S1OFFICES","SH-WCLOSE")),
    "S201":("多用途会议室",("SH-ROOMLIST","SH-FORUM")),
    "S216":("国家治理研究院联系点",("SH-S21","SH-FORUM")),
    "S412":("自贸区综合研究院会议室",("SH-ROOMLIST","SH-FORUM","SH-MEET")),
    "S502":("小型会议室",("SH-ROOMLIST","SH-FORUM","SH-SMALL")),
    "N216":("专业学位办公室",("SH-N2",)),
    "N218":("MBA 与会计专业学位办",("SH-N2",)),
    "N419":("研究生教研接收点",("SH-N4",)),
}


def declare(model,key,title,level,role,bounds):
    if title in NAMED:
        label,refs=NAMED[title]
        return model.room(title,level,role,label,bounds,refs,"documented")
    return model.room(key,level,role,title,bounds,("SH-HIST","SH-MEET","SH-GIS"))


def room_rows(model,tag,level,span,y0,y1,aisle,top,names):
    z=FLOORS[level]
    entries=[]
    for i,(a,b,(title,mode)) in enumerate(zip(span[:-1],span[1:],names,strict=True),1):
        bds=(a+.115,y0+.120,b-.114,y1-.113)
        room=declare(model,f"{tag}.{level}.{i:02d}",title,level,mode,bds)
        mid=(a+b)/2
        if title in {"S201","S131"}:
            mid=a+1.45
        if title=="S109":
            mid=a+5.69
        width=1.23 if mode in {"meeting_large","training","meeting_oval","auditorium","flex"} else 1.01
        entries.append((mid,width))
        room["entrance_local_xy"]=[mid,aisle]
        if b!=span[-1]:
            model.add(f"int.{tag}.{level}.divider{i}","wall",cuboid(b-.082,y0,b+.082,y1,z,top),
                      "wall",("SH-HIST","SH-GIS"),level=level,walk="obstacle")
    opening_wall(model,f"int.{tag}.{level}.corridor_wall","xz",aisle,span[0],span[-1],z,top,entries,level,
                 ("SH-HIST","SH-GIS"))


def wing_rooms(model):
    for i,(level,z) in enumerate(FLOORS.items()):
        nxt=list(FLOORS.values())[i+1] if i<5 else N_ROOF
        top=nxt-SLAB
        n=N_PROGRAM[i]
        model.room(f"N.{level}.HALL",level,"corridor","北座走道",(-36.9,34.24,-9.08,36.45),("SH-HIST","SH-GIS"))
        model.room(f"N.{level}.STAIR",level,"stairwell","北座楼梯",N_STAIR,("SH-LIFT","SH-ORAL"))
        room_rows(model,"N.NORTH",level,[-34.37,-27.76,-21.33,-15.20,-9.075],36.45,43.17,36.45,top,n[:4])
        room_rows(model,"N.SOUTH",level,[-27.30,-21.10,-15.42,-9.075],27.88,34.21,34.21,top,n[4:])
        for j,x in enumerate((-31.42,-29.79,-27.31)):
            model.add(f"int.N.{level}.arrive_walls{j}","wall",cuboid(x-.079,27.898,x+.078,34.22,z,top),
                      "wall",("SH-HIST","SH-DRONE"),level=level,walk="obstacle")
        if i>=5:
            continue
        top=(nxt if i<4 else S_ROOF)-SLAB
        model.room(f"S.{level}.HALL",level,"corridor","南座走道",(-28.44,*S_GALLERY[:1],-5.77,S_GALLERY[1]),
                   ("SH-HIST","SH-ROOMLIST","SH-GIS"))
        model.room(f"S.{level}.STAIR",level,"stairwell","南座楼梯",S_STAIR,("SH-HIST","SH-GIS"))
        if level in S_UPPER:
            bounds=[-28.40,-18.24,-13.22,-9.25,-5.64] if level in {"L4","L5"} else [-28.40,-22.43,-16.82,-11.20,-5.64]
            room_rows(model,"S.ROWW",level,bounds,-8.185,4.537,4.537,top,S_UPPER[level])
        else:
            programme=(("S131","auditorium"),) if level=="L1" else (("S201","flex"),)
            room_rows(model,"S.ASSEMBLY",level,[-28.40,-5.64],-8.185,4.537,4.537,top,programme)
        avroom = model.room(f"S.{level}.AV",level,"utility","教学后勤和器材",(-5.49,-8.02,-.38,1.48),
                            ("SH-HIST","SH-REPAIR"))
        avroom["entrance_local_xy"]=[-5.64,-7.29]
        opening_wall(model,f"int.S.{level}.av_partition","yz",-5.64,-8.17,1.68,z,top,[(-7.29,1.04)],level,("SH-HIST",))
        model.add(f"int.S.{level}.av_stair_edge","wall",cuboid(-5.64,1.588,-.33,1.744,z,top),"wall",
                  ("SH-HIST","SH-GIS"),level=level,walk="obstacle")
        if i<2:
            swtop=(FLOORS["L2"] if i==0 else SW_ROOF)-SLAB
            model.room(f"SW.{level}.HALL",level,"corridor","西南段走道",(-43.64,4.52,-28.77,7.26),
                       ("SH-GIS","SH-HIST"))
            prog1=[("S109","meeting_oval"),("S135","office")]
            prog2=[("S216","office"),("研讨服务","reading"),("长期档案","archive")]
            swbed=[-43.60,-31.18,-28.97] if i==0 else [-43.60,-37.48,-31.20,-28.97]
            room_rows(model,"SW.SOUTH",level,swbed,-4.88,4.55,4.55,swtop,prog1 if i==0 else prog2)
            upper=[("S137","office"),("问询与后勤","utility")] if i==0 else [("项目协调","office"),("办公设备","utility")]
            room_rows(model,"SW.NORTH",level,[-43.57,-38.95,-35.68],7.27,9.61,7.27,swtop,upper)


def lights(model,room,r,top):
    x0,y0,x1,y1=r["local_bounds_m"]
    key=room+".ceiling"
    if x1-x0<1.8 or y1-y0<1.8:
        return
    model.add(key,"ceiling",cuboid(x0,y0,x1,y1,top-.079,top-.01),"ceiling",r["sources"],
              level=r["level"],walk="obstacle")
    for i,(x,y) in enumerate(((x0+(x1-x0)*.35,(y0+y1)*.50),(x0+(x1-x0)*.71,(y0+y1)*.50)),1):
        a=room_fixture(model,room,f"light_{i:02d}","ceiling_light",(x,y,top-.065),kind="equipment")
        pendant(a,min(1.47,(x1-x0)*.27))
    if r["use"] in {"classroom","meeting_large","meeting_small","meeting_oval","flex","auditorium"}:
        for i,(x,y) in enumerate(((x0+(x1-x0)*.26,y0+(y1-y0)*.34),(x0+(x1-x0)*.74,y0+(y1-y0)*.68)),1):
            a=room_fixture(model,room,f"hvac_{i:02d}","ceiling_cassette",(x,y,top-.079),
                           kind="equipment",state="inferred")
            a("device",eased_box(-.30,-.30,.30,.30,-.068,.019,.013))
            for dx in (-.161,.161):
                a("shadow",cuboid(dx-.024,-.204,dx+.024,.204,-.069,-.063))


def furnish_standard(model,r,z):
    key=r["id"]
    x0,y0,x1,y1=r["local_bounds_m"]
    width,depth=x1-x0,y1-y0
    use=r["use"]
    x,y=(x0+x1)*.5,(y0+y1)*.5
    entry=r.get("entrance_local_xy")
    from_near_y=entry is not None and abs(entry[1]-y0)<abs(entry[1]-y1)
    if key.startswith("S.") and key.endswith(".AV"):
        a=room_fixture(model,key,"service_workbench","equipment_workbench",(x1-.55,y0+2.34,z),math.pi/2)
        desk(a,1.55,.68,"office")
        for i,yy in enumerate((y1-1.14,y1-2.31),1):
            a=room_fixture(model,key,f"av_cart_{i}","teaching_cart",(x1-.52,yy,z),math.pi/2,kind="equipment")
            av_cart(a)
        a=room_fixture(model,key,"av_storage","equipment_cabinet",(x0+.36,y1-1.32,z),math.pi/2)
        shelves(a,1.26,.42,1.79,books=False)
        return
    if use=="utility":
        a=room_fixture(model,key,"utility_sink","utility_unit",(x0+min(.59,width*.42),y0+.56,z),math.pi,"equipment")
        utility(a)
        a=room_fixture(model,key,"maintenance_storage","closed_storage",(x1-.37,y1-.51,z),-math.pi/2)
        shelves(a,w=min(1.15,depth*.31),d=.36,books=False)
        return
    if use in {"reading","archive"}:
        along_y=y1-.29 if from_near_y else y0+.29
        for i,xx in enumerate(np.linspace(x0+.58,x1-.58,max(1,round(width/1.45))),1):
            a=room_fixture(model,key,f"rack_{i:02d}","bookcase" if use=="reading" else "archive_cabinet",
                           (xx,along_y,z),0. if from_near_y else math.pi)
            shelves(a,w=min(1.06,width*.83),d=.40,books=use=="reading")
    if use in {"office","computer"}:
        n=max(1,min(4,math.floor(width/1.72)))
        narrow_entry=from_near_y and depth<2.8
        y_run=y0+(min(1.92,max(1.51,depth*.38)) if from_near_y and not narrow_entry else min(1.11,depth*.47))
        if key=="S135":
            positions=[x]
        elif narrow_entry:
            positions=[x0+width*.25]
        else:
            positions=np.linspace(x0+width*.25,x1-width*.25,n)
        for i,xx in enumerate(positions,1):
            a=room_fixture(model,key,f"workstation_{i:02d}","office_table",(xx,y_run,z))
            desk(a,min(1.32,width/(n+.18)),.67,"office")
            a=room_fixture(model,key,f"task_chair_{i:02d}","office_chair",(xx,y_run-.585,z),math.pi)
            chair(a,"operative")
            a=room_fixture(model,key,f"screen_{i:02d}","desktop_computer",(xx+.071,y_run+.092,z+.745),0,"equipment")
            computer(a)
        a=room_fixture(model,key,"file_storage","closed_storage",(x1-.315,y1-.58,z),-math.pi/2)
        shelves(a,w=min(1.14,depth*.36),d=.355,books=False)
    if use in {"discuss","classroom","reading","archive"}:
        if use=="classroom":
            columns=max(1,min(3,int(width//1.75)))
            rows=2 if depth<5.6 else 3
            for j,yy in enumerate(np.linspace(y0+1.72,y1-1.24,rows)):
                for i,xx in enumerate(np.linspace(x0+.94,x1-.94,columns)):
                    a=room_fixture(model,key,f"class_table_{j}_{i}","classroom_table",(xx,yy,z))
                    desk(a,min(1.24,width/columns-.25),.57)
                    for sign in (-1,1):
                        a=room_fixture(model,key,f"class_seat_{j}_{i}_{sign:+}","classroom_chair",
                                       (xx+sign*.265,yy-.58,z),math.pi)
                        chair(a)
        else:
            a=room_fixture(model,key,"center_table","work_table",(x,y,z))
            desk(a,min(width*.58,2.25),min(depth*.34,.91),"office")
            for i,xx in enumerate((x-.377,x+.377),1):
                for sign in (-1,1):
                    a=room_fixture(model,key,f"work_seat_{i}_{sign:+}","meeting_chair",(xx,y+sign*.69,z),
                                   math.pi if sign<0 else 0.)
                    chair(a)
        if use in {"classroom","discuss"}:
            a=room_fixture(model,key,"presentation_screen","wall_display",(x1-.10,y,z),-math.pi/2,"equipment")
            screen(a,width=min(2.64,depth-.32),height=1.17,bottom=1.26)
            a=room_fixture(model,key,"portable_av","teaching_cart",(x1-.52,y0+.65,z),-math.pi/2,"equipment")
            av_cart(a)


def seating(model,key,positions,mode="meeting",special=None,state=None):
    for i,(x,y,z,rotation) in enumerate(positions,1):
        a=room_fixture(model,key,f"chair_{i:03d}","controlled_chair",(x,y,z),rotation,state=state,
                       unit_index=i,storage=bool(special and i in special))
        chair(a,mode)


def auditorium(model,key,z):
    positions=[]
    for row in range(12):
        x=-25.81+row*1.105
        for start,n in ((-7.51,5),(-3.63,6),(.934,5)):
            positions.extend((x,start+j*.559,z,math.pi/2) for j in range(n))
    positions.append((-24.83,3.86,z,math.pi/2))
    seating(model,key,positions,"auditorium",state="photo_estimated")
    model.expected_assets[key]={"controlled_chair":193,"capacity_basis":"SH-ROOMLIST"}
    a=room_fixture(model,key,"stage","presentation_platform",(-8.63,-1.65,z),state="photo_estimated")
    a("desk",eased_box(-1.58,-4.97,2.24,5.61,0.,.365,.018))
    a("edge",eased_box(-1.592,-4.967,-1.535,5.61,.307,.363,.008))
    for k in range(3):
        a("stone",cuboid(-1.90-.308*k,4.579,-1.58-.308*k,5.389,0.,.365-(k+1)*.091))
    a=room_fixture(model,key,"recessed_display","wall_display",(-6.25,-1.68,z),-math.pi/2,
                   "equipment","photo_estimated")
    screen(a,6.83,1.884,1.511)
    a=room_fixture(model,key,"decorated_podium","lectern",(-8.71,2.59,z+.365),-math.pi/2,"equipment","photo_estimated")
    lectern(a,1.11)
    for k,y in enumerate((-6.15,2.73),1):
        a=room_fixture(model,key,f"av_column_{k}","loudspeaker",(-6.32,y,z),-math.pi/2,"equipment","photo_estimated")
        a("frame",eased_box(-.108,-.059,.112,.062,1.852,2.593,.018))
        for i in range(15):
            a("shadow",cuboid(-.087,-.064,.087,-.059,1.888+i*.042,1.899+i*.042))
        a("device",eased_box(-.092,-.044,.088,.058,1.631,1.751,.021))
        a("frame",turned(0,-.031,[(1.748,.039),(1.811,.065),(1.829,.051)],21),True)
    for ybase,width in ((-6.11,1.08),(-3.72,2.74),(-.78,2.74),(2.17,2.74)):
        a=room_fixture(model,key,f"acoustic_panel_{ybase:.2f}","acoustic_trim",(-5.817,ybase,z),-math.pi/2,
                       "equipment","photo_estimated")
        half=width*.50
        a("panel",eased_box(-half,-.028,half,.032,.47,3.571,.017))
        for i in range(46):
            h=.541+i*.061
            a("edge",cuboid(-half+.017,-.037,half-.019,-.028,h,h+.009))
    for x in (-24.96,-21.79,-18.63,-15.48,-12.34,-9.4):
        for y in (-5.73,-1.66,2.45):
            a=room_fixture(model,key,f"linear_light_{x:.2f}_{y:.2f}","linear_fixture",(x,y,FLOORS["L2"]-.331),
                           math.pi/2,"equipment","photo_estimated")
            pendant(a,2.58)
    a=room_fixture(model,key,"hearing_av","media_rack",(-26.91,-6.90,z),math.pi,kind="equipment")
    av_cart(a)


def flex_room(model,key,z):
    positions=[]
    for i,x in enumerate(np.linspace(-24.93,-11.36,8),1):
        for j,y in enumerate((-6.68,-4.01,-.888,1.97),1):
            a=room_fixture(model,key,f"table_{i:02d}_{j:02d}","movable_rectangular_table",(x,y,z),math.pi/2,unit_index=4*(i-1)+j)
            desk(a,1.34,.606)
            positions.extend((x-.63,y+side*.319,z,math.pi/2) for side in (-1,1))
    for j,y in enumerate((-6.69,-5.09),33):
        a=room_fixture(model,key,f"table_stored_{j}","movable_rectangular_table",(-6.88,y,z),math.pi/2,unit_index=j,storage=True)
        desk(a,1.34,.606)
    for x in (-9.10,-8.42,-7.73):
        for y in (2.92,3.64):
            positions.extend((x,y+i*.039,z+i*.096,0.) for i in range(6))
    seating(model,key,positions,special=set(range(65,101)))
    model.expected_assets[key]={"controlled_chair":100,"movable_rectangular_table":34,
                                "chairs_in_table_layout":64,"chairs_stored":36,"capacity_basis":"SH-ROOMLIST"}
    a=room_fixture(model,key,"av_wall_panel","wall_display",(-6.45,-1.48,z),-math.pi/2,kind="equipment")
    screen(a,4.54,1.75,1.04)
    a=room_fixture(model,key,"room_lectern","lectern",(-8.57,-2.22,z),-math.pi/2,kind="equipment")
    lectern(a,1.09)


def ellipse_meeting(model,key,z):
    x,y=-37.38,-.04
    a=room_fixture(model,key,"documented_oval","fixed_oval_table",(x,y,z),state="photo_estimated",table_seats=14)
    oval_table(a)
    chairs=[]
    for side in (-1,1):
        for i in np.linspace(-1.87,1.87,6):
            xx=x+i
            yy=y+side*(1.35-.22*(i/1.87)**2)
            chairs.append((xx,yy,z,0. if side>0 else math.pi))
        chairs.append((x+side*2.96,y,z,math.pi/2 if side<0 else -math.pi/2))
    for xx in np.linspace(-42.38,-32.31,13):
        chairs.append((xx,-4.21,z,math.pi))
    for xx in (-42.38,-41.73,-41.08,-40.43,-39.78,-36.4,-35.75,-35.10,-34.45,-33.8,-33.15):
        chairs.append((xx,3.79,z,0.))
    for xx in (-42.98,-31.77):
        for yy in (-2.81,-2.13,-1.43,1.40,2.11):
            chairs.append((xx,yy,z,math.pi/2 if xx<-37 else -math.pi/2))
    seating(model,key,chairs)
    model.expected_assets[key]={"controlled_chair":48,"fixed_oval_table":1,"chairs_at_oval":14,
                                "capacity_basis":"SH-ROOMLIST"}
    a=room_fixture(model,key,"auxiliary_display","wall_display",(-31.47,-.044,z),-math.pi/2,kind="equipment")
    screen(a,2.79,1.39,1.20)


def meeting_room(model,key,z,expected):
    x,y=-23.20,-1.79
    before=[(-25.40,-2.60),(-23.57,-2.60),(-21.74,-2.60),(-25.40,-1.94),(-23.57,-1.94),(-21.74,-1.94)]
    for i,(xx,yy) in enumerate(before,1):
        a=room_fixture(model,key,f"meeting_segment_{i:02d}","seminar_table",(xx,yy,z),unit_index=i)
        desk(a,1.823,.66,"meeting")
    rows=[]
    long_count=10 if expected==40 else 8
    for i,xx in enumerate(np.linspace(-26.13,-21.03,long_count),1):
        rows.extend(((xx,-3.549,z,math.pi),(xx,-.904,z,0.)))
    rows.extend((xx,yy,z,angle) for xx,angle in ((-26.78,math.pi/2),(-20.23,-math.pi/2))
                for yy in (-2.51,-1.86))
    remaining=expected-len(rows)
    spots=[(t,-7.29,z,math.pi) for t in np.linspace(-27.72,-19.26,9)]
    spots.extend((-18.789,t,z,-math.pi/2) for t in (-5.66,-4.62,-3.47,-2.32,-1.27,.26,1.26))
    rows.extend(spots[:remaining])
    seating(model,key,rows)
    model.expected_assets[key]={"controlled_chair":expected,"capacity_basis":"SH-ROOMLIST"}
    a=room_fixture(model,key,"boardroom_display","wall_display",(-18.42,-.943,z),-math.pi/2,kind="equipment")
    screen(a,2.72 if expected==40 else 2.31,1.36,1.15)
    a=room_fixture(model,key,"wall_av_cart","meeting_recorder",(-20.44,-6.67,z),0.,kind="equipment")
    av_cart(a)


def furniture(model):
    empty={"stairwell","corridor"}
    for key,row in model.rooms.items():
        use=row["use"]
        if use in empty or key.startswith("F."):
            continue
        level=row["level"]
        z=FLOORS[level]
        higher=list(FLOORS.values())
        pos=higher.index(z)
        top=(higher[pos+1] if pos<len(higher)-1 else N_ROOF)-SLAB
        lights(model,key,row,top)
        if key=="S131":
            auditorium(model,key,z)
        elif key=="S201":
            flex_room(model,key,z)
        elif key=="S109":
            ellipse_meeting(model,key,z)
        elif key in {"S412","S502"}:
            meeting_room(model,key,z,40 if key=="S412" else 25)
        else:
            furnish_standard(model,row,z)


def atrium(model):
    z,z1=FLOORS["L1"],FLOORS["L2"]
    ref=("SH-WEST","SH-ORAL","SH-LOBBY")
    model.room("F.L1.HALL","L1","lobby","西入口双层大厅",(-35.48,9.99,-26.35,27.43),ref,"photo_estimated")
    model.room("F.L2.GALLERY","L2","corridor","门厅二层内廊",(-35.43,9.99,-26.29,27.39),ref,"photo_estimated")
    a=room_fixture(model,"F.L1.HALL","welcome_desk","reception_desk",(-30.42,12.46,z),math.pi/2)
    desk(a,2.27,.77,"office",1.051)
    a=room_fixture(model,"F.L1.HALL","checkin_terminal","visitor_terminal",(-30.37,12.58,z+1.06),math.pi/2,kind="equipment")
    computer(a)
    for i,(x,y,angle) in enumerate(((-29.21,11.29,math.pi/2),(-33.96,25.08,0.),(-29.89,26.65,math.pi)),1):
        a=room_fixture(model,"F.L1.HALL",f"bench_{i}","reception_bench",(x,y,z),angle)
        bench(a,1.73)
    a=room_fixture(model,"F.L1.HALL","notice_display","notice_board",(-30.54,11.26,z),math.pi/2,kind="equipment")
    a("metal",cuboid(-.441,-.190,.442,.180,0.,.065))
    a("metal",tube([(0.,0.,.059),(0.,0.,1.386)],.028,12))
    screen(a,1.09,.63,1.103)
    dx=.342
    n=21
    first=FOYER_RISER_END-dx*n
    stairs=model.group("foyer.inside.stairs","stair",ref,level="L1",walk="support")
    rails=model.group("foyer.inside.rail","handrail",ref,level="L1",walk="obstacle")
    half=.94
    route=[(first-.27,FOYER_FLIGHT_Y,z)]
    for i in range(n):
        x=first+i*dx
        h=z+(z1-z)*(i+1)/n
        stairs("stone",cuboid(x,FOYER_FLIGHT_Y-half,x+dx,FOYER_FLIGHT_Y+half,h-.235,h))
        route.append((x+dx*.49,FOYER_FLIGHT_Y,h))
    span=Polygon(((first,z-.251),(FOYER_RISER_END,z1-.422),(FOYER_RISER_END,z1-.178),(first,z-.022)))
    stairs("stone_dark",prism(span,FOYER_FLIGHT_Y-half+.037,FOYER_FLIGHT_Y+half-.038,"xz"))
    for side in (-1,1):
        y=FOYER_FLIGHT_Y+side*(half-.055)
        coords=[]
        for i in range(0,n,2):
            x=first+(i+.48)*dx
            h=z+(z1-z)*(i+1)/n
            rails("metal",tube([(x,y,h),(x,y,h+.917)],.018,10))
            coords.append((x,y,h+.917))
        rails("metal",tube(coords,.031,12),True)
    model.path("front_hall_L1_to_L2","L2",[*route,(-27.10,FOYER_FLIGHT_Y,z1),(-26.85,FOYER_FLIGHT_Y,z1)],.18)
    balcony=model.group("foyer.mezzanine.guard","handrail",ref,level="L2",walk="obstacle")
    for a,b in (((-35.50,13.72),(-27.37,13.72)),
                ((-35.50,24.65),(-27.34,24.65)),
                ((-27.20,13.75),(-27.20,21.85)),
                ((-27.20,23.82),(-27.20,24.63))):
        coordinates=[((1-p)*a[0]+p*b[0],(1-p)*a[1]+p*b[1]) for p in np.linspace(0.,1.,max(2,round(math.dist(a,b)/.85)))]
        for x,y in coordinates:
            balcony("metal",tube([(x,y,z1+.004),(x,y,z1+.991)],.017,9))
        for h in (.136,.635,.989):
            balcony("metal",tube([(x,y,z1+h) for x,y in coordinates],.021,9),True)
    for level in ("L1","L2"):
        h=FLOORS[level]
        starter=(-33.48,ENTRY_Y,h) if level=="L1" else (-26.77,22.81,h)
        up=[starter,(-28.55,ENTRY_Y,h),(-28.55,25.11,h)] if level=="L1" else [starter,(-26.77,25.19,h),(-28.55,25.19,h)]
        model.path(f"foyer_{level}_to_north_wing",level,[*up,(ENTRY_BRANCH,27.72,h),
                   (ENTRY_BRANCH,29.95,h),(ENTRY_BRANCH,N_AISLE,h),(-24.42,N_AISLE,h)],.21)
        down=[starter,(-33.30,15.73,h),(-33.30,8.65,h)] if level=="L1" else [starter,(-26.77,12.62,h),(-33.30,12.62,h),(-33.30,8.65,h)]
        model.path(f"foyer_{level}_to_south_wing",level,[*down,(-33.30,S_AISLE,h),(-28.72,S_AISLE,h),
                   (-26.90,S_AISLE,h),(-18.30,S_AISLE,h),(-6.12,S_AISLE,h)],.21)
    model.path("lobby_main_door_to_east","L1",[(-34.41,ENTRY_Y,z),(-32.50,ENTRY_Y,z),(-27.5,ENTRY_Y,z)],.21)


def room_routing(model):
    for key in ("S131","S201","S109","S412","S502"):
        r=model.rooms[key]
        x,y=r["entrance_local_xy"]
        z=FLOORS[r["level"]]
        start=(x,S_AISLE,z)
        model.path("room_"+key,r["level"],[start,(x,y+.315,z),(x,y-.31,z),
                                        (x,y-(.64 if key in {"S131","S201","S109"} else .65),z)],.154)


def build_rooms(model):
    plates(model)
    wing_rooms(model)
    elevator(model)
    stone_stair(model,"N",N_STAIR)
    stone_stair(model,"S",S_STAIR)
    atrium(model)
    furniture(model)
    room_routing(model)
