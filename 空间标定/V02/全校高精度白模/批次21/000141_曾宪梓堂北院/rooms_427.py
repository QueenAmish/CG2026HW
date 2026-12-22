"""Build separate floor cells, connected stairs and 427's working rooms."""
from __future__ import annotations

from itertools import pairwise
from math import floor

from geom_427 import lettering, pole_between, tube, wall, wall_prism
from shell_427 import WIDTH, DEPTH, ANNEX_EVIDENCE


CORRIDOR_S = 7.2
CORRIDOR_N = 9.7
CORRIDOR_AXIS = 8.45
FROM_VISIT = ["427-VISIT2020", "427-PLAN2022"]
ROOMS_REF = ["427-2018", "427-VISIT2020"]
CIVIL = ["427-PLAN2022", "427-LIFT"]
STAIR_REGIONS = ((2.49, 11.01, 6.05, 15.58), (45.47, 11.01, 49.03, 15.58))
LIFT_HOLE = (20.78, 11.28, 22.73, 13.72)
ROOF_HOLE = (24.57, 10.03, 28.39, 13.67)


def slab_rect(model,cid,a,b,c,d,z,lv,holes,**meta):
    bx=sorted({a,c,*[p for hole in holes for p in (hole[0],hole[2])]})
    by=sorted({b,d,*[p for hole in holes for p in (hole[1],hole[3])]})
    boxes=[]
    for left,right in pairwise(bx):
        for low,high in pairwise(by):
            x,y=(left+right)/2,(low+high)/2
            if not any(h[0]<x<h[2] and h[1]<y<h[3] for h in holes):
                boxes.append((left,low,z-.205,right,high,z))
    return model.grouped_boxes(cid,boxes,"floor","slab",level=lv,refs=CIVIL,walk="both",**meta)


def floor_slabs(model):
    for i,(lv,z) in enumerate(model.levels.items()):
        if i==0:
            holes=[]
        elif i<5:
            holes=[*STAIR_REGIONS,LIFT_HOLE]
        else:
            holes=[ROOF_HOLE]
        slab_rect(model,f"427.{lv}.slab",.0,.0,WIDTH,DEPTH,z,lv,holes)
        if i<5:
            model.prism(f"427.{lv}.central-bay-floor",
                        [(20.28,.02),(21.14,-.46),(25.66,-.46),(26.52,.02)],z-.175,z,
                        "floor","slab",level=lv,refs=FROM_VISIT,walk="both")


def stroke_well(model, prefix, lv, a,b,z0, z1, lo,hi, first_at_min, profile_axis, clearance_y=True):
    """A solid stepped panel with a sloped underside and nosed treads."""
    count=10
    run=b-a
    tread=run/count
    rise=(z1-z0)/count
    face_points=[]
    stations=[]
    for i in range(count):
        j=i+1
        p0=a+i*tread if first_at_min else b-i*tread
        p1=a+(i+1)*tread if first_at_min else b-(i+1)*tread
        face_points.extend([(p0,z0+j*rise),(p1,z0+j*rise)])
        longitudinal=(p0+p1)/2
        q=(lo+hi)/2
        if profile_axis=="v":
            stations.append((q,longitudinal,z0+j*rise))
        else:
            stations.append((longitudinal,q,z0+j*rise))
    x0,x1=(a,b) if first_at_min else (b,a)
    face_points.extend(((x1,z1-.21),(x0,z0-.115)))
    if profile_axis=="v":
        verts=[(side,point[0],point[1]) for side in (lo,hi) for point in face_points]
    else:
        verts=[(point[0],side,point[1]) for side in (lo,hi) for point in face_points]
    n=len(face_points)
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    model.mesh(prefix,verts,faces,"stair","stone",level=lv,refs=CIVIL,walk="both")
    return stations


def stair_guard(model,prefix,lv,points,*,posts=None):
    ext={"level":lv,"refs":CIVIL,"walk":"obstacle"}
    pole_between(model,prefix+".handrail",points,.035,"railing","metal",**ext)
    if not posts:
        return
    for i,(u,v,z) in enumerate(posts):
        tube(model,f"{prefix}.guardpost-{i}",(u,v,z),(u,v,z+1.03),.025,"railing","metal",sides=8,**ext)
        model.box(f"{prefix}.base-{i}",(u-.037,v-.037,z,u+.037,v+.037,z+.028),"railing","metal",level=lv,refs=CIVIL)


