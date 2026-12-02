"""屋面分段、两条室内楼梯、半地下台阶和连续院地。"""

from mathutils import Vector
import math

from metric_geometry import Face, MeshBuffer, basic_rails
from residence_dimensions import (BASE, CELLAR, CELLAR_STAIR, CELLAR_TREADS, DOOR_X, EAST, EAVE, L0, L1,
                                  L2, MAIN_STAIR, NORTH, OUTLINE, PORCH_FOOT, PORCH_N, RIDGE, SOUTH, SPIRAL,
                                  STATUE, WEST_ANNEX, WEST_MAIN)
from residence_structure import door, emit_wall, shaped_opening


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def roof_panel(mesh, edge_start, edge_end, ridge_end, ridge_start, material="roof", tiling=True,
               aligned_rows=None, edge_caps=True):
    A, B, C, D = map(Vector, (edge_start, edge_end, ridge_end, ridge_start))
    points = [A, B, C, D]
    underside = [v - Vector((0, 0, .097)) for v in points]
    mesh.add([*points, *underside], ((0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)), material)
    if not tiling:
        return
    along = aligned_rows or max(2, round((B-A).length/.294))
    path = max((D-A).length, (C-B).length)
    count = max(3, round(path/.48))
    for i in range(along):
        t = (i+.5)/along
        bottom = A.lerp(B,t)
        upper = D.lerp(C,t)
        vec = upper - bottom
        if vec.length < 1e-5:
            continue
        v = vec.normalized()
        offset = Vector((0,0,.042))
        width = min(.082, (B-A).length/along*.35)
        for j in range(count):
            p=bottom.lerp(upper,j/count)+offset
            q=bottom.lerp(upper,min(1.0,(j+.989)/count))+offset
            mesh.tube([p-v*.012,p+(q-p)*.36,q], [width*.92,width,width*.89], "tile" if (j+2*i)%7 else "ridge", n=10)
            if j==0 and edge_caps:
                mesh.tube([p-v*.041,p-v*.014], [width*.90,width*.93], "ridge", n=14)
    if edge_caps:
        for t in (.023, .064):
            mesh.tube([A.lerp(D,t)-Vector((0,0,.053)), B.lerp(C,t)-Vector((0,0,.053))], .031, "post", n=9)


