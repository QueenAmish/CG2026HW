
"""Furniture and spaces by floor, placed against the cafeteria's own shell."""

from math import atan2, cos, pi, sin, sqrt
from itertools import pairwise

from songtao_architecture import hole, shaped_outline, window
from songtao_geometry import (
    ATRIUM, BASE_PLAN, FIFTH_PLAN, LEVELS, Centerline, Mesh, box_points, inside, rectangle,
)


def rotated(x,y,u,v,a):
    return x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a)


def dining_chair(m,x,y,z,angle,wicker=False):
    for dx in (-.166,.166):
        for dy in (-.16,.16):
            low=rotated(x,y,dx*1.13,dy*1.13,angle)
            high=rotated(x,y,dx,dy,angle)
            m.tube((*low,z),(*high,z+.44),.018 if wicker else .025,"dark" if wicker else "wood",6)
    m.box(x,y,z+.428,.448,.440,.048,"seat" if wicker else "wood",angle)
    if wicker:
        rail=[]
        for n in range(16):
            t=-.05*pi+1.1*pi*n/15
            x0,y0=rotated(x,y,-.252*cos(t),.248*sin(t),angle)
            z0=z+.71 + .09*sin(t)
            m.tube((*rotated(x,y,-.189*cos(t),.18*sin(t),angle),z+.455),
                   (x0,y0,z0),.012,"dark",5)
            rail.append((x0,y0,z0))
        for a,b in pairwise(rail):
            m.tube(a,b,.022,"dark",6)
        return
    for dx in (-.17,.17):
        wx,wy=rotated(x,y,dx,.174,angle)
        m.box(wx,wy,z+.45,.045,.054,.432,"wood",angle)
    b=rotated(x,y,0,.181,angle)
    m.box(*b,z+.735,.39,.057,.121,"wood",angle)
    for dx in (-.092,0,.092):
        pos=rotated(x,y,dx,.186,angle)
        m.box(*pos,z+.48,.035,.034,.265,"wood",angle)


def restaurant_table(m,x,y,z,angle,seats=4,kind="dining"):
    if kind in ("atrium","round","patio"):
        r={"atrium":.39,"round":.76,"patio":.47}[kind]
        m.upright(x,y,z+.716,r,.052,"wood",16)
        m.upright(x,y,z+.08,.10,.64,"frame",10)
        m.upright(x,y,z+.015,r*.54,.075,"frame",12)
        if kind=="round":
            m.upright(x,y,z+.768,.39,.042,"stone",15)
        for i in range(seats):
            theta=2*pi*i/seats+angle
            distance=r+.396
            xx,yy=x+distance*cos(theta),y+distance*sin(theta)
            dining_chair(m,xx,yy,z,theta-pi/2,kind=="atrium")
        return
    length=1.63 if seats==4 else 2.32
    m.box(x,y,z+.72,length,.76,.058,"wood",angle)
    for dx in (-length*.42,length*.42):
        for dy in (-.29,.29):
            cx,cy=rotated(x,y,dx,dy,angle)
            m.box(cx,cy,z,.071,.065,.725,"wood",angle)
    offsets=[-.43,.43] if seats==4 else [-.75,0,.75]
    for tx in offsets:
        for sign in (-1,1):
            cx,cy=rotated(x,y,tx,.654*sign,angle)
            dining_chair(m,cx,cy,z,angle+(pi if sign<0 else 0))


def rounded_profile(width,depth,radius):
    # Counterclockwise profile with five measured positions per eased corner.
    x,y=width*.5-radius,depth*.5-radius
    corners=[(x,y,0),(-x,y,pi/2),(-x,-y,pi),(x,-y,3*pi/2)]
    return [(u+radius*cos(k+j*pi/8),v+radius*sin(k+j*pi/8))
            for u,v,k in corners for j in range(5)]


def upholstered_loft(mesh,rings,material):
    size=len(rings[0])
    count=len(rings)
    faces=[tuple(reversed(range(size)))]
    for layer in range(count-1):
        lo,hi=layer*size,(layer+1)*size
        faces.extend((lo+i,lo+(i+1)%size,hi+(i+1)%size,hi+i) for i in range(size))
    faces.append(tuple(range((count-1)*size,count*size)))
    mesh.add([p for ring in rings for p in ring],faces,material,
             [False]+[True]*((count-1)*size)+[False])


def rounded_pad(mesh,x,y,z,width,depth,height,radius,angle,material):
    eased=min(.017,height*.22)
    rings=[]
    for h,trim in [(0,eased),(eased,0),(height-eased,0),(height,eased)]:
        points=rounded_profile(width-2*trim,depth-2*trim,max(.009,radius-trim*.55))
        rings.append([(*rotated(x,y,u,v,angle),z+h) for u,v in points])
    upholstered_loft(mesh,rings,material)


def upholstered_back(mesh,x,y,z,width,height,thickness,angle,material,radius,lean=.0):
    rings=[]
    for front,trim in [(thickness*.5,.014),(thickness*.38,0),
                       (-thickness*.36,0),(-thickness*.5,.014)]:
        shape=rounded_profile(width-trim*2,height-trim*2,max(.014,radius-.44*trim))
        rings.append([(*rotated(x,y,u,front+v*lean,angle),z+v) for u,v in shape])
    upholstered_loft(mesh,rings,material)


def articulated_flower_slot(mesh,x,y,z,angle):
    width,depth=1.84,.25
    outer=rounded_profile(width,depth,.055)
    inner=rounded_profile(width-.07,depth-.075,.027)
    def ring(shape,h):
        return [(*rotated(x,y,u,v,angle),z+h) for u,v in shape]
    rim=[ring(outer,0),ring(outer,.139),ring(inner,.139),ring(inner,.032)]
    n=len(outer)
    polygons=[]
    for j in range(3):
        lo,hi=j*n,(j+1)*n
        polygons.extend((lo+k,lo+(k+1)%n,hi+(k+1)%n,hi+k) for k in range(n))
    polygons.extend((k,(k+1)%n,(k+1)%n+3*n,k+3*n) for k in range(n))
    mesh.add([pt for band in rim for pt in band],polygons,"wood")
    mesh.solid([rotated(x,y,u,v,angle) for u,v in inner],z+.028,z+.064,"soil")
    for i,(u,v) in enumerate([(-.66,.015),(-.39,-.024),(-.13,.028),
                               (.19,-.006),(.44,.022),(.70,-.024)]):
        tip=z+.23+(.037 if i%2 else .0)
        foot=rotated(x,y,u,v,angle)
        stem=rotated(x,y,u+.038,v-.004,angle)
        mesh.tube((*foot,z+.063),(*stem,tip),.007,"green",6)
        for j in range(3):
            a=angle+i*.67+j*2.4
            lx,ly=.100*cos(a),.100*sin(a)
            cx,cy=stem
            b=tip-.085+.026*j
            mesh.add([(cx,cy,b),(cx+lx*.57-ly*.18,cy+ly*.57+lx*.18,b+.033),
                      (cx+lx,cy+ly,b+.052),(cx+lx*.53+ly*.20,cy+ly*.56-lx*.20,b+.036),
                      (cx+lx*.47,cy+ly*.45,b+.043)],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],"green",True)
        if i%2==0:
            mesh.upright(*stem,tip-.016,.027,.037,"soft",9,.043)
            mesh.upright(*stem,tip+.019,.039,.014,"soft",10,.024)


