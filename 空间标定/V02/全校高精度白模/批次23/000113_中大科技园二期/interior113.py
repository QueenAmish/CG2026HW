"""Walls, vertical circulation and room allocation for 705."""
import math
from envelope113 import Span, rail
from geometry113 import EAST_TERRACES, LENGTH, LEVELS, NORTH_CORRIDOR, ORDER, SOUTH_CORRIDOR, UPPER_RECESS, Geometry, outline, rectangle, rounded, xyz, north_line
from fixtures113 import fitout, planter, bench, toilets


STAIRS = {
    "E": (64.48,68.11,14.10,17.90,12.48,19.48),
    "W": (.46,4.24,8.20,2.70,9.95,1.18),
    "P": (22.20,26.53,8.08,3.06,9.62,1.55),
}
LIFTS = [(69.03,71.52,14.22,16.40),(69.03,71.52,16.60,19.25),
         (75.13,77.72,12.71,14.54),(75.13,77.72,14.78,16.78),
         (75.13,77.72,17.02,19.23),(4.76,7.04,7.02,9.91)]
GARAGE_CUT = (18.5,39.1,17.24,21.28)


def floors(model):
    for lev,z in LEVELS.items():
        holes=[]
        if lev!="B2":
            for key in (("E","W","P") if lev=="L02" else ("E","W")):
                x0,x1,near,far,front,outer=STAIRS[key]
                holes.append(rectangle(x0,x1,min(near,outer),max(near,outer)))
            holes.extend(rectangle(*bounds) for bounds in LIFTS)
        if lev=="B1":
            holes.append(rectangle(*GARAGE_CUT))
        if lev.startswith("L") and lev not in {"L01","L02","L03","L04"}:
            holes.append(rectangle(68.78,76.22,5.49,9.25))
        if lev=="L17":
            holes.append(rectangle(UPPER_RECESS[0]+.11,UPPER_RECESS[1]-.11,-.05,3.84))
        geom=Geometry().prism(outline(lev),z-(.37 if lev.startswith("B") else .27),z,
                              "concrete" if lev.startswith("B") else "floor",holes)
        model.mesh(f"{lev}-STRUCTURAL-SLAB",geom,"floor","photo_estimated" if lev in {"L10","L16"} else "inferred",
                   ["plan","plan16"] if lev in {"L10","L16"} else ["rooms","earth","roof"],model.structure,lev,
                   walk="support",feature="primary_slab")


def flight(g,x0,x1,va,vb,z0,z1,n):
    """Extrude the tread-and-soffit profile across the full stair width."""
    coords=[(va,z0-.19),(va,z0)]
    rise,delta=(z1-z0)/n,(vb-va)/n
    for i in range(n):
        y,z=va+i*delta,z0+(i+1)*rise
        coords.extend([(y,z),(y+delta,z)])
    coords.append((vb,z1-.19))
    k=len(coords)
    faces=[tuple(range(k)),tuple(reversed(range(k,2*k)))]
    faces.extend((i,(i+1)%k,(i+1)%k+k,i+k) for i in range(k))
    if vb>va:
        faces=[tuple(reversed(p)) for p in faces]
    g.add([(x,v,z) for x in (x0,x1) for v,z in coords],faces,"tile")
    return [((x0+x1)*.5,va+(i+.58)*delta,z0+(i+1)*rise) for i in range(n)]


def patent_post(g,u,v,base,top):
    """Square tube with a bolted plate on an actual tread or landing."""
    g.box(u-.037,u+.037,v-.037,v+.037,base+.023,top,"screen")
    g.box(u-.071,u+.071,v-.078,v+.078,base-.008,base+.025,"metal")
    for dx,dy in ((-.051,-.055),(.051,.055)):
        g.cylinder(u+dx,v+dy,base+.025,base+.045,.014,"frame",8)


def patent_frame_rails(g,p,q):
    for height,width,thickness in ((1.064,.083,.080),(.753,.059,.057),(.402,.061,.061)):
        g.beam((p[0],p[1],p[2]+height),(q[0],q[1],q[2]+height),width,thickness,"screen")