def stair_paths(model):
    vals=list(model.levels.items())
    all_routes={}
    for side,offset in (("west",0.),("east",42.98)):
        a,b=11.015,14.155
        u1a,u1b=2.55+offset,4.10+offset
        u2a,u2b=4.44+offset,5.99+offset
        char=[]
        for i in range(4):
            lv,z=vals[i]
            upper,top=vals[i+1]
            mid=(z+top)/2
            prefix=f"427.stair-{side}.{lv}"
            s1=stroke_well(model,prefix+".up",lv,a,b,z,mid,u1a,u1b,True,"v")
            s2=stroke_well(model,prefix+".return",lv,a,b,mid,top,u2a,u2b,False,"v")
            model.box(prefix+".mid-landing",(u1a-.026,b,mid-.208,u2b+.027,15.56,mid),
                      "stair","slab",level=lv,refs=CIVIL,walk="both")
            center1=(u1a+u1b)/2
            center2=(u2a+u2b)/2
            char.append([(center1,CORRIDOR_AXIS,z),(center1,10.30,z),*s1,
                         (center1,14.90,mid),(center2,14.90,mid),*s2,(center2,10.43,top),
                         (center2,CORRIDOR_AXIS,top)])
            p=12.50
            stair_guard(model,prefix+".centre-rail-lower",lv,[(u1b+.045,a-.23,z+1.02),(u1b+.045,b+.08,mid+1.02)],
                        posts=[(u1b+.045,a+.12,z+(mid-z)*.10),(u1b+.045,p,z+(mid-z)*.48),(u1b+.045,b-.2,mid)])
            stair_guard(model,prefix+".centre-rail-upper",lv,[(u2a-.047,b+.07,mid+1.02),(u2a-.047,a-.05,top+1.02)],
                        posts=[(u2a-.047,b-.1,mid+(top-mid)*.10),(u2a-.047,p,mid+(top-mid)*.55),(u2a-.047,a+.11,top)])
            for k,x in enumerate((u1a-.025,u2b+.035)):
                rail=[(x,a,z+1.00),(x,b,mid+1.00)] if k==0 else [(x,b,mid+1.),(x,a,top+1.)]
                stair_guard(model,prefix+f".outer-{k}",lv,rail)
        all_routes[side]=char

    lv,base=vals[4]
    upper,roof=vals[5]
    middle=(base+roof)/2
    port=(24.63,27.10)
    north=(12.06,13.48)
    south=(10.11,11.52)
    prefix="427.stair-L6"
    s1=stroke_well(model,prefix+".up",lv,*port,base,middle,*south,True,"u")
    s2=stroke_well(model,prefix+".return",lv,*port,middle,roof,*north,False,"u")
    model.box(prefix+".middle-platform",(27.10,10.08,middle-.2,28.32,13.54,middle),"stair","slab",
              level=lv,refs=CIVIL,walk="both")
    for i,(y,z1,z2) in enumerate(((11.57,base,middle),(12.02,roof,middle))):
        stair_guard(model,prefix+f".guard-{i}",lv,[(24.64,y,z1+1.01),(27.12,y,z2+1.01)],
                    posts=[(24.78,y,z1),(26.1,y,(z1+z2)*.5),(27.11,y,z2)])
    all_routes["roof"]=[(24.1,CORRIDOR_AXIS,base),(24.1,10.81,base),*s1,
                        (27.77,10.81,middle),(27.77,12.77,middle),*s2,
                        (23.93,12.77,roof),(23.93,CORRIDOR_AXIS,roof)]
    return all_routes