def booth(m,x,y,z,angle):
    for sign in (-1,1):
        cx,cy=rotated(x,y,0,sign*.85,angle)
        rounded_pad(m,cx,cy,z,1.44,.47,.064,.046,angle,"frame")
        rounded_pad(m,cx,cy,z+.053,1.55,.54,.303,.063,angle,"casework")
        for u in (-.366,.366):
            q=rotated(x,y,u,sign*.846,angle)
            rounded_pad(m,*q,z+.352,.724,.525,.112,.063,angle,"soft")
        q=rotated(x,y,0,sign*1.180,angle)
        rounded_pad(m,*q,z+.078,1.815,.118,.998,.046,angle,"casework")
        # The back carries three independent upholstered rolls with recessed joints.
        for j,(h,width) in enumerate([(.537,1.535),(.725,1.548),(.911,1.559)]):
            v=sign*(1.102+j*.012)
            px=rotated(x,y,0,v,angle)
            upholstered_back(m,*px,z+h,width,.174,.137,angle,"boothback",.055,sign*.14)
            a=rotated(x,y,-width*.45,v-sign*.072,angle)
            b=rotated(x,y,width*.45,v-sign*.072,angle)
            m.tube((*a,z+h+.071),(*b,z+h+.071),.0055,"upholstery_piping",6)
            # Back faces also show the softer divided upholstery in the guest aisle.
            facade=rotated(x,y,0,sign*(1.241+j*.006),angle)
            upholstered_back(m,*facade,z+h+.027,1.752,.177,.079,angle,"boothback",.043,sign*.095)
        for u in (-.768,.768):
            p=rotated(x,y,u,sign*.938,angle)
            rounded_pad(m,*p,z+.348,.19,.424,.265,.052,angle,"casework")
            rounded_pad(m,*p,z+.591,.194,.446,.082,.063,angle,"soft")
        planter=rotated(x,y,0,sign*1.234,angle)
        rounded_pad(m,*planter,z+1.065,1.87,.214,.077,.057,angle,"casework")
        articulated_flower_slot(m,*planter,z+1.141,angle)
    rounded_pad(m,x,y,z+.72,1.36,.76,.052,.055,angle,"wood")
    rounded_pad(m,x,y,z+.047,.553,.267,.676,.06,angle,"casework")
    rounded_pad(m,x,y,z,.75,.53,.049,.075,angle,"metal")


def work_table(m,x,y,z,w=1.74,d=.65):
    m.box(x,y,z+.831,w,d,.064,"kitchen")
    m.box(x,y,z+.192,w-.17,d-.12,.043,"kitchen")
    for a in (-1,1):
        for b in (-1,1):
            m.box(x+a*(w/2-.085),y+b*(d/2-.08),z,.049,.049,.85,"metal")


def shelving(m,x,y,z,w=1.58,d=.58,tall=1.84):
    for i in range(5):
        h=z+.12+i*(tall-.15)/4
        m.box(x,y,h,w,d,.038,"wood" if d<.44 else "metal")
        if i<4:
            for dx in (-w*.29,0,w*.29):
                m.box(x+dx,y,h+.042,w*.20,d*.72,.23,"accent")
    for a in (-1,1):
        for b in (-1,1):
            m.box(x+a*w*.474,y+b*d*.478,z,.035,.035,tall,"metal")


def basin(m,x,y,z,w=1.24):
    work_table(m,x,y,z,w,.61)
    for sign in (-1,1):
        bx=x+sign*w*.264
        m.box(bx,y,z+.899,w*.407,.42,.029,"tray")
        m.box(bx,y+.21,z+.925,w*.407,.054,.067,"kitchen")
        m.box(bx,y-.21,z+.925,w*.407,.054,.067,"kitchen")
        for k in (-1,1):
            m.box(bx+k*w*.2035,y,z+.925,.044,.39,.067,"kitchen")
        m.tube((bx,y+.20,z+.985),(bx,y+.20,z+1.23),.018,"metal",8)
        m.tube((bx,y+.20,z+1.23),(bx,y+.046,z+1.23),.018,"metal",8)


def range_top(m,x,y,z,w=1.65):
    m.box(x,y,z+.11,w,.75,.77,"kitchen")
    m.box(x,y,z+.885,w+.05,.79,.065,"dark")
    for ax in (-.51,0,.51):
        m.upright(x+ax,y,z+.950,.19,.025,"metal",12)
        m.upright(x+ax,y,z+.973,.127,.06,"dark",12)
        m.tube((x+ax,y-.376,z+.76),(x+ax,y-.409,z+.76),.047,"frame",8)
    m.box(x,y,z+1.98,w+.33,.96,.17,"metal")
    m.box(x,y+.11,z+2.15,w*.49,.54,.62,"metal")
    m.upright(x+.08,y,z+1.035,.125,.138,"kitchen",12)
    m.tube((x+.21,y,z+1.13),(x+.39,y,z+1.13),.022,"frame",7)


def trays(m,x,y,z,n=3):
    for i in range(n):
        xx=x+.42*(i-(n-1)/2)
        m.box(xx,y,z,.36,.44,.036,"tray")
        m.box(xx,y-.215,z+.032,.36,.040,.057,"metal")
        m.box(xx,y+.215,z+.032,.36,.040,.057,"metal")
        for side in (-.18,.18):
            m.box(xx+side,y,z+.032,.037,.439,.057,"metal")