def patent_flight_guard(g,glass,wall_rail,inner,outer,va,vb,z0,z1,treads,mount_side):
    patent_frame_rails(g,(inner,va,z0),(inner,vb,z1))
    total=vb-va
    risers=z1-z0
    positions=[i for i in range(1,len(treads)-1,3)]
    stops=[0.]
    for j in positions:
        v,z=treads[j][1:]
        along=(v-va)/total
        stops.append(along)
        patent_post(g,inner,v,z,z0+risers*along+1.103)
    stops.append(1.)
    for start,end in zip(stops,stops[1:]):
        start+=.048/abs(total)
        end-=.048/abs(total)
        y0,y1=va+start*total,va+end*total
        a,b=z0+start*risers,z0+end*risers
        pts=[(inner+dx,v,z) for dx in (-.009,.009) for v,z in
             ((y0,a+.13),(y1,b+.13),(y1,b+.722),(y0,a+.722))]
        glass.add(pts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],"glass_clear")
    y0,y1=va-.065*total,vb+.058*total
    u=outer+mount_side*.122
    wall_rail.beam((u,y0,z0+.956),(u,y1,z1+.956),.056,.061,"metal")
    for t in (.035,.245,.465,.685,.915):
        v=va+t*total
        z=z0+t*risers+.91
        a=outer-mount_side*.097
        bx0,bx1=sorted((a,a+mount_side*.042))
        wall_rail.box(bx0,bx1,v-.070,v+.070,z-.063,z+.047,"frame")
        wall_rail.beam((a,v,z-.017),(u,v,z+.016),.045,.039,"metal")


def patent_landing_guard(g,v,z,u0,u1):
    patent_frame_rails(g,(u0,v,z),(u1,v,z))
    for u in (u0,(u0+u1)*.5,u1):
        patent_post(g,u,v,z,z+1.102)


def stair_between(model,kind,first,second):
    a,b=LEVELS[first],LEVELS[second]
    z=(a+b)*.5
    l,r,near,far,front,outer=STAIRS[kind]
    mid=(l+r)*.5
    g,guides=Geometry(),Geometry()
    n=math.ceil((b-a)/.347)
    steps1=flight(g,l,mid-.085,near,far,a,z,n)
    steps2=flight(g,mid+.085,r,far,near,z,b,n)
    g.box(l,r,min(far,outer),max(far,outer),z-.21,z,"tile")
    if kind=="P":
        glass,wall_rail=Geometry(),Geometry()
        patent_flight_guard(guides,glass,wall_rail,mid-.085,l,near,far,a,z,steps1,1.)
        patent_flight_guard(guides,glass,wall_rail,mid+.085,r,far,near,z,b,steps2,-1.)
        landing_y=far+(outer-far)*.092
        patent_landing_guard(guides,landing_y,z,mid-.085,mid+.085)
        for u in (mid-.085,mid+.085):
            patent_frame_rails(guides,(u,far,z),(u,landing_y,z))
        patent_post(guides,mid+.085,near+.064,b,b+1.107)
        patent_frame_rails(guides,(mid+.085,near,b),(mid+.085,near+.064,b))
    else:
        for u,va,vb,lo,hi in ((mid-.085,near,far,a,z),(mid+.085,far,near,z,b)):
            guides.beam((u,va,lo+1.03),(u,vb,hi+1.03),.06,.065)
            for k in range(0,n+1,2):
                t=k/n
                v,h=va+(vb-va)*t,lo+(hi-lo)*t
                guides.box(u-.027,u+.027,v-.025,v+.025,h,h+1.026,"metal")
    wy=far+(outer-far)*.60
    start=(steps1[0][0],(front+near)*.5,a)
    landing1=(steps1[0][0],wy,z)
    landing2=(steps2[0][0],wy,z)
    end=(steps2[0][0],(near+front)*.5,b)
    key=f"STAIR-{kind}-{first}-{second}"
    refs=["patents","transfer"] if kind=="P" else ["plan","plan16","building"]
    state="photo_estimated" if kind=="P" else "inferred"
    model.mesh(key,g,"stair",state,refs,model.structure,first,walk="support",
               feature="patent_stair" if kind=="P" else "egress_stair")
    model.mesh(key+"-HANDRAIL",guides,"railing",state,refs,model.structure,first,walk="obstacle",
               feature="patent_guard_steel" if kind=="P" else "stair_guard")
    if kind=="P":
        model.mesh(key+"-GLASS-INFILL",glass,"railing",state,refs,model.structure,first,
                   walk="obstacle",feature="patent_guard_glass")
        model.mesh(key+"-WALL-RAILS",wall_rail,"railing",state,refs,model.structure,first,
                   walk="obstacle",feature="patent_wall_handrail")
    model.route(key,second,[start,*steps1,landing1,landing2,*steps2,end],.235)
    model.stair_specs[(kind,first,second)]=(start,end)
    model.checks["stairs"].append(dict(component=key,direction=kind,from_level=first,to_level=second,risers=2*n,
          riser_m=round((b-a)/(2*n),5),tread_m=round(abs(far-near)/n,5),landings_xyz=[rounded(xyz(*loc)) for loc in (landing1,landing2)]))


