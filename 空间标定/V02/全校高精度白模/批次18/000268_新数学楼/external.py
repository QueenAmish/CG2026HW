"""266 site, independent exterior wall runs, roof terraces and fixed joinery."""
import math

from mathutils import Vector

from mesh_parts import DETAIL, DESIGN, Shape


BASE = .35
PANEL = .31
GLAZING = ["MATH-ENTRY-PHOTO","MATH-CENTENARY-2024","GDMS-DIRECTIONS"]
VIEWS = {
    "east":["FLYBY-2024","SYSU-OCT24-MAP"],
    "north":["FLYBY-2021-NORTH","FLYBY-2024","SYSU-OCT24-MAP"],
    "south":["FLYBY-2024","GOOGLE-AERIAL","ESRI-IMAGERY"],
    "west":["MATH-ENTRY-PHOTO","MATH-CENTENARY-2024","SYSU-OCT24-MAP"],
}


def frame(origin,tangent,inward):
    return lambda along,depth,z:(origin[0]+along*tangent[0]+depth*inward[0],
                                  origin[1]+along*tangent[1]+depth*inward[1],z)


def panel(shape,x0,x1,z0,z1,holes,y0,y1,mat):
    """Continuous solid wall surface carried around actual openings."""
    xs = sorted({x0,x1,*[p for x,y,a,b in holes for p in (x,y) if x0 < p < x1]})
    for left,right in zip(xs,xs[1:]):
        center = (left+right)/2
        separated = sorted((max(z0,a),min(z1,b)) for x,y,a,b in holes if x+1e-8<center<y-1e-8)
        low = z0
        for a,b in separated:
            if b > low:
                shape.box(left,right,y0,y1,low,a,mat)
                low = max(low,b)
        shape.box(left,right,y0,y1,low,z1,mat)
    return shape


def square_opening(spot,z,kind):
    if kind == "brick-ribs":
        return spot-.48,spot+.48,z+.77,z+2.63
    if kind == "gallery":
        return spot-.91,spot+.91,z+.70,z+2.82
    if kind == "entry":
        return spot-.64,spot+.64,z+.61,z+2.73
    if kind == "slit":
        return spot-.43,spot+.43,z+1.56,z+1.93
    return spot-.47,spot+.47,z+.88,z+2.47


def joinery(result,a,b,lo,hi,kind):
    width = b-a
    stile = .057 if kind!="gallery" else .081
    depth = .122 if kind=="slit" else .155
    roomface = .255
    for left,right in [(a,a+stile),(b-stile,b)]:
        result.box(left,right,depth,roomface,lo,hi,"frame")
    for h in (lo,hi-stile):
        result.box(a+stile,b-stile,depth,roomface,h,h+stile,"frame")
    if kind=="atrium":
        for x in [a+stile+(b-a-2*stile)*i/4 for i in range(1,4)]:
            result.box(x-.043,x+.043,depth-.031,roomface,lo+stile,hi-stile,"frame")
        for z in (lo+(hi-lo)*.43,lo+(hi-lo)*.72):
            result.box(a,b,depth-.025,roomface,z-.034,z+.029,"frame")
        result.box(a+stile,b-stile,depth+.017,depth+.043,lo+stile,hi-stile,"glass")
    elif kind=="gallery":
        result.box(a,b,.035,.19,lo-.077,lo,"concrete")
        for x in (a+.13,(a+b)/2,b-.13):
            result.box(x-.018,x+.018,.04,.105,lo-.02,lo+.39,"metal")
        result.box(a,b,.037,.112,lo+.362,lo+.435,"metal")
    else:
        result.box(a+stile,b-stile,depth+.013,depth+.034,lo+stile,hi-stile,"glass")
        if width>.78 and hi-lo>.85:
            x=(a+b)/2
            result.box(x-.025,x+.025,depth-.026,roomface,lo+stile,hi-stile,"frame")
            h=lo+(hi-lo)*.37
            result.box(a+stile,b-stile,depth-.020,roomface,h-.025,h+.025,"frame")
    result.box(a-.085,b+.085,-.105,.24,lo-.078,lo-.012,"concrete")
    result.box(a-.09,b+.09,-.067,.238,hi+.003,hi+.063,"rib")


