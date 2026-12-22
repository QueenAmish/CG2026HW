
"""Ground, envelope, roof and six-storey access of the 359 cafeteria."""

from math import cos, hypot, pi, sin, sqrt, ceil
from collections import defaultdict
from itertools import pairwise

from songtao_geometry import (
    ATRIUM, BASE_PLAN, CORE_HOLE, EAST_KNEE, EAST_POINT, ESC_N, ESC_S, FIFTH_PLAN,
    ESC_BOTTOM_Y, ESC_LANES, ESC_TOP_Y, L5_SOUTH, LEVELS, NE_TOWER, NORTH_AXIS, NORTH_CENTER, NORTH_GRADE, NW_TOWER,
    SOUTH, WEST_KNEE, WEST_POINT, Centerline, Mesh, curved, inside, north_y,
    polygon_area, rectangle, shifted, triangulated,
)


NORTH_WEST = Centerline([WEST_POINT, NORTH_CENTER[0]])
NORTH_EAST = Centerline([NORTH_CENTER[-1], EAST_POINT])
NORTH_MID = Centerline(NORTH_CENTER)
EAST = Centerline([EAST_POINT, EAST_KNEE, SOUTH[0]])
WEST = Centerline([SOUTH[-1], WEST_KNEE, WEST_POINT])
SOUTH_ARC = Centerline(SOUTH)
CLOSURE_L5 = Centerline(curved(L5_SOUTH,3))
NORTH_ENTRY_BAY = NORTH_MID.length * .54
STAIR_FRONT, STAIR_BACK = 337.18, 341.83
STAIR_WEST, STAIR_EAST = 438.50, 441.10
STAIR_ROOM_X = 439.80
FLOORS = list(LEVELS)


def floor_landings(floor):
    """Landing slab extensions mirror only the attainable photographed pair runs."""
    pockets=[]
    if any(upper==floor for lower,upper in ESC_LANES):
        pockets.append(ESC_N)
    if floor!="L1" and any(lower==floor for lower,upper in ESC_LANES):
        pockets.append(ESC_S)
    return pockets


def select_cells(point, floor):
    if not inside(point, BASE_PLAN):
        return False
    if floor != "B1" and inside(point,CORE_HOLE):
        return False
    if floor in ("B1","L1") or not inside(point,ATRIUM):
        return True
    return any(inside(point,landing) for landing in floor_landings(floor))


def arch_profile(begin, end, bottom, spring, apex, segments=18):
    if apex <= spring + 1.e-6:
        return rectangle(begin,bottom,end,apex)
    center=(begin+end)/2
    half=(end-begin)/2
    return [(begin,bottom),(end,bottom)] + [
        (center + half*cos(pi*i/segments),spring+(apex-spring)*sin(pi*i/segments))
        for i in range(segments+1)]


def shaped_outline(start,end,low,high):
    count=max(2,ceil((end-start)/1.15))
    along=[start+(end-start)*i/count for i in range(count+1)]
    return [(u,low) for u in along]+[(u,high) for u in reversed(along)]


def hole(name, start,end,bottom,top,spring=None,door=False,slits=3,bars=None):
    return (name,start,end,bottom,top,top if spring is None else spring,door,slits,bars)


def roof_trim(solid, tiles, line, start, end, low, width=1.50, rise=.65, exposed_color="roof"):
    outside=line.sweep(start-.11,end+.11,-.44,.70)
    inside=line.sweep(start-.11,end+.11,width-.44,.70)
    solid.strip(outside,inside,low,low+rise,.14,exposed_color)
    solid.strip(line.sweep(start-.13,end+.13,-.54,.70),
                line.sweep(start-.13,end+.13,-.34,.70),
                low-.08,low-.08,.135,"stone")
    solid.strip(line.sweep(start-.13,end+.13,width-.56,.70),
                line.sweep(start-.13,end+.13,width-.34,.70),
                low+rise+.015,low+rise+.015,.13,"roof_light")
    count=max(1,ceil((end-start)/.295))
    for i in range(count):
        d=start+(end-start)*(i+.50)/count
        x,y=line.at(d,-.46)
        u,v=line.at(d,width-.45)
        tiles.tube((x,y,low+.045),(u,v,low+rise+.045),.071,"roof_light",6)


def moulding(details,line,start,end,bottom,spring,top,wrap=.15):
    if top==spring:
        details.panel(arch_profile(start-wrap,end+wrap,bottom-wrap,spring,top+wrap),
                      [rectangle(start,bottom,end,top)],line,(-.21,-.025),"stone")
    else:
        details.panel(arch_profile(start-wrap,end+wrap,bottom-wrap,spring,top+wrap),
                      [arch_profile(start,end,bottom,spring,top)],line,(-.24,-.025),"pilaster")


def window(glass, frames, line, config):
    name,a,b,z0,z1,spring,door,n_col,bars=config
    def rise(u):
        if spring>=z1:
            return z1
        t=(2*u-a-b)/(b-a)
        return spring+(z1-spring)*sqrt(max(0,1-t*t))
    center=(a+b)/2
    door_top=min(z0+2.57,z1-.068)
    glz_bottom = door_top if door else z0+.12
    frames.panel(arch_profile(a,b,z0,spring,z1),
        [arch_profile(a+.105,b-.105,z0+.10,spring-.09,z1-.115)],
        line,(.118,.30),"frame")
    if glz_bottom < z1-.18:
        glass.panel(arch_profile(a+.115,b-.115,glz_bottom,spring-.095,z1-.123),
                    [],line,(.205,.237),"glass")
    xa,xb=line.at(a+.06,.157),line.at(b-.06,.157)
    if door:
        frames.edge_beam(xa,xb,.074,door_top-.045,door_top+.05,"frame")
        for side,hinge in [(1,a+.17),(-1,b-.17)]:
            px,py=line.at(hinge,.28)
            qx,qy=line.at(hinge+side*.18,1.28)
            frames.edge_beam((px,py),(qx,qy),.057,z0+.04,door_top-.07,"frame")
            for altitude in (z0+.05,door_top-.11):
                frames.edge_beam((px,py),(qx,qy),.084,altitude,altitude+.05,"frame")
            frames.box(qx,qy,z0+.10,.048,.057,door_top-z0-.19,"frame")
            # The glass doors are held open into the recess.
            glass.edge_beam((px,py),(qx,qy),.024,z0+.105,door_top-.11,"glass")
            frames.upright(qx-.05,qy+.02,z0+.89,.025,.42,"metal",8)
    elif bars is not False:
        n_rows=max(1,round((z1-z0)/1.12))
        for i in range(1,n_rows):
            z=z0+(z1-z0)*i/n_rows
            chord=b-a
            if z>spring and z1>spring:
                chord *= sqrt(max(0,1-((z-spring)/(z1-spring))**2))
            points=[line.at(center-chord*.5+.13,.167),line.at(center+chord*.5-.13,.167)]
            if chord>.32:
                frames.edge_beam(*points,.061,z-.033,z+.033,"frame")
    for i in range(1,n_col):
        u=a+(b-a)*i/n_col
        z_hi=rise(u)-.07
        if z_hi>glz_bottom+.1:
            x,y=line.at(u,.173)
            frames.box(x,y,glz_bottom,.068,.064,z_hi-glz_bottom,"frame",line.forward(u))


