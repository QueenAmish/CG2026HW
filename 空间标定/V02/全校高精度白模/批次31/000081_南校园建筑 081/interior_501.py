"""501 social sciences interior, level slabs, room fit-out and switchback stair."""

import math

from mathutils import Vector

from geometry_501 import (
    BACK, CENTRE, CORRIDOR, D, L, SHAFT, SOURCE_INTERIOR, THICK, TOP, X0,
    X1, Y0, Y1, Z, Mesh, Side, anchor, box, opening_checks, rooms, route,
    solid_steps, world,
)


ROOM_SCHEDULE = (
    (
        ("101", .78, 4.28, "接待办公室", "office", None),
        ("102", 4.28, 7.69, "田野资料和领取", "archive", None),
        ("103", 7.69, 17.75, "103 讲座与社会工作实验室", "seminar", "E081-103"),
        ("104", 21.40, 24.64, "社会调查工作间", "office", None),
        ("107", 24.64, 34.83, "107 社会工作实验室", "practice", "E081-107"),
        ("109", 34.83, L-.78, "首层盥洗", "washroom", None),
    ),
    (
        ("201", .78, 4.28, "访问研究室", "office", None),
        ("202", 4.28, 7.69, "调查数据工作间", "office", None),
        ("203", 7.69, 11.10, "资料分类与整理", "archive", None),
        ("205", 11.10, 14.50, "205 办公室", "office", "E081-205"),
        ("206", 14.50, 17.75, "访问教师工作位", "office", None),
        ("207", 21.40, 24.64, "共享办公", "office", None),
        ("208", 24.64, 28.04, "茶水与印务", "pantry", None),
        ("209", 28.04, 34.83, "组会研讨室", "meeting", None),
        ("211", 34.83, L-.78, "二层盥洗", "washroom", None),
    ),
    (
        ("301", .78, 4.28, "人口研究办公室", "office", None),
        ("302", 4.28, 7.69, "访谈资料工作间", "office", None),
        ("303", 7.69, 11.10, "期刊资料和分类档案", "archive", None),
        ("305", 11.10, 17.75, "阅览和审稿讨论", "reading", None),
        ("310", 21.40, 28.04, "310 编辑部工作室", "editorial", "E081-310"),
        ("311", 28.04, 31.44, "编辑资料库", "archive", None),
        ("312", 31.44, 34.83, "项目工作间", "office", None),
        ("313", 34.83, L-.78, "三层盥洗", "washroom", None),
    ),
)


def build_floor(number):
    z = Z[number]
    level = f"L{number+1}"
    slab = Mesh()
    if number == 0:
        slab.box(X0, X1, Y0, Y1, z-.24, z, "terrazzo")
    else:
        x0,x1,y0,y1 = SHAFT
        for place in [(X0,x0,Y0,Y1), (x1,X1,Y0,Y1),
                      (x0,x1,Y0,y0), (x0,x1,y1,Y1)]:
            slab.box(*place,z-.225,z,"terrazzo")
    obj = slab.object("slab-"+level,"实厚楼板 · "+level,"floor",level,SOURCE_INTERIOR,
                      walk="support")
    if number > 0:
        anchor(obj,6)
    soffit = Mesh()
    for y in (BACK-.125, Y0+.425):
        soffit.box(X0+.4,X1-.4,y-.054,y+.054,TOP[number+1]-.25,TOP[number+1]-.116,"plaster")
    if number == 2:
        soffit.box(X0+THICK,X1-THICK,Y0+THICK,Y1-THICK,25.53,25.66,"plaster")
    soffit.object("interior-ceiling-"+level,"层顶压梁及封顶 · "+level,"ceiling",level,
                  SOURCE_INTERIOR,walk="obstacle")


def rotate_parts(mesh, parts, x, y, z, angle=0.0):
    c,s = math.cos(angle), math.sin(angle)
    mesh.add_from(parts, lambda p:(x+c*p[0]-s*p[1], y+s*p[0]+c*p[1], z+p[2]))


