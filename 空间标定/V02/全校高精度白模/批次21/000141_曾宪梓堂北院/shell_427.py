"""427-specific envelope, portico, roof and closable end-wing candidates."""
from __future__ import annotations

from math import atan2, cos, pi, sin, sqrt
from mathutils import Vector

from geom_427 import lettering, tube, wall, wall_coords, wall_prism


WIDTH = 51.33375
DEPTH = 16.65
FRONT_PHOTO = ["427-FRONT2022", "427-FRONT2024", "427-FRONT2019"]
ROOF_IMAGES = ["427-AIR2024", "427-ESRI", "427-GOOGLE", "427-FRONT2022"]
SITED_WALL = ["427-PLAN2022"]
ANNEX_EVIDENCE = ["427-PLAN2022", "427-PLAN2019", "427-ESRI"]


def installed_window(model, tag, a,b, window, level, refs, state, n=None, divisions=3, sill=True, col=None, side_opening=False):
    left,right,bottom,top = window
    if n is None:
        n = .052 if side_opening else .091
    at = {"level":level,"state":state,"refs":refs,"col":col}
    ext=.185
    stile=.060
    wall_prism(model,tag+".jamb-L",a,b,left,left+stile,n-.042,n+.042,bottom,top,"window","metal",**at)
    wall_prism(model,tag+".jamb-R",a,b,right-stile,right,n-.042,n+.042,bottom,top,"window","metal",**at)
    wall_prism(model,tag+".head",a,b,left+stile,right-stile,n-.042,n+.042,top-stile,top,"window","metal",**at)
    wall_prism(model,tag+".lower",a,b,left+stile,right-stile,n-.042,n+.042,bottom,bottom+stile,"window","metal",**at)
    wall_prism(model,tag+".glass",a,b,left+stile,right-stile,n-.014,n+.007,bottom+stile,top-stile,"window","glass",**at)
    for i in range(1,divisions):
        center=left+(right-left)*i/divisions
        wall_prism(model,f"{tag}.mullion-{i}",a,b,center-.019,center+.019,n+.008,n+.062,bottom+stile,top-stile,
                   "window","metal",**at)
    if right-left>2.6:
        band=bottom+.67*(top-bottom)
        wall_prism(model,tag+".transom",a,b,left+stile,right-stile,n+.016,n+.052,band-.018,band+.018,"window","metal",**at)
    if sill:
        wall_prism(model,tag+".projecting-sill",a,b,left-.09,right+.09,ext-.02,ext+.135,bottom-.107,bottom-.003,"trim","stone",**at)
        wall_prism(model,tag+".sill-drip",a,b,left-.057,right+.057,ext+.104,ext+.15,bottom-.127,bottom-.104,"trim","joint",**at)


def entry_door(model,tag,a,b,opening,lv,refs,*,state="photo_estimated", thickness=.32, col=None, left_leaf=True):
    x0,x1,z0,z1=opening
    rim=.084
    meta={"level":lv,"refs":refs,"state":state,"col":col}
    for key,left,right in (("L",x0,x0+rim),("R",x1-rim,x1)):
        wall_prism(model,f"{tag}.frame-{key}",a,b,left,right,-thickness/2-.02,.015,z0,z1,"door","metal",walk="obstacle",**meta)
    wall_prism(model,tag+".frame-head",a,b,x0+rim,x1-rim,-thickness/2-.02,.015,z1-.11,z1,"door","metal",**meta)
    if z1-z0>2.34:
        transom=z0+2.21
        wall_prism(model,tag+".transom",a,b,x0+rim,x1-rim,-.10,.014,transom-.035,transom+.04,"door","metal",**meta)
        wall_prism(model,tag+".upper-glass",a,b,x0+rim,x1-rim,-.06,-.038,transom+.04,z1-.11,"door","glass",**meta)
    if not left_leaf:
        return
    left=x0+.13
    # Two door leaves are parked in their recesses. The central opening remains walkable.
    start=wall_coords(a,b,left,-.08,z0)
    finish=wall_coords(a,b,left+.15,-.78,z0)
    vec=Vector(finish)-Vector(start)
    if vec.length > .01:
        wall_prism(model,tag+".leaf",start[:2],finish[:2],0.0,vec.length,-.035,.035,z0+.025,z0+2.17,"door","glass",walk="obstacle",**meta)
        wall_prism(model,tag+".leaf-top",start[:2],finish[:2],0.0,vec.length,-.047,.048,z0+2.10,z0+2.19,"door","metal",**meta)
        wall_prism(model,tag+".leaf-bottom",start[:2],finish[:2],0.0,vec.length,-.047,.048,z0+.02,z0+.21,"door","metal",**meta)
        at=wall_coords(start[:2],finish[:2],vec.length-.10,.07,z0+1.03)
        tube(model,tag+".pull",at,(at[0],at[1],at[2]+.27),.018,"door","metal",**meta)