def facade_run(model, key, line, architecture):
    fill, glass, frames, details, cap, tiles = [Mesh() for _ in range(6)]
    source, which, shell_defs, bands, tile_defs = architecture
    for start,end,low,high,material,openings,trim in shell_defs:
        outlines=[arch_profile(a,b,z0,shoulder,z1) for _,a,b,z0,z1,shoulder,*_ in openings]
        fill.panel(shaped_outline(start,end,low,high),outlines,line,(0.0,.48),material)
        for config in openings:
            window(glass,frames,line,config)
            _,a,b,z0,z1,shoulder,door,*_ = config
            if trim and not door:
                moulding(details,line,a,b,z0,shoulder,z1,.14 if z1-shoulder<.05 else .235)
    for a,b,z0,z1,off,w,mat in bands:
        details.strip(line.sweep(a,b,off,.8),line.sweep(a,b,off+w,.8),z1,z1,z1-z0,mat)
    for a,b,z0,w,r in tile_defs:
        roof_trim(cap,tiles,line,a,b,z0,w,r)

    for mesh,id_suffix,desc,kind,walk,group in [
        (fill,"walls","外墙和实洞","wall","obstacle","facade"),
        (glass,"glazing","玻璃与门扇","window","obstacle","facade"),
        (frames,"frames","门窗框扇及分格","window","obstacle","facade"),
        (details,"details","砖墩、收口和窗套","detail","obstacle","facade"),
        (cap,"eaves","坡檐与檐底","roof","","roof"),
        (tiles,"tiles","逐道檐瓦","roof","","roof")]:
        if mesh.faces:
            obj=model.issue(f"{key}-{id_suffix}",f"{which} · {desc}",mesh,kind,group,source,
                            "photo_estimated" if key in ("north-east","north-west","north-center","south") else "inferred",walk)
            if id_suffix=="walls" and key in ("north-west","south","east"):
                model.control(obj,obj.data.polygons[0].vertices[0])


def north_side(model, key,line,name):
    length=line.length
    if key=="north-west":
        bay_bounds=[.4,8.05,16.85,25.58,34.68,length-.7]
        high_edge=False
    else:
        bay_bounds=[.68,8.98,17.9,25.9,34.86,length-.54]
        high_edge=True
    half_steps=(0,len(bay_bounds)-2)
    groups=[]
    details=[]
    roofs=[]
    for i,(a,b) in enumerate(pairwise(bay_bounds)):
        lower=[hole(f"sub-{i}",a+.6,b-.6,11.17,13.13,slits=5),
               hole(f"big-{i}",a+.87,b-.87,13.99,21.12,19.16,slits=5)]
        groups.append((a,b,10.25,21.40,"shell",lower,True))
        upper=[]
        for floor_index,lo,hi in [(3,22.0,24.91),(4,25.98,28.84)]:
            for j in range(3):
                u=a+(b-a)*(j+.5)/3
                upper.append(hole(f"slits-{i}-{floor_index}-{j}",u-.56,u+.56,lo,hi,slits=1))
        # On each short outer return the roof is one storey lower.
        on_end=(i==half_steps[int(high_edge)])
        eyebrow=29.32 if on_end else 32.76
        if not on_end:
            upper.append(hole(f"top-{i}",a+.45,b-.45,29.91,32.31,slits=8))
        groups.append((a,b,21.40,eyebrow,"shell",upper,True))
        for z in (21.43,25.45,29.30):
            details.append((a+.39,b-.39,z,z+.105,-.15,.15,"stone"))
        roofs.append((a,b,eyebrow,1.72,.62))
    for a,b in [(0.0,bay_bounds[0]),(bay_bounds[-1],length)]:
        groups.append((a,b,10.24,29.40,"shell",[],False))
    for u in bay_bounds[1:-1]:
        details.append((u-.28,u+.28,13.48,29.30,-.31,.34,"pilaster"))
    details.append((0.10,length-.15,13.13,13.78,-.17,.19,"stone"))
    facade_run(model,key,line,(["N","ROOF"],name,groups,details,roofs))