def chair(mesh, x, y, z, angle=0.0, visitor=False):
    part = Mesh()
    part.box(-.225,.225,-.222,.222,.416,.465,"upholstery")
    part.box(-.197,.197,.178,.242,.553,.852,"upholstery")
    for u in (-.174,.174):
        for v in (-.169,.17):
            end = .575 if v > 0 else .42
            part.tube((u,v,0),(u*.91,v*.91,end),.014,"metal",8)
        part.tube((u,.187,.47),(u,.203,.71),.015,"metal",8)
        if visitor:
            part.box(u-.028,u+.028,-.15,.18,.62,.673,"wood")
            part.tube((u,-.116,.43),(u,-.116,.62),.012,"metal",8)
    rotate_parts(mesh,part,x,y,z,angle)


def desk(mesh,x,y,z,w=1.35,d=.66,h=.75,angle=0.0, equipment=False):
    part = Mesh()
    part.box(-w/2,w/2,-d/2,d/2,h-.040,h,"wood")
    for u in (-w/2+.068,w/2-.068):
        for v in (-d/2+.055,d/2-.055):
            part.box(u-.022,u+.022,v-.022,v+.022,0,h-.037,"metal")
    part.box(-w/2+.045,w/2-.045,d*.34,d*.34+.042,h-.35,h-.04,"wood")
    if equipment:
        part.box(-.15,.15,.027,.245,h,h+.023,"equipment")
        part.box(-.030,.030,.14,.195,h+.023,h+.254,"metal")
        part.box(-.244,.244,.157,.208,h+.22,h+.535,"equipment")
        part.box(-.224,.224,.148,.156,h+.240,h+.518,"window_glass")
        part.box(-.222,.155,-.203,-.083,h,h+.021,"equipment")
        part.box(.226,.290,-.19,-.084,h,h+.026,"equipment")
    rotate_parts(mesh,part,x,y,z,angle)


def shelf(mesh,x,y,z,w=.96,d=.35,h=1.92,angle=0.0, books=True):
    part = Mesh()
    part.box(-w/2+.015,w/2-.015,d/2-.026,d/2,.055,h-.031,"wood")
    for a in (-w/2,w/2-.031):
        part.box(a,a+.031,-d/2,d/2,0,h,"wood")
    for i in range(6):
        zz = .075 + (h-.107)*i/5
        part.box(-w/2+.03,w/2-.03,-d/2,d/2,zz,zz+.029,"wood")
        if books and i < 5:
            for j in range(int((w-.14)/.07)):
                a = -w/2+.07+.07*j
                height = .143 + ((i*7+j*3)%9)*.013
                part.box(a,a+.046+(j%2)*.008,-d*.34,d*.35,zz+.03,zz+.03+height,"paper")
    rotate_parts(mesh,part,x,y,z,angle)


def tube_curve(mesh, points, radius, material):
    rings = []
    for i,p in enumerate(points):
        direction = (points[min(i+1,len(points)-1)]-points[max(0,i-1)]).normalized()
        transverse = direction.cross(Vector((1,0,0))).normalized()
        axis = direction.cross(transverse)
        rings.append([radius*(math.cos(j*math.tau/12)*transverse+math.sin(j*math.tau/12)*axis)
                      for j in range(12)])
    mesh.cyclic_sweep(points,rings,material)


def microphone(mesh,x,y,z):
    base = Vector((x,y,z))
    mesh.tube(base,base+Vector((0,0,.028)),.064,"equipment",24)
    mesh.tube(base+Vector((0,0,.024)),base+Vector((0,0,.065)),.028,"metal",16)
    ctrl = [base+Vector(offset) for offset in [(0,0,.038),(0,0,.29),(0,-.12,.319),(0,-.251,.336)]]
    points = []
    for i in range(21):
        t = i/20
        u = 1-t
        points.append(u**3*ctrl[0]+3*u*u*t*ctrl[1]+3*u*t*t*ctrl[2]+t**3*ctrl[3])
    tube_curve(mesh,points,.0115,"metal")
    axis = (ctrl[3]-ctrl[2]).normalized()
    mesh.tube(points[-1]-axis*.016,points[-1]+axis*.069,.023,"equipment",16)