def partition(model,key,lev,a,b,top,portals=(),refs=None,material="wall",outward=True):
    z=LEVELS[lev]
    wall,frame,doors=Geometry(),Geometry(),Geometry()
    span=Span(wall,a,b,-.08,.08,z,top,material)
    span.open(portals)
    model.mesh(f"{lev}-{key}-WALL",wall,"wall","inferred",refs or ["rooms"],lev=lev,walk="obstacle")
    for s,t,z0,z1 in portals:
        span.portal(frame,doors,0.,s,t,z0,z1,t-s>1.65,outward)
    if doors.faces:
        doors.add(frame.vertices,frame.faces,"frame")
        model.mesh(f"{lev}-{key}-DOORS",doors,"door","inferred",refs or ["rooms"],lev=lev,walk="obstacle")


def register(model,lev,key,name,use,box,g,refs,evidence="inferred",role="equipment"):
    rid=model.room(lev,key,name,use,box,evidence,refs)
    model.mesh(f"{rid}-FIXTURES",g,role,evidence,refs,lev=lev,room=rid,walk="obstacle")
    return rid


def core(model,lev,high):
    z=LEVELS[lev]
    shaft,windows,fixtures=Geometry(),Geometry(),Geometry()
    for i,(x0,x1,y0,y1) in enumerate(LIFTS):
        if lev=="RF" and i not in (0,1,2,3):
            continue
        sgn=-1 if i in (2,3,4) else 1
        x=x1 if sgn==1 else x0
        back=x0 if sgn==1 else x1
        shaft.box(x0-.10,x1+.10,y0-.10,y0+.01,z,high-.01,"concrete")
        shaft.box(x0-.10,x1+.10,y1-.01,y1+.10,z,high-.01,"concrete")
        shaft.box(back-.104,back+.104,y0,y1,z,high-.01,"concrete")
        mid=(y0+y1)*.5
        for a,b in ((y0,mid-.60),(mid+.60,y1)):
            shaft.box(x-.086,x+.086,a,b,z,high-.01,"wall")
        shaft.box(x-.086,x+.086,mid-.6,mid+.6,z+2.23,high-.01,"wall")
        xu=x+sgn*.094
        for yy in (mid-.59,mid+.59):
            fixtures.box(xu-.043,xu+.043,yy-.035,yy+.035,z,z+2.26,"frame")
        for yy0,yy1 in ((mid-.57,mid-.006),(mid+.006,mid+.57)):
            fixtures.box(xu-.021,xu+.021,yy0,yy1,z+.032,z+2.202,"equipment")
        fixtures.box(xu-.027,xu+.027,mid+.65,mid+.82,z+1.03,z+1.27,"metal")
        for t in (.31,.63):
            xx=back+.30*sgn
            y=y0+(y1-y0)*t
            windows.box(xx-.023,xx+.023,y-.033,y+.033,z,high-.01,"frame")
        if (lev=="L01" and i in (2,5)) or (lev=="B1" and i==1):
            windows.box(x0+.13,x1-.14,y0+.14,y1-.15,z-.07,z,"metal")
    model.mesh(f"{lev}-CONCRETE-LIFT-SHAFTS",shaft,"wall","photo_estimated" if not lev.startswith("B") else "inferred",
               ["plan","plan16","earth"],lev=lev,walk="obstacle",feature="lift_shafts")
    model.mesh(f"{lev}-LIFT-GUIDES-CAR-SILLS",windows,"equipment","inferred",["plan","plan16"],lev=lev,walk="obstacle")
    register(model,lev,"LIFT","电梯厅","lift",(68.9,77.7,12.4,19.8),fixtures,["plan","plan16"])

    for key in ("E","W"):
        x0,x1,near,far,front,outer=STAIRS[key]
        x0,x1=x0-.1,x1+.10
        if lev=="RF":
            top=z+3.31
        else:
            top=high-.27
        w=x1-x0
        refs=["plan","roof"] if lev=="RF" else ["plan","plan16"]
        partition(model,"CORE-"+key+"-SIDE-A",lev,(x0,front),(x0,outer),top,refs=refs)
        partition(model,"CORE-"+key+"-SIDE-B",lev,(x1,front),(x1,outer),top,refs=refs)
        partition(model,"CORE-"+key+"-FRONT",lev,(x0,front),(x1,front),top,
                [(.245,w-.244,z,z+2.24)],refs,outward=key!="E")
        if lev=="RF":
            partition(model,"CORE-"+key+"-BACK",lev,(x0,outer),(x1,outer),top,refs=refs)
            g=Geometry().box(x0-.11,x1+.11,min(front,outer)-.13,max(front,outer)+.13,top-.014,top+.20,"stone")
            model.mesh(f"RF-CORE-{key}-HEADHOUSE-ROOF",g,"roof","inferred",["roof","estimate"],lev=lev,walk="obstacle")
        model.room(lev,"STAIR-"+key,"东防烟楼梯" if key=="E" else "西疏散楼梯","circulation",
                   (x0,x1,min(front,outer),max(front,outer)),"photo_estimated",["plan","plan16"])
    model.room(lev,"MAIN-SPINE","贯通走廊及分租门厅","circulation",(2.15,82.2,10.26,12.25),
               "photo_estimated",["plan","plan16"])
    if lev=="RF":
        return
    for j,box in enumerate(((77.83,82.20,12.26,19.65),(7.24,12.02,3.06,9.95))):
        x0,x1,y0,y1=box
        y=y0 if j==0 else y1
        w=x1-x0
        key=f"WC-{j+1}"
        partition(model,key+"-ENTRY",lev,(x0,y),(x1,y),high-.27,[(w*.37,w*.63,z,z+2.13)],["plan"])
        for side,x in enumerate((x0,x1)):
            partition(model,key+f"-SIDE-{side}",lev,(x,y0),(x,y1),high-.28,refs=["plan"])
        register(model,lev,key,("东" if j==0 else "西")+"卫生间","toilet",box,toilets(x0+.86,y0+.82,z),["plan"])
        if j==0:
            md=(x0+x1)*.5
            model.route(f"{lev}-{key}-ENTRY",lev,[(md,y0-.46,z),(md,y0+.49,z)],.18)