def real_entry_frames(part,a,b,base,high,entry):
    stile = .065
    for x,sgn in [(a,1),(b,-1)]:
        half = x+sgn*stile
        part.box(min(x,half),max(x,half),-.024,.334,base,high,"frame")
    part.box(a,b,-.018,.337,high-stile,high,"frame")
    part.box(a,b,.017,.240,base+2.36,base+2.43,"frame")
    part.box(a+stile,b-stile,.028,.053,base+2.43,high-stile,"glass")
    for x in (a+.11,b-.11):
        part.box(x-.032,x+.032,.181,1.107,base+.032,base+2.357,"frame")
        for height in (base+.034, base+2.30):
            part.box(x-.05,x+.05,.195,1.14,height,height+.05,"frame")
        for d in (.19,1.07):
            part.box(x-.051,x+.051,d,d+.034,base+.06,base+2.30,"frame")
        part.box(x-.012,x+.012,.224,1.07,base+.087,base+2.24,"glass")
        part.rod((x,.83,base+.91),(x,1.06,base+.91),.024,"metal")


def building_shell(m,data):
    floors = data["floors"]
    entry = data["entrance"]
    first = floors[0]["floor_z_m"]
    for edge in data["edges"]:
        le = edge["len"]
        if le < .26:
            continue
        face = edge["face"]
        index = edge["id"]
        use = edge["use"]
        count = edge["bays"]
        route = frame(edge["a"],edge["tau"],edge["inside"])
        sources = VIEWS[face]
        state = "photo_estimated" if face in ("east","west") or index==2 else "inferred"
        height = {"north_wing":39.70,"southeast_wing":39.40,"southwest_wing":39.60,
                  "center_east":38.65}[edge["zone"]]
        if index == 18:
            height=39.4
        if index in (0,6):
            height=38.65
        wall = Shape().box(-.070,le+.070,0,.32,first-.74,first,"plinth")
        added_sources = sources + [s for s in GLAZING if s not in sources]
        bays = [(le/count)*(i+.5) for i in range(count)] if count else []
        for j,floor in enumerate(floors):
            label = floor["id"]
            low = floor["floor_z_m"]
            top = floors[j+1]["floor_z_m"] if j+1<len(floors) else height
            cutouts = []
            windows = Shape()
            trims = Shape()
            entry_joinery = Shape()
            for i,s in enumerate(bays):
                if min(s,le-s) < .63:
                    continue
                kind = "simple"
                if use in ("brick_ribs","southern_tower","rib_end"):
                    kind = "brick-ribs"
                if use=="east_link":
                    if 16.0<s<25.0:
                        if i%2 or j in (0,3,6):
                            continue
                        kind="slit"
                    else:
                        kind="brick-ribs"
                if use=="gallery":
                    kind = "gallery"
                if use=="entry_wing":
                    kind = "entry"
                if use=="north_end":
                    if i==0 or i==count-1 or j<=1:
                        continue
                    kind="slit" if index==2 else "simple"
                if face=="south" and index==17 and i in (0,6) and j<5:
                    continue
                opening = square_opening(s,low,kind)
                if opening[3]>top-.30:
                    opening=(*opening[:3],top-.30)
                if opening[3]-opening[2] < .12:
                    continue
                if index in (12,13) and j in (0,1):
                    continue
                if index==entry["edge_id"] and j==0:
                    x = entry["station_m"]
                    if opening[0]<x+entry["clear_width_m"]/2+.12 and opening[1]>x-entry["clear_width_m"]/2-.12:
                        continue
                cutouts.append(opening)
                joinery(windows,*opening,kind)
                a,b,z0,z1=opening
                if kind in ("brick-ribs","simple","entry"):
                    for side in (a-.24,b+.01):
                        trims.box(side,side+.232,-.175,0,low,top,"rib")
                    for h in (z0-.21,z1+.102):
                        trims.box(a-.19,b+.17,-.054,0,h,h+.065,"mortar")
                if kind=="gallery":
                    trims.box(a-.22,b+.22,-.176,.02,low+.45,low+.62,"concrete")
            if index in (12,13) and j in (0,1):
                a0,b0 = (1.1,le-.58) if index==12 else (4.21,le-.36)
                tall=(a0,b0,low+.21,min(low+3.49,top-.35))
                cutouts.append(tall)
                joinery(windows,*tall,"atrium")
                for s0 in (a0-.30,b0+.055):
                    trims.box(s0,s0+.27,-.213,.015,low,top,"rib")
                if index==13 and j==1:
                    vent=(1.34,3.88,low+.21,min(low+3.49,top-.35))
                    cutouts.append(vent)
                    joinery(windows,*vent,"atrium")
            if index==entry["edge_id"] and j==0:
                s=entry["station_m"]
                a,b=s-entry["clear_width_m"]/2,s+entry["clear_width_m"]/2
                high=low+entry["height_m"]
                cutouts.append((a,b,low,high))
                real_entry_frames(entry_joinery,a,b,low,high,entry)
                trims.box(a-.52,b+.55,-.86,.03,high+.105,high+.299,"concrete")
                trims.box(a-.55,b+.58,-.912,-.81,high+.105,high+.269,"plinth")
                for station in (a+.31,b-.31):
                    trims.rod((station,-.77,high+.25),(station,-.048,high+.62),.031,"metal",10)
                for x in (a-.27,b+.08):
                    trims.box(x,x+.25,-.265,.005,low,high+.13,"rib")
                m.openings.append({"id":"main_entry","frame":"266-main-entry","point":m.world(*entry["point"],low),
                                   "outward":(-m.u[0]*entry["inside"][0]-m.v[0]*entry["inside"][1],
                                              -m.u[1]*entry["inside"][0]-m.v[1]*entry["inside"][1],0.),
                                   "width_m":b-a,"clear_height_m":2.31,"floor":label})
            if index==15 and j==0:
                a,b=13.1,14.6
                cutouts = [o for o in cutouts if o[1]<a-.1 or o[0]>b+.1]
                cutouts.append((a,b,low,low+2.49))
                real_entry_frames(entry_joinery,a,b,low,low+2.49,entry)
            brick = panel(Shape(),0,le,low,top,cutouts,0,.32,"brick")
            brick.box(0,le,-.061,0,low,low+.076,"mortar")
            if j==0:
                brick.box(0,le,-.105,0,first-.215,first-.017,"plinth")
            key=f"266-{label}-wall-{index:02d}"
            m.add(key,"wall",brick.reframe(route),"shell",f"{face}_{label}_{index:02d}",
                  state,sources,level=label,walk="obstacle",view="wall",anchors=(0,) if j==0 and index in (2,14,17) else ())
            if windows.faces:
                m.add(key+"-windows","window",windows.reframe(route),"shell",state=state,sources=sources,
                      level=label,walk="obstacle",view="joinery")
            if trims.faces:
                m.add(key+"-brick-ribs","trim",trims.reframe(route),"shell",state=state,sources=sources,
                      level=label,view="external_trim")
            if entry_joinery.faces:
                point = entry["point"] if index==entry["edge_id"] else None
                name = "266-main-entry" if point else "266-south-exit"
                m.add(name,"door",entry_joinery.reframe(route),"shell",state="photo_estimated" if point else "inferred",
                      sources=added_sources,level=label,walk="obstacle",view="entry_joinery")
        m.add(f"266-plinth-edge-{index:02d}","foundation",wall.reframe(route),"site",
              state="inferred",sources=["FROZEN-268-TERRAIN","SYSU-OCT24-MAP"],level="L1",view="plinth")