def outer_set():
    return [
        {"id":"S-west","a":(0,0),"b":(20.28,0),"windows":[(2.1,3.10),(6.3,3.18),(10.45,3.15),(14.6,3.18),(18.75,3.08)],
         "refs":FRONT_PHOTO,"status":"photo_estimated","side":"south"},
        {"id":"S-centrewest","a":(20.28,0),"b":(21.14,-.46),"windows":[],
         "refs":FRONT_PHOTO,"status":"photo_estimated","side":"south"},
        {"id":"S-centre","a":(21.14,-.46),"b":(25.66,-.46),"windows":[(2.26,3.68)],
         "refs":FRONT_PHOTO,"status":"photo_estimated","side":"south"},
        {"id":"S-centreeast","a":(25.66,-.46),"b":(26.52,0),"windows":[],
         "refs":FRONT_PHOTO,"status":"photo_estimated","side":"south"},
        {"id":"S-east","a":(26.52,0),"b":(WIDTH,0),
         "windows":[(2.28,3.18),(6.88,3.20),(11.42,3.13),(15.88,3.15),(20.3,3.12),(23.67,1.53)],
         "refs":FRONT_PHOTO+["427-AIR2024"],"status":"inferred","side":"south"},
        {"id":"E","a":(WIDTH,0),"b":(WIDTH,DEPTH),"windows":[(8.77,1.53)],
         "refs":["427-AIR2024","427-PLAN2022"],"status":"photo_estimated","side":"east"},
        {"id":"N","a":(WIDTH,DEPTH),"b":(0,DEPTH),
         "windows":[(5.1,1.82),(9.88,2.34),(14.27,2.74),(18.86,2.63),(23.25,2.48),
                    (27.93,2.46),(32.50,2.66),(36.88,2.50),(41.37,2.45),(46.25,1.62)],
         "refs":["427-PLAN2022","427-ESRI","427-VISIT2020"],"status":"inferred","side":"north"},
        {"id":"W","a":(0,DEPTH),"b":(0,0),"windows":[(4.54,1.21),(10.65,1.62)],
         "refs":["427-PLAN2022","427-ESRI"],"status":"inferred","side":"west"},
    ]