# The north and south strips have independently allocated divisions at each level.
NORTH = {
 "L01":[(16.1,"control","物业及安保"),(33.7,"retail","园区商业用房"),(49.9,"work","后场办公"),(64.0,"storage","商业储运")],
 "L02":[(13.5,"service","综合服务工作间"),(28.2,"meeting","交易洽谈"),(45.1,"immersive","沉浸成果体验"),(63.9,"work","企业公共行政")],
 "L03":[(15.0,"work","孵化服务"),(27.2,"office","财务室"),(48.7,"training","小企业培训"),(64.0,"office","物业协调")],
 "L04":[(22.2,"work","开放研发协作"),(37.6,"meeting","协作会议室"),(64.0,"work","研发北区")],
 "L05":[(13.1,"office","培训辅导"),(33.0,"training","项目培训室"),(53.0,"work","租户工作区"),(64.0,"storage","教具及资料")],
 "L06":[(14.8,"office","企业接待"),(35.9,"work","项目研发"),(57.3,"work","技术服务"),(64.0,"meeting","讨论间")],
 "L07":[(20.9,"work","北侧员工工位"),(31.2,"meeting","分租会议"),(50.2,"work","科技团队"),(64.0,"office","项目服务")],
 "L08":[(28.4,"work","北侧开敞办公"),(44.2,"meeting","园区伙伴会议"),(64.0,"office","小企业办公")],
 "L09":[(27.1,"work","北向分租办公区"),(37.8,"meeting","北向组团会议室"),(50.3,"office","北向独立办公"),(64.0,"work","余下北向工作区")],
 "L10":[(36.7,"work","北向开敞办公"),(52.8,"work","北向连续租区"),(64.0,"office","北东分租室")],
 "L11":[(16.2,"office","科技孵化服务"),(34.0,"work","北向团队办公"),(51.2,"work","项目研发办公"),(64.0,"meeting","团队会议")],
 "L12":[(30.2,"work","企业北区办公"),(46.0,"meeting","业务会议"),(64.0,"work","安静研发区")],
 "L13":[(18.8,"work","企业行政"),(40.5,"meeting","工程部门会议"),(64.0,"work","北东协同工位")],
 "L14":[(14.2,"office","咨询接待"),(34.5,"work","咨询办理"),(50.0,"meeting","客户会议"),(64.0,"work","孵化项目")],
 "L15":[(22.8,"work","科研转化北区"),(41.1,"work","企业项目办公"),(64.0,"training","合作培训")],
 "L16":[(14.8,"meeting","北区会议"),(35.6,"work","北区开敞办公"),(55.3,"work","北区双梯厅租区"),(64.0,"office","北区服务")],
 "L17":[(27.7,"work","高区北向办公组团"),(45.6,"office","研发项目间"),(64.0,"meeting","高区北会议")],
 "L18":[(43.1,"work","北侧企业单元"),(60.1,"meeting","企业协作"),(64.0,"storage","共享资料")],
 "L19":[(25.2,"work","企业高层办公"),(42.9,"office","管理办公"),(59.3,"meeting","决策会议"),(64.0,"storage","运维备件")],
}
SOUTH = {
 "L01":[(35.10,"gallery","智慧成果展厅"),(57.3,"flex","成果发布多功能厅"),(68.62,"retail","临街商业"),(82.10,"reception","东南写字楼大堂")],
 "L02":[(36.5,"training","创新创业培训"),(52.0,"service","综合服务大厅"),(68.62,"gallery","分区成果体验"),(82.10,"office","园区东翼办公")],
 "L03":[(35.6,"reception","园区服务及接待"),(53.7,"meeting","公共会议"),(68.62,"work","孵化办公室"),(82.10,"storage","后勤和周转")],
 "L04":[(35.2,"work","创业协作区"),(56.5,"lounge","露台公共休息"),(68.62,"office","管理办公室")],
 "L05":[(27.8,"meeting","教学讨论室"),(46.9,"work","企业工作区"),(61.0,"office","培训办公室"),(68.62,"storage","案例资料室")],
 "L06":[(32.4,"work","产品团队"),(52.7,"meeting","客户洽谈"),(68.62,"work","开敞办公")],
 "L07":[(38.4,"work","启动企业"),(53.2,"meeting","协作会议"),(68.62,"office","项目侧厅")],
 "L08":[(26.3,"meeting","项目会议室"),(49.4,"work","研发工位"),(68.62,"work","创企办公")],
 "L09":[(33.0,"work","南向企业办公室"),(49.6,"office","租户接待"),(68.62,"meeting","共享讨论")],
 "L10":[(46.05,"work","南向约445平米开敞区"),(60.2,"meeting","协作会议"),(68.62,"office","南东租室")],
 "L11":[(36.9,"work","应用工程办公室"),(51.9,"office","企业支持"),(68.62,"training","场景演示")],
 "L12":[(32.7,"office","静音小组"),(47.2,"work","项目专席"),(68.62,"meeting","大开间会议")],
 "L13":[(26.0,"office","行政与洽谈"),(46.3,"work","研发办公"),(68.62,"meeting","面向平台的会议厅")],
 "L14":[(29.3,"meeting","业务会务"),(54.2,"work","资产顾问办公"),(68.62,"office","企业顾问接待")],
 "L15":[(38.7,"work","项目技术组"),(53.9,"meeting","来访会议"),(68.62,"office","企业独立办公")],
 "L16":[(30.9,"reception","南区接待"),(46.1,"work","南区企业大开间"),(58.0,"meeting","落地窗会议"),(68.62,"office","园区服务")],
 "L17":[(31.5,"work","科创办公"),(49.4,"office","南部项目间"),(68.62,"work","小凸阳台旁办公")],
 "L18":[(36.1,"work","企业主办公组团"),(52.7,"office","企业独立办公室"),(68.62,"meeting","东端接待会议")],
 "L19":[(27.0,"office","设施管理"),(50.1,"work","高区办公与技术交流"),(68.62,"meeting","高区南会议")],
}