def basin(mesh,x,y,z):
    part = Mesh()
    part.box(-.30,.30,-.265,.265,0,.86,"wood")
    part.box(-.34,.34,-.30,.30,.86,.905,"stone")
    rim = []
    lower = []
    for j in range(28):
        a=j*math.tau/28
        rim.append((.218*math.cos(a),.163*math.sin(a),.988))
        lower.append((.163*math.cos(a),.115*math.sin(a),.903))
    part.add(rim + lower, [(j,(j+1)%28,(j+1)%28+28,j+28) for j in range(28)],
             "porcelain")
    part.add(lower,[tuple(range(28))],"porcelain")
    path = [Vector(p) for p in ((0,.186,.897),(0,.186,.991),(0,.178,1.075),
                                (0,.152,1.116),(0,.117,1.122),(0,.054,1.116),(0,.025,1.094))]
    tube_curve(part,path,.012,"metal")
    rotate_parts(mesh,part,x,y,z)


def furniture_for(row, level, z, door_x):
    number, left, right, room_name, use, citation = row
    room_id = level+"-"+number
    center = (left+right)/2
    ids=[]
    source = SOURCE_INTERIOR + ([citation] if citation else [])

    def finish(g, key, title, role="furniture"):
        component = f"{room_id}-{key}"
        ids.append(component)
        g.object(component,title,role,level,source,walk="obstacle",room=room_id)
    
    if use == "seminar":
        seating = Mesh()
        for col in (0,1,2):
            for stagger in range(4):
                x = left + 2.18 + 1.46*stagger
                y = 2.21 + col*1.19
                desk(seating,x,y+.40,z,1.08,.46,.73)
                for j in (-.262,.262):
                    chair(seating,x+j,y-.12,z)
        finish(seating,"seats","103 两组课桌与可移动坐席")
        speaker = Mesh()
        for x in (center-1.62,center+1.62):
            speaker.box(x-.11,x+.11,6.26,6.44,z+1.54,z+1.99,"equipment")
            speaker.tube((x,6.37,z+.11),(x,6.37,z+1.55),.033,"metal",14)
            for dx,dy in ((-.30,.14),(.30,.14),(0,-.26)):
                speaker.tube((x+dx,6.37+dy,z+.024),(x,6.37,z+.29),.024,"metal",12)
                speaker.tube((x+dx,6.37+dy,z),(x+dx,6.37+dy,z+.04),.036,"equipment",12)
        desk(speaker,center,6.59,z,2.66,.44,.716)
        for x in (center-.88,center+.88):
            speaker.box(x-.15,x+.15,6.42,6.72,z+.716,z+.746,"metal")
            speaker.box(x-.038,x+.038,6.43,6.50,z+.746,z+1.23,"metal")
        speaker.box(center-1.36,center+1.36,6.33,6.47,z+1.07,z+2.51,"equipment")
        speaker.box(center-1.31,center+1.31,6.317,6.33,z+1.12,z+2.46,"paper")
        speaker.box(center-.51,center+.51,5.46,6.02,z,z+.99,"wood")
        speaker.box(center-.55,center+.55,5.43,6.05,z+.99,z+1.05,"wood")
        microphone(speaker,center,5.72,z+1.05)
        finish(speaker,"lecture","103 演讲台、连续鹅颈、屏幕与音箱","equipment")
        service = Mesh()
        shelf(service,right-.51,2.23,z,1.62,.34,1.47,math.pi/2)
        finish(service,"storage","103 教具与补给柜")
    elif use == "practice":
        session = Mesh()
        stations = ((left+2.28,2.10), (left+5.55,2.10), (left+3.50,4.60))
        for x,y in stations:
            desk(session,x,y,z,1.50,.92,.73)
            for sv in (-1,1):
                for dx in (-.38,.38):
                    chair(session,x+dx,y+.67*sv,z,0 if sv==-1 else math.pi)
        finish(session,"worktables","107 三组社会工作模拟桌与椅")
        interview = Mesh()
        for q in (-1,1):
            chair(interview,right-1.88,4.81+q*.82,z,0 if q==-1 else math.pi,True)
        desk(interview,right-1.88,4.81,z,.66,.62,.46)
        shelf(interview,right-.35,2.62,z,1.82,.38,1.83,math.pi/2)
        finish(interview,"session","107 小组访谈区与器具柜")
    elif use == "meeting":
        g=Mesh()
        desk(g,center,3.94,z,2.72,1.26)
        for dx in (-.91,0,.91):
            chair(g,center+dx,2.99,z)
            chair(g,center+dx,4.88,z,math.pi)
        chair(g,center-1.66,3.94,z,-math.pi/2)
        chair(g,center+1.66,3.94,z,math.pi/2)
        g.box(center-1.02,center+1.02,1.38,1.47,z+1.16,z+2.32,"equipment")
        for x in (center-.66,center+.66):
            g.box(x-.126,x+.126,1.14,1.66,z,z+.052,"metal")
            g.box(x-.033,x+.033,1.43,1.49,z+.052,z+1.38,"metal")
        shelf(g,left+.38,4.80,z,1.28,.34,1.56,math.pi/2)
        finish(g,"meeting","研讨会议桌、椅和显示设备")
    elif use in ("office","reading","editorial"):
        g=Mesh()
        desk(g,center,2.42,z,equipment=use!="reading")
        chair(g,center,1.81,z)
        desk(g,center+.23,4.90,z,1.20,.63,.72,math.pi/2,use=="editorial")
        chair(g,center-.39,4.90,z,-math.pi/2)
        shelf(g,right-.38,3.05,z,1.82,.35,1.87,math.pi/2)
        if use != "office":
            desk(g,center-.19,3.53,z,1.15,.59,.73)
            chair(g,center-.17,4.03,z,math.pi)
            shelf(g,left+.37,2.75,z,1.61,.39,2.02,math.pi/2)
        if use == "editorial":
            g.box(right-.83,right-.29,4.52,5.09,z,z+.76,"wood")
            g.box(right-.80,right-.31,4.56,5.04,z+.76,z+1.02,"equipment")
        finish(g,"workset",room_name+" · 桌椅、案头和资料")
    elif use == "archive":
        g=Mesh()
        for y in (2.16,3.52,4.87):
            shelf(g,left+.31,y,z,1.24,.40,2.13,math.pi/2)
        desk(g,center+.24,2.53,z,1.07,.58,.74,equipment=True)
        chair(g,center+.24,1.94,z)
        finish(g,"catalog","图书、档案架与检索桌")
    elif use == "washroom":
        g=Mesh()
        g.box(center-1.20,center+.95,2.769,2.86,z,z+2.11,"plaster")
        for x in (center-.71,center+.41):
            basin(g,x,2.49,z)
            g.box(x-.26,x+.26,2.73,2.771,z+1.19,z+1.89,"window_glass")
            g.box(x-.233,x+.233,4.79,5.06,z+.09,z+.82,"porcelain")
            g.box(x-.115,x+.115,4.62,4.87,z,z+.33,"porcelain")
            g.tube((x,4.49,z+.27),(x,4.49,z+.44),.197,"porcelain",24)
            g.tube((x,4.49,z+.433),(x,4.49,z+.449),.161,"equipment",24)
        g.box(center-.20,center-.133,4.16,5.65,z,z+2.01,"plaster")
        g.box(center+.90,center+.97,4.18,5.65,z,z+2.01,"plaster")
        finish(g,"sanitary","盥洗台、盆、龙头及厕间设备","equipment")
    else:
        g=Mesh()
        basin(g,center-.80,2.52,z)
        g.box(center-.44,center+.73,2.26,2.76,z,z+.864,"wood")
        g.box(center-.51,center+.79,2.21,2.81,z+.864,z+.907,"stone")
        g.box(center+.18,center+.68,2.30,2.73,z+.907,z+1.177,"equipment")
        g.box(center-.60,center+.19,4.25,4.88,z,z+.83,"porcelain")
        finish(g,"pantry","茶水台、接水设施和印务设备","equipment")

    # Ceiling lights have separate editable housings and diffusers.
    lights=Mesh()
    ceiling=25.507 if level=="L3" else TOP[int(level[-1])]-.25
    for x in ([center] if right-left < 5 else [left+1.5,center,right-1.5]):
        for y in (2.91,5.84):
            lights.box(x-.63,x+.63,y-.13,y+.13,ceiling-.021,ceiling+.059,"metal")
            lights.box(x-.58,x+.58,y-.103,y+.103,ceiling-.041,ceiling-.021,"porcelain")
    finish(lights,"lights","实体线性灯具","equipment")
    rooms.append({"id":room_id,"level":level,"name":room_name,"use":use,"state":"inferred",
                  "function_state":"documented" if citation else "inferred",
                  "source_ids":source,"fixture_ids":ids,
                  "local_bounds":[left,.77,right,BACK-.072],
                  "entrance_world":world((door_x,BACK,z))})