def general_site(m,data):
    site = data["site"]
    tri = site["triangles"]
    t=Shape()
    for face in tri:
        t.add(face,[(0,1,2)],"earth")
    m.add("266-frozen-ground","site",t,"site","冻结场地裁片及邻栋保存面收口","inferred",
          ["FROZEN-268-TERRAIN","NEIGHBOR-XICHANG-SAVE","NEIGHBOR-ZIJING-SAVE"],walk="support",view="site")
    foundation=Shape().patch(data["foundation_triangles"],14.39,15.46-.255,"plinth")
    m.add("266-foundation","foundation",foundation,"site","墙脚下实体基础","inferred",
          ["FROZEN-268-TERRAIN","SYSU-OCT24-MAP"],view="base")
    for row in site["contacts"]:
        m.contact(row["id"],row["uvz"])
    scope = data["entrance"]
    baseline = scope["outside_grade_xyz"][2]
    elevation = m.plan["levels"][0]["floor_z_m"]
    entry = frame(scope["point"],scope["tangent"],scope["inside"])
    platform = Shape().box(-3.13,3.91,-1.68,.017,baseline-.11,elevation,"paving")
    low_d,high_d = -7.10,-1.68
    ramp_width=(-2.81,-.88)
    ra=[(ramp_width[0],low_d,baseline),(ramp_width[1],low_d,baseline),
        (ramp_width[1],high_d,elevation),(ramp_width[0],high_d,elevation)]
    ramp = Shape().add([(u,v,baseline-.15) for u,v,z in ra]+ra,
                       [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],"concrete")
    apron=Shape().box(-3.21,3.5,-9.25,-7.10,baseline-.16,baseline,"paving")
    lower_grade=scope["approach_edge_z_m"]
    aa=[(-3.22,-10.65,lower_grade),(3.52,-10.65,lower_grade),(3.52,-9.25,baseline),(-3.22,-9.25,baseline)]
    apron.add([(u,v,z-.11) for u,v,z in aa]+aa,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],"paving")
    m.add("266-entry-plaza","site",apron.reframe(entry),"site","西院接校路铺装",
          "photo_estimated",GLAZING+["FROZEN-268-TERRAIN"],walk="support",view="entry_site")
    m.add("266-entrance-ramp","ramp",ramp.reframe(entry),"site","实接无障碍坡道",
          "photo_estimated",GLAZING,walk="support",view="entry_site",anchors=(4,))
    m.add("266-entry-landing","landing",platform.reframe(entry),"site","入口平台","photo_estimated",
          GLAZING,walk="support",view="entry_site")
    stages=Shape()
    depth=.335
    for i in range(3):
        back=-1.68-(2-i)*depth
        z=baseline+(i+1)*(elevation-baseline)/3
        stages.box(-.72,3.19,back-depth,back,baseline-.10,z,"concrete")
        stages.box(-.71,3.18,back-depth+.016,back-depth+.047,z+.001,z+.008,"mortar")
    m.add("266-entry-three-stages","stair",stages.reframe(entry),"site","门前三级实体台阶","photo_estimated",
          GLAZING,walk="support",view="entry_site")
    handrails=Shape()
    for a in (-2.82,-.86):
        for j in range(7):
            f=j/6
            y=low_d+.13+(high_d-low_d-.27)*f
            z=baseline+(elevation-baseline)*f
            handrails.rod((a,y,z),(a,y,z+.88),.025,"metal")
            handrails.box(a-.062,a+.062,y-.071,y+.071,z,z+.027,"metal")
        for h in (.66,.89):
            handrails.rod((a,low_d-.18,baseline+h),(a,high_d-.08,elevation+h),.028,"metal")
    m.add("266-ramp-rails","rail",handrails.reframe(entry),"site","坡道双侧扶手与支脚","photo_estimated",
          GLAZING,walk="obstacle",view="entry_site")
    sill=Shape().box(-1.209,1.209,-.018,.345,elevation,elevation+.008,"metal")
    m.add("266-entry-threshold","threshold",sill.reframe(entry),"site","连续门槛","inferred",GLAZING,
          walk="support",view="entry_site")
    sign=Shape().prism([(-4.55,-3.53),(-3.84,-3.56),(-3.69,-2.79),(-4.32,-2.66)],baseline-.17,baseline+1.77,"plinth")
    sign.box(-4.70,-3.52,-3.68,-2.56,baseline-.075,baseline+.13,"concrete")
    sign.rod((-4.19,-3.61,baseline+1.43),(-4.19,-3.53,baseline+1.43),.227,"metal")
    sign.engraved_label("数学学院",(-4.19,-3.584,baseline+.70),.132,"frame")
    sign.engraved_label("School of Mathematics",(-4.19,-3.583,baseline+.57),.043,"frame")
    m.add("266-school-stone-sign","sign",sign.reframe(entry),"site","数学学院石牌及落座","photo_estimated",
          GLAZING,view="entry_site")
    east = data["edges"][15]
    local_exit = frame(east["a"],east["tau"],east["inside"])
    exit_site = Shape().box(12.72,15.06,-1.43,0,elevation-.23,elevation,"concrete")
    for j in range(3):
        edge=-1.44-(2-j)*.29
        exit_site.box(12.75,15.04,edge-.29,edge,14.68,14.91+(j+1)*(elevation-14.91)/3,"concrete")
    m.add("266-auxiliary-exit-landing","landing",exit_site.reframe(local_exit),"site",
          "东南侧疏散口补全","inferred",DESIGN,walk="support",view="entry_site")
    approach_z = lower_grade + (baseline-lower_grade)*.35/1.4
    pts=[entry(-1.86,-10.30,approach_z),entry(-1.86,-9.24,baseline),
         entry(-1.86,-7.10,baseline),entry(-1.86,-5.8,baseline+(elevation-baseline)*1.30/5.42),
         entry(-1.86,-3.62,baseline+(elevation-baseline)*3.48/5.42),entry(-1.86,-1.50,elevation),
         entry(0,-1.50,elevation),entry(0,.04,elevation+.008),entry(0,.62,elevation)]
    m.path("266-approach-through-main-door","L1",pts,.216)
    m.contact("door_threshold",entry(0,.12,elevation+.008))