def roof(builder):
    west, east = WEST_MAIN-.49,EAST+.63
    south,north = SOUTH-.59,NORTH+.59
    zw=EAVE+.041
    under = [(west,south,zw),(east,south,zw),(east,north,zw),(west,north,zw)]
    fold = [(WEST_MAIN+1.290,-3.92,EAVE+.63),(EAST-1.33,-3.92,EAVE+.63),
            (EAST-1.33,3.94,EAVE+.63),(WEST_MAIN+1.29,3.94,EAVE+.63)]
    core = MeshBuffer()
    row_match = round((fold[1][0]-fold[0][0])/.283)
    for i in range(4):
        n = (i+1)%4
        roof_panel(core,under[i],under[n],fold[n],fold[i],aligned_rows=row_match if i%2==0 else None)
    ridge_left = (fold[0][0], .13, RIDGE)
    ridge_right = (fold[1][0], .13, RIDGE)
    roof_panel(core,fold[0],fold[1],ridge_right,ridge_left,aligned_rows=row_match,edge_caps=False)
    roof_panel(core,fold[2],fold[3],ridge_left,ridge_right,aligned_rows=row_match,edge_caps=False)
    builder.emit("ROOF-MAIN","主屋面·瓦垄、上下坡折与短端歇山",core,"roof",("CY-01","CY-02","CY-03","CY-04"),
                 "photo_estimated",group="屋面")
    pediments = MeshBuffer()
    for a,b,c,n in ((fold[1],fold[2],ridge_right,1),(fold[3],fold[0],ridge_left,-1)):
        plane = Face(a[:2],b[:2])
        center = (c[1]-a[1])*plane.u[1]
        plane.prism(pediments,[(0.,a[2]-.081),(plane.length,b[2]-.081),(center,c[2]-.034)],-.048,.198,"post")
        for i in range(19):
            alpha=(i+.5)/19
            z=a[2]+.05+(c[2]-a[2]-.11)*alpha
            width=plane.length*(1.-alpha)*.488
            plane.band(pediments,max(.012,center-width),min(plane.length-.012,center+width),z,z+.023,-.066,-.039,"roof")
        for q in (a,b):
            pediments.tube([q,c],.079,"post",n=12)
    builder.emit("EAST-WEST-GABLES","短端山花·斜边、雨护与横格",pediments,"roof_detail",("CY-03","CY-04","CY-15"),
                 "photo_estimated",group="屋面")

    crest=MeshBuffer()
    ridge_z = RIDGE+.048
    crest.box(ridge_left[0]-.074,ridge_right[0]+.074,.038,.224,ridge_z-.045,ridge_z+.076,"ridge")
    crest.tube([(ridge_left[0]-.14,.13,ridge_z+.095),(ridge_right[0]+.14,.13,ridge_z+.095)], .085,"tile",n=14)
    for sign, p in ((-1, ridge_left),(1,ridge_right)):
        profile=[(p[0]+sign*a,.13,p[2]+b) for a,b in ((-.18,.025),(.02,.067),(.165,.103),(.32,.158),(.45,.281))]
        crest.tube(profile,[.080,.075,.062,.049,.015],"ridge",n=14)
    for a,b in zip(under,under[1:]+under[:1]):
        crest.tube([(a[0],a[1],a[2]-.094),(b[0],b[1],b[2]-.094)],.038,"post",n=10)
        n=max(3,int(math.dist(a,b)/.38))
        for i in range(n):
            p=lerp(a,b,(i+.5)/n)
            q=(p[0]+(.41 if abs(a[0]-b[0])<.1 and p[0]<0 else
                     -.41 if abs(a[0]-b[0])<.1 else 0.),
                     p[1]+(.47 if abs(a[1]-b[1])<.1 and p[1]<0 else
                           -.47 if abs(a[1]-b[1])<.1 else 0.),p[2]+.024)
            crest.tube([(p[0],p[1],p[2]-.143),q], .058, "post", n=6)
    builder.emit("ROOF-RIDGE-RAFTERS","主脊、灰脊饰与外露椽子",crest,"roof_detail",("CY-01","CY-03","CY-04"),
                 "photo_estimated",group="屋面")

    chimney=MeshBuffer()
    for i,(x,y,z_top) in enumerate(((EAST-1.87,-.72,RIDGE+.68),(WEST_MAIN+1.72,2.06,RIDGE+.46))):
        a,b=x-.34,x+.34
        low,high=y-.29,y+.29
        chimney.box(a,b,low,high,EAVE+.194,z_top-.185,"mortar")
        for p,q in (((a,low),(b,low)),((b,low),(b,high)),((b,high),(a,high)),((a,high),(a,low))):
            Face(p,q).bricks(chimney,EAVE+.215,z_top-.185,[],brick_h=.072,brick_w=.244)
        chimney.box(a-.062,b+.062,low-.056,high+.053,z_top-.227,z_top-.127,"alt")
        for x0,x1 in ((a-.028,a+.104),(b-.108,b+.028)):
            chimney.box(x0,x1,low-.049,high+.050,z_top-.127,z_top-.038,"brick")
        chimney.box(a-.077,b+.077,low-.073,high+.073,z_top-.037,z_top+.028,"stone_dark")
    builder.emit("ROOF-CHIMNEYS","山墙错位的砖烟囱与分层压顶",chimney,"roof_detail",("CY-03","CY-04","CY-15"),
                 "photo_estimated",group="屋面")

    wing=MeshBuffer()
    h=EAVE-.023
    a,b=WEST_ANNEX-.48,WEST_MAIN+.56
    s,n=OUTLINE[3][1]-.46,OUTLINE[4][1]+.49
    eaves=[(a,s,h),(b,s,h),(b,n,h),(a,n,h)]
    upper=[(a+.72,s+.80,h+.48),(b+.19,s+.80,h+.60),(b+.19,n-.80,h+.60),(a+.72,n-.80,h+.48)]
    for i in range(4):
        j=(i+1)%4
        roof_panel(wing,eaves[i],eaves[j],upper[j],upper[i])
    roof_panel(wing,upper[0],upper[1],upper[2],upper[3])
    builder.emit("ROOF-WEST-WING","西侧附跨接主屋屋面",wing,"roof",("CY-03","CY-15"),"photo_estimated",group="屋面")
    awning=MeshBuffer()
    low_y,high_y=1.15,3.07
    roof_panel(awning,(WEST_ANNEX-1.02,low_y,L1+2.29),(WEST_ANNEX-1.02,high_y,L1+2.29),
               (WEST_ANNEX-.016,high_y,L1+2.53),(WEST_ANNEX-.016,low_y,L1+2.53),tiling=False)
    for y in (low_y+.06,high_y-.067):
        awning.tube([(WEST_ANNEX-.030,y,L1+1.82),(WEST_ANNEX-.897,y,L1+2.23)],.028,"post",n=8)
    builder.emit("WEST-SIDE-COVER","西便门·挑檐及斜向支件",awning,"porch",("CY-03","CY-15"),"inferred",group="外壳")