def build_rooms():
    for floor,z in enumerate(Z):
        level=f"L{floor+1}"
        top=TOP[floor+1]-.226
        plan=ROOM_SCHEDULE[floor]
        partitions=Mesh()
        for x in sorted({p[1] for p in plan} | {p[2] for p in plan}):
            if .90 < x < X1-THICK-.09:
                partitions.box(x-.058,x+.058,Y0+THICK,BACK-.05,z,top,"plaster")
        for room in plan:
            number,left,right,title,use,citation=room
            center=(left+right)/2
            width=1.16 if use in {"seminar","practice","meeting"} else .97
            if number in {"103","107"}:
                center = right-1.47
            lo,hi=center-width/2,center+width/2
            partition_th=.15
            partitions.box(left,lo,BACK-partition_th/2,BACK+partition_th/2,z,top,"plaster")
            partitions.box(hi,right,BACK-partition_th/2,BACK+partition_th/2,z,top,"plaster")
            partitions.box(lo,hi,BACK-partition_th/2,BACK+partition_th/2,z+2.25,top,"plaster")
            trim=Mesh()
            trim.box(lo-.061,lo+.054,BACK-.104,BACK+.116,z,z+2.25,"wood")
            trim.box(hi-.054,hi+.061,BACK-.104,BACK+.116,z,z+2.25,"wood")
            trim.box(lo-.062,hi+.062,BACK-.104,BACK+.117,z+2.193,z+2.259,"wood")
            panel=Mesh()
            panel.box(0,width-.129,-.017,.032,0,2.08,"wood")
            panel.box(.09,width-.22,-.020,.035,.15,.83,"brick_trim")
            panel.box(.10,width-.25,-.019,.034,1.34,1.98,"window_glass")
            for yy in (-.053,.060):
                panel.tube((width-.277,yy,1.04),(width-.167,yy,1.04),.015,"metal",10)
            rotate_parts(trim,panel,lo+.071,BACK-.087,z+.026,-math.pi*.495)
            trim.object(f"door-{level}-{number}", "实体框扇 · "+number, "door", level,
                        SOURCE_INTERIOR, walk="obstacle",room=level+"-"+number)
            opening_checks.append({"id":f"door-{level}-{number}","axis":"interior","level":level,
                                   "outside":world((center,BACK+.20,z+1.43)),
                                   "inside":world((center,BACK-.25,z+1.43))})
            furniture_for(room,level,z,center)
            route("room-"+level+"-"+number,level,
                  [(center,CORRIDOR,z),(center,8.59,z),(center,7.39,z)], .23)
        partitions.object("partition-"+level,"室内承重及分隔墙 · "+level,"wall",level,
                          SOURCE_INTERIOR,walk="obstacle")
        furnishings=Mesh()
        for x in (2.10,L-2.45):
            furnishings.box(x-.59,x+.59,8.315,8.634,z+.428,z+.485,"wood")
            for dx in (-.42,.42):
                furnishings.box(x+dx-.027,x+dx+.027,8.37,8.58,z,z+.429,"metal")
        for x in (17.22,22.52):
            furnishings.tube((x,8.352,z+.02),(x,8.352,z+.48),.084,"equipment",16)
            furnishings.tube((x,8.353,z+.479),(x,8.353,z+.556),.036,"metal",16)
        furnishings.object("gallery-bench-fire-"+level,"北廊靠墙坐凳与消防瓶","equipment",level,
                            SOURCE_INTERIOR,walk="obstacle",room=level+"-GALLERY")
        rooms.append({"id":level+"-GALLERY","level":level,"name":"北廊及楼梯过厅",
                      "use":"circulation","state":"inferred","source_ids":SOURCE_INTERIOR,
                      "fixture_ids":["gallery-bench-fire-"+level]})
        route("north-gallery-"+level,level,[(1.41,CORRIDOR,z),(CENTRE,CORRIDOR,z),
                                             (L-1.41,CORRIDOR,z)],.30)