def north_entry(model):
    north_side(model,"north-west",NORTH_WEST,"北立面西翼")
    north_side(model,"north-east",NORTH_EAST,"北立面东翼")
    l=NORTH_MID.length
    tower_w=5.65
    center_a,center_b=tower_w,l-tower_w
    tower_defs=[
        (0.0,tower_w,10.20,33.55,"shell",[hole("tall-west",.96,tower_w-.89,14.04,32.73,30.76,slits=3)],True),
        (l-tower_w,l,10.20,33.55,"shell",[hole("tall-east",l-tower_w+.89,l-.96,14.04,32.73,30.76,slits=3)],True),
    ]
    portal_mid=NORTH_ENTRY_BAY
    # Ground portal is one physical opening. The canopy and its piers are separate masonry.
    portal=hole("north-leaves",portal_mid-2.18,portal_mid+2.18,13.46,17.56,16.83,
                door=True,slits=5)
    side=[hole("side-low-left",center_a+.37,center_a+2.31,13.67,17.24,slits=2),
          hole("side-low-right",center_b-2.31,center_b-.37,13.67,17.24,slits=2)]
    upper=[hole("central-arch",portal_mid-3.10,portal_mid+3.10,18.01,21.35,20.18,slits=5)]
    for starts in [(center_a+.40,center_a+1.25),(center_a+2.01,center_a+3.22),
                   (center_b-3.22,center_b-2.01),(center_b-1.25,center_b-.40)]:
        for z in (18.13,21.93,25.88,29.62):
            upper.append(hole("slim",*starts,z,min(z+3.12,32.22),slits=1))
    # The perforated cut-through decorative panel occupies the solid outer portal wall.
    # It opens into a recessed secondary light shaft immediately behind this face.
    screen_a=portal_mid-3.9
    screen_b=portal_mid+3.9
    upper.extend(hole("screen",screen_a+.44+j*1.36+(i%2)*.45,
                       screen_a+.70+j*1.36+(i%2)*.45,
                       22.18+i*.92,22.50+i*.92,slits=1,bars=False)
                 for i in range(9) for j in range(5))
    holes=[arch_profile(a,b,lo,s,hi) for name,a,b,lo,hi,s,*more in upper if name=="screen"]
    upper_windows=[cfg for cfg in upper if cfg[0]!="screen"]
    tower_defs.append((center_a,center_b,10.20,17.68,"stone",[portal,*side],False))
    tower_defs.append((center_a,center_b,17.68,33.02,"stone",upper_windows,False))
    stone_rails=[
        (center_a-.04,center_a+.42,13.45,33.04,-.27,.27,"stone"),
        (center_b-.42,center_b+.04,13.45,33.04,-.27,.27,"stone"),
    ]
    for a,b in [(.75,tower_w-.77),(l-tower_w+.77,l-.75)]:
        for z in (17.58,21.55,25.50,29.40):
            stone_rails.append((a,b,z-.12,z+.10,-.24,.24,"stone"))
        for u in (a+.04,b-.04):
            stone_rails.append((u-.13,u+.13,13.54,33.55,-.34,.35,"pilaster"))
    facade_run(model,"north-center",NORTH_MID,(["N","VIDEO","ROOF"],"北向浅石门心与双塔",
               tower_defs,stone_rails,[(0,tower_w,33.55,1.95,.75),
                                       (tower_w,l-tower_w,32.97,1.85,.72),
                                       (l-tower_w,l,33.55,1.95,.75)]))
    screen=Mesh()
    screen.panel(shaped_outline(screen_a-.15,screen_b+.15,21.82,30.24),holes,NORTH_MID,(-.29,-.10),"stone")
    screen.panel(shaped_outline(screen_a-.16,screen_b+.16,21.82,30.24),[],NORTH_MID,(-.065,-.035),"accent")
    for u in (screen_a-.18,screen_b+.18):
        anchor=NORTH_MID.at(u,-.43)
        screen.box(*anchor,21.62,.30,.29,8.82,"stone",NORTH_MID.forward(u))
    model.issue("north-perforated-panel","北门面透孔格片与后置深槽",screen,"detail","facade",
                ["N","VIDEO"],"photo_estimated","obstacle")

    landing=Mesh()
    stair=Mesh()
    pylons=Mesh()
    capitals=Mesh()
    vault=Mesh()
    roofs=Mesh()
    tiles=Mesh()
    xs=[386.55 + 30.9*i/44 for i in range(45)]
    platform_x=[385.85 + 32.30*i/48 for i in range(49)]
    rear=[(x,north_y(x)-.12) for x in platform_x]
    front=[(x,north_y(x)+3.95) for x in platform_x]
    landing.strip(rear,front,LEVELS["L1"],LEVELS["L1"],.42,"stone")
    control=model.issue("north-arcade-platform","北门廊标高和门槛平台",landing,"floor","site",
                         ["N","SITE","VIDEO"],"photo_estimated","support")
    model.control(control,control.data.polygons[0].vertices[0])
    step_count=10
    riser=(LEVELS["L1"]-NORTH_GRADE)/step_count
    width=.48
    for i in range(step_count):
        depth=(step_count-i)*width
        spread=(step_count-i)*.36+.20
        bounds=[386.55-spread+(30.90+2*spread)*j/44 for j in range(45)]
        toward_building=[(x,north_y(x)+3.95+depth-width) for x in bounds]
        toward_plaza=[(x,north_y(x)+3.95+depth) for x in bounds]
        stair.strip(toward_building,toward_plaza,NORTH_GRADE+(i+1)*riser,NORTH_GRADE+(i+1)*riser,
                    .34+i*.07,"stone")
    model.issue("north-fan-steps","北广场扇形十级实阶",stair,"stair","site",
                ["N","VIDEO","SITE"],"photo_estimated","support")
    arcade_pts=[(x,north_y(x)+3.02) for x in xs]
    arcade=Centerline(arcade_pts)
    openings=7
    interval=arcade.length/openings
    for i in range(openings+1):
        d=i*interval
        x,y=arcade.at(d)
        theta=arcade.forward(d)
        pylons.box(x,y,13.45,.66,.75,.27,"stone",theta)
        pylons.box(x,y,13.72,.51,.56,2.74,"stone",theta)
        pylons.box(x,y,16.46,.69,.64,.19,"stone",theta)
        capitals.box(x,y,16.63,.72,.70,.15,"stone",theta)
    for i in range(openings):
        a,b=i*interval+.25,(i+1)*interval-.25
        curve=arch_profile(a,b,13.42,16.10,17.27)
        limit=[p for p in curve if p[1]>13.42]
        arch_top=[(u,z+.25) for u,z in limit]
        vault.panel([*limit,*reversed(arch_top)],[],arcade,(-.21,.27),"stone")
        # On the arch upper surface the thin lintel independently spans the recess.
        roofs.strip(arcade.sweep(i*interval,(i+1)*interval,-.44),
                    arcade.sweep(i*interval,(i+1)*interval,3.10),
                    17.86,18.15,.23,"stone")
    roof_trim(roofs,tiles,arcade,0,arcade.length,18.05,3.57,.67)
    model.issue("north-arcade-piers","八根浅石墩脚和柱身",pylons,"column","facade",["N","VIDEO"],"photo_estimated","obstacle")
    model.issue("north-arcade-capitals","拱廊八组浅石柱头",capitals,"column","facade",["N","VIDEO"],"photo_estimated")
    model.issue("north-arcade-arches","北入口曲线拱廊实拱",vault,"arch","facade",["N","VIDEO"],"photo_estimated","obstacle")
    model.issue("north-arcade-eaves","北门瓦雨篷与檐底",roofs,"roof","facade",["N","VIDEO"],"photo_estimated")
    model.issue("north-arcade-roof-tiles","北门瓦雨篷陶瓦",tiles,"roof","facade",["N","VIDEO"],"photo_estimated")
    return [[NORTH_AXIS,north_y(NORTH_AXIS)+3.95+(step_count-i-.50)*width,
             NORTH_GRADE+(i+1)*riser] for i in range(step_count)]


def south_entry(model):
    lower,upper=[],[]
    borders=[SOUTH_ARC.length*i/12 for i in range(13)]
    joint_trims=[]
    entry_bays=(5,6)
    route=None
    for i,(a,b) in enumerate(pairwise(borders)):
        cfg=hole("ground",a+.36,b-.36,13.47 if i in entry_bays else 13.86,
                 17.39,16.69,door=i in entry_bays,slits=5)
        lower.append((a,b,12.11,17.72,"stone",[cfg],False))
        high_cfg=hole("high",a+.54,b-.54,18.10,28.62,26.31,slits=4)
        upper.append((a,b,17.72,29.20,"shell",[high_cfg],True))
        if i in entry_bays and route is None:
            d=(a+b)*.5
            route=d
        if i:
            joint_trims.append((a-.215,a+.215,18.14,29.16,-.30,.31,"pilaster"))
            joint_trims.append((a-.35,a+.35,26.44,26.69,-.38,.37,"stone"))
            joint_trims.append((a-.35,a+.35,18.19,18.35,-.35,.36,"stone"))
    facade_run(model,"south",SOUTH_ARC,(["S","ROOF","DOORS"],"南弧形立面",
              [*lower,*upper],joint_trims,
              [(0,SOUTH_ARC.length,17.66,1.50,.46),(0,SOUTH_ARC.length,29.16,1.52,.53)]))
    steps=Mesh()
    landing=Mesh()
    for i,(a,b) in enumerate(pairwise(borders)):
        if 3<=i<=8:
            outer=SOUTH_ARC.sweep(a,b,-1.09,.40)
            inner=SOUTH_ARC.sweep(a,b,.06,.40)
            landing.strip(outer,inner,13.45,13.45,.25,"stone")
            for j in range(1,4):
                left=SOUTH_ARC.sweep(a,b,-1.09-j*.39,.38)
                right=SOUTH_ARC.sweep(a,b,-1.09-(j-1)*.39,.38)
                top=13.45-(j-1)*.15
                steps.strip(left,right,top,top,.38,"stone")
    model.issue("south-entrance-platform","南弧侧门阈平台",landing,"floor","site",["S","DOORS","SITE"],
                "photo_estimated","support")
    model.issue("south-steps","南侧入口三级浅阶",steps,"stair","site",["S","DOORS","SITE"],
                "photo_estimated","support")
    return route