def stairs(builder, site):
    x0,y0,x1,y1=MAIN_STAIR
    height=L2-L1
    rise=height/20
    cy0,cy1=3.65,5.005
    tread=.338
    landing_edge=x1-.050-10*tread
    mesh=MeshBuffer()
    step_lines=[(x1+.385,cy0,L1),(x1+.135,cy0,L1)]
    for j in range(10):
        x=x1-.051-j*tread
        z=L1+(j+1)*rise
        mesh.box(x-tread,x+.018,cy0-.616,cy0+.617,z-.183,z,"post")
        mesh.tube([(x+.015,cy0-.613,z-.013),(x+.015,cy0+.609,z-.014)],.014,"frame",n=9)
        step_lines.append((x-tread*.48,cy0,z))
    mid=L1+height*.5
    mesh.box(x0+.015,landing_edge+.004,cy0-.616,cy1+.616,mid-.189,mid,"floor")
    step_lines.extend([(x0+.41,cy0,mid),(x0+.41,cy1,mid),(landing_edge+.002,cy1,mid)])
    for j in range(10):
        x=landing_edge+j*tread
        z=mid+(j+1)*rise
        mesh.box(x-.010,x+tread+.012,cy1-.617,cy1+.618,z-.185,z,"post")
        mesh.tube([(x-.012,cy1-.612,z-.013),(x-.012,cy1+.610,z-.013)],.014,"frame",n=9)
        step_lines.append((x+tread*.52,cy1,z))
    # A narrow joist-backed top nosing closes the perimeter of the measured upper opening.
    mesh.box(x1-.088,x1+.105,cy1-.615,cy1+.62,L2-.193,L2,"post")
    step_lines.extend([(x1-.006,cy1,L2),(x1+.263,cy1,L2),(x1+.76,cy1,L2)])
    builder.emit("STAIR-PRIMARY-TREADS","北门木楼梯·两跑、实踏和转向平台",mesh,"stair",("CY-03","CY-13"),
                 "photo_estimated","L1",walk="support",group="楼梯")
    detail=MeshBuffer()
    for run, cy, z0 in ((0,cy0,L1),(1,cy1,mid)):
        boundary=cy+.592 if run==0 else cy-.596
        xmin,xmax=landing_edge,x1-.03
        sign=-1 if run==0 else 1
        a=xmax if run==0 else xmin
        zbase=z0+rise*.39
        rail = [(a+sign*j*tread,boundary,zbase+j*rise+.883) for j in range(11)]
        detail.tube(rail,.039,"frame",n=12)
        for j in range(21):
            d=j/2
            x=a+sign*d*tread
            z=zbase+d*rise
            detail.box(x-.021,x+.020,boundary-.020,boundary+.020,z-.049,z+.862,"post")
        for boundary2 in (cy-.617,cy+.617):
            detail.tube([(a,boundary2,z0+.016),(a+sign*tread*10,boundary2,z0+rise*10)], .069,"frame",n=6)
        detail.box(a-.067,a+.067,boundary-.061,boundary+.073,z0,z0+.99,"frame")
        detail.box(a-.092,a+.092,boundary-.088,boundary+.097,z0+.953,z0+1.001,"post")
    basic_rails(detail,(x0+.03,cy0-.574),(x0+.03,cy1+.580),mid,.888,.135)
    basic_rails(detail,(x0+.04,y0-.01),(x1-.029,y0-.01),L2,.914,.13)
    basic_rails(detail,(x0+.032,y0),(x0+.032,y1),L2,.914,.13)
    builder.emit("STAIR-PRIMARY-RAILS","木梯·方帽柱、梯梁、雕花栏杆",detail,"rail",("CY-03","CY-13"),
                 "photo_estimated","L1",walk="obstacle",group="楼梯")
    builder.path("primary-wooden-flight","L2",step_lines,.155)

    sx,sy,r=SPIRAL
    turn_count=22
    start=-math.pi/2
    step_turn=-1.5*math.pi/turn_count
    z_step=height/turn_count
    steps=MeshBuffer()
    bal=MeshBuffer()
    ring=[]
    secondary=[(sx, sy-1.33, L1),(sx,sy-1.112,L1)]
    for i in range(turn_count):
        a=start+step_turn*i
        b=a+step_turn
        z=L1+(i+1)*z_step
        profile=[(sx+rad*math.cos(t),sy+rad*math.sin(t))
                 for rad, values in ((r,[a+(b-a)*j/5 for j in range(6)]),
                                      (.109,[b+(a-b)*j/5 for j in range(6)])) for t in values]
        steps.prism(profile,z-.127,z,"post")
        t=(a+b)/2
        secondary.append((sx+r*.748*math.cos(t),sy+r*.748*math.sin(t),z))
        rx,ry=sx+(r-.051)*math.cos(t),sy+(r-.051)*math.sin(t)
        if 0 < i < turn_count-1:
            bal.tube([(rx,ry,z-.040),(rx,ry,z+.894)],.022,"iron",n=10)
            ring.append((rx,ry,z+.896))
    steps.box(sx+r-.061,sx+1.406,sy-.35,sy+.30,L2-.152,L2,"post")
    steps.circle(sx,sy,L1-.011,L2+1.017,.080,"iron",n=24)
    bal.tube(ring,.031,"frame",n=12)
    bal.tube([(sx+r-.078,sy+.271,L2+.9),(sx+1.44,sy+.271,L2+.9)],.030,"frame",n=12)
    secondary.extend([(sx+r+.033,sy-.026,L2),(sx+1.382,sy-.026,L2),(sx+1.61,sy-.026,L2)])
    builder.emit("STAIR-SECONDARY-TREADS","西次楼梯·回转梯及实楼板支承",steps,"stair",("CY-03","CY-15"),
                 "inferred","L1",walk="support",group="楼梯")
    builder.emit("STAIR-SECONDARY-RAILS","西次梯·防护栏与连续扶手",bal,"rail",("CY-03",),
                 "inferred","L1",walk="obstacle",group="楼梯")
    builder.path("secondary-spiral-flight","L2",secondary,.086)

    trench=MeshBuffer()
    walls=MeshBuffer()
    a,lo,b,hi=CELLAR_STAIR
    y=(lo+hi)/2
    upper=site["cellar_head_z_m"]
    # Generate contiguous risers from grade into the excavated western stair well.
    dz=(upper-L0)/CELLAR_TREADS
    dx=(b-a-.65)/CELLAR_TREADS
    cellar_path=[tuple(s["xyz"]) for s in reversed(site["cellar_approach"])]
    stair_start=a+.079
    trench.box(a-.05,stair_start+.024,lo,hi,upper-.162,upper,"stone_light")
    for i in range(CELLAR_TREADS):
        x=stair_start+i*dx
        z=upper-(i+1)*dz
        trench.box(x,x+dx+.016,lo+.04,hi-.04,z-.286,z,"stone_light")
        cellar_path.append((x+dx*.5,y,z))
    trench.box(stair_start+CELLAR_TREADS*dx-.024,b+.372,lo+.04,hi-.04,L0-.22,L0,"stone")
    cellar_path.extend([(b-.124,y,L0),(b+.259,y,L0),(b+1.645,y,L0)])
    for q in (lo,hi):
        walls.box(a+.088,b+.071,q-.055,q+.070,L0-.111,upper+.12,"stone")
        walls.box(a+.088,b+.081,q-.100,q+.103,upper+.079,upper+.153,"stone_light")
        if q == lo:
            basic_rails(walls,(a+.162,q-.029),(b-.051,q-.029),upper,.85,.187)
    builder.emit("B1-OUTSIDE-STAIR","西侧半地下室·原位推定外阶",trench,"stair",("CY-03","CY-05"),"inferred","B1",
                 walk="support",group="楼梯")
    builder.emit("B1-STAIR-RETURNS","外阶挡土侧壁和扶手",walls,"site",("CY-03","CY-05"),"inferred","B1",
                 walk="obstacle",group="楼梯")
    p0,q0,p1,q1=CELLAR
    basement=MeshBuffer()
    for x0,x1,y0,y1 in ((p0,p1,q0-.15,q0+.01),(p0,p1,q1-.02,q1+.168),(p1-.07,p1+.13,q0,q1)):
        basement.box(x0,x1,y0,y1,L0,L1-.212,"mortar")
    opening=Face((p0,q1),(p0,q0))
    h=door("B1-door",opening,(p0,(lo+hi)/2),L0,1.15,2.01,1)
    emit_wall(builder,"WEST-CELLAR-WALL","半地下储藏间入口墙",opening,L0,L1-.216,.16,[h],("CY-03","CY-05"),"B1")
    builder.emit("B1-CELLAR-WALLS","半地下室砌体与顶承",basement,"wall",("CY-05",),"inferred","B1",walk="obstacle",
                 group="B1 地下室")
    builder.path("cellar-steps-to-store","B1",cellar_path,.148)