def door_model(model,tag,a,b,left,right,z,lv,refs,*,toward):
    """Separate wood casing, partially open leaf and recessed glazing."""
    frame=.059
    height=2.10
    at={"level":lv,"state":"photo_estimated" if refs==FROM_VISIT else "inferred","refs":refs}
    wall_prism(model,tag+".frame-left",a,b,left,left+frame,-.092,.092,z,z+height,"door","wood",walk="obstacle",**at)
    wall_prism(model,tag+".frame-right",a,b,right-frame,right,-.092,.092,z,z+height,"door","wood",walk="obstacle",**at)
    wall_prism(model,tag+".frame-head",a,b,left,right,-.093,.093,z+height-.061,z+height,"door","wood",**at)
    from geom_427 import wall_coords
    hinge=wall_coords(a,b,left+frame+.022,toward*.075,z)
    stop=wall_coords(a,b,left+frame+.12,toward*.80,z)
    from mathutils import Vector
    length=(Vector(stop)-Vector(hinge)).length
    wall_prism(model,tag+".leaf-lower",hinge[:2],stop[:2],0,length,-.025,.025,z+.032,z+1.12,
               "door","wood",walk="obstacle",**at)
    wall_prism(model,tag+".leaf-upper",hinge[:2],stop[:2],0,length,-.024,.025,z+1.12,z+2.028,
               "door","glass",walk="obstacle",**at)
    for i,(u1,u2) in enumerate(((0.,.054),(length-.063,length))):
        wall_prism(model,tag+f".leaf-stile-{i}",hinge[:2],stop[:2],u1,u2,-.031,.031,z+1.116,z+2.037,"door","wood",**at)
    center=wall_coords(hinge[:2],stop[:2],length-.088,.079,z+1.095)
    tube(model,tag+".pull",center,(center[0],center[1],center[2]+.19),.013,"door","metal",**at)


def partitions(model):
    room_data=model.design["room_plans"]
    for i,(lv,z) in enumerate(model.levels.items()):
        roof=i==5
        top=list(model.levels.values())[i+1]-.205 if not roof else 34.26
        rooms=[x for x in room_data[lv] if x["use"]!="circulation"]
        front=7.25 if roof else CORRIDOR_S
        rear=9.65 if roof else CORRIDOR_N
        a,b=(19.78,36.64) if roof else (.162,WIDTH-.163)
        s_open=[]
        n_open=[]
        for room in rooms:
            x0,y0,x1,y1=room["uv_bounds_m"]
            door=room["door_uv"]
            if door and room["id"]!="L1-117A":
                width=.64 if room["use"] in {"lab","instrument","plant"} else .54
                case=(door[0]-a-width,door[0]-a+width,z,z+2.10)
                (s_open if y1<=front+.02 else n_open).append((case, room))
        extra_s=[(17.88-a,25.72-a,z,z+2.81)] if i==0 else []
        if i<5:
            extra_n=[(2.60-a,5.87-a,z,z+2.42),(45.58-a,48.87-a,z,z+2.42),(20.76-a,28.10-a,z,z+2.49)]
            if i < 2:
                extra_n.extend(((.56-a,1.57-a,z,z+2.21),(49.75-a,50.78-a,z,z+2.21)))
        else:
            extra_n=[(23.42-a,24.52-a,z,z+2.28)]
        for suffix,depth,op,extra,side in (("south",front,s_open,extra_s,1),("north",rear,n_open,extra_n,-1)):
            left,right=(a,depth),(b,depth)
            refs=FROM_VISIT if i==4 else ROOMS_REF
            wall(model,f"427.{lv}.corridor-wall-{suffix}",left,right,z,top,[o[0] for o in op]+extra,
                 thickness=.13,material="plaster",refs=refs,level=lv)
            for aperture,room in op:
                door_model(model,f"427.{room['id']}.door",left,right,aperture[0],aperture[1],z,lv,refs,toward=side)
            for j, (start, stop, _, _) in enumerate([(a-.1,a,z,z)]+[o[0] for o in op]):
                pass
            all_holes=sorted([(item[0]+a-.015,item[1]+a+.015) for item in [x[0] for x in op]+extra])
            route_spans=[a,*[x for hole in all_holes for x in hole],b]
            for j,(lo,hi) in enumerate(zip(route_spans[::2],route_spans[1::2])):
                if hi-lo<.03:
                    continue
                sk=depth+(.071 if side==1 else -.087)
                model.box(f"427.{lv}.corridor-skirting-{suffix}-{j}",(lo,sk,z,hi,sk+.016,z+.115),
                          "trim","wood",level=lv,refs=refs)
        divided=set()
        for room in rooms:
            x0,y0,x1,y1=room["uv_bounds_m"]
            for x in (x0,x1):
                key=(x,round(y0,3),round(y1,3))
                if key in divided or (not roof and (x<.60 or x>50.76)) or (roof and (x<20.25 or x>=36.5)):
                    continue
                divided.add(key)
                opening=[]
                if lv=="L1" and abs(x-39.8)<1e-5 and y1<7.3:
                    opening=[(3.0,4.27,z,z+2.10)]
                part=f"427.{lv}.partition-{len(divided):02d}"
                wall(model,part,(x,y0),(x,y1),z,top,opening,thickness=.115,material="plaster",refs=ROOMS_REF,level=lv)
                if opening:
                    door_model(model,"427.L1-117.interior-door",(x,y0),(x,y1),3.0,4.27,z,lv,ROOMS_REF,toward=1)
        corridor_running_fitout(model,lv,z,west=a,east=b,roof=roof)

    lintel=model.box("427.L1.foyer-centre-wall-subframe",(21.13,.452,14.8,25.67,.585,17.75),
                     "trim","plaster",level="L1",refs=["427-FRONT2024"])
    lintel["description"]="门厅中段展示背墙的内饰线"