def wall_details(model,panel,level,z0,z1):
    a,b = panel["a"],panel["b"]
    if panel["id"] not in ("S-west","S-centre","S-east"):
        return
    cid=f"427.{level}.{panel['id']}"
    refs=panel["refs"]
    state=panel["status"]
    span=(Vector(a)-Vector(b)).length
    runs=[]
    if panel["id"]=="S-west":
        runs=[4.2,8.37,12.56,16.69,20.10]
    if panel["id"]=="S-east":
        runs=[.17,4.57,9.14,13.63,18.09,22.13]
    for i,x in enumerate(runs):
        w=.30 if .35<x<span-.35 else .24
        wall_prism(model,f"{cid}.brick-pier-{i}",a,b,x-w/2,x+w/2,.156,.284,z0,z1-.004,"trim","pier",level=level,
                   state=state,refs=refs,col=model.exterior)
        # Shallow brick joints are physical thin grooves delineating the face courses.
        wall_prism(model,f"{cid}.pier-base-{i}",a,b,x-w/2-.025,x+w/2+.025,.161,.30,z0+.008,z0+.15,"trim","masonry",
                   level=level,state=state,refs=refs,col=model.exterior)
        courses=[z0+.22+j*.085 for j in range(int((z1-z0-.25)/.085))]
        coords=[]
        faces=[]
        for course in courses:
            polygon=[wall_coords(a,b,s,.285,z) for s,z in ((x-w/2,course),(x+w/2,course),(x+w/2,course+.006),(x-w/2,course+.006))]
            k=len(coords)
            coords+=polygon
            faces.append((k,k+1,k+2,k+3))
        model.mesh(f"{cid}.pier-joints-{i}",coords,faces,"trim","masonry",level=level,state=state,refs=refs,col=model.exterior)
    course_ranges=[(.02,span-.02)]
    if level=="L1" and panel["id"]=="S-west":
        course_ranges=[(.02,17.31),(19.97,span-.02)]
    if level=="L1" and panel["id"]=="S-east":
        course_ranges=[(.02,.27),(2.85,span-.02)]
    if level=="L2" and panel["id"]=="S-centre":
        course_ranges=[(.02,.39),(4.13,span-.02)]
    for j,(l,r) in enumerate(course_ranges):
        wall_prism(model,f"{cid}.thin-course-{j}",a,b,l,r,.160,.201,z0+.55,z0+.603,"trim","stone",
                   level=level,state=state,refs=refs,col=model.exterior)
    if panel["id"]=="S-centre" or panel["id"]=="S-west":
        spandrel_around_cladding(model,cid,a,b,panel,level,z0,z1)

def spandrel_around_cladding(model,cid,a,b,panel,level,z0,z1):
    span=(Vector(a)-Vector(b)).length
    fronts = ((0.95,3.90),(5.15,7.45)) if panel["id"]=="S-west" else ((.10,span-.10),)
    if panel["id"]=="S-west" and level=="L1":
        fronts=((.64,3.55),(5.04,7.63))
    start=1.42 if panel["id"]=="S-centre" and level=="L2" else .10
    finish=.38 if panel["id"]=="S-centre" and level=="L2" else .52
    if start > finish:
        start,finish=.08,.39
    rectangles=[]
    for i in range(6):
        height=z0+start+i*(finish-start)/6
        hh=(finish-start)/6-.007
        for a0,a1 in fronts:
            width=.211
            g=.006
            t=a0+(.10 if i%2 else 0)
            while t+width<a1:
                rectangles.append((t,t+width-g,height,height+hh))
                t+=width
    vertices=[]
    faces=[]
    for s0,s1,h0,h1 in rectangles:
        index=len(vertices)
        vertices.extend(wall_coords(a,b,s,n,h) for s,n,h in
                        ((s0,.159,h0),(s1,.159,h0),(s1,.159,h1),(s0,.159,h1),
                         (s0,.168,h0),(s1,.168,h0),(s1,.168,h1),(s0,.168,h1)))
        faces.extend(tuple(index+k for k in q) for q in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)))
    model.mesh(cid+".shallow-cladding",vertices,faces,"trim","wall",level=level,state=panel["status"],
               refs=panel["refs"],col=model.exterior)