def grounds(builder, site):
    m=MeshBuffer()
    palette={"lawn":"site","paving":"edge","cement":"ivory"}
    raw=site["terrain"]
    m.vertices=raw["vertices"]
    m.faces=raw["faces"]
    m.colors=[palette[m] for m in raw["surface"]]
    m.smooths=[True] * len(raw["surface"])
    builder.emit("SITE-SURFACE","院地·白路东西端、草坡和铺面统一网",m,"site",("CY-01","CY-03","CY-08",
                 "V01/校园显示地形"),"photo_estimated",walk="support",group="庭院接地")
    for key, txt in (("east_route","white-walk-east"),("west_route","white-walk-west"),("monument_route","court-monument-route")):
        builder.path(txt,"L1",[tuple(r["xyz"]) for r in site[key]],.25)

    paved=MeshBuffer()
    for i,(x,y,z) in enumerate(site["statue_pavers"]):
        paved.cushion(x+.092,y+.097,z-.009,z+.007,.189,.207,.013,"walk" if i%6 else "stone_light")
    builder.emit("NORTH-COURT-PAVERS","铜像广场实铺格块",paved,"site_detail",("CY-01","CY-03","CY-08"),
                 "photo_estimated",walk="support",group="庭院接地")
    marker=MeshBuffer()
    for x,y,z in [(row["xyz"][0],row["xyz"][1]-.985,row["xyz"][2]) for row in
                  (site["east_route"][4],site["east_route"][12],site["east_route"][21],site["west_route"][8],site["west_route"][20])]:
        marker.box(x-.084,x+.084,y-.085,y+.082,z-.18,z+.050,"stone_dark")
        marker.box(x-.060,x+.061,y-.061,y+.064,z+.033,z+.375,"frame")
        marker.box(x-.055,x+.058,y-.056,y+.058,z+.21,z+.328,"glass_light")
        marker.box(x-.082,x+.083,y-.080,y+.081,z+.355,z+.390,"post")
    builder.emit("PATH-LIGHTS","低杆灯、玻璃面与贴地脚座",marker,"equipment",("CY-01","CY-03"),"photo_estimated",group="庭院接地")