def end_wing(model, side, line, roof_end, design):
    section=[]
    trims=[]
    roof=[]
    n=len(design)
    for i,(left_fraction,right_fraction,bay_type,z_top) in enumerate(design):
        a,b=left_fraction*line.length,right_fraction*line.length
        h=[]
        for floor,z in LEVELS.items():
            if floor=="B1":
                continue
            start,stop=a+.42,b-.42
            if z+2.7<z_top:
                if bay_type=="service" and floor=="L1":
                    h.append(hole("service-door",a+1.06,min(a+3.39,b-.58),z+.012,z+2.48,door=True,slits=2))
                elif bay_type!="blind":
                    dz=.90 if bay_type=="window" else .71
                    h.append(hole("side-window",start,stop,z+dz,z+2.81,slits=max(2,round((stop-start)/1.14))))
        section.append((a,b,10.2,z_top,"shell",h,True))
        trims.append((a+.03,a+.27,13.62,min(30.56,z_top-.09),-.20,.22,"pilaster"))
        trims.append((a+.05,b-.04,13.08,13.65,-.11,.12,"stone"))
        roof.append((a,b,z_top,roof_end,.60))
    facade_run(model,side,line,(["ROOF","N","ESRI"],"东侧巷" if side=="east" else "西侧湖向",
                                 section,trims,roof))


def floor_and_roof(model):
    for floor,z in LEVELS.items():
        slab=Mesh()
        loops=[BASE_PLAN]
        if floor!="B1":
            loops.append(CORE_HOLE)
        if floor not in ("B1","L1"):
            loops += [ATRIUM,*floor_landings(floor)]
        slab.thick_cells(loops,lambda p,height:(p[0],p[1],height),z-.27,z,"slab",
                         lambda point: select_cells(point,floor))
        obj=model.issue(f"slab-{floor}",f"{floor} 楼板和扶梯落台",slab,"floor",
                        f"level-{floor}",["ATRIUM","VIDEO","ROOMS"],"inferred","support")
        if floor in ("B1","L5"):
            model.control(obj,obj.data.polygons[0].vertices[0])

    lower_wall=Mesh()
    lower_wall.thick_cells([BASE_PLAN,shifted(BASE_PLAN,.42)],
                           lambda p,z:(p[0],p[1],z),8.78,11.05,"rock")
    model.issue("basement-structure","地下周壁及基础勒脚",lower_wall,"wall","basement",
                ["B1","N","SITE"],"inferred","obstacle")

    roof=Mesh()
    roof.thick_cells([FIFTH_PLAN,ATRIUM],lambda p,z:(p[0],p[1],z),32.74,33.09,"roof_light")
    end_patches=[
        ([(344.30,337.00),(352.0,341.76),(356.9,330.95),(354.55,319.80),
          (354.50,317.45)],28.50,29.14),
        ([(352.0,341.76),(357.15,344.95),(361.05,334.75),(359.35,322.40),
          (354.55,319.80),(356.9,330.95)],30.03,30.84),
        ([(453.3,351.62),(459.30,350.0),(452.75,334.8),(446.13,336.2)],30.40,31.32),
        ([(452.75,334.8),(449.10,326.30),(442.00,325.40),(446.13,336.2)],28.81,29.14),
    ]
    for outline,deck,edge_h in end_patches:
        roof.solid(outline,deck-.26,deck,"roof_light")
        edge=Centerline(outline+[outline[0]])
        roof.strip(edge.sweep(0,edge.length,-.07,.78),edge.sweep(0,edge.length,.21,.78),
                   edge_h,edge_h,edge_h-deck+.08,"stone")
    # Low cross-walls connect each exposed roof edge to the wing tiers.
    for p,q,h in [((353.1,342.40),(350.52,331.35),30.84),
                  ((350.52,331.35),(355.5,320.94),29.10),
                  ((452.0,351.98),(449.2,339.5),31.27),
                  ((449.2,339.5),(446.70,328.15),29.13)]:
        roof.edge_beam(p,q,.33,h,33.04,"shell")

    # The north roof rises in a bent pentagonal head, with low runs near the end towers.
    inner_shape=curved([(377.7,348.0),(394.0,357.0),(402.9,360.2),(409.1,359.3),
                       (429.1,353.4),(424.9,342.3),(404.8,347.0),(394.0,343.7),(382.5,339.1)],3,True)
    roof.solid(inner_shape,33.07,34.77,"shell")
    roof.solid(inner_shape,34.77,34.97,"roof_light")
    model.issue("roof-main-plates","分段平屋面和北折弧屋座",roof,"roof","roof",["ROOF","ESRI"],"photo_estimated")

    caps,tiles,equipment=Mesh(),Mesh(),Mesh()
    ls=Centerline(inner_shape+[inner_shape[0]])
    roof_trim(caps,tiles,ls,0,ls.length,34.91,1.27,.47)
    # Wings have individual edge-fed shallow roof blocks with exposed light roofs.
    tiers=[
      ([(350.65,339.28),(367.42,349.87),(372.65,341.32),(359.67,333.60)],33.66),
      ([(365.7,325.35),(378.14,321.05),(382.75,325.88),(371.9,331.03)],33.44),
      ([(437.5,352.35),(449.40,350.10),(447.3,341.98),(435.25,344.70)],33.77),
      ([(432.0,333.85),(438.55,329.23),(445.7,333.96),(439.12,338.0)],33.57),
    ]
    for zone,z in tiers:
        caps.solid(zone,33.064,z-.054,"shell")
        caps.solid(zone,z-.054,z+.12,"roof_light")
        # Tile bands in the aerial image end independently at each zone.
        edge=Centerline(zone+[zone[0]])
        roof_trim(caps,tiles,edge,0,edge.length,z+.069,1.12,.51)

    for key,px,py,a,base in [("nw",375.6,346.3,.56,33.095),("ne",430.21,350.35,-.29,33.095),
                             ("sw",369.15,334.68,.45,33.095),("se",440.9,340.54,-.65,33.095)]:
        shift=base-33.095
        for dy in (-1.9,.4,2.5):
            for dx in (-1.6,.15,1.90):
                x,y=px+dx,py+dy
                equipment.box(x,y,base,1.52,1.46,.21,"rock",a)
                equipment.box(x,y,33.305+shift,1.20,1.24,.79,"metal",a)
                equipment.upright(x,y,34.096+shift,.43,.06,"dark",12)
                for du in (-.32,-.16,0,.16,.32):
                    equipment.box(x+du,y,34.15+shift,.043,.71,.047,"metal",a)
        equipment.box(px-2.45,py+.35,base,.86,6.85,.48,"metal",a)
        equipment.upright(px+3.35,py+.79,base,.28,1.48,"metal",12)
        equipment.upright(px+3.35,py+.79,34.56+shift,.38,.1,"metal",12)
    model.issue("roof-upstand-eaves","北折脊收边及坡檐",caps,"roof","roof",["ROOF","ESRI"],"photo_estimated")
    model.issue("roof-upstand-tile-lines","折脊瓦排",tiles,"roof","roof",["ROOF"],"photo_estimated")
    model.issue("roof-plant-clusters","四处分组屋面设备与底座",equipment,"equipment","roof",
                ["ROOF","ESRI","VENT26"],"photo_estimated")

    south_wall_parts=[]
    ss=CLOSURE_L5
    for i in range(11):
        a,b=i*ss.length/11,(i+1)*ss.length/11
        opening=hole("terrace-door" if i in (2,8) else "terrace-window",a+.31,b-.31,
                     29.42 if i in (2,8) else 30.14,32.45,door=i in (2,8),slits=4)
        south_wall_parts.append((a,b,29.40,32.83,"shell",[opening],False))
    facade_run(model,"fifth-south",ss,(["ROOF","ESRI","ROOMS"],"五层退台及露台门",
                                   south_wall_parts,[],[]))
    parapet=Mesh()
    s_start,s_end=SOUTH_ARC.length*.08,SOUTH_ARC.length*.91
    parapet.strip(SOUTH_ARC.sweep(s_start,s_end,.12),SOUTH_ARC.sweep(s_start,s_end,.37),
                   30.30,30.30,.94,"stone")
    parapet.strip(SOUTH_ARC.sweep(s_start,s_end,.04),SOUTH_ARC.sweep(s_start,s_end,.44),
                   30.40,30.40,.11,"stone")
    model.issue("south-roof-terrace-parapet","南半环屋面露台女儿墙",parapet,"guardrail","roof",
                ["ROOF","ESRI"],"photo_estimated","obstacle")

    frame,glass,curb=Mesh(),Mesh(),Mesh()
    outline=Centerline(ATRIUM+[ATRIUM[0]])
    curb.strip(outline.sweep(0,outline.length,-.18,.55),
               outline.sweep(0,outline.length,.25,.55),33.65,33.65,.68,"stone")
    def top(x,y):
        return 33.70+1.18*max(.0,1-abs(y-332.5)/11.55)
    grid=[(x/2,y/2) for x in range(763,857,5) for y in range(647,686,5) if inside((x/2,y/2),ATRIUM)]
    coords,faces=triangulated([ATRIUM],extra=grid)
    glass.add([(x,y,top(x,y)) for x,y in coords],faces,"skylight")
    for x in [380.6+i*2.42 for i in range(20)]:
        pts=[(x,322.0+j*.38) for j in range(56) if inside((x,322.0+j*.38),ATRIUM)]
        for p,q in pairwise(pts):
            frame.tube((*p,top(*p)-.045),(*q,top(*q)-.045),.091,"skylight_frame",6)
    for y in [322.45+i*1.86 for i in range(12)]:
        pts=[(379.5+j*.42,y) for j in range(120) if inside((379.5+j*.42,y),ATRIUM)]
        for p,q in pairwise(pts):
            frame.tube((*p,top(*p)-.074),(*q,top(*q)-.074),.081,"skylight_frame",6)
    for p,q in pairwise(ATRIUM+[ATRIUM[0]]):
        frame.tube((*p,top(*p)-.12),(*q,top(*q)-.12),.19,"skylight_frame",9)
    model.issue("atrium-skylight-glass","中庭扇叶形采光顶板",glass,"roof","roof",["ROOF","ATRIUM"],"photo_estimated")
    model.issue("atrium-skylight-grid","采光顶弧缘框与网格钢构",frame,"roof","roof",["ROOF","ATRIUM"],"photo_estimated")
    model.issue("atrium-skylight-curb","采光顶四周反坎、女儿板及排水边",curb,"roof","roof",
                ["ROOF","ATRIUM"],"photo_estimated")