def room_parts(model,lev,side,i,label,use,x0,x1,v0,v1,high):
    z=LEVELS[lev]
    key=f"{side}-{i+1:02}"
    corridor=NORTH_CORRIDOR if side=="N" else SOUTH_CORRIDOR
    dir=1. if side=="N" else -1.
    documented=(lev in {"L01","L02"} and side=="S" and i<2 or 
                lev in {"L09","L10","L16","L18"} and i==0)
    refs=["rooms"]
    if lev in {"L01","L02"} and use in {"gallery","flex","training","service","immersive"}:
        refs.append("transfer")
    if lev in {"L09","L10","L16","L18"}:
        refs.append({"L09":"leasing","L10":"plan","L16":"plan16","L18":"leasing"}[lev])
    door=(x0+x1)*.5
    if lev=="L01" and side=="S" and i in {0,3}:
        door=18.18 if i==0 else 77.83
    if lev=="L02" and side=="S" and i==0:
        door=30.
    w=2.23 if use in {"gallery","flex","reception","training"} and x1-x0>5.1 else 1.24
    p=door-x0
    partition(model,key+"-CORRIDOR",lev,(x0,corridor),(x1,corridor),high-.27,
              [(p-w*.5,p+w*.5,z,z+2.26)],refs,outward=side!="N")
    if side=="N" and x1<63.99:
        partition(model,key+"-DIVIDER",lev,(x1,corridor+.08),
                  (x1,north_line(x1,lev)-.345),high-.27,refs=refs)
    elif side=="S" and x1<68.61:
        front=3.94 if lev in {"L16","L17"} and x1>45.8 else (2.34 if lev=="L04" else 1.5)
        partition(model,key+"-DIVIDER",lev,(x1,front),(x1,corridor-.08),high-.27,refs=refs)
    if lev=="L01" and side=="S" and i==0:
        fixtures=fitout("gallery",27.21,34.25,1.95,7.15,z)
        fixtures.box(28.6,34.01,9.55,9.76,z+.63,z+3.51,"screen")
        fixtures.box(28.83,33.78,9.515,9.553,z+.83,z+3.29,"glass")
        for j in range(4):
            fixtures.box(29.05,33.5,9.508,9.515,z+1.26+j*.48,z+1.32+j*.48,"white")
        planter(fixtures,15.4,2.1,z,.62)
        bench(fixtures,20.04,7.3,z,1.35)
    elif lev=="L01" and side=="S" and i==3:
        fixtures=fitout("reception",69.65,75.93,2.18,8.99,z)
        bench(fixtures,81.05,7.72,z,1.08)
        planter(fixtures,81.22,4.21,z,.64,.57)
        for x in (76.45,79.19):
            for y in (4.14,5.78):
                fixtures.cylinder(x,y,z,z+.93,.047,"metal")
    elif lev=="L02" and side=="S" and i==0:
        fixtures=fitout("training",27.05,35.76,2.10,8.95,z)
        lounge=fitout("lounge",14.95,21.25,2.16,9.05,z)
        fixtures.add(lounge.vertices,lounge.faces,"equipment")
    else:
        if side=="S" and lev in {"L16","L17"} and x1>45.75:
            v0=max(v0,4.00)
        fixtures=fitout(use,x0+.32,x1-.33,v0+.77,v1-.66,z)
    register(model,lev,key,label,use,(x0,x1,v0,v1),fixtures,refs,"documented" if documented else "inferred",
             role="equipment" if use in {"gallery","retail","control","storage","immersive"} else "furniture")
    model.route(f"{lev}-{key}-ENTRY",lev,[(door,corridor-dir*.62,z),(door,corridor+dir*.45,z)],.20)