def corridor_running_fitout(model,lv,z,west,east,roof):
    refs=FROM_VISIT
    if roof:
        extents=(20.30,35.85)
    else:
        extents=(.45,WIDTH-.37)
    # Floor-five corridor still reads as the specific 2020 photograph at eye level.
    for i,y in enumerate((7.49,9.32)):
        if roof:
            y=7.66 if i==0 else 9.25
        depth=z+(2.49 if roof else (2.74 if lv=="L5" else 2.78))
        model.box(f"427.{lv}.corridor-trunk-{i}",(extents[0],y-.095,depth,extents[1],y+.095,depth+.14),
                  "equipment","finish",level=lv,state="photo_estimated" if lv=="L5" else "inferred",refs=refs)
    lights=(22.1,27.9,34.55) if roof else (2.42,7.1,11.78,17.8,24.02,30.25,37.15,42.4,48.7)
    for j,x in enumerate(lights):
        lamp_bottom=2.52 if roof else 2.807
        model.box(f"427.{lv}.corridor-strip-{j}",(x-.54,8.37,z+lamp_bottom,x+.54,8.53,z+lamp_bottom+.09),"equipment","light",
                  level=lv,refs=refs)
    if lv=="L5":
        model.box("427.L5.room-504-badge",(5.172,7.262,z+2.166,5.532,7.289,z+2.326),"trim","shadow",level=lv,refs=refs)
        lettering(model,"427.L5.room-504-numeral","504",(5.35,7.298,z+2.247),.250,.104,material="light",level=lv,refs=refs,col=model.floor[lv],facing="north")
        # Fit a recessed-looking framed case in the clear stretch between L5 south doors.
        x0,x1, v0,v1=11.05,14.20,7.276,7.417
        model.box("427.L5.corridor-display-back",(x0,7.264,z+.78,x1,7.295,z+2.20),"equipment","cabinet",
                  level=lv,state="photo_estimated",refs=refs)
        model.box("427.L5.corridor-display-glass",(x0+.072,v1-.025,z+.85,x1-.072,v1,z+2.13),"equipment","glass",
                  level=lv,state="photo_estimated",refs=refs)
        decorative=[(x0,v0,z+.78,x1,v1,z+.851),(x0,v0,z+2.13,x1,v1,z+2.201),
                    (x0,v0,z+.851,x0+.073,v1,z+2.13),(x1-.073,v0,z+.851,x1,v1,z+2.13)]
        model.grouped_boxes("427.L5.corridor-display-wood-frame",decorative,"trim","wood",level=lv,state="photo_estimated",refs=refs)
        model.box("427.L5.corridor-exit-panel",(50.15,8.08,z+2.41,50.29,8.81,z+2.60),"equipment","cabinet",
                  level=lv,state="photo_estimated",refs=refs)
        model.box("427.L5.corridor-panel-suspension",(50.2,8.42,z+2.60,50.246,8.48,z+2.82),"equipment","metal",
                  level=lv,state="photo_estimated",refs=refs)
        for i,x in enumerate((3.57,8.22,12.42,17.82,21.62,26.96,32.12,37.11,42.62,46.19)):
            for j,y in enumerate((7.49,9.32)):
                model.box(f"427.L5.corridor-duct-cleat-{i}-{j}",(x-.028,y-.135,z+2.76,x+.028,y+.135,z+2.98),
                          "equipment","metal",level=lv,state="photo_estimated",refs=refs)