def envelope(model):
    levels=list(model.levels)
    roof_y=31.63
    for p in outer_set():
        a,b = p["a"], p["b"]
        side = p["side"]
        wall(model,f"427.foundation-{p['id']}",a,b,12.10,14.79,[],thickness=.38,material="stone",
             refs=SITED_WALL,col=model.exterior)
        for i,lv in enumerate(levels[:5]):
            floor=model.levels[lv]
            top=model.levels[levels[i+1]] if i<4 else roof_y
            refs, state=p["refs"],p["status"]
            windows, doors = [], []
            for j,(center,width) in enumerate(p["windows"]):
                if i == 0 and p["id"] == "S-centre":
                    continue
                if i == 0 and p["id"] in {"E","W"} and center > 8:
                    continue
                if i < 2 and p["id"] == "W" and center<5.1:
                    continue
                if i == 0 and p["id"] == "S-west" and center > 17.0:
                    continue
                if i == 0 and p["id"] == "S-east" and center < 3:
                    continue
                if i < 2 and p["id"] == "N" and (center < 5.2 or center > 45.8):
                    continue
                sill = (.76,.83,.95,.81,.57)[i] if side=="south" else (.88,1.02,1.15,.93,.88)[i]
                height = (1.69,1.65,1.49,1.72,1.85)[i] if side=="south" else (1.37,1.17,1.03,1.18,1.10)[i]
                if p["id"] == "S-centre":
                    sill=.44 if i==1 else (1.40 if i==2 else .81)
                    height=1.58
                variation=.08*cos(j*1.73+i*.54)
                windows.append((center-width/2,center+width/2,floor+sill,floor+sill+height+variation))
            if i == 0 and p["id"] == "S-west":
                doors.append((17.34, 19.94, floor, floor+2.80))
            if i == 0 and p["id"] == "S-east":
                doors.append((.30, 2.82, floor, floor+2.79))
            if i < 2 and side in {"west","east"}:
                center = 12.73 if side == "east" else DEPTH-12.73
                doors.append((center-.68,center+.68,floor,floor+2.22))
            cid=f"427.{lv}.{p['id']}"
            shell=wall(model,cid,a,b,floor,top,windows+doors,thickness=.32,refs=refs,state=state,
                       level=lv,col=model.exterior)
            if (i,p["id"]) in {(0,"S-west"),(1,"E"),(3,"N")}:
                model.world_anchor(shell,0)
            for j,aperture in enumerate(windows):
                n=.071 if p['id']!="S-centre" else .105
                installed_window(model,f"{cid}.window-{j+1}",a,b,aperture,lv,refs,state,n=n,
                                 divisions=4 if p['id']=="S-centre" else (1 if side in {"west","east"} else 3),
                                 col=model.exterior,side_opening=side in {"west","east"})
            for j,opening in enumerate(doors):
                entry_door(model,f"{cid}.door-{j+1}",a,b,opening,lv,refs,
                           state=state, col=model.exterior,left_leaf=side=="south")
            wall_details(model,p,lv,floor,top)
        if side=="south":
            span=(Vector(a)-Vector(b)).length
            if span>3:
                for i in (1,2,3,4):
                    v=model.levels[levels[i]]
                    for j,(center,size) in enumerate(p["windows"]):
                        if (i*3+j*2)%5 not in (1,2) or p["id"]=="S-centre" and i==2:
                            continue
                        ac_external(model,f"427.{p['id']}.{levels[i]}.air-conditioner-{j}",a,b,center+.33*size,v+.66,levels[i])


def ac_external(model,cid,a,b,u,top,lv):
    meta={"level":lv,"refs":FRONT_PHOTO,"state":"photo_estimated","col":model.exterior}
    wall_prism(model,cid+".cabinet",a,b,u-.36,u+.36,.213,.52,top-.49,top,"equipment","cabinet",**meta)
    for i,x in enumerate((u-.235,u+.235)):
        wall_prism(model,f"{cid}.base-{i}",a,b,x-.029,x+.032,.17,.53,top-.54,top-.487,"trim","metal",**meta)
        ab=wall_coords(a,b,x,.51,top-.53)
        cd=wall_coords(a,b,x,.17,top-.72)
        tube(model,f"{cid}.support-{i}",ab,cd,.017,"trim","metal",sides=8,**meta)
    left=wall_coords(a,b,u-.11,.526,top-.235)
    end=wall_coords(a,b,u-.11,.545,top-.235)
    tube(model,cid+".fan-rim",left,end,.143,"equipment","metal",sides=16,**meta)
    for i in range(6):
        height=top-.34 + i*.037
        wall_prism(model,f"{cid}.grille-{i}",a,b,u-.229,u+.01,.545,.553,height,height+.009,"equipment","shadow",**meta)


def extrude_side_profile(model,cid,u0,u1,section,role,material,**meta):
    profile=[tuple(p) for p in section]
    count=len(profile)
    verts=[(u0,v,z) for v,z in profile]+[(u1,v,z) for v,z in profile]
    faces=[tuple(reversed(range(count))),tuple(range(count,count*2))]
    faces += [(i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count)]
    return model.mesh(cid,verts,faces,role,material,**meta)