def garage(model,lev,high):
    z=LEVELS[lev]
    g=Geometry()
    for y in (1.05,15.01):
        for i in range(17):
            x=10.+3.02*i
            g.box(x,x+.037,y,y+3.61,z+.006,z+.015,"white")
            g.box(x+.15,x+2.83,y+.269,y+.309,z+.006,z+.014,"white")
            g.box(x+.54,x+2.46,y+.347,y+.50,z,z+.11,"concrete")
    for x in (13.72,25.6,43.0,58.3):
        g.box(x-.27,x+.27,13.02,13.52,z,high-.27,"concrete")
        g.box(x-.286,x+.285,13.00,13.56,z+.51,z+.86,"frame")
    register(model,lev,"PARK","车库与车挡","parking",(8.2,62.,1.,19.4),g,["earth","building"])
    for i,(box,name,use) in enumerate([((1.50,12.00,13.11,23.60),"配电泵房","plant"),
                  ((44.7,63.7,19.42,22.45),"通风和运维","plant"),((41.5,53.2,5.33,8.1),"车库储运","storage")]):
        a,b,c,d=box
        pts=rectangle(a,b,c,d)
        for j,(p,q) in enumerate(zip(pts,pts[1:]+pts[:1])):
            n=math.dist(p,q)
            partition(model,f"GARAGE-{i+1}-{j+1}",lev,p,q,high-.28,[(n*.4,n*.6,z,z+2.12)] if j==0 else [],["earth"])
        register(model,lev,f"SUPPLY-{i+1}",name,use,box,fitout(use,a+.39,b-.38,c+.43,d-.2,z),["earth","building"])


def patent_walls(model):
    x0,x1,near,far,front,outer=STAIRS["P"]
    for lev,z,h in (("L01",LEVELS["L01"],LEVELS["L02"]-.031),("L02",LEVELS["L02"],LEVELS["L02"]+2.78)):
        walls,frames=Geometry(),Geometry()
        y0,y1=outer+.01,front-.135
        for u in (x0-.077,x1+.084):
            s=1. if u<x0 else -1.
            walls.box(u-.066,u+.069,y0,y1,z,h,"wall")
            for j in range(13):
                vv=y0+.20+j*.518
                for k in range(int((h-z-.37)/.43)):
                    a=z+.34+k*.43
                    center_v=vv+.206
                    if far<=center_v<=near:
                        t=(center_v-far)/(near-far)
                        mid=(LEVELS["L01"]+LEVELS["L02"])*.5
                        rail_height=(mid+(LEVELS["L01"]-mid)*t if s==1. else
                                     mid+(LEVELS["L02"]-mid)*t)+.956
                        if a<rail_height+.11 and a+.349>rail_height-.11:
                            continue
                    xa,xb=sorted((u+s*.073,u+s*.111))
                    frames.box(xa,xb,vv,vv+.412,a,a+.349,"frame")
                    xa,xb=sorted((u+s*.110,u+s*.123))
                    frames.box(xa,xb,vv+.024,vv+.386,a+.029,a+.324,"white")
        walls.box(x0-.135,x1+.153,y0-.125,y0,z,h,"wall")
        for j in range(8):
            x=x0+.077+j*.526
            for k in range(int((h-z-.46)/.438)):
                a=z+.36+k*.438
                frames.box(x,x+.405,y0+.001,y0+.049,a,a+.357,"frame")
                frames.box(x+.028,x+.378,y0+.05,y0+.056,a+.025,a+.335,"white")
        register(model,lev,"PATENT","专利墙展梯","gallery",(x0,x1,outer,front),frames,["patents","transfer"],"photo_estimated")
        model.mesh(f"{lev}-PATENT-ENCLOSURE",walls,"wall","photo_estimated",["patents","transfer"],lev=lev,
                   walk="obstacle",feature="patent_stair_wall")
        if lev=="L02":
            guard=Geometry()
            center=(x0+x1)*.5
            patent_landing_guard(guard,near+.140,z,x0+.11,center+.085)
            patent_frame_rails(guard,(center+.085,near+.064,z),(center+.085,near+.140,z))
            model.mesh("L02-PATENT-VOID-GUARD",guard,"railing","photo_estimated",["patents"],
                       lev=lev,walk="obstacle",feature="patent_landing_guard")