def lift(model):
    for i,(lv,z) in enumerate(list(model.levels.items())[:5]):
        top=list(model.levels.values())[i+1]-.206
        x0,x1,y0,y1=20.57,22.94,11.03,13.94
        m={"level":lv,"refs":["427-LIFT"],"walk":"obstacle"}
        model.box(f"427.{lv}.lift-back",(x0,y1-.122,z,x1,y1,top),"wall","plaster",**m)
        model.box(f"427.{lv}.lift-sided-wall-left",(x0,y0,z,x0+.135,y1-.122,top),"wall","plaster",**m)
        model.box(f"427.{lv}.lift-sided-wall-right",(x1-.135,y0,z,x1,y1-.122,top),"wall","plaster",**m)
        opening=(.49,1.88,z,z+2.20)
        wall(model,f"427.{lv}.lift-front",(x0,y0),(x1,y0),z,top,[opening],
             thickness=.17,material="plaster",refs=["427-LIFT"],level=lv)
        for j,(a,b) in enumerate(((x0+.52,x0+1.165),(x0+1.185,x0+1.84))):
            model.box(f"427.{lv}.lift-door-panel-{j}",(a,y0-.034,z+.016,b,y0+.007,z+2.164),"equipment","metal",**m)
        model.box(f"427.{lv}.lift-indicator",(x0+.99,y0-.092,z+2.25,x0+1.40,y0-.06,z+2.42),
                  "equipment","shadow",level=lv,refs=["427-LIFT"])
        model.box(f"427.{lv}.lift-call",(x1-.32,y0-.106,z+1.11,x1-.19,y0-.064,z+1.34),
                  "equipment","metal",level=lv,refs=["427-LIFT"])
        for j,x in enumerate((x0+.31,x1-.31)):
            model.box(f"427.{lv}.lift-guide-{j}",(x-.049,y0+1.7,z,x+.049,y0+1.81,top),
                      "equipment","metal",level=lv,refs=["427-LIFT"])
        if i==0:
            model.box("427.lift-cabin-platform",(x0+.2,y0+.10,z-.135,x1-.2,y1-.15,z+.008),"equipment","stone",
                      level=lv,refs=["427-LIFT"])
            model.box("427.lift-cabin-ceiling",(x0+.2,y0+.10,z+2.303,x1-.2,y1-.15,z+2.38),"equipment","stone",
                      level=lv,refs=["427-LIFT"])