def roof_frame(mesh,rim,low,top,gates,width=.25):
    pts=[*rim,rim[0]]
    for edge_index,(start,finish) in enumerate(zip(pts,pts[1:])):
        line=Vector(finish)-Vector(start)
        length=line.length
        unit=line.normalized()
        direct=(unit[0],unit[1])
        convert=frame(start,direct,(-unit[1],unit[0]))
        count=round(length/1.66)
        holes=[]
        for i in range(count):
            center=length*(i+.5)/count
            holes.append((center-.404,center+.404,low+.81,top-.24))
        gate=gates.get(edge_index)
        if gate:
            station=(Vector(gate)-Vector(start)).dot(unit)
            door=(station-.62,station+.62,low,top-.141)
            holes=[row for row in holes if row[1]<door[0]-.08 or row[0]>door[1]+.08]
            holes.append(door)
        part=panel(Shape(),0,length,low,top,holes,0,width,"brick")
        if gate:
            a0,b0,_,z1=door
            for x in (a0,b0-.046):
                part.box(x,x+.046,-.01,width+.02,low,z1,"metal")
            part.box(a0,b0,-.012,width+.02,z1-.047,z1,"metal")
            part.box(b0-.115,b0-.071,.20,1.103,low+.037,low+1.16,"metal")
            for h in (.19,.50,.83,1.05):
                part.rod((b0-.092,.236,low+h),(b0-.092,1.078,low+h),.016,"metal",8)
            part.rod((b0-.093,1.047,low+.22),(b0-.093,1.047,low+1.13),.021,"metal",8)
        part.box(-.05,length+.05,-.095,width+.09,top,top+.103,"concrete")
        if gate:
            part.box(0,a0,-.062,width+.04,low+.12,low+.272,"concrete")
            part.box(b0,length,-.062,width+.04,low+.12,low+.272,"concrete")
        else:
            part.box(0,length,-.062,width+.04,low+.12,low+.272,"concrete")
        for slit in holes:
            if gate and slit==door:
                continue
            a0,b0,_,_=slit
            part.box(a0-.080,a0+.048,-.104,0,low,top,"rib")
        mesh.append(part.reframe(convert))