def south_entry(model):
    z=model.levels["L1"]
    ex={"refs":FRONT_PHOTO,"state":"photo_estimated","col":model.exterior}
    for k, center in enumerate((16.05,20.25,25.60,29.75),1):
        bx=.27 if k in (2,3) else .245
        model.box(f"427.entry.column-{k}",(center-bx,-3.34,z,center+bx,-2.81,17.69),"column","stone",
                  walk="obstacle",**ex)
        model.box(f"427.entry.column-foot-{k}",(center-bx-.043,-3.385,z,center+bx+.043,-2.77,z+.12),"trim","stone",**ex)
        model.box(f"427.entry.column-cap-{k}",(center-bx-.039,-3.375,17.58,center+bx+.039,-2.777,17.69),
                  "trim","soffit",**ex)
    canopy_profile=[(-3.76,17.70),(-3.76,18.18),(-3.48,18.49),(.02,18.48),(.02,17.95),(-.18,17.7)]
    extrude_side_profile(model,"427.entry.canopy",15.30,30.50,canopy_profile,"roof","stone",walk="obstacle",**ex)
    model.box("427.entry.canopy-bottom",(15.35,-3.70,17.635,30.45,-.015,17.70),"trim","soffit",**ex)
    model.box("427.entry.canopy-drip",(15.365,-3.755,17.661,30.425,-3.71,17.697),"trim","joint",**ex)
    for i,x in enumerate((17.87,20.89,23.18,25.97,28.58),1):
        model.box(f"427.entry.recessed-light-{i}",(x-.35,-2.95,17.586,x+.35,-2.68,17.643),"equipment","metal",**ex)
        model.box(f"427.entry.recessed-diffuser-{i}",(x-.31,-2.92,17.576,x+.31,-2.71,17.585),"equipment","light",**ex)
        model.box(f"427.entry.inboard-light-{i}",(x-.34,-1.04,17.572,x+.34,-.97,17.648),"equipment","light",**ex)
    model.box("427.entry.fascia-name-panel",(19.82,-3.800,17.932,25.92,-3.748,18.465),"trim","light",**ex)
    lettering(model,"427.entry.fascia-name","生命科學學院",(22.87,-3.803,18.181),5.82,.395,**ex)
    model.box("427.entry.building-badge",(20.032,-3.358,16.16,20.303,-3.339,16.355),"trim","shadow",**ex)
    lettering(model,"427.entry.building-num","427",(20.168,-3.373,16.247),.211,.113,**ex)
    model.box("427.entry.upper-stone-sign",(21.10,-.710,19.62,25.72,-.599,20.43),"trim","shadow",**ex)
    lettering(model,"427.entry.upper-stone-lettering","曾憲梓堂",(23.388,-.723,20.038),4.11,.56,material="light",**ex)

    model.box("427.entry.platform",(13.9,-3.73,14.56,31.9,-.05,z),"floor","stone",walk="support",**ex)
    model.box("427.entry.threshold",(13.9,-.051,14.57,31.9,.12,z),"floor","stone",walk="support",**ex)
    zs=13.25
    for step in range(10):
        start=-7.32+step*.36
        top=zs+.155*(step+1)
        model.box(f"427.entry.step-{step+1:02d}",(13.9,start,12.78,31.9,start+.36,top),"stair","stone",walk="both",**ex)
    for name,x0,x1 in (("west",13.6,13.9),("east",31.9,32.2)):
        section=[(-7.33,12.92),(-3.73,13.19),(-3.73,15.63),(-7.33,14.07)]
        extrude_side_profile(model,"427.entry.stair-side-"+name,x0,x1,section,"railing","rail",walk="obstacle",**ex)
        cap=[(-7.34,14.059),(-3.72,15.619),(-3.72,15.719),(-7.34,14.159)]
        extrude_side_profile(model,"427.entry.stair-side-cap-"+name,x0-.050,x1+.051,cap,"trim","stone",**ex)
    for direction, edges in (
        ("west",(4.9,7.7,10.52,13.66)),
        ("east",(32.15,34.98,37.80,40.62))):
        for j,x in enumerate(edges):
            model.box(f"427.entry.{direction}.baluster-{j}",(x-.14,-2.78,z,x+.14,-2.49,z+.83),"railing","stone",walk="obstacle",**ex)
            model.box(f"427.entry.{direction}.cap-{j}",(x-.18,-2.821,z+.81,x+.18,-2.457,z+.92),"trim","rail",**ex)
            if j:
                left,right=edges[j-1]+.14,x-.14
                model.box(f"427.entry.{direction}.panel-{j}",(left,-2.728,z+.06,right,-2.54,z+.65),
                          "railing","rail",walk="obstacle",**ex)
                model.box(f"427.entry.{direction}.rail-{j}",(left,-2.767,z+.648,right,-2.507,z+.777),"trim","stone",**ex)
                center=(right+left)/2
                loop=[(center+.43*cos(2*pi*i/32),-2.741,z+.362+.22*sin(2*pi*i/32)) for i in range(33)]
                ribbon_oval(model,f"427.entry.{direction}.oval-detail-{j}",loop,.017,ex)
    model.world_anchor(model.components["427.entry.platform"], 0)
    bust_candidate(model,z)