def serving(m,x,y,z,width,style,rotate=0):
    body="casework" if style in ("bar","buffet") else "kitchen"
    m.box(x,y,z+.10,width,.77,.74,body,rotate)
    m.box(x,y,z+.84,width+.13,.87,.062,"stone",rotate)
    edge=rotated(x,y,0,-.437,rotate)
    m.box(*edge,z+.725,width,.14,.041,"metal",rotate)
    rear=rotated(x,y,0,.325,rotate)
    m.box(*rear,z+1.25,width,.035,.150,"rail_glass",rotate)
    for i in range(3):
        v=rotated(x,y,(i-1)*width*.43,.32,rotate)
        m.box(*v,z+.90,.043,.051,.515,"frame",rotate)
    if rotate==0.0:
        trays(m,x,y,z+.906,max(2,int(width//.6)))
    if style=="bar":
        qp=rotated(x,y,width*.32,.04,rotate)
        m.box(*qp,z+.902,.32,.36,.445,"frame",rotate)
        m.box(*qp,z+1.14,.38,.25,.09,"kitchen",rotate)
    else:
        qp=rotated(x,y,width*.37,.12,rotate)
        m.box(*qp,z+.911,.32,.35,.26,"accent",rotate)
    # Continuous work counter behind the serving line.
    mount=rotated(x,y,0,2.1,rotate)
    m.box(*mount,z+.16,width*.82,.56,.72,"kitchen",rotate)
    m.box(*mount,z+.879,width*.84,.61,.061,"stone",rotate)
    for sign in (-1,1):
        child=rotated(x,y,sign*width*.34,.02,rotate)
        m.box(*child,z+1.95,width*.23,.1,.32,"frame",rotate)
    pick_up=rotated(x,y,-width*.34,.05,rotate)
    m.box(*pick_up,z+.904,.35,.33,.074,"tray",rotate)


def infer_room(floor, room, name, use, bounds, source, door_side="south", door_shift=0.0):
    return dict(floor=floor,id=f"{floor}-{room}",name=name,use=use,bounds=bounds,source=source,
                door_side=door_side,door_shift=door_shift)


def rooms_for_building():
    r=infer_room
    return [
       r("B1","RECEIVING","西翼配送理货","store",(354.0,330.1,368.0,342.6),["B1","ROOMS"],"east"),
       r("B1","WEST-PREP","清洗周转","food_prep",(365.7,318.4,376.6,327.0),["B1","ROOMS"],"north"),
       r("B1","DRY-SECOND","南弧周转物料","store",(390.6,307.2,412.0,316.5),["B1","ROOMS"],"north"),
       r("B1","CARTS","设备和推车暂放","store",(427.1,332.2,435.8,339.9),["B1","ROOMS"],"north"),
       r("B1","STORAGE","入库与干货","store",(379.0,345.3,391.9,353.8),["B1"],"south"),
       r("B1","COOL","冷藏和分类周转","cold_store",(396.0,346.85,409.0,353.7),["B1"],"south"),
       r("B1","PREP","食材分洗与备料","food_prep",(372.0,332.7,387.1,340.9),["B1"],"east"),
       r("B1","HOT","中央烹调","commercial_kitchen",(394.4,325.4,420.5,339.9),["B1"],"north"),
       r("B1","WASH","餐具洗消","dishwashing",(415.7,345.1,429.9,352.6),["B1"],"south",1.53),
       r("B1","STAFF","后勤换装及值班","staff_support",(426.1,319.4,437.0,326.1),["B1","ROOMS"],"west"),
       r("B1","MACHINE","机电与抽排设备","mechanical",(447.4,337.9,452.5,345.9),["B1","VENT26"],"west"),
       r("L1","SHOP","茶饮旁小卖部","retail",(379.7,349.5,388.2,354.0),["F1","OPEN"],"south"),
       r("L1","PREP","大众档后备餐间","food_prep",(418.0,352.00,430.5,356.1),["F1","F1-NUTRI","ADD-L1-26"],"north"),
       r("L1","WASH","首层洗手及无障碍卫生间","restroom",(446.0,336.2,452.0,342.4),["OPEN","VIDEO"],"west"),
       r("L1","RETURN","回收及清洁","dishwashing",(371.55,319.1,380.0,324.8),["F1","VIDEO"],"east"),
       r("L2","WASH","西侧洗手及便所","restroom",(365.7,336.1,374.8,342.4),["OPEN"],"east"),
       r("L2","PREP","自选餐后区","food_prep",(413.6,352.3,427.3,358.4),["F2","F23"],"south"),
       r("L2","SUPPLY","出餐物料与餐盘","store",(427.0,319.1,435.8,324.3),["F2"],"north"),
       r("L2","RETURN","收碗与回送","dishwashing",(446.0,337.2,452.7,343.0),["F2"],"west"),
       r("L3","NOODLE","面点与沸煮操作间","commercial_kitchen",(370.1,338.4,381.8,347.0),["F3","OPEN"],"east"),
       r("L3","GRIDDLE","热台与专档备餐","commercial_kitchen",(422.1,349.0,437.1,354.4),["F23","F3-2026"],"south"),
       r("L3","WASH","回廊边便所","restroom",(446.1,337.0,453.0,343.1),["OPEN"],"west"),
       r("L3","STORE","风味档备品","store",(372.7,318.5,382.2,324.9),["F3","ROOMS"],"east"),
       r("L4","WASH","餐厅卫生间","restroom",(366.6,337.1,374.6,345.0),["OPEN"],"east"),
       r("L4","PREP","自助餐备餐","food_prep",(411.4,351.4,424.6,357.1),["F4"],"south"),
       r("L4","RETURN","餐厅洗消","dishwashing",(446.0,336.1,452.3,342.8),["F4"],"west"),
       r("L4","BANQUET","中餐小活动室","banquet",(376.00,346.08,386.3,353.84),["ADD-L4-25","F4"],"south"),
       r("L5","PASTRY-OVENS","醒发及蒸烤","pastry",(384.8,350.4,395.5,358.20),["F5-PASTRY","ROOMS"],"south"),
       r("L5","STAFF-TEA","餐饮备品与配膳","food_prep",(397.6,349.8,409.7,356.2),["F5-PASTRY","ROOMS"],"south"),
       r("L5","PASTRY","面点制作间","pastry",(368.7,340.5,383.2,350.7),["F5-PASTRY"],"east"),
       r("L5","PANTRY","面点干货及醒发储存","store",(361.2,331.7,369.5,338.5),["F5-PASTRY","ROOMS"],"east"),
       r("L5","SUPPORT","面点备餐及值班","staff_support",(417.5,350.9,426.3,356.5),["ROOMS"],"south"),
       r("L5","ROOM-A","餐饮小包间一","banquet",(428.2,347.7,436.0,353.5),["F5-ROOMS"],"south"),
       r("L5","ROOM-B","餐饮小包间二","banquet",(437.4,346.0,445.8,351.9),["F5-ROOMS"],"south"),
       r("L5","WASH","五层茶歇与清洁","dishwashing",(445.6,338.6,448.65,344.0),["F5-PASTRY","ROOMS"],"south"),
    ]


def room_delimit(model, data):
    r=data["id"]
    level=data["floor"]
    x0,y0,x1,y1=data["bounds"]
    polygon=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
    high=LEVELS[level]+(2.89 if level=="L5" else 3.19)
    floor=LEVELS[level]
    model.room(r,level,data["name"],data["use"],"inferred",data["source"],data["bounds"])
    shell,frames,glass=Mesh(),Mesh(),Mesh()
    dirs=["south","east","north","west"]
    door_waypoints=None
    for direction, (a,b) in zip(dirs,pairwise(polygon+[polygon[0]])):
        line=Centerline([a,b])
        lo,hi=-.12,.12
        vacancy=[]
        if data["door_side"]==direction:
            center=line.length*.5+data["door_shift"]
            opening_start,opening_end=center-.78,center+.78
            vacancy=[rectangle(opening_start,floor+.008,opening_end,floor+2.46)]
            window(glass,frames,line,hole("room-door",opening_start,opening_end,floor+.008,
                                        floor+2.46,door=True,slits=2))
            door_waypoints=[[*line.at(center,offset),floor] for offset in (1.08,0,-.92)]
        shell.panel(rectangle(0.0,floor,line.length,high),vacancy,line,(lo,hi),"interior")
    model.issue(f"room-walls-{r}",f"{data['name']}隔墙与真实门洞",shell,"wall",f"level-{level}",
                data["source"]+["ROOMS"],"inferred","obstacle")
    model.issue(f"room-door-{r}",f"{data['name']}门框和开门扇",frames,"door",f"level-{level}",
                data["source"]+["ROOMS"],"inferred","obstacle")
    model.issue(f"room-door-glass-{r}",f"{data['name']}门扇芯板",glass,"door",f"level-{level}",
                data["source"]+["ROOMS"],"inferred","obstacle")
    if door_waypoints:
        model.paths.append({"id":f"room-case-{r}","level":level,"points":door_waypoints,"clearance_m":.22})
    return (x0,y0,x1,y1)


def furnish_room(model,data):
    level=data["floor"]
    z=LEVELS[level]
    x0,y0,x1,y1=data["bounds"]
    x=(x0+x1)*.5
    y=(y0+y1)*.5
    fx=Mesh()
    use=data["use"]
    side=data["door_side"]
    if use=="commercial_kitchen":
        yy=y1-1.06 if side=="south" else y0+1.04
        for k in range(max(2,int((x1-x0)//3.2))):
            xx=x0+1.31+2.62*k
            if xx<x1-1:
                range_top(fx,xx,yy,z)
        for bx in (x0+2.4,x1-2.4):
            work_table(fx,bx,y,z)
        basin(fx,x1-1.25,y1-1.12,z)
    elif use=="dishwashing" and x1-x0<4.0:
        work_table(fx,x,y1-.82,z,1.54,.63)
        basin(fx,x1-.68,y+.27,z,1.17)
        shelving(fx,x0+.61,y+.85,z,.83,.41,tall=1.67)
        trays(fx,x,y1-.82,z+.90,2)
    elif use in ("food_prep","pastry","dishwashing"):
        back_wall_y=y0+.81 if side=="north" else y1-.81
        for xx in [x0+1.4+i*2.25 for i in range(max(1,int((x1-x0-1.7)//2.25)))]:
            work_table(fx,xx,back_wall_y,z)
            if use=="pastry":
                fx.box(xx,y1-.92,z+.90,1.49,.67,.82,"kitchen")
                for j in range(3):
                    fx.box(xx,y1-1.27,z+1.00+j*.205,1.11,.053,.115,"frame")
            elif use=="dishwashing":
                trays(fx,xx,y1-.82,z+.90)
        for xx in [x0+1.37,x1-1.37]:
            basin(fx,xx,y0+1.13,z,1.66)
        if use=="pastry":
            work_table(fx,x,y,z,2.16,.86)
            fx.upright(x-.52,y,z+.895,.31,.23,"metal",14)
            fx.box(x+.51,y,z+.896,.58,.55,.29,"kitchen")
        shelving(fx,(x1-.74 if side=="west" else x0+.73),y,z,w=1.02,d=.55,tall=1.68)
    elif use in ("store","retail","staff_support","cold_store"):
        for j in range(max(1,int((x1-x0-1)//1.83))):
            xx=x0+1.20+j*1.74
            if side!="north" or abs(xx-x)>1.47:
                shelving(fx,xx,y1-.74,z,1.45,.62)
        for j in range(max(1,int((x1-x0-1)//2.05))):
            xx=x0+1.19+j*2.02
            if side!="south" or abs(xx-x)>1.54:
                shelving(fx,xx,y0+.69,z,1.39,.51)
        if use=="retail":
            serving(fx,x1-1.54,y+.28,z,1.83,"bar")
        elif use=="staff_support":
            restaurant_table(fx,x-1.20,y+.46,z,0.,4)
        elif use=="cold_store":
            for bx in (x0+2.1,x1-2.3):
                fx.box(bx,y,z+.035,1.46,.85,1.80,"kitchen")
                fx.box(bx,y-.45,z+.10,1.31,.095,1.66,"stone")
                fx.tube((bx+.44,y-.53,z+.51),(bx+.44,y-.53,z+1.18),.033,"metal")
    elif use=="restroom":
        basin(fx,x0+1.30,y1-.68,z,1.65)
        for j in range(max(1,int((x1-x0-1.8)//1.38))):
            xx=x0+1.30+j*1.35
            yy=y0+.88
            fx.box(xx-.42,yy,z,.065,1.23,1.83,"stone")
            fx.box(xx+.08,yy-.41,z+.035,.38,.56,.39,"stone")
            fx.upright(xx+.08,yy-.24,z+.39,.183,.10,"stone",12)
            fx.box(xx+.08,yy-.70,z+.43,.40,.18,.28,"stone")
        fx.tube((x0+.42,y0+.90,z+.81),(x0+.42,y0+1.63,z+.81),.035,"metal")
    elif use=="mechanical":
        for xx in (x0+1.0,x1-1.0):
            fx.box(xx,y1-1.50,z+.08,1.41,.99,1.54,"frame")
            fx.box(xx,y1-2.01,z+.30,1.23,.070,1.02,"metal")
            fx.tube((xx,y1-1.5,z+1.62),(xx,y1-1.5,z+2.82),.13,"metal")
        fx.box(x,y0+.81,z+.18,1.52,.54,1.71,"metal")
    elif use=="office":
        for bx in (x0+1.55,x1-1.55):
            fx.box(bx,y1-1.01,z+.705,1.53,.73,.069,"wood")
            fx.box(bx+.54,y1-1.01,z,.44,.69,.709,"casework")
            fx.box(bx-.18,y1-1.01,z,.055,.62,.709,"frame")
            fx.box(bx,y1-.91,z+.76,.52,.035,.325,"frame")
            dining_chair(fx,bx,y1-1.87,z,pi)
        shelving(fx,x0+.90,y+.18,z,1.18,.39,1.73)
    elif use=="banquet":
        if level=="L4":
            banquet_round(fx,x,y+.79,z,draped=True)
        else:
            restaurant_table(fx,x,y+.79,z,0,8,"round")
        work_table(fx,x0+1.05,y1-.73,z,1.46)
        shelving(fx,x1-.68,y1-.58,z,1.07,.35,1.30)
    model.issue(f"fixtures-{data['id']}",f"{data['name']}设施及家具",fx,
                "equipment" if use!="banquet" else "furniture",f"level-{level}",
                data["source"]+["ROOMS"],"inferred","obstacle",data["id"])



# Each row records one span seen in a distinct room or the remaining space next to it.
# Coordinates are project metres. Adjustments for unwitnessed recesses remain inferred.
DINING_ROWS = {
 "L1-SOUTH": [
   (366.3,320.2, .54, 2.76,5,"four"), (368.1,317.9, .46,2.80,6,"four"),
   (372.5,314.4, .30,2.79,7,"four"), (383.1,310.2, .14,2.85,5,"four"),
   (417.2,312.3,-.35,2.91,4,"four"), (417.3,315.3,-.40,2.88,6,"four"),
   (420.6,319.1,-.40,2.83,6,"four"), (422.75,323.1,-.37,2.74,5,"four"),
 ],
 "L1-WEST": [
   (351.0,333.7,.57,2.79,6,"four"), (353.1,331.2,.52,2.76,7,"four"),
   (355.4,328.3,.51,2.69,6,"six"), (357.1,325.83,.51,2.76,6,"four"),
   (360.0,323.45,.38,2.62,6,"four"), (364.1,327.4,.47,2.70,7,"four"),
   (359.1,340.9,.56,2.75,6,"four"), (361.8,343.4,.56,2.76,6,"four"),
   (364.75,345.8,.52,2.79,5,"four"),
 ],
 "L1-EAST": [
   (435.0,342.0,-.15,2.82,6,"four"), (434.2,345.1,-.23,2.89,7,"four"),
   (435.6,352.0,-.28,2.89,6,"four"), (434.60,355.1,-.275,2.85,6,"four"),
 ],
 "L2-WINDOWS": [
   (361.1,338.8,.52,2.84,8,"four"), (358.9,335.6,.54,2.82,8,"four"),
   (356.9,332.4,.53,2.78,8,"four"), (357.85,328.8,.54,2.82,8,"six"),
   (359.95,325.6,.45,2.83,7,"four"), (363.6,322.8,.43,2.89,5,"four"),
   (373.3,316.0,.34,3.08,9,"six"), (375.8,313.25,.30,2.87,7,"four"),
   (396.1,308.8,.06,2.88,8,"four"), (396.3,311.8,.08,3.05,10,"six"),
   (407.0,315.4,.02,3.08,8,"four"), (420.0,320.35,-.34,2.8,5,"four"),
   (436.5,344.9,-.265,2.8,6,"four"), (435.7,347.6,-.25,2.81,6,"four"),
   (432.2,352.7,-.29,2.80,7,"four"), (428.6,355.7,-.24,2.80,8,"four"),
 ],
 "L3-WINDOWS": [
   (349.8,336.9,.55,3.12,9,"six"), (351.5,333.4,.52,3.11,9,"six"),
   (353.4,329.7,.51,3.10,9,"six"), (355.8,326.4,.49,2.78,8,"four"),
   (358.9,324.2,.48,2.77,6,"four"), (365.8,320.95,.39,2.85,6,"four"),
   (376.0,312.9,.35,3.12,7,"six"), (378.0,316.0,.27,3.12,8,"six"),
   (392.05,306.3,.10,3.11,8,"six"), (392.6,309.6,.07,2.88,8,"four"),
   (396.4,313.0,.04,3.10,11,"six"), (421.5,319.8,-.38,3.15,6,"six"),
   (422.34,323.92,-.33,2.76,5,"four"), (437.0,343.8,-.27,2.86,5,"four"),
   (438.25,347.5,-.29,2.88,5,"four"), (438.4,351.1,-.30,2.84,5,"four"),
 ],
 "L4-ROUND":[
   (367.7,330.9,.48,3.92,4,"banquet"), (369.7,327.2,.35,3.90,5,"banquet"),
   (372.02,323.9,.31,3.86,5,"banquet"), (376.1,319.8,.23,3.87,4,"banquet"),
   (384.8,314.95,.17,4.13,5,"banquet"), (386.0,319.2,.16,4.12,4,"banquet"),
   (401.05,310.3,.06,4.1,5,"banquet"), (400.82,314.7,.04,4.1,4,"banquet"),
 ],
 "L4-CASUAL":[
   (353.5,340.07,.51,3.0,7,"four"), (355.95,343.3,.56,2.95,7,"four"),
   (437.2,345.55,-.18,2.91,6,"four"), (434.7,351.0,-.28,2.91,6,"four"),
 ],
}
ROOM_NAMES = {
 "L1-SOUTH": ("南窗带就餐","dining",["ADD-L1-26","ADD-L1-20"]),
 "L1-WEST": ("湖侧木桌用餐区","dining",["ADD-L1-26","ADD-L1-20"]),
 "L1-EAST": ("东厅木桌区","dining",["ADD-L1-26","F1"]),
 "L2-WINDOWS": ("自选厅长桌与靠窗座","dining",["ADD-L2-21","ADD-L2-CAMPUS-24"]),
 "L3-WINDOWS": ("三层风味档靠窗用餐","dining",["ADD-ESC-L3-21","F3","ADD-L3-25"]),
 "L4-ROUND": ("四层中式活动餐厅","dining",["ADD-L4-23","ADD-L4-25"]),
 "L4-CASUAL": ("四层西翼散座","dining",["ADD-L4-GEO25","F4"]),
}
CLEAR_AREAS = {
 "L1":[(394.5,323.08,423.44,345.2),(386.4,327.4,394.23,339.8),
       (399.85,343.3,405.2,365.9),(399.5,345.54,432.8,350.75),
       (430.05,332.05,433.15,348.7),(431.8,331.1,445.4,344.82),
       (397.6,300.5,408.92,323.92),(407.3,346.66,443.35,352.5)],
 "L2":[(384.1,326.6,396.3,343.1),(376.55,323.6,386.0,341.2),(381.4,342.7,432.2,355.7),
       (429.6,330.75,447.3,345.1),(395.1,318.5,402.25,324.8)],
 "L3":[(384.1,326.6,396.3,343.1),(376.55,323.6,386.0,341.2),(376.8,345.9,431.5,355.26),
       (430.0,330.65,446.9,345.5),(396.4,315.9,401.6,323.4)],
 "L4":[(382.9,327.4,397.3,343.5),(387.2,340.2,433.8,346.4),
       (430.3,331.1,448.5,344.63),(409.7,322.7,428.1,330.0)],
}
COLUMNS=[(356.2,334.0),(365.95,331.85),(374.5,335.82),(386.65,343.8),
         (397.7,348.8),(410.65,348.27),(423.20,344.32),(444.75,347.58),
         (434.65,330.46),(420.9,321.25),(412.1,316.73),(394.96,317.25),(375.1,320.95)]


def in_box(p,box,m=.0):
    x0,y0,x1,y1=box
    return x0-m<=p[0]<=x1+m and y0-m<=p[1]<=y1+m


def placeable(level,x,y,room_bounds,radius_x,radius_y,ang):
    for lx,ly in ((-radius_x,-radius_y),(-radius_x,radius_y),(radius_x,-radius_y),(radius_x,radius_y)):
        p=rotated(x,y,lx,ly,ang)
        if not inside(p,BASE_PLAN) or any(in_box(p,b,.33) for b in room_bounds):
            return False
        if inside(p,ATRIUM) or any(in_box(p,b) for b in CLEAR_AREAS[level]):
            return False
        if any((a-p[0])**2+(b-p[1])**2<.66**2 for a,b in COLUMNS):
            return False
    return True


def banquet_chair(mesh,x,y,z,angle,dressed):
    rounded_pad(mesh,x,y,z+.412,.456,.448,.094,.094,angle,"soft")
    tail=rotated(x,y,0,.180,angle)
    upholstered_back(mesh,*tail,z+.733,.448,.583,.106,angle,"boothback",.104,.138)
    # The inner raised panel and the outer welt separate the cushion from the case.
    panel=rotated(x,y,0,.138,angle)
    upholstered_back(mesh,*panel,z+.738,.389,.483,.042,angle,"soft",.090,.138)
    profile=rounded_profile(.416,.550,.097)
    welt=[(*rotated(x,y,u,.122+h*.138,angle),z+.741+h) for u,h in profile]
    for start,end in pairwise(welt+[welt[0]]):
        mesh.tube(start,end,.0048,"upholstery_piping",6)
    if dressed:
        for u in (-.178,.178):
            q=rotated(x,y,u,.175,angle)
            rounded_pad(mesh,*q,z+.044,.063,.075,.408,.022,angle,"boothback")
        # Fitted slipcover bridged underneath the rear half of the seat.
        q=rotated(x,y,0,.137,angle)
        upholstered_back(mesh,*q,z+.263,.414,.344,.062,angle,"boothback",.048)
    for u in (-.172,.172):
        for v in (-.159,.159):
            contact=rotated(x,y,u*1.14,v*1.13,angle)
            seat=rotated(x,y,u,v,angle)
            mesh.tube((*contact,z+.011),(*seat,z+.435),.022,"wood",8)
            mesh.upright(*contact,z,.023,.016,"frame",8)


def tablecloth(mesh,x,y,z,phase,radius):
    bands=[(.773,radius-.006,0),(.745,radius+.015,.003),(.647,radius+.017,.008),
           (.449,radius+.020,.020),(.245,radius+.025,.028),(.102,radius+.033,.035)]
    count=80
    points=[]
    for i,(lift,base,fold) in enumerate(bands):
        for j in range(count):
            angle=2*pi*j/count
            wave=(.62*sin(13*angle+phase)+.26*cos(20*angle+.91*phase)+.12*sin(6*angle))
            radius_at=base+wave*fold
            amplitude=0 if i==0 else (.023 if i==len(bands)-1 else .005)
            drop_wave=sin(7*angle+phase)*amplitude
            points.append((x+radius_at*cos(angle),y+radius_at*sin(angle),z+lift+drop_wave))
    faces=[tuple(range(count))]
    for k in range(len(bands)-1):
        a,b=k*count,(k+1)*count
        faces.extend((a+j,b+j,b+(j+1)%count,a+(j+1)%count) for j in range(count))
    mesh.add(points,faces,"table_linen",[False]+[True]*(len(faces)-1))


def banquet_round(mesh,x,y,z,seats=8,draped=False):
    radius=.93
    mesh.upright(x,y,z+.724,radius,.039,"stone",44)
    mesh.upright(x,y,z+.713,radius-.018,.017,"wood",40,radius-.003)
    mesh.upright(x,y,z+.052,.480,.034,"wood",34,.443)
    mesh.upright(x,y,z+.015,.455,.044,"frame",32,.482)
    mesh.upright(x,y,z+.086,.250,.635,"wood",32,.228)
    if draped:
        tablecloth(mesh,x,y,z,.20*x+.39*y,radius)
    h=.773 if draped else .763
    mesh.upright(x,y,z+h,.263,.018,"metal",28)
    mesh.upright(x,y,z+h+.018,.592,.017,"turntable_glass",44,.588)
    for j in range(seats):
        a=2*pi*j/seats
        cx,cy=x+1.233*cos(a),y+1.233*sin(a)
        banquet_chair(mesh,cx,cy,z,a-pi/2,draped)


def seats_from_rows(model,rooms):
    statistics={k:0 for k in ("L1","L2","L3","L4")}
    assigned={key:[] for key in statistics}
    for room,rows in DINING_ROWS.items():
        level=room.split("-",1)[0]
        name,use,source=ROOM_NAMES[room]
        z=LEVELS[level]
        boxes=[item["bounds"] for item in rooms if item["floor"]==level]
        model.room(room,level,name,use,"inferred",source)
        details=Mesh()
        total=0
        for x,y,a,pitch,n,kind in rows:
            rx,ry={"four":(.877,1.08),"six":(1.22,1.08),"banquet":(1.43,1.43)}[kind]
            for j in range(n):
                px,py=rotated(x,y,j*pitch,0,a)
                if not placeable(level,px,py,boxes,rx,ry,a):
                    continue
                taken=assigned[level]
                if any((px-u)**2+(py-v)**2<(2.17 if kind=="banquet" else 1.82)**2
                       for u,v in taken):
                    continue
                if kind=="banquet":
                    draped=(378.2<px<388.0 and 314.1<py<324.5) or (397.0<px<405.2 and py<312.1)
                    banquet_round(details,px,py,z,draped=draped)
                    total+=8
                else:
                    seats=4 if kind=="four" else 6
                    restaurant_table(details,px,py,z,a,seats)
                    total+=seats
                assigned[level].append((px,py))
        obj=model.issue(f"{room}-tables",f"{name}活动桌椅",details,"furniture",f"level-{level}",
                        source+["ROOMS"],"inferred","obstacle",room)
        obj["model_seats"]=total
        statistics[level]+=total
    return statistics


def wicker_set(mesh,x,y,z,angle):
    radius=.448
    mesh.upright(x,y,z+.710,.393,.025,"rail_glass",30)
    for i in range(32):
        a,b=(i*2*pi/32,(i+1)*2*pi/32)
        mesh.tube((x+radius*cos(a),y+radius*sin(a),z+.726),
                  (x+radius*cos(b),y+radius*sin(b),z+.726),.033,"woven",7)
    for a in [1,2.6,4.15,5.72]:
        mesh.tube((x+.32*cos(a),y+.32*sin(a),z+.011),
                  (x+.175*cos(a),y+.175*sin(a),z+.71),.022,"frame",7)
    for i in range(4):
        a=angle+i*pi/2
        cx,cy=x+.902*cos(a),y+.902*sin(a)
        theta=a+pi/2
        seat=[rotated(cx,cy,.226*cos(j*2*pi/20),.199*sin(j*2*pi/20),theta) for j in range(20)]
        mesh.solid(seat,z+.435,z+.477,"woven")
        for j in range(16):
            t=-.22+j*3.58/15
            base=rotated(cx,cy,.195*cos(t),.175*sin(t),theta)
            top=rotated(cx,cy,.282*cos(t),.252*sin(t),theta)
            cap=z+.72+.098*sin(t)
            mesh.tube((*base,z+.465),(*top,cap),.0105,"woven",6)
            tt=t+.238 if j<15 else t
            q=rotated(cx,cy,.282*cos(tt),.252*sin(tt),theta)
            mesh.tube((*top,cap),(*q,z+.72+.098*sin(tt)),.018,"woven",7)
        for ux in (-.156,.156):
            for uy in (-.147,.147):
                a0=rotated(cx,cy,ux*1.18,uy*1.14,theta)
                a1=rotated(cx,cy,ux,uy,theta)
                mesh.tube((*a0,z),(*a1,z+.433),.017,"frame",7)


def grand_piano(mesh,x,y,z,angle):
    shape=[(-.75,-.82),(.75,-.82),(.75,.51),(.61,.78),(.29,.98),
           (-.09,.94),(-.40,.71),(-.49,.35),(-.55,-.27),(-.75,-.40)]
    traced=[rotated(x,y,*p,angle) for p in shape]
    mesh.solid(traced,z+.74,z+1.046,"piano_case")
    for lx,ly in [(-.62,-.67),(.62,-.67),(.03,.67)]:
        a=rotated(x,y,lx,ly,angle)
        mesh.upright(*a,z+.035,.065,.72,"piano_case",9,.096)
        mesh.upright(*a,z,.068,.056,"frame",8)
    for i in range(52):
        key=rotated(x,y,-.644+(i+.5)*1.288/52,-.735,angle)
        mesh.box(*key,z+1.053,.0222,.167,.035,"stone",angle)
        if i%7 in (0,1,3,4,5) and i<51:
            t=rotated(x,y,-.644+(i+.97)*1.288/52,-.692,angle)
            mesh.box(*t,z+1.086,.014,.092,.026,"dark",angle)
    points=[]
    for dz in (0,.038):
        points.extend((*rotated(x,y,lx,ly,angle),z+1.089+max(0,lx+.65)*.455+dz)
                      for lx,ly in shape[2:])
    count=len(shape)-2
    mesh.add(points,[tuple(range(count)),tuple(reversed(range(count,2*count)))]
             +[(i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count)],"piano_case")
    a,b=rotated(x,y,.40,.40,angle),rotated(x,y,.63,.59,angle)
    mesh.tube((*a,z+1.031),(*b,z+1.637),.022,"piano_case",7)
    bench=rotated(x,y,0,-1.24,angle)
    mesh.box(*bench,z+.499,.73,.47,.085,"soft",angle)
    for u in (-.30,.30):
        for v in (-.174,.174):
            leg=rotated(*bench,u,v,angle)
            mesh.box(*leg,z,.046,.041,.505,"piano_case",angle)
    mesh.solid(box_points(x,y,.49,.27,angle),z+.035,z+.09,"frame")
    for xloc in (-.14,0,.14):
        pedal=rotated(x,y,xloc,-.44,angle)
        mesh.box(*pedal,z+.09,.063,.15,.030,"metal",angle)


def public_court(model):
    level="L1"
    z=LEVELS[level]
    foyer=Mesh()
    grand_piano(foyer,408.80,327.0,z,.271)
    model.room("L1-ATRIUM",level,"首层通高中庭与活动钢琴","event_hall","documented",
                ["ADD-L1-26","ADD-PIANO-26","ADD-COURT-26"])
    model.issue("atrium-wood-grand","实际活动琴的琴盖、键列和琴凳",foyer,"furniture","level-L1",
                ["ADD-PIANO-26","ADD-L2-CAMPUS-24"],"photo_estimated","obstacle","L1-ATRIUM")
    collection=Mesh()
    for a,b,angle in [(378.55,330.95,.09),(380.23,334.0,.26),(382.34,336.82,.25)]:
        wicker_set(collection,a,b,z,angle)
    row="L1-WICKER-SIDE"
    model.room(row,level,"中庭外围藤家具活动组","dining","inferred",["ADD-L1-20","ADD-L1-26"])
    ob=model.issue("atrium-historic-wicker-three","靠外三组透明圆盘、藤边和弯靠藤椅",
                   collection,"furniture","level-L1",["ADD-L1-20","ROOMS"],"inferred","obstacle",row)
    ob["model_seats"]=12
    return 12


def counter_wall(model,key,label,level,line,modules,source,menu_color,front=1):
    room=f"{level}-{key}"
    model.room(room,level,label,"service_counter","inferred",source)
    z=LEVELS[level]
    counter,wall,frame,cupboards=Mesh(),Mesh(),Mesh(),Mesh()
    length=line.length
    bay=length/modules
    extents=[line.sweep(.0,length,k*front,.48) for k in (-.82,-.69,.10,.27)]
    counter.strip(extents[0],extents[2],z+.866,z+.866,.796,"stone")
    counter.strip(extents[0],extents[3],z+.931,z+.931,.069,"stone")
    counter.strip(extents[1],extents[2],z+.038,z+.038,.034,"metal")
    for i in range(modules):
        a,b=bay*i,bay*(i+1)
        panel_edge=min(.35,(b-a)*.17)
        aper=rectangle(a+panel_edge,z+.940,b-panel_edge,z+2.06)
        wall.panel(shaped_outline(a,b,z+.935,z+2.89),[aper],line,(-.175,.093),"interior")
        frame.panel(rectangle(a+.04,z+2.10,b-.055,z+2.70),[],line,(-.05,.143),menu_color)
        for d in (a+panel_edge,b-panel_edge):
            x,y=line.at(d,.11)
            frame.box(x,y,z+.934,.086,.122,1.172,"frame",line.forward(d))
        point=line.at((a+b)*.5,.12)
        frame.box(*point,z+1.855,b-a-panel_edge*2,.103,.058,"frame",line.forward((a+b)*.5))
        glazing=rectangle(a+panel_edge+.047,z+1.914,b-panel_edge-.047,z+2.071)
        frame.panel(glazing,[],line,(.094,.118),"rail_glass")
        tx,ty=line.at(b-.67,.187)
        frame.box(tx,ty,z+.944,.286,.232,.183,"frame",line.forward(b-.67))
        if i in (0,modules-1):
            px,py=line.at(a+.74,front*.58)
            shelving(cupboards,px,py,z,.78,.343,1.21)

        a1,b1=a+.12,b-.12
        # An 8 mm raised steel insert keeps its exposed plane distinct from the stone cap.
        counter.strip(line.sweep(a1,b1,-.74*front,.53),line.sweep(a1,b1,-.29*front,.53),
                      z+.939,z+.939,.027,"kitchen")
        for j in (-.63,0,.63):
            p1=(a+b)*.5+j
            x,y=line.at(p1,-.55*front)
            frame.box(x,y,z+.928,.44,.306,.048,"tray",line.forward(p1))
        center=(a+b)*.5
        x,y=line.at(center,-2.1*front)
        work_table(cupboards,x,y,z,1.70,.69)
        if i%3==1:
            x,y=line.at(center,-2.81*front)
            cupboards.box(x,y,z,1.63,.65,1.94,"kitchen",line.forward(center))
            for d in (-.39,.38):
                px,py=rotated(x,y,d,.34,line.forward(center))
                cupboards.box(px,py,z+.22,.18,.054,1.46,"frame",line.forward(center))
    for idx,d in enumerate([.40+i*(length-1)/max(7,modules*2) for i in range(max(6,modules*2))]):
        x,y=line.at(d,front*1.21)
        frame.upright(x,y,z,.117,.021,"frame",10)
        frame.upright(x,y,z+.024,.023,.94,"metal",8)
        if idx%2==0:
            u,v=line.at(d+min(1.21,(length-d)*.49),front*1.21)
            frame.tube((x,y,z+.914),(u,v,z+.914),.028,"casework",6)
    for name,part,key_type in [
        ("base",counter,"equipment"),("openings",wall,"wall"),("frames",frame,"equipment"),("rear",cupboards,"equipment")]:
        model.issue(f"{room}-{name}",f"{label} {name}",part,key_type,f"level-{level}",
                    source+["ROOMS"],"inferred","obstacle",room if name in ("base","rear") else None)


def counters(model):
    counter_wall(model,"FOOD","首层长档口及早餐选餐线","L1",
        Centerline([(407.82,354.2),(413.58,351.58),(428.96,350.68),(441.7,349.62)]),9,
        ["ADD-L1-26","ADD-L3-25","ADD-csu-exchange-photo-02"],"stone",-1)
    counter_wall(model,"SELF","二层沿回廊的称重自选柜","L2",
        Centerline([(384.3,350.25),(407.9,351.55),(418.52,350.20)]),8,
        ["ADD-L2-21","ADD-L2-CAMPUS-24"],"dark",1)
    counter_wall(model,"FLAVOUR","三层风味餐口连续窗线","L3",
        Centerline([(379.3,350.57),(402.52,352.22),(419.13,351.12)]),8,
        ["ADD-ESC-L3-21","ADD-L3-25","F3-2026"],"casework",1)
    for level,key,name,pos,source,width,kind in [
        ("L1","WATER","扶梯下厅侧饮品区",(386.05,337.1),["ADD-L1-26","F1"],4.05,"bar"),
        ("L4","BUFFET","四层自助餐岛台",(410.4,351.73),["ADD-L4-25","F4"],6.20,"buffet")]:
        m=Mesh()
        z=LEVELS[level]
        room=f"{level}-{key}"
        model.room(room,level,name,"service_counter","inferred",source)
        serving(m,*pos,z,width,kind)
        model.issue(f"{room}-counter",name,m,"equipment",f"level-{level}",
                    source+["ROOMS"],"inferred","obstacle",room)
    z=LEVELS["L1"]
    passage=Mesh()
    basin(passage,395.6,360.7,z,1.80)
    basin(passage,408.0,360.7,z,1.80)
    passage.box(410.25,359.5,z,.84,.54,1.55,"frame")
    passage.box(410.25,359.16,z+1.03,.64,.16,.40,"metal")
    passage.box(411.25,359.5,z,.48,.46,1.31,"stone")
    model.room("L1-ENTRY","L1","北门洗手与校园卡服务","service", "documented",["F1-DEV","ADD-L1-26"])
    model.issue("north-entry-service","北门洗手台、校园卡终端与引导台",passage,"equipment",
                "level-L1",["F1-DEV","ADD-L1-26"],"inferred","obstacle","L1-ENTRY")


def upper_restaurant(model):
    z=LEVELS["L4"]
    model.room("L4-WESTERN","L4","西餐卡座与分隔花台","dining","inferred",["ADD-L4-25","F4"])
    mesh,overhead=Mesh(),Mesh()
    for group in [
        [(419.7,321.8,-.30),(422.44,321.39,-.36),(426.27,322.92,-.46),(429.94,325.14,-.51)],
        [(423.99,315.24,-.45),(427.31,317.32,-.48),(431.8,320.84,-.54)],
    ]:
        for x,y,a in group:
            booth(mesh,x,y,z,a)
    for i in range(26):
        overhead.box(419.1+i*.60,322.6,z+3.405,.16,10.78,.091,"casework",-.42)
        overhead.box(419.46+i*.60,326.8,z+3.443,.075,1.12,.061,"opal",-.42)
    for x,y in [(420.12,323.85),(425.1,323.3),(430.75,322.43)]:
        overhead.box(x,y,z+3.356,.65,2.13,.056,"stone",-.43)
    ob=model.issue("L4-western-booths","四层包面长靠背、扶手基座、卡座台与花槽",mesh,"furniture","level-L4",
                ["ADD-L4-25","ADD-L4-SEA25","F4"],"inferred","obstacle","L4-WESTERN")
    ob["model_seats"]=28
    model.issue("L4-restaurant-ceilings","四层西餐局部木格吊顶和嵌槽",
                overhead,"detail","level-L4",["ADD-L4-25","ADD-L4-SEA25","F4"],"photo_estimated")
    return 28


def terrace_and_core(model):
    z=LEVELS["L5"]
    terrace=Mesh()
    model.room("L5-TERRACE","L5","南退台活动露台","terrace","inferred",["ROOF","ADD-L5-20"])
    for x,y,w,d,a in [(386.0,310.3,4.22,1.10,-.34),(392.3,307.58,4.82,1.32,-.17),
                      (400.06,306.63,5.05,1.24,-.05),(408.45,307.19,5.03,1.27,.13),
                      (416.19,308.58,4.79,1.27,.28),(423.93,313.14,4.82,1.17,.52)]:
        terrace.box(x,y,z,w,d,.565,"stone",a)
        terrace.box(x,y,z+.53,w-.25,d-.21,.073,"soil",a)
        for j in (-1,0,1):
            cx,cy=rotated(x,y,j*w*.257,0,a)
            terrace.upright(cx,cy,z+.584,.30,.263,"green",9)
    model.issue("terrace-planters","南半环露台实体花池和种植板",terrace,"equipment","level-L5",
                ["ROOF","ADD-L5-20"],"photo_estimated","obstacle","L5-TERRACE")

    for level,z in LEVELS.items():
        supports=Mesh()
        current=FIFTH_PLAN if level=="L5" else BASE_PLAN
        hi=LEVELS[list(LEVELS)[list(LEVELS).index(level)+1]]-.268 if level!="L5" else 32.763
        for x,y in COLUMNS:
            if not inside((x,y),current):
                continue
            if level!="B1" and inside((x,y),ATRIUM):
                continue
            radius=.455 if level in ("B1","L1") else .335
            supports.upright(x,y,z,radius,hi-z,"interior",32)
            supports.smoothing[-32:]=[True]*32
            supports.upright(x,y,z,radius+.012,.025,"stone",24)
            supports.smoothing[-24:]=[True]*24
        model.issue(f"{level}-supports","走廊内侧的素圆柱与楼板齐口",supports,"column",f"level-{level}",
                    ["ADD-ESC-20","ADD-ESC-L3-21","ADD-L1-26"],"inferred","obstacle")
        lift=Mesh()
        x,y=444.02,341.55
        lift.box(x,y,z+.01,1.72,2.24,2.81,"stone")
        lift.box(x-.875,y,z+.06,.071,1.32,2.4,"frame")
        for dy in (-.32,.32):
            lift.box(x-.918,y+dy,z+.09,.053,.632,2.30,"metal")
        lift.box(x-.904,y+.82,z+1.01,.093,.142,.36,"frame")
        room=f"{level}-LIFT"
        model.room(room,level,"电梯与厅门","equipment","inferred",["OPEN","ADD-L1-26","ROOMS"])
        model.issue(f"{level}-lift-doors","同栋竖向电梯井和对开厅门",lift,"equipment",f"level-{level}",
                    ["OPEN","ADD-L1-26","ROOMS"],"inferred","obstacle",room)


def interiors(model):
    rooms=rooms_for_building()
    for room in rooms:
        room_delimit(model,room)
        furnish_room(model,room)
    stats=seats_from_rows(model,rooms)
    stats["L1"]+=public_court(model)
    stats["L4"]+=upper_restaurant(model)
    counters(model)
    terrace_and_core(model)
    return stats