def finish_roofs(m,data):
    specs={
        "north_wing":([(19.65,62.8),(18.0,48.01),(19.58,41.2),(33.42,42.83),(34.72,60.75)],41.71),
        "southeast_wing":([(22.04,.96),(39.42,4.56),(37.53,18.65),(22.37,16.71)],41.56),
        "southwest_wing":([(1.77,2.61),(17.66,2.66),(16.58,16.47),(3.27,18.34)],41.77),
    }
    gates={"north_wing":{2:(28.3,42.25)},
           "southeast_wing":{2:(28.3,17.50),3:(22.16,10.0)},
           "southwest_wing":{1:(17.0,10.0)}}
    for roof in data["roof"]:
        key=roof["id"]
        z=roof["z"]
        plate=Shape().patch(roof["triangles"],z-.29,z,"concrete")
        m.add("266-RF-"+key,"roof",plate,"roof",state="photo_estimated",
              sources=DETAIL+["ESRI-IMAGERY","FLYBY-2021-NORTH"],level="RF",walk="support",view="roof",
              anchors=(0,) if key=="north_wing" else ())
        if key not in specs:
            continue
        rim,top=specs[key]
        screens=Shape()
        roof_frame(screens,rim,z,top,gates[key])
        m.add("266-RF-brick-screens-"+key,"parapet",screens,"roof",
              "有实体开孔和压顶的砖围屏 "+key,"photo_estimated",
              DETAIL+["FLYBY-2021-NORTH"],level="RF",walk="obstacle",view="roof_details")
        a,b,c,d=min(x for x,y in rim),min(y for x,y in rim),max(x for x,y in rim),max(y for x,y in rim)
        small=Shape().box((a+c)/2-1.25,(a+c)/2+1.21,b+1.0,b+2.24,z,z+.19,"plinth")
        for i in range(4):
            x=(a+c)/2-1.12+i*.57
            small.box(x,x+.37,b+1.17,b+2.03,z+.19,z+.74,"metal")
            for k in range(5):
                small.box(x+.038,x+.333,b+1.11,b+1.17,z+.26+k*.083,z+.283+k*.083,"frame")
        m.add("266-RF-drain-and-service-"+key,"equipment",small,"roof",state="inferred",
              sources=DETAIL,level="RF",view="roof_details")