def build_stairs(exterior_points):
    left,right,south,north=SHAFT
    middle=5.03
    low_x=(left+19.41)/2
    high_x=(19.63+right)/2
    route_pts=[*exterior_points, (CENTRE,CORRIDOR,Z[0])]
    route("north-path-to-L1","L1",route_pts,.27)
    for i,(z0,z1) in enumerate(zip(Z,Z[1:])):
        mid=(z0+z1)/2
        early, seq1=solid_steps("y",left,19.41,north,middle,z0,mid,10,"terrazzo")
        late, seq2=solid_steps("y",19.63,right,middle,north,mid,z1,10,"terrazzo")
        key=f"L{i+1}-L{i+2}"
        for pref,g in (("A",early),("B",late)):
            o=g.object("stair-"+key+"-"+pref,"十级实踏面 "+key+" "+pref,"stair",
                       "stairs",SOURCE_INTERIOR,walk="support")
            o["treads"]=10
        box("landing-"+key,"中间休息平台 "+key,"stair","stairs",
            (left,right,south,middle,mid-.22,mid),"terrazzo",source=SOURCE_INTERIOR,
            walk="support")
        rails=Mesh()
        for x,seq,lower in ((left+.093,seq1,True),(19.32,seq1,True),
                            (19.72,seq2,False),(right-.093,seq2,False)):
            interior_line = seq[:]
            start_y,start_z=(north,z0) if lower else (middle,mid)
            end_y,end_z=(middle,mid) if lower else (north,z1)
            path=[Vector((x,start_y,start_z+.93)),
                  Vector((x,interior_line[0][0],interior_line[0][1]+.93)),
                  Vector((x,interior_line[-1][0],interior_line[-1][1]+.93)),
                  Vector((x,end_y,end_z+.93))]
            tube_curve(rails,path,.028,"wood")
            for y,z in interior_line[::2]+[interior_line[-1]]:
                rails.tube((x,y,z-.018),(x,y,z+.94),.015,"metal",10)
                rails.tube((x,y,z-.021),(x,y,z+.019),.037,"stone",12)
        landing_side= [(left+.09,south+.09),(right-.09,south+.09)]
        for x,y in landing_side:
            rails.tube((x,y,mid-.019),(x,y,mid+.92),.025,"metal",12)
        rails.tube((*landing_side[0],mid+.92),(*landing_side[1],mid+.92),.029,"wood")
        rails.object("rail-"+key,"楼梯连续扶手与嵌承托杆 "+key,"rail","stairs",
                     SOURCE_INTERIOR,walk="obstacle")
        path=[
            (CENTRE,CORRIDOR,z0),(low_x,CORRIDOR,z0),(low_x,8.22,z0),
            *[(low_x,y,z) for y,z in seq1],(low_x,4.18,mid),(high_x,4.18,mid),
            *[(high_x,y,z) for y,z in seq2],(high_x,8.28,z1),(high_x,CORRIDOR,z1),
            (CENTRE,CORRIDOR,z1),
        ]
        route_pts=route_pts+path[1:]
        route(f"entry-to-L{i+2}",f"L{i+2}",route_pts,.26)