def furniture(model,lv,row):
    use=row["use"]
    if use=="circulation":
        return []
    a,b,c,d=row["uv_bounds_m"]
    z=model.levels[lv]
    ref=row.get("source_ids") or ROOMS_REF
    out=[]
    tag=f"427.{row['id']}"
    cx=(a+c)/2
    south=d<=7.3
    far=b+.64 if south else d-.69
    # Built-in pieces stay clear of a repeated 1.35 m approach strip from each actual door.
    smeta={"level":lv,"refs":ref,"room":row["id"],"walk":"obstacle"}

    def assembly(name, geometry, category="furniture", material="cabinet"):
        out.append(model.grouped_boxes(tag+"."+name,geometry,category,material,**smeta))

    def worktable(name,x,y,width=1.56,depth=.68,height=.88,cabinet=False):
        l=x-width/2
        r=x+width/2
        low=y-depth/2
        high=y+depth/2
        t=[(l,low,z+height-.055,r,high,z+height)]
        for i in (l+.06,r-.104):
            for j in (low+.056,high-.104):
                t.append((i,j,z,i+.048,j+.048,z+height-.055))
        if cabinet:
            t.append((l+.17,low+.09,z+.11,l+min(.67,width*.45),high-.09,z+height-.067))
        assembly(name,t)

    def seat(name,x,y,bk=-1):
        seatx, seatz = .205, z+.45
        pts=[(x-seatx,y-seatx,seatz-.042,x+seatx,y+seatx,seatz),
             (x-.18,y+bk*.186-.023,z+.45,x+.18,y+bk*.186+.023,z+.81)]
        for i in (-.145,.145):
            for j in (-.145,.145):
                pts.append((x+i-.023,y+j-.023,z,x+i+.024,y+j+.024,seatz-.04))
        assembly(name,pts,material="soft")

    def shelves(name,x,y,w=.94,h=1.89,depth=.42):
        coords=[(x-w/2,y-depth/2,z,x-w/2+.047,y+depth/2,z+h),
                (x+w/2-.047,y-depth/2,z,x+w/2,y+depth/2,z+h),
                (x-w/2+.047,y+depth/2-.038,z,x+w/2-.047,y+depth/2,z+h)]
        for i in range(5):
            rz=z+.09 + (h-.12)*i/4
            coords.append((x-w/2+.047,y-depth/2,rz,x+w/2-.047,y+depth/2-.039,rz+.031))
        assembly(name,coords)
        for i in range(3):
            rz=z+.13 + (h-.12)*i/4
            assembly(name+f".case-{i}",[(x-.25,y-.168,rz,x+.222,y+.135,rz+.196)],"equipment","fixture")

    def wash(name,x,y):
        geometry=[(x-.43,y-.26,z+.67,x+.43,y+.26,z+.76),
                  (x-.40,y-.23,z+.76,x-.30,y+.24,z+.84),
                  (x+.30,y-.23,z+.76,x+.40,y+.24,z+.84),
                  (x-.30,y+.15,z+.76,x+.30,y+.23,z+.84),
                  (x-.30,y-.23,z+.76,x+.30,y-.15,z+.84),
                  (x-.15,y-.12,z,x+.15,y+.16,z+.67)]
        assembly(name,geometry,"equipment","light")
        tap=(x,y+.18,z+.84)
        out.append(tube(model,tag+"."+name+".tap",tap,(x,y+.18,z+1.04),.029,"equipment","metal",
                        sides=10,**smeta))
        out.append(tube(model,tag+"."+name+".spout",(x,y+.18,z+1.04),(x,y+.01,z+1.04),.02,"equipment","metal",
                        sides=10,**smeta))

    if use in {"lab","instrument","prep"}:
        long=min(c-a-1.58,5.45)
        worktable("rear-bench",cx,far,long,.68,cabinet=True)
        worktable("side-bench",c-.66 if row["id"]=="L1-117A" else a+.66,(b+d)/2,.70,2.2,cabinet=True)
        seat("stool-1",cx-.80,far+(.82 if south else -.82))
        seat("stool-2",cx+.80,far+(.82 if south else -.82))
        if lv!="L6":
            shelves("glass-door-cabinet",c-.69,far,w=.93,h=1.92)
        if use=="instrument":
            mx,my=cx+.18,far
            if row["id"]=="L1-101":
                zc=z+.88
                physical=[(mx-.51,my-.31,zc,mx+.51,my+.31,zc+.76),
                          (mx-.38,my-.329,zc+.20,mx+.30,my-.309,zc+.64),
                          (mx-.26,my-.339,zc+.40,mx+.20,my-.329,zc+.43)]
                assembly("instrument-cabinet",physical,"equipment","fixture")
            elif row["id"] in {"L1-117","L1-117A"}:
                zc=z+.88
                forms=[(mx-.28,my-.22,zc,mx+.26,my+.21,zc+.086),
                       (mx-.16,my+.07,zc+.084,mx+.16,my+.22,zc+.60),
                       (mx-.17,my-.16,zc+.26,mx+.15,my+.10,zc+.304),
                       (mx-.14,my-.08,zc+.54,mx+.20,my+.23,zc+.66)]
                assembly("imaging-instrument",forms,"equipment","fixture")
            else:
                zc=z+.88
                assembly("measurement-unit",[(mx-.26,my-.22,zc,mx+.27,my+.23,zc+.345),
                                              (mx-.22,my-.231,zc+.11,mx+.22,my-.218,zc+.285)],"equipment","fixture")
        elif use=="lab":
            if c-a>=9.0:
                worktable("work-island",c-2.10,(b+d)/2,2.18,.88,cabinet=True)
            if c-a>=7.7:
                wash("workroom-sink",a+1.05,far+.03)
            if row["id"]=="L5-504":
                g=[]
                for i in range(3):
                    y=b+1.68+i*.69
                    g.append((.163,y-.315,z+1.64,.558,y+.315,z+2.24))
                    g.append((.56,y-.303,z+1.65,.583,y+.303,z+2.23))
                    g.append((.586,y-.089,z+1.70,.614,y+.126,z+1.73))
                assembly("three-upper-cabinet-doors",g)
                worktable("second-island",c-2.56,b+2.48,2.38,.94,.86,cabinet=True)
                seat("island-chair",c-2.56,b+3.31,bk=1)
                assembly("benchtop-housing",[(c-3.08,b+2.25,z+.86,c-2.56,b+2.69,z+1.21),
                            (c-2.94,b+2.71,z+1.03,c-2.70,b+2.737,z+1.17)],"equipment","fixture")
        elif c-a>5.0:
            wash("preparation-sink",a+1.13,far+.028)
    elif use=="meeting":
        table_y=(b+d)/2- (.39 if south else -.38)
        length=min(c-a-2.9,4.65)
        worktable("conference-table",cx,table_y,length,1.07,.76)
        for i,x in enumerate((cx-length*.36,cx-length*.12,cx+length*.12,cx+length*.36)):
            seat(f"meeting-chair-{i}a",x,table_y-.83)
            seat(f"meeting-chair-{i}b",x,table_y+.83,bk=1)
        y=far
        assembly("demonstration-board",[(cx-1.22,y-.062,z+1.10,cx+1.22,y+.062,z+2.17)],"equipment","light")
    elif use in {"office","study","entry"}:
        worktable("work-desk",cx-.31,far+.02,min(c-a-1.,2.35),.68,.75,True)
        seat("desk-chair",cx-.33,far+(.77 if south else -.77))
        if c-a>4.4:
            shelves("office-storage",c-.68,far)
        if use!="entry":
            assembly("display",[(cx-.38,far-.086,z+.755,cx-.24,far+.084,z+.83),
                                 (cx-.56,far-.029,z+.819,cx-.02,far+.061,z+1.184)],"equipment","fixture")
        else:
            # Entry furnishings sit to the right of the documented door alignment.
            assembly("reception-seat",[(27.25,4.72,z+.37,29.05,5.17,z+.48),
                                       (27.25,5.12,z+.48,29.05,5.25,z+.902),
                                       (27.33,4.79,z,27.47,5.11,z+.37),
                                       (28.77,4.79,z,28.91,5.11,z+.37)],"furniture","soft")
    elif use=="store":
        for i,y in enumerate((b+1.10,(b+d)/2,d-1.04)):
            shelves(f"storage-rack-{i}",a+.64,y,w=.97,h=1.94)
        worktable("packing-table",c-.95,far,1.19,.61,.76)
        assembly("rolling-cart",[(c-1.28,far+.42,z+.10,c-.69,far+.78,z+.22),
                                 (c-.73,far+.45,z+.21,c-.68,far+.48,z+.74)],"equipment","metal")
    elif use=="plant":
        count=3 if c-a>=8 else 2
        for i in range(count):
            x=a+1.04+i*1.40
            assembly(f"plant-enclosure-{i}",[(x-.42,far-.42,z+.077,x+.42,far+.42,z+1.92),
                                             (x-.41,far-.43,z,x+.41,far+.41,z+.08),
                                             (x-.19,far-.446,z+1.34,x+.20,far-.417,z+1.65)],"equipment","fixture")
        worktable("maintenance-desk",c-1.03,far+.1,1.27,.59,.86)
    elif use=="sanitary":
        num=2 if c-a>=4.5 else 1
        away=(b+1.22 if south else d-1.15)
        for j in range(num):
            x=a+.77+j*1.18
            assembly(f"cubicle-{j}",[(x-.57,away-.54,z+.10,x-.51,away+.65,z+2.04),
                                     (x+.51,away-.54,z+.10,x+.57,away+.65,z+2.04),
                                     (x-.507,away+.59,z+.11,x+.508,away+.65,z+2.04)],"equipment","paint")
            out.append(tube(model,tag+f".sanitary-bowl-{j}",(x,away,z+.075),(x,away,z+.415),.185,
                            "equipment","light",radius_b=.245,sides=16,**smeta))
            assembly(f"cistern-{j}",[(x-.20,away+.18,z+.34,x+.20,away+.42,z+.797)],"equipment","light")
        wash("public-basin",c-.72,(b+d)/2)
        assembly("mirror-frame",[(c-.65,(b+d)/2-.047,z+1.21,c-.28,(b+d)/2+.047,z+1.77)],"equipment","glass")
    if not out:
        raise ValueError(f"No physical contents for {row['id']}, use {use}")
    return out