def railing(buffer,a,b,z,has_post=True):
    buffer.edge_beam(a,b,.015,z+.122,z+.977,"rail_glass")
    buffer.tube((*a,z+1.057),(*b,z+1.057),.035,"metal",9)
    if has_post:
        buffer.upright(*a,z+.031,.024,1.022,"metal",10)
        for h in (z+.28,z+.82):
            buffer.box(*a,h,.071,.065,.042,"metal")


def atrium_edges(model):
    route=Centerline(ATRIUM+[ATRIUM[0]])
    for floor in FLOORS[2:]:
        h=LEVELS[floor]
        fascia,guard,lamps=Mesh(),Mesh(),Mesh()
        pockets=floor_landings(floor)
        boundary={}
        vertices,regions=triangulated([BASE_PLAN,CORE_HOLE,ATRIUM,*pockets],
                                     lambda xy: select_cells(xy,floor))
        for face in regions:
            p=[vertices[i] for i in face]
            if polygon_area(p)<0:
                face=tuple(reversed(face))
            for u,v in pairwise(tuple(face)+tuple(face[:1])):
                if (v,u) in boundary:
                    boundary.pop((v,u))
                else:
                    boundary[u,v]=True
        left={v:u for u,v in boundary}
        right={u:v for u,v in boundary}
        def joint(index,setback=.14):
            prev,curr,nxt=[vertices[i] for i in (left[index],index,right[index])]
            x,y=curr
            ux,uy=x-prev[0],y-prev[1]
            vx,vy=nxt[0]-x,nxt[1]-y
            un,vn=hypot(ux,uy),hypot(vx,vy)
            a,b=(-uy/un,ux/un),(-vy/vn,vx/vn)
            ratio=setback/max(.61,1+a[0]*b[0]+a[1]*b[1])
            return x+(a[0]+b[0])*ratio,y+(a[1]+b[1])*ratio
        pads=[]
        for u,v in boundary:
            a,b=vertices[u],vertices[v]
            ab=Centerline([a,b])
            if ab.length<.011:
                continue
            m=ab.at(ab.length*.5)
            # Include the actual opening boundary and the inset landing edges.
            if not (378.6<m[0]<430.0 and 321.3<m[1]<343.3):
                continue
            breaks=[0,ab.length]
            passage=[]
            for pair,lanes in ESC_LANES.items():
                if floor==pair[0] and abs(a[1]-ESC_BOTTOM_Y)<.002 and abs(b[1]-ESC_BOTTOM_Y)<.002:
                    passage.extend((lane-.91,lane+.91) for lane in lanes)
                if floor==pair[1] and abs(a[1]-ESC_TOP_Y)<.002 and abs(b[1]-ESC_TOP_Y)<.002:
                    passage.extend((lane-.91,lane+.91) for lane in lanes)
            for lo,hi in passage:
                if min(a[0],b[0])<lo<max(a[0],b[0]):
                    breaks.append(abs(lo-a[0]))
                if min(a[0],b[0])<hi<max(a[0],b[0]):
                    breaks.append(abs(hi-a[0]))
            for low,high in pairwise(sorted(set(breaks))):
                if high-low<.016:
                    continue
                mu=ab.at((low+high)*.5)[0]
                away_from_tracks=not any(lo<mu<hi for lo,hi in passage)
                # The stone cap projects in front of the structural slab. The thin
                # recess exposes a recessed solid backer, leaving distinct surfaces.
                start=abs(low)<.0002
                end=abs(high-ab.length)<.0002
                q0=joint(u,-.044) if start else ab.at(low,.044)
                q1=joint(v,-.044) if end else ab.at(high,.044)
                v0=joint(u) if start else ab.at(low,-.14)
                v1=joint(v) if end else ab.at(high,-.14)
                k0=joint(u,-.016) if start else ab.at(low,.016)
                k1=joint(v,-.016) if end else ab.at(high,.016)
                j0=joint(u,.105) if start else ab.at(low,-.105)
                j1=joint(v,.105) if end else ab.at(high,-.105)
                fascia.strip([k0,k1],[j0,j1],h-.071,h-.071,.738,"stone")
                fascia.strip([q0,q1],[v0,v1],h-.027,h-.027,.218,"stone")
                fascia.strip([q0,q1],[v0,v1],h-.287,h-.287,.432,"casework")
                fascia.strip([q0,q1],[v0,v1],h-.752,h-.752,.043,"frame")
                lamps.strip([q0,q1],[v0,v1],h-.795,h-.795,.038,"opal")
                if away_from_tracks:
                    pads.append((v0,v1))
        supports=[]
        for a,b in pads:
            post=not any(hypot(a[0]-x,a[1]-y)<.98 for x,y in supports)
            railing(guard,a,b,h,post)
            if post:
                supports.append(a)
        model.issue(f"atrium-edge-{floor}",f"{floor} 曲线板缘与水平落台实带",fascia,"detail",
                    f"level-{floor}",["ATRIUM","ADD-ESC-20","ADD-COURT-26"],"photo_estimated")
        model.issue(f"atrium-guard-{floor}",f"{floor} 栏杆按开口真实网格边界施工",guard,"guardrail",
                    f"level-{floor}",["ATRIUM","ADD-ESC-20","ADD-ESC-L3-21"],"photo_estimated","obstacle")
        model.issue(f"atrium-illumination-{floor}",f"{floor} 中庭实边灯槽",lamps,"detail",
                    f"level-{floor}",["ADD-ESC-20","ADD-L2-CAMPUS-24"],"photo_estimated")

    tile=Mesh()
    for x in [379.7+i*1.86 for i in range(27)]:
        for y in [322.0+j*1.86 for j in range(13)]:
            points=rectangle(x-.53,y-.53,x+.53,y+.53)
            if all(inside(p,ATRIUM) for p in points):
                tile.solid(points,13.448,13.456,"paver")
    tile.strip(route.sweep(0,route.length,-.36,.43),route.sweep(0,route.length,-.24,.43),
               13.456,13.456,.012,"accent")
    model.issue("atrium-square-pavers","首层连续格砖及暗色弧形地坪收边",tile,"detail","level-L1",
                ["ADD-L1-26","ADD-COURT-26","ADD-L1-20"],"photo_estimated")