def detached(builder, site):
    ground=site["loose_annex_grade_m"]
    fz=ground+.139
    west,east=-17.95,-12.48
    south,north=-8.2,-6.04
    z=fz+2.21
    floor=MeshBuffer()
    floor.box(west,east,south,north,ground-.08,fz,"stone")
    builder.emit("ANNEX-SLAB","两格西外低屋完成面",floor,"floor",("CY-03","CY-05"),"inferred","L1",walk="support",
                 group="西外辅助低屋")
    options=[(Face((west,south),(east,south)),[]),(Face((east,south),(east,north)),[]),
             (Face((east,north),(west,north)),["doors"]),(Face((west,north),(west,south)),[]),
             (Face((-15.23,south),(-15.23,north)),[])]
    for i,(face,open_list) in enumerate(options):
        openings=([door("low-shed-door",face,s,fz,1.012,1.95,1) for s in (1.30,4.03)]
                  if open_list else [])
        if not open_list and i in {1,3}:
            openings=[shaped_opening("shed-vent",face,face.length*.54,fz,.58,.37,1.42,.0,"vent")]
        emit_wall(builder,f"LOOSE-ANNEX-WALL-{i}",f"西外低屋·砌体 {i+1}",face,fz,z,.17,openings,
                  ("CY-03","CY-05"),"L1",i!=4)
    shed=MeshBuffer()
    yy=(south+north)*.5
    roof_panel(shed,(west-.19,south-.27,z),(east+.22,south-.27,z),(east+.22,yy,z+.67),(west-.19,yy,z+.67))
    roof_panel(shed,(east+.22,north+.26,z),(west-.19,north+.26,z),(west-.19,yy,z+.67),(east+.22,yy,z+.67))
    builder.emit("LOOSE-ANNEX-ROOF","西外低屋·独立瓦屋顶",shed,"roof",("CY-02","CY-03","CY-05"),"inferred",
                 group="屋面")
    entries=MeshBuffer()
    for j,x in enumerate((east-1.30,east-4.03)):
        entries.box(x-.556,x+.557,north-.064,north+.563,ground-.081,ground+.064,"stone")
        entries.box(x-.525,x+.521,north-.081,north+.282,ground-.077,fz,"stone_light")
        builder.path(f"detached-annex-{j+1}","L1",[(x,north+.438,ground+.064),(x,north+.152,fz),
                                                    (x,north-.142,fz),(x,north-.838,fz)],.146)
    builder.emit("LOOSE-ANNEX-STEPS","两格低屋踏步与门道找地",entries,"stair",("CY-03","CY-05"),"inferred","L1",
                 walk="support",group="西外辅助低屋")