def additional_rooms(model,lev,high):
    z=LEVELS[lev]
    if lev not in {"L01","L02","L03"}:
        x0,x1,y0,y1=76.36,82.18,6.71,10.18
        use="office" if lev in EAST_TERRACES else "plant"
        partition(model,"E-SERVICES-FRONT",lev,(x0,y1),(x1,y1),high-.27,[(2.24,3.72,z,z+2.15)],["plan"])
        partition(model,"E-SERVICES-WEST",lev,(x0,y0),(x0,y1),high-.27,refs=["plan"])
        register(model,lev,"E-SERVICES","东端小办公室" if use=="office" else "东端设备管理间",
                 use,(x0,x1,y0,y1),fitout(use,x0+.19,x1-.19,y0+.13,y1-.83,z),["plan","rooms"])
        model.route(lev+"-E-SERVICES-ENTRY",lev,[(79.34,10.83,z),(79.34,9.75,z)],.18)
    if lev in EAST_TERRACES:
        g=Geometry()
        for x in (69.50,70.74,74.20,75.40):
            planter(g,x,6.11,z-.28,.90,.52,.45)
        bench(g,71.3,7.07,z-.28,1.40)
        register(model,lev,"E-GARDEN","东端空中花园","garden",(68.81,76.18,5.60,9.24),
                 g,["plan","south"],"photo_estimated" if lev=="L10" else "inferred")
        u=72.355
        model.route(lev+"-E-GARDEN-ENTRY",lev,
                    [(u,10.7,z),(u,9.44,z),(u,9.14,z),(u,8.89,z-.14),(u,8.43,z-.28)],.20)
    if lev in {"L16","L17"}:
        g=Geometry()
        a,b=(46.04,68.50) if lev=="L16" else (54.86,64.63)
        planter(g,a+.48,2.97,z,.55,.48)
        planter(g,b-.49,2.95,z,.55,.48)
        bench(g,a+2.04,2.18,z,1.50)
        register(model,lev,"S-HIGH-TERRACE","南面错层露台","garden",(a,b,.97,3.81),g,["south","plan16"],"photo_estimated")


def rooftop(model):
    z=LEVELS["RF"]
    g=Geometry()
    for x,y,r in [(4.6,14.5,1.16),(7.1,14.5,1.16),(6.8,17.9,1.06),(74.,10.1,1.05),(76.6,9.9,1.1),(78.6,11.6,.85)]:
        g.box(x-r-.13,x+r+.13,y-.82,y+.81,z,z+.24,"concrete")
        g.box(x-r,x+r,y-.67,y+.63,z+.24,z+1.95,"equipment")
        g.cylinder(x,y,z+1.94,z+2.01,r*.61,"frame",16)
        for j in range(8):
            yy=y-.58+j*.151
            g.beam((x-r*.8,yy,z+1.969),(x+r*.8,yy,z+1.969),.041,.038,"metal")
        g.beam((x+.20,y+.64,z+.48),(x+.26,y+1.55,z+.48),.14,.13,"metal")
    register(model,"RF","HVAC","天台设备与检修区","plant",(3.0,80.5,8.6,20.6),g,["roof","estimate"])
    model.route("RF-ROOF-ACCESS","RF",[(67.24,13.38,z),(65.43,13.38,z),(65.43,12.25,z),(65.43,11.30,z),(55.7,11.30,z)],.23)