def escalators(model):
    y0,y1=ESC_BOTTOM_Y,ESC_TOP_Y
    for (ground,upper),positions in ESC_LANES.items():
        low,high=LEVELS[ground],LEVELS[upper]
        for side,x in enumerate(positions,1):
            steps,sides,tails=Mesh(),Mesh(),Mesh()
            n=ceil((high-low)/.174)
            yy=lambda f:y0+(y1-y0)*f
            zz=lambda f:low+(high-low)*f
            for i in range(n):
                ya,yb=yy(i/n),yy((i+1)/n)
                top=zz((i+1)/n)
                bottom=top-max(.20,(high-low)/n+.05)
                steps.box(x,(ya+yb)/2,bottom,1.29,abs(ya-yb),top-bottom,"frame")
                for grooves in (-.46,-.34,-.22,-.11,.11,.22,.34,.46):
                    steps.box(x+grooves,(ya+yb)/2,top-.001,.016,abs(ya-yb)*.88,.011,"metal")
            sides.strip([(x-.87,y0),(x-.87,y1)],[(x+.87,y0),(x+.87,y1)],
                        [low-.17,high-.17],[low-.17,high-.17],.48,"stone")
            for sign in (-1,+1):
                a,b=(x+sign*.72,y0),(x+sign*.72,y1)
                c,e=(x+sign*.86,y0),(x+sign*.86,y1)
                sides.strip([a,b],[c,e],[low+.16,high+.16],[low+.16,high+.16],.43,"stone")
                sides.strip([a,b],[c,e],[low+.935,high+.935],[low+.935,high+.935],.77,"rail_glass")
                sides.tube((*c,low+1.002),(*e,high+1.002),.067,"frame",9)
                sides.tube((*c,low+1.002),(c[0],c[1]-.53,low+.96),.067,"frame",9)
                sides.tube((*e,high+1.002),(e[0],e[1]+.58,high+.96),.067,"frame",9)
                tails.edge_beam(a,(a[0],a[1]-.61),.125,low+.08,low+.94,"rail_glass")
                tails.edge_beam(b,(b[0],b[1]+.58),.125,high+.08,high+.94,"rail_glass")
            for end,grade,sign in [(y0,low,-1),(y1,high,1)]:
                tails.box(x,end+sign*.245,grade-.039,1.35,.47,.047,"metal")
                for j in range(3):
                    tails.box(x,end+sign*(.05+j*.058),grade+.006,1.31,.012,.006,"frame")
            model.issue(f"escalator-{ground}-{upper}-{side}-treads",f"{ground} 到 {upper} 并列踏面 {side}",
                        steps,"stair",f"level-{ground}",["ADD-ESC-20","ADD-ESC-L3-21"],"photo_estimated","support")
            model.issue(f"escalator-{ground}-{upper}-{side}-sides",f"{ground} 到 {upper} 白色梯腹及玻璃扶手 {side}",
                        sides,"guardrail",f"level-{ground}",["ADD-ESC-20","ADD-L2-CAMPUS-24"],"photo_estimated","obstacle")
            model.issue(f"escalator-{ground}-{upper}-{side}-landings",f"{ground} 到 {upper} 两端梳齿落板 {side}",
                        tails,"detail",f"level-{ground}",["ADD-ESC-20","ADD-ESC-L3-21"],"photo_estimated")

def flight(buffer, handrails,x,y0,y1,z0,z1, count, width=1.82):
    stations=[]
    side_h=1.04
    for i in range(count):
        a=y0+(y1-y0)*i/count
        b=y0+(y1-y0)*(i+1)/count
        bottom=z0+(z1-z0)*i/count
        top=z0+(z1-z0)*(i+1)/count
        buffer.box(x,(a+b)/2,bottom-.185,width,abs(b-a),top-bottom+.185,"slab")
        buffer.box(x,b-(b-a)*.10,top-.013,width,.033,.012,"accent")
        stations.append([x,(a+b)/2,top])
    d=1 if y1>y0 else -1
    for side in (-1,+1):
        xx=x+side*(width/2-.085)
        for k in range(0,count+1,4):
            yy=y0+(y1-y0)*k/count
            h=z0+(z1-z0)*k/count
            handrails.upright(xx,yy,h+.015,.033,side_h,"metal",8)
        handrails.tube((xx,y0,z0+side_h),(xx,y1,z1+side_h),.045,"frame",10)
    return stations