def deck_walk(m):
    t=Shape()
    rails=Shape()
    u=28.30
    core=38.65
    start=[(30.95,30.35,core),(30.95,29.34,core),(29.12,29.34,core),(u,29.34,core)]
    north=[*start,(u,37.38,core)]
    south=[*start,(u,20.28,core)]
    for key,route,beg,end,hi,count in [
        ("north",north,37.62,39.44,39.70,6),
        ("south",south,20.12,18.49,39.40,5),
    ]:
        station=(end-beg)/count
        for i in range(count):
            a,b=beg+i*station,beg+(i+1)*station
            z=core+(hi-core)*(i+1)/count
            t.box(u-.623,u+.623,min(a,b),max(a,b),core-.145,z-.003,"concrete")
            route.append((u,(a+b)/2,z-.003))
            if i%2==0:
                for x in (u-.586,u+.586):
                    rails.rod((x,(a+b)/2,z),(x,(a+b)/2,z+.81),.023,"metal",8)
        for x in (u-.586,u+.586):
            rails.rod((x,beg+.16*(1 if end>beg else -1),core+.81),
                      (x,end,hi+.81),.033,"metal",10)
    north.extend([(u,39.66,39.70),(u,41.72,39.70),(u,42.52,39.70),(u,44.28,39.70)])
    south.extend([(u,18.32,39.4),(u,17.25,39.4),(u,10.0,39.4)])
    west=[(u,10.,39.40),(22.75,10.,39.40),(21.56,10.,39.40),(19.81,10.,39.40)]
    t.box(19.11,19.69,9.42,10.58,39.27,39.504,"concrete")
    t.box(18.89,19.11,9.42,10.58,39.26,39.604,"concrete")
    west.extend([(19.49,10.,39.504),(19.005,10.,39.604),(18.50,10.,39.60),
                 (17.46,10.,39.60),(16.30,10.,39.60),(14.51,10.,39.60)])
    m.add("266-RF-terrace-connecting-stairs","stair",t,"roof","三段屋面之间的实体检修踏面",
          "inferred",DETAIL,level="RF",walk="support",view="roof_details")
    m.add("266-RF-terrace-step-rails","rail",rails,"roof","屋顶高差扶手",
          "inferred",DETAIL,level="RF",walk="obstacle",view="roof_details")
    m.path("266-RF-door-to-north-terrace","RF",north,.19)
    m.path("266-RF-door-to-southeast-terrace","RF",south,.19)
    m.path("266-RF-southeast-to-southwest-terrace","RF",west,.19)