def documented_ceiling_fixtures(model):
    """The documented 16F north baffles and the display-centre light grids."""
    north_ceiling=LEVELS["L17"]-.27
    for key in ("L16-N-01","L16-N-02","L16-N-03"):
        a,b,c,d=model.rooms[key]["bounds_uv_m"]
        geom=Geometry()
        count=max(3,math.floor((b-a-1.6)/1.02))
        for j in range(count):
            x=a+.78+(j+.4)*(b-a-1.56)/count
            if j % 3:
                geom.box(x-.067,x+.067,c+.31,d-.22,north_ceiling-.24,north_ceiling,"wood")
            else:
                for y in (c+2.31,d-2.19):
                    geom.box(x-.303,x+.303,y-.49,y+.49,north_ceiling-.19,north_ceiling,"frame")
                    geom.box(x-.269,x+.269,y-.455,y+.455,north_ceiling-.207,north_ceiling-.185,"white")
        for y in (c+.31,d-.25):
            geom.box(a+.29,b-.27,y-.12,y+.12,north_ceiling-.30,north_ceiling,"tile")
        model.mesh(key+"-BAFFLES-AND-LIGHTS",geom,"equipment","photo_estimated",["plan16"],lev="L16",
                   room=key,walk="obstacle",feature="northern_ceiling_fitout")
    for key,lev,areas in [
        ("L01-S-01","L01",[(14.3,21.7,2.1,8.23),(26.92,34.5,2.1,8.72)]),
        ("L01-S-02","L01",[(36.48,55.93,1.97,8.74)]),
        ("L02-S-01","L02",[(14.47,21.9,2.10,8.54),(26.78,35.98,2.11,8.77)]),
    ]:
        z=LEVELS[ORDER[ORDER.index(lev)+1]]-.27
        geom=Geometry()
        for a,b,c,d in areas:
            nu=math.floor((b-a)/1.25)
            nv=math.floor((d-c)/1.17)
            for ix in range(nu):
                u=a+(ix+.51)*(b-a)/nu
                for iy in range(nv):
                    v=c+(iy+.48)*(d-c)/nv
                    geom.box(u-.53,u+.53,v-.44,v+.44,z-.079,z,"metal")
                    ma="white" if (ix+iy)%2==0 else "tile"
                    geom.box(u-.512,u+.51,v-.422,v+.422,z-.091,z-.073,ma)
            for y in (c+.09,d-.08):
                geom.box(a,b,y-.045,y+.045,z-.112,z-.012,"concrete")
        model.mesh(key+"-GRID-LUMINAIRES",geom,"equipment","photo_estimated",["transfer","fire"],lev=lev,
                   room=key,walk="obstacle",feature="showroom_ceiling_lights")

def build_interiors(model):
    floors(model)
    for l0,l1 in zip(ORDER,ORDER[1:]):
        for key in ("E","W"):
            stair_between(model,key,l0,l1)
    stair_between(model,"P","L01","L02")
    for j,lev in enumerate(ORDER):
        z=LEVELS[lev]
        high=LEVELS[ORDER[j+1]] if j+1<len(ORDER) else z+3.29
        core(model,lev,high)
        if lev=="RF":
            rooftop(model)
            continue
        model.route(lev+"-E-LANDING-TO-SPINE",lev,[(67.24,13.38,z),(65.43,13.38,z),(65.43,12.47,z),(65.43,11.13,z),(3.16,11.13,z)],.19)
        model.route(lev+"-W-LANDING-TO-SPINE",lev,[(1.36,8.90,z),(3.16,8.90,z),(3.16,9.95,z),(3.16,11.13,z)],.21)
        if lev.startswith("B"):
            garage(model,lev,high)
            continue
        for direction,bounds in (("N",NORTH[lev]),("S",SOUTH[lev])):
            x0=.42 if direction=="N" else 13.78
            for i,(x1,use,label) in enumerate(bounds):
                a,b=(NORTH_CORRIDOR+.04,north_line(x1,lev)-.56) if direction=="N" else (1.84,SOUTH_CORRIDOR-.02)
                if lev=="L04" and direction=="S":
                    a=2.49
                room_parts(model,lev,direction,i,label,use,x0,x1,a,b,high)
                x0=x1
        additional_rooms(model,lev,high)
    patent_walls(model)
    documented_ceiling_fixtures(model)
    lower,upper=LEVELS["L01"],LEVELS["L02"]
    model.route("L01-TRANSFER-TO-PATENT-STAIR","L01",[(18.18,8.70,lower),(20.55,8.70,lower),(20.55,9.76,lower),
                 (23.24,9.76,lower),(23.24,8.87,lower)],.18)
    model.route("L02-PATENT-STAIR-TO-TRANSFER","L02",[(25.53,8.89,upper),(25.53,9.76,upper),(27.27,9.76,upper),
                 (27.27,9.11,upper),(30.,9.11,upper),(30.,10.93,upper)],.18)
    for lev,u in (("L16",51.29),("L17",59.70)):
        z=LEVELS[lev]
        model.route(lev+"-S-HIGH-TERRACE-ENTRY",lev,[(u,4.43,z),(u,3.93,z),(u,3.01,z)],.2)