def stair_tower(model):
    tower_sequences=[]
    for k,(lower,upper) in enumerate(pairwise(FLOORS)):
        z0,z1=LEVELS[lower],LEVELS[upper]
        middle=(z0+z1)*.5
        count=ceil((middle-z0)/.17)
        support,rails=Mesh(),Mesh()
        start=flight(support,rails,STAIR_WEST,STAIR_FRONT,STAIR_BACK,z0,middle,count)
        finish=flight(support,rails,STAIR_EAST,STAIR_BACK,STAIR_FRONT,middle,z1,count)
        support.solid(rectangle(437.18,STAIR_BACK,442.50,343.74),middle-.24,middle,"slab")
        rails.edge_beam((437.19,343.68),(442.48,343.68),.085,middle+.93,middle+1.035,"metal")
        rails.box(439.80,339.32,z0,.23,4.48,z1-z0,"stone")
        model.issue(f"stairs-{lower}-{upper}",f"{lower} 至 {upper} 双跑楼梯踏面与平台",support,
                    "stair",f"level-{lower}",["ROOMS","VIDEO"],"inferred","support")
        model.issue(f"stairs-rail-{lower}-{upper}",f"{lower} 至 {upper} 梯段扶手和中央隔墙",rails,
                    "guardrail",f"level-{lower}",["ROOMS"],"inferred","obstacle")
        tower_sequences.append([[STAIR_WEST,336.93,z0],*start,
                     [STAIR_WEST,342.32,middle],[STAIR_EAST,342.32,middle],
                     *finish,[STAIR_EAST,336.94,z1]])
    walls=Mesh()
    frames=Mesh()
    glow=Mesh()
    for floor,z in LEVELS.items():
        high=LEVELS[FLOORS[FLOORS.index(floor)+1]]-.28 if floor!="L5" else 32.7
        for a,b in [((436.93,334.62),(436.93,343.95)),((442.75,334.62),(442.75,343.95)),
                    ((436.93,343.95),(442.75,343.95))]:
            walls.edge_beam(a,b,.23,z,high,"interior")
        front=Centerline([(436.93,334.62),(442.75,334.62)])
        inset=2.87
        outlines=arch_profile(inset-1.01,inset+1.01,z+.012,z+2.37,z+2.37)
        walls.panel(shaped_outline(0,front.length,z,high),[outlines],front,(-.11,.12),"interior")
        window(glow,frames,front,hole("hall-door",inset-1.01,inset+1.01,z+.012,z+2.37,door=True,slits=2))
        for dy in (337.8,341.1):
            frames.box(437.15,dy,z+2.36,.22,1.05,.09,"metal")
    model.issue("service-stair-core","服务楼梯间围墙与实体洞口",walls,"wall","interior-fixed",
                ["ROOMS","VIDEO"],"inferred","obstacle")
    model.issue("service-stair-doors","服务核心门框、开扇和平台照明",frames,"door","interior-fixed",
                ["ROOMS","VIDEO"],"inferred","obstacle")
    model.issue("service-stair-glazing","服务楼梯门玻璃",glow,"window","interior-fixed",
                ["ROOMS"],"inferred","obstacle")
    return tower_sequences