def ribbon_oval(model,cid,loop,width,meta):
    center=Vector(loop[0])+Vector(loop[len(loop)//2])
    center*=.5
    verts=[]
    for co in loop[:-1]:
        v=Vector(co)
        along=(v-center).normalized()
        verts.extend([tuple(v+along*width),tuple(v-along*width),tuple(v-Vector((0,.017,0)))])
    n=len(loop)-1
    faces=[]
    for i in range(n):
        j=(i+1)%n
        for a,b in ((0,1),(1,2),(2,0)):
            faces.append((i*3+a,j*3+a,j*3+b,i*3+b))
    model.mesh(cid,verts,faces,"trim","joint",**meta)


def bust_candidate(model,z):
    refs=["427-FRONT2019","427-FRONT2024"]
    meta={"level":"L1","refs":refs,"state":"photo_estimated","col":model.exterior}
    model.box("427.entry.display-back",(21.72,-.68,z+1.29,24.74,-.63,z+2.04),
              "fixture","wood",**meta)
    plinth_meta={**meta,"refs":["427-FRONT2019"]}
    panel=model.box("427.entry.bust-pedestal",(22.83,-1.22,z,23.55,-.72,z+1.03),"furniture","stone",
                    walk="obstacle",**plinth_meta)
    panel_top=model.box("427.entry.bust-plinth-top",(22.79,-1.265,z+1.027,23.59,-.69,z+1.097),"trim","rail",**plinth_meta)
    panel_top["description"]="2019课件旧正照可见的台座上缘，厚度为估读，现状待核。"
    # Source photos resolve the pedestal and approximate silhouette only.
    rings=[
        (1.097,.212,.133,0), (1.16,.231,.138,0), (1.25,.253,.119,0),
        (1.33,.176,.093,.003), (1.39,.088,.083,.012), (1.46,.087,.085,.013),
        (1.53,.108,.097,.008), (1.62,.098,.092,.007), (1.674,.063,.059,.004), (1.693,.019,.024,0)
    ]
    vertices=[(23.18+offset+a*cos(2*pi*j/16),-1.01+b*sin(2*pi*j/16),z+h)
              for h,a,b,offset in rings for j in range(16)]
    faces=[tuple(reversed(range(16))),tuple(range(len(vertices)-16,len(vertices)))]
    for row in range(len(rings)-1):
        for j in range(16):
            k=(j+1)%16
            faces.append((16*row+j,16*row+k,16*(row+1)+k,16*(row+1)+j))
    bust=model.mesh("427.entry.bust-candidate",vertices,faces,"artwork","light",level="L1",refs=["427-FRONT2019"],
                    col=model.historical_candidates,state="inferred")
    bust["description"]="旧正照提供弱轮廓，人物身份、侧背与现状待核。作为独立隐藏候选。"
    panel["description"]="2019课件转载旧正照可辨台座。比例、落位和高度为照片估读，现状待核。"


def roof_perimeter(model):
    outer_u0,outer_v0,outer_u1,outer_v1=-.86,-.90,WIDTH+.86,DEPTH+.90
    outer=[(outer_u0,outer_v0),(outer_u1,outer_v0),(outer_u1,outer_v1),(outer_u0,outer_v1)]
    inner=[(1.32,1.33),(WIDTH-1.32,1.33),(WIDTH-1.32,DEPTH-1.33),(1.32,DEPTH-1.33)]
    base=31.52
    for side in range(4):
        o,o2=Vector(outer[side]),Vector(outer[(side+1)%4])
        a,a2=Vector(inner[side]),Vector(inner[(side+1)%4])
        span=(o2-o).length
        divisions=max(24,round(span/.38))
        vertices=[]
        for i in range(divisions+1):
            t=i/divisions
            end=min(t*span,(1-t)*span)
            lift=.22*max(0.,1-end/2.22)**2
            point=o.lerp(o2,t)
            inside=a.lerp(a2,t)
            rim_z=base+lift
            inside_z=32.02+lift*.17
            vertices.extend(((point.x,point.y,rim_z),(inside.x,inside.y,inside_z),
                             (point.x,point.y,rim_z-.155),(inside.x,inside.y,inside_z-.155)))
        faces=[]
        for i in range(divisions):
            va=4*i
            vb=4*(i+1)
            faces.extend(((va,vb,vb+1,va+1),(va+3,vb+3,vb+2,va+2),
                          (va+2,vb+2,vb,va),(va+1,vb+1,vb+3,va+3)))
        faces.extend(((3,2,0,1),(4*divisions,4*divisions+2,4*divisions+3,4*divisions+1)))
        model.mesh(f"427.roof.slope-{side}",vertices,faces,"roof","roof",col=model.roof,
                   state="photo_estimated",refs=ROOF_IMAGES)
        tile_faces,tile_vertices=[],[]
        for i in range(2,divisions-1):
            t=i/divisions
            end=min(t*span,(1-t)*span)
            lift=.22*max(0.,1-end/2.22)**2
            start=o.lerp(o2,t)
            endpt=a.lerp(a2,t)
            across=(o2-o).normalized()
            # Tile rolls sit on the same segmented, gently lifted eave.
            index=len(tile_vertices)
            radius=.078 if side in (0,2) else .071
            for q in (0,.43,1.0):
                p=start.lerp(endpt,q)
                z=base+lift+(.50-.83*lift)*q+.009
                for j in range(7):
                    angle=pi*j/6
                    s=p+across*(cos(angle)*radius)
                    tile_vertices.append((s.x,s.y,z+sin(angle)*.072))
            for q in range(2):
                for j in range(6):
                    j0=index+q*7+j
                    tile_faces.append((j0,j0+1,j0+8,j0+7))
            tile_faces += [tuple(index+j for j in range(7)),tuple(index+14+j for j in range(6,-1,-1))]
        model.mesh(f"427.roof.tiles-{side}",tile_vertices,tile_faces,"roof","tile",col=model.roof,
                   state="photo_estimated",refs=ROOF_IMAGES)
        tube(model,f"427.roof.cap-{side}",(a.x,a.y,32.047),(a2.x,a2.y,32.047),.088,"roof","tile",sides=12,
             col=model.roof,refs=ROOF_IMAGES,state="photo_estimated")
        n=(o2-o).normalized()
        innern=Vector((-n.y,n.x))
        l=(o2-o).length
        for j,d in enumerate(range(1,round(l))):
            p=o+n*d+innern*.15
            if j%2==1:
                continue
            q=p+innern*.70
            tube(model,f"427.roof.underside-support-{side}-{j}",(p.x,p.y,31.408),(q.x,q.y,31.235),.051,
                 "trim","soffit",col=model.roof,refs=ROOF_IMAGES,state="photo_estimated",sides=8)
    for key, bounds, floor in (
        ("west-low-cover",(9.5,2.7,15.8,8.9),31.83),
        ("east-equipment-screen",(38.15,4.10,45.30,12.70),32.47)):
        u0,v0,u1,v1=bounds
        model.box(f"427.roof.{key}",(u0,v0,31.56,u1,v1,floor),"roof","soffit",col=model.roof,
                  state="photo_estimated",refs=ROOF_IMAGES)
        model.box(f"427.roof.{key}.coping",(u0-.08,v0-.08,floor,u1+.08,v1+.08,floor+.105),
                  "roof","roof",col=model.roof,state="photo_estimated",refs=ROOF_IMAGES)


def setback(model):
    poly=model.design["outlines"]["L6_setback"]["local_uv_m"]
    z=model.levels["L6"]
    top=34.26
    refs=["427-PLAN2022","427-AIR2024","427-GOOGLE"]
    for i,(a,b) in enumerate(zip(poly,poly[1:]+poly[:1])):
        l=(Vector(b)-Vector(a)).length
        openings=[]
        if i in (0,2) and l>7:
            for ratio in ((.23,.63,.81) if i==0 else (.17,.45,.76)):
                c=l*ratio
                openings.append((c-.82,c+.82,z+.93,z+2.05))
        if i==1:
            openings.append((4.82,6.04,z,z+2.19))
        cid=f"427.L6.setback-wall-{i}"
        wall(model,cid,a,b,z,top,openings,thickness=.255,state="inferred",refs=refs,level="L6",col=model.roof)
        for j,x in enumerate(openings):
            if x[2]==z:
                entry_door(model,f"{cid}.roof-service-door",a,b,x,"L6",refs,state="inferred",col=model.roof,left_leaf=False)
            else:
                installed_window(model,f"{cid}.window-{j}",a,b,x,"L6",refs,"inferred",col=model.roof,n=.010,divisions=2)
    model.prism("427.L6.setback roof",poly,34.26,34.42,"roof","roof",refs=refs,level="L6",col=model.roof)
    model.world_anchor(model.components["427.L6.setback roof"],0)


def annexes(model):
    for direction in ("west","east"):
        outline=model.site[f"{direction}_projection_uv"]
        col=model.alt[direction]
        common=model.world
        for i,(a,b) in enumerate(zip(outline,outline[1:]+outline[:1])):
            same_main_short = (abs(a[0]-(0 if direction=="west" else WIDTH))<.001 and
                               abs(b[0]-(0 if direction=="west" else WIDTH))<.001)
            same_main_long = abs(a[1]-DEPTH)<.001 and abs(b[1]-DEPTH)<.001
            if same_main_short or same_main_long:
                continue
            span=(Vector(b)-Vector(a)).length
            wall(model,f"427.candidate-{direction}.foundation-{i}",a,b,12.55,14.8,[],thickness=.30,
                 refs=ANNEX_EVIDENCE,material="stone",col=col)
            for lv,limit in (("L1",18.16),("L2",21.48)):
                z=model.levels[lv]
                choices=(.27,.68) if span>6.4 else ((.50,) if span>3.8 else ())
                holes=[(span*p-.56,span*p+.56,z+1.12,z+2.22) for p in choices]
                tag=f"427.candidate-{direction}.{lv}.wall-{i}"
                wall(model,tag,a,b,z,limit,holes,thickness=.28,state="inferred",refs=ANNEX_EVIDENCE,level=lv,col=col)
                for j,hole in enumerate(holes):
                    installed_window(model,f"{tag}.side-window-{j}",a,b,hole,lv,ANNEX_EVIDENCE,"inferred",col=col,n=.02,divisions=2)
                wall_prism(model,tag+".belt",a,b,.02,span-.02,.142,.20,z+.31,z+.367,"trim","stone",
                           col=col,level=lv,refs=ANNEX_EVIDENCE)
        for lvl in ("L1","L2"):
            z=model.levels[lvl]
            model.prism(f"427.candidate-{direction}.{lvl}.slab",outline,z-.215,z,"floor","slab",level=lvl,col=col,
                        refs=ANNEX_EVIDENCE,walk="both")
        model.prism(f"427.candidate-{direction}.cap",outline,21.32,21.56,"roof","soffit",col=col,refs=ANNEX_EVIDENCE)
        for j,(a,b) in enumerate(zip(outline,outline[1:]+outline[:1])):
            if abs(a[1]-DEPTH)<.001 and abs(b[1]-DEPTH)<.001:
                continue
            w=(Vector(a)-Vector(b)).length
            wall_prism(model,f"427.candidate-{direction}.coping-{j}",a,b,.0,w,-.155,.175,21.56,21.84,
                       "roof","roof",col=col,refs=ANNEX_EVIDENCE)


def building_shell(model):
    envelope(model)
    south_entry(model)
    roof_perimeter(model)
    setback(model)
    annexes(model)