def room_paths(model,routes):
    z0=model.levels["L1"]
    outside=[tuple(p) for p in model.site["court_route_uvz"] if p[1]<-7.40]
    for step in range(10):
        outside.append((22.9,-7.32+(step+.5)*.36,13.25+.155*(step+1)))
    approach=[*outside,(22.9,-3.30,z0),(22.9,-2.47,z0),(18.79,-2.47,z0),
              (18.79,-.23,z0),(18.79,2.14,z0),(18.79,CORRIDOR_AXIS,z0)]
    model.path("427.campus-to-L1","L1",approach)
    core_routes={}
    for side in ("west","east"):
        all_stations=list(approach)
        for i, flight in enumerate(routes[side]):
            all_stations+=flight
            level=f"L{i+2}"
            model.path(f"427.{side}-entry-to-{level}",level,all_stations)
            if side=="west":
                core_routes[level]=list(all_stations)
    model.path("427.entry-to-L6","L6",core_routes["L5"]+routes["roof"])
    for lv,rooms in model.design["room_plans"].items():
        z=model.levels[lv]
        for row in rooms:
            fixtures=furniture(model,lv,row)
            model.register_room(row,lv,fixtures)
            door=row["door_uv"]
            if door and row["id"]!="L1-117A":
                x,y=door
                delta=-1.0 if y<CORRIDOR_AXIS else 1.0
                model.path("427.in-room-"+row["id"],lv,[(x,CORRIDOR_AXIS,z),(x,y+delta*.28,z),(x,y+delta*.97,z)],
                           clearance=.18)
            if row["id"]=="L1-117A":
                model.path("427.117-to-inner-room",lv,[(34.725,8.45,z),(34.725,5.97,z),(34.725,4.18,z),
                         (39.36,4.18,z),(40.52,4.18,z)],clearance=.18)
    for side,route in routes.items():
        if side=="roof":
            continue
        for i,lv in enumerate(("L1","L2")):
            z=model.levels[lv]
            p1=1.07 if side=="west" else 50.26
            p2=-3.10 if side=="west" else 54.90
            cx=-5.55 if side=="west" else 56.34
            room_id=f"{lv}-{'W' if side=='west' else 'E'}-AFF"
            cad={"level":lv,"refs":ANNEX_EVIDENCE,"room":room_id,"col":model.alt[side],"walk":"obstacle"}
            pts=[(cx-.92,16.12,z+.665,cx+.92,16.77,z+.74)]
            for x in (cx-.845,cx+.79):
                for y in (16.18,16.66):
                    pts.append((x,y,z,x+.050,y+.05,z+.666))
            worktop=model.grouped_boxes(f"427.candidate-{side}.{lv}.worktop",pts,"furniture","cabinet",**cad)
            stash=model.box(f"427.candidate-{side}.{lv}.store-cabinet",(cx-.88,18.13,z,cx+.88,18.66,z+1.79),
                            "furniture","cabinet",**cad)
            bench=model.box(f"427.candidate-{side}.{lv}.bench",(cx-1.23,14.84,z,cx+.75,15.25,z+.46),
                            "furniture","soft",**cad)
            model.register_room({"id":room_id,"name":("西端附体" if side=="west" else "东端附体")+"配套间（推定）","use":"store" if i==0 else "prep",
                                 "state":"inferred","source_ids":ANNEX_EVIDENCE},lv,[worktop,stash,bench])
            model.path(f"427.optional-{side}-{lv}",lv,[(p1,CORRIDOR_AXIS,z),(p1,12.73,z),(p2,12.73,z)],clearance=.18)
    for con in model.site["contacts"]:
        model.contacts.append({"id":con["id"],"xyz":[round(float(x),5) for x in model.world(con["uvz"])]})


def building_rooms(model):
    floor_slabs(model)
    stair_sets=stair_paths(model)
    partitions(model)
    lift(model)
    room_paths(model,stair_sets)