class Ground:
    def __init__(self,source):
        self.cells=defaultdict(list)
        self.vertices=source["vertices"]
        for ia,ib,ic in source["faces"]:
            a,b,c=[self.vertices[i] for i in (ia,ib,ic)]
            c1,c2=b[0]-a[0],b[1]-a[1]
            d1,d2=c[0]-a[0],c[1]-a[1]
            det=c1*d2-c2*d1
            if abs(det)<1.e-9:
                continue
            rec=(a,b,c,c1,c2,d1,d2,det)
            for keyx in range(int(min(a[0],b[0],c[0])//4),int(max(a[0],b[0],c[0])//4)+1):
                for keyy in range(int(min(a[1],b[1],c[1])//4),int(max(a[1],b[1],c[1])//4)+1):
                    self.cells[keyx,keyy].append(rec)

    def frozen(self,x,y):
        for a,b,c,c1,c2,d1,d2,det in self.cells[int(x//4),int(y//4)]:
            sx,sy=x-a[0],y-a[1]
            u=(sx*d2-sy*d1)/det
            v=(c1*sy-c2*sx)/det
            if u>=-1.e-7 and v>=-1.e-7 and u+v<=1.0000001:
                return a[2] + u*(b[2]-a[2]) + v*(c[2]-a[2])
        raise ValueError(f"frozen terrain unavailable at ({x:.3f},{y:.3f})")

    @staticmethod
    def smooth(value):
        value=min(1,max(0,value))
        return value*value*(3-2*value)

    def shown(self,x,y):
        base=self.frozen(x,y)
        center_gate=365.4-.0124*(x-402)**2
        distance=max(0,abs(x-402)-17,abs(y-center_gate-6.75)-3.75)
        north_weight=(1-self.smooth(distance/14.75))
        north_target=11.70 + min(.09,max(-.18,(center_gate+9.0-y)*.026))
        floor=base + (north_target-base)*north_weight
        # Shear the southern hardscape to the observed low stair base without flattening the roads.
        south_distance=hypot(max(0,abs(x-404)-10),max(0,abs(y-300.0)-2.18))
        south_weight=1-self.smooth(south_distance/10.9)
        south_target=12.99+.006*(404-x)+.020*(300.0-y)
        return floor+(south_target-floor)*south_weight


def site(model, frozen, south_station):
    terrain=Ground(frozen)
    path_s=[SOUTH_ARC.at(south_station,offset) for offset in (-4.1,-2.34,-2.05,-1.66,-1.27,-.47,.48,2.78)]
    service_d=EAST.length*.43+2.225
    east_origin=EAST.at(service_d,-4.20)
    east_grade=terrain.shown(*east_origin)
    entry_xy=[
      (NORTH_AXIS,388.0),(NORTH_AXIS,382.3),(NORTH_AXIS,377.0),(NORTH_AXIS,374.3),
      *path_s[:2],east_origin,
    ]
    contacts={
        "north-step-base":entry_xy[3],"west-wall-foot":(347.7,328.3),
        "east-wall-foot":(457.1,337.8),"south-wall-foot":(390.9,299.3),
        "north-west-foot":(371.1,354.9),"north-east-foot":(451.0,354.1),"east-service-approach":east_origin,
    }
    # This local display surface is joined to the original triangulation through a buffer.
    x0,y0,x1,y1=329.2,282.2,472.0,391.5
    boundary=rectangle(x0,y0,x1,y1)
    grids=[(x0+1.60*i,y0+1.60*j) for i in range(1,int((x1-x0)/1.60)+1)
           for j in range(1,int((y1-y0)/1.60)+1) if not inside((x0+1.60*i,y0+1.60*j),BASE_PLAN)]
    border_points = [(x0+i*(x1-x0)/87,y) for i in range(1,87) for y in (y0,y1)]
    border_points.extend((x,y0+j*(y1-y0)/68) for j in range(1,68) for x in (x0,x1))
    explicit=[p for p in [*entry_xy,*contacts.values()] if not inside(p,BASE_PLAN)]
    north_paving=[(339.0,339.0),(355.7,349.4),(369.2,358.8),(377.5,370.9),
                  (378.7,389.7),(469.5,381.1),(469.3,351.2),(458.0,329.8),
                  (445.5,314.1),(438.0,322.0),(420.0,336.1),(384.0,329.1),(354.5,321.8)]
    south_paving=[*SOUTH_ARC.sweep(0,SOUTH_ARC.length,-6.5,.94),
                  *SOUTH_ARC.sweep(SOUTH_ARC.length,0,.27,.94)]
    def densify(outer, pitch=1.58):
        sampled=[]
        for a,b in pairwise(outer+[outer[0]]):
            pieces=max(1,ceil(hypot(b[0]-a[0],b[1]-a[1])/pitch))
            sampled.extend((a[0]+(b[0]-a[0])*i/pieces,a[1]+(b[1]-a[1])*i/pieces)
                           for i in range(pieces))
        return sampled
    north_paving=densify(north_paving)
    south_paving=densify(south_paving)
    seams=[]
    joint_x=[339.50+131.0*i/85 for i in range(86)]
    for j in range(13):
        y=360.53+j*1.72
        for dy in (-.017,.017):
            seams.extend(((a,y+dy),(b,y+dy)) for a,b in pairwise(joint_x))
    def ground_cell(p):
        return inside(p,boundary) and not inside(p,BASE_PLAN)
    points,triangles=triangulated([boundary,BASE_PLAN,north_paving,south_paving],
                                  inclusion=ground_cell,extra=[*grids,*border_points,*explicit],
                                  cuts=seams)
    changed, diffs = Mesh(), []
    data=[]
    for x,y in points:
        before=terrain.frozen(x,y)
        after=terrain.shown(x,y)
        data.append((x,y,after))
        diffs.append(after-before)
    changed.add(data,triangles,"site",smooth=True)
    for i,face in enumerate(triangles):
        xy=tuple(sum(points[idx][k] for idx in face)/3 for k in (0,1))
        if inside(xy,north_paving) or inside(xy,south_paving):
            j=(xy[1]-360.53)/1.72
            at_seam=xy[0]>339.5 and 360.50<xy[1]<381.20 and abs(j-round(j))<.011
            changed.materials[i]="paving_joint" if at_seam else "paver"

    side_steps,side_rails=Mesh(),Mesh()
    side_depth=.292
    count=9
    rise=(13.45-east_grade)/count
    start=-1.24-count*side_depth
    east_run=[[*east_origin,east_grade]]
    for j in range(count):
        a,b=start+j*side_depth,start+(j+1)*side_depth
        top=east_grade+(j+1)*rise
        ll=EAST.sweep(service_d-1.14,service_d+1.14,a,.48)
        rr=EAST.sweep(service_d-1.14,service_d+1.14,b,.48)
        side_steps.strip(ll,rr,top,top,.28,"stone")
        east_run.append([*EAST.at(service_d,(a+b)/2),top])
    ll=EAST.sweep(service_d-1.14,service_d+1.14,-1.24,.48)
    rr=EAST.sweep(service_d-1.14,service_d+1.14,.005,.48)
    side_steps.strip(ll,rr,13.45,13.45,.24,"stone")
    for u in (service_d-1.08,service_d+1.08):
        a,b=EAST.at(u,start),EAST.at(u,-1.24)
        side_rails.tube((*a,east_grade+1.05),(*b,14.45),.041,"metal",9)
        for t in (0,.33,.66,1):
            xy=(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t)
            h=east_grade+(13.45-east_grade)*t
            side_rails.upright(*xy,h+.08,.031,1.0,"metal",8)
    east_run.extend([[*EAST.at(service_d,-1.03),13.45],[*EAST.at(service_d,-.36),13.45],
                     [*EAST.at(service_d,1.55),13.45]])
    model.issue("east-stair-service","东巷服务门直梯与外平台",side_steps,"stair","site",
                ["N","ROOF","SITE"],"inferred","support")
    model.issue("east-stair-handrails","东巷服务外梯护栏",side_rails,"guardrail","site",
                ["N","SITE"],"inferred","obstacle")
    model.paths.append({"id":"east-lane-to-service-L1","level":"L1",
                        "points":east_run,"clearance_m":.24})
    model.issue("site-local-adjustment","冻土地面接续、北广场和南入口局部显示调整",changed,"site","site",
                ["SITE","MAP","S","N"],"inferred","support")
    fill=cut=0.0
    for face in triangles:
        a,b,c=[points[i] for i in face]
        area=abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))*.5
        signed=area*sum(diffs[i] for i in face)/3
        if signed>=0:
            fill+=signed
        else:
            cut-=signed
    for label,xy in contacts.items():
        z=terrain.shown(*xy)
        model.contacts.append({"id":label,"xyz":[*xy,z],"frozen_z_m":terrain.frozen(*xy)})
    model.contacts.extend([
      {"id":"north-middle-threshold","xyz":[NORTH_AXIS,368.0,13.45]},
      {"id":"south-door-ledge","xyz":[*path_s[5],13.45]},
    ])
    pads=Mesh()
    for x,y in [(388.0,372.42),(413.35,371.95),(388.3,376.7),(416.35,376.3)]:
        y = y if not inside((x,y),BASE_PLAN) else y+2.0
        grade=terrain.shown(x,y)
        pads.box(x,y,grade-.015,.45,.45,.065,"stone")
        pads.box(x,y,grade+.04,.24,.24,.86,"stone")
    model.issue("site-north-plaza-bollards","北广场近台阶限行矮柱",pads,"site","site",["N","SITE"],"inferred")
    return terrain,entry_xy,path_s,{"fill_m3_estimate":round(fill,3),"cut_m3_estimate":round(cut,3),
                                 "minimum_delta_m":round(min(diffs),3),"maximum_delta_m":round(max(diffs),3),
                                 "bounds_xy_m":[x0,y0,x1,y1]}


def structure(model,frozen):
    floor_and_roof(model)
    lead_steps=north_entry(model)
    south_station=south_entry(model)
    end_wing(model,"east",EAST,1.68,[
        (0,.18,"window",32.43),(.18,.43,"window",32.43),(.43,.64,"service",29.15),
        (.64,.84,"window",29.15),(.84,1,"blind",27.90)])
    end_wing(model,"west",WEST,1.70,[
        (0,.195,"window",29.16),(.195,.36,"window",28.18),(.36,.61,"blind",27.65),
        (.61,.815,"window",30.18),(.815,1,"window",32.06)])
    atrium_edges(model)
    escalators(model)
    stairs=stair_tower(model)
    return lead_steps,stairs,site(model,frozen,south_station)


