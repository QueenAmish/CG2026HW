"""Interior envelope, classroom entries and circulation finishes for 389."""

import json

from envelope_389 import Face, architrave, glazing
from fitout_389 import bench, cabinet
from forms_389 import Fittings, Form, rounded
from geometry import Geometry, readable_sign
from layout_389 import Room


def boundary(rig, room, z, ceiling, key, kind, code, source, has_follower):
    wall, window, glass, trim, leaf, pulls, skirting, screen = (Form(room,z) for _ in range(8))
    a,b=room.door-.549,room.door+.549
    head=2.206
    h=ceiling-z
    v0,v1=sorted((room.wall-room.inward*.078,room.wall+room.inward*.078))
    spans=[]
    if kind not in {"toilet","equipment", "lecture_tiered", "lecture"} and code not in {"405", "506"} and room.width>4.2:
        l=a-.76
        if l-room.lo>.88:
            spans.append((room.lo+.22,l,2.40,2.79))
        extra=b+.28
        end=room.hi-.28
        if end-extra>1.15:
            n=1 if end-extra<4.1 else 2
            for i in range(n):
                l=extra+(end-extra)*i/n
                r=extra+(end-extra)*(i+1)/n
                spans.append((l+.012,r-.092,2.35,min(2.79,h-.16)))
    openings=[(a,b,z,z+head)]+[(l,r,z+low,z+upper) for l,r,low,upper in spans]
    rig.wall_bands(wall.mesh,room.lo,room.hi,v0,v1,z,ceiling,openings,room.axis)
    face=Face(room.axis,room.wall,-room.inward)
    for l,r,low,upper in spans:
        architrave(face,window.mesh,l,r,z+low,z+upper,-.055,.054,width=.045)
        mid=(l+r)/2
        face.block(window.mesh,mid-.018,mid+.018,-.037,.04,z+low+.044,z+upper-.045)
        for x,y in ((l+.046,mid-.019),(mid+.019,r-.046)):
            face.block(glass.mesh,x,y,-.006,.006,z+low+.046,z+upper-.046)
    for l,r in ((room.lo, a-.052),(b+.052,room.hi)):
        for y in (-.096,.092):
            skirting.box(l,r,y-.013,y+.013,.0,.098)
    architrave(face,trim.mesh,a-.046,b+.046,z,z+head+.029,-.104,.114,width=.062,sill=False)
    # Leaf at 90 degrees to the opening. Its vision panel is a real cutout.
    x=room.door+(.503 if key=="L3-301" else -.503)
    l,r=.107,1.102
    sight0,sight1=.581,.812
    for t,q,base,top in [(l,sight0,.026,head-.036),(sight1,r,.026,head-.036),
                         (sight0,sight1,.026,1.134),(sight0,sight1,1.783,head-.036)]:
        leaf.box(x-.023,x+.023,t,q,base,top)
    for q in (sight0,sight1-.021):
        trim.box(x-.031,x+.031,q,q+.021,1.135,1.781)
    for rail_z in (1.134,1.758):
        trim.box(x-.031,x+.031,sight0+.022,sight1-.022,rail_z,rail_z+.023)
    glass.box(x-.006,x+.006,sight0+.022,sight1-.023,1.158,1.756)
    for sign in (-1,1):
        pulls.pipe((x+.023*sign,1.010,.974),(x+.092*sign,1.010,.974),.013,12)
        pulls.pipe((x+.092*sign,1.010,.974),(x+.092*sign,.865,.974),.020,12)
    for hinge_z in (.273,1.14,1.934):
        pulls.pipe((x,.112,hinge_z-.036),(x,.112,hinge_z+.035),.0165,12)
    wall.box(room.lo-.065,room.lo+.065,.081,room.depth,z-z,h)
    if not has_follower:
        wall.box(room.hi-.065,room.hi+.065,.081,room.depth,0,h)
    if key == "L3-301":
        # The south closure is explicit in the drawing. The recess, glazing and
        # wall composition await a verified view, so the finish is inferred.
        wall.box(room.lo + .065, room.hi - .065, room.depth - .078, room.depth + .078, 0., h)
        skirting.box(room.lo + .066, room.hi - .066, room.depth - .094, room.depth - .078, 0., .098)
    if room.bay in {"E1", "E2", "E3", "N4"}:
        far=room.depth
        if room.bay != "N4":
            wall.box(room.lo+.065,room.hi-.064,far-.063,far+.064,0,h)
    if kind not in {"toilet","equipment"} and code.isnumeric():
        u=a-.356 if key=="L3-301" else b+.356
        screen.slab(rounded(u,-.102,.23,.052,.019),1.406,1.739)
        window.box(u-.100,u+.101,-.136,-.128,1.479,1.691)
        for x in (u-.070,u-.055,u-.038):
            pulls.pipe((x,-.136,1.446),(x,-.142,1.446),.0048,8)
        side={("x",1):"south",("x",-1):"north",("y",1):"west",("y",-1):"east"}[room.axis,room.inward]
        x,y=room.xy(u,-.146)
        plate=readable_sign(code,(x,y,z+1.584),rig,rig.active_floor,side,.060)
        plate["component_id"]=f"{key}-room-number"
        plate["source_ids_json"]=json.dumps(source,ensure_ascii=False)
        plate["evidence_state"]="documented" if source[0]!="389-DESIGN" else "inferred"
        plate["room_id"]=key
    for label,shape,role,mat in [
        ("walls", wall,"wall","interior"),("door-frames",trim,"door","steel"),
        ("door-leaf",leaf,"door","door"),("door-hardware",pulls,"door_hardware","steel"),
        ("overdoor-frames",window,"window","window"),("overdoor-glass",glass,"window","pane"),
        ("skirting",skirting,"trim","stone"),("electronic-sign",screen,"equipment","ceramic"),
    ]:
        if shape.mesh.faces:
            rig.create(f"{key}-{label}",shape.mesh,role,mat,room=key,src=source,walk="obstacle")


def circulations(rig,level,z,head):
    draw,lights,mount,strips,service=(Geometry() for _ in range(5))
    spans=[("x",21.08,65.08,56.44)] if level < 7 else [("x",36.19,62.68,56.44)]
    if level<7:
        spans += [("y",17.13,55.43,31.16),("y",21.06,55.42,65.08),
                  ("x",3.22,30.70,16.85),("x",32.44,65.0,20.02)]
    for kind, lo, hi, line in spans:
        span=hi-lo
        draw.between(lo,hi,line-.87,line+.87,head-.101,head,kind)
        draw.between(lo,hi,line-.931,line-.87,head-.144,head-.018,kind)
        draw.between(lo,hi,line+.87,line+.931,head-.144,head-.018,kind)
        n=max(1,round(span/3.14))
        for i in range(n):
            x=lo+(i+.55)*span/n
            g=Face(kind,line,1.)
            g.block(mount,x-.54,x+.54,-.095,.095,head-.138,head-.090)
            g.block(lights,x-.49,x+.49,-.070,.070,head-.149,head-.134)
            if i%3==0:
                for j in range(7):
                    g.block(service,x-.268+j*.077,x-.251+j*.077,.385,.73,head-.119,head-.104)
            strips.between(x-.21,x+.21,line-.91,line-.883,z+.011,z+.014,kind)
    source=["389-DESIGN","SYSU-2023"]
    tags=[("soffits",draw,"ceiling","interior"),("light-mounts",mount,"ceiling","steel"),
          ("lights",lights,"ceiling","lamp"),("grilles",service,"ceiling","metal"),("floor-insets",strips,"trim","stone")]
    key=f"L{level}-CIRC"
    ids=[]
    for name,g,role,mat in tags:
        if g.faces:
            cid=f"L{level}-circulation-{name}"
            rig.create(cid,g,role,mat,room=key,fixture=name,src=source)
            ids.append(cid)
    if level<7:
        fittings=Fittings(Room("H",21.4,64.5,55.66,1.30),z)
        for x in (43.13,58.42):
            bench(fittings,x,.018)
        ids.extend(fittings.save(rig,key,source))
        gallery=Fittings(Room("H",24.5,48.9,33.92,2.41,"y",1),z)
        for u in (33.30,42.56):
            bench(gallery,u,1.302)
        ids.extend(gallery.save(rig,f"{key}-COURT",source,room_id=key))
    return {"id":key,"level":f"L{level}","name":"公共走廊及楼梯候梯区","use":"corridor",
            "state":"inferred","fixture_ids":ids}


def lobbies(rig,z,h):
    source=["SSSE-2023", "SSSE-106-2025", "389-DESIGN"]
    items=[]
    for key,depth,base in [("L1-LOBBY",5.66,49.53),("L1-SOUTH-LOBBY",6.1,12.69)]:
        f=Fittings(Room("H",44.63,51.37,base,depth),z)
        coffer=f.part("coffer","interior","ceiling",None)
        led=f.part("ceiling-cove-lights","lamp","ceiling",None)
        trim=f.part("coffer-edges","stone","ceiling",None)
        lobby_name="北翼学院门厅" if key=="L1-LOBBY" else "南翼入口门厅"
        x0,x1=44.68,51.32
        y0,y1=.12,depth-.12
        coffer.box(x0+.38,x1-.38,y0+.32,y1-.31,h-.091,h)
        for l,r,a,b in ((x0,x0+.551,y0,y1),(x1-.55,x1,y0,y1),
                        (x0+.55,x1-.551,y0,y0+.455),(x0+.55,x1-.55,y1-.458,y1)):
            trim.box(l,r,a,b,h-.259,h-.042)
        for x in (x0+.56,x1-.56):
            led.pipe((x,y0+.46,h-.184),(x,y1-.46,h-.184),.019,12)
        for y in (y0+.468,y1-.456):
            led.pipe((x0+.55,y,h-.184),(x1-.55,y,h-.184),.018,12)
        for x in (45.62,47.15,48.85,50.36):
            for v in (1.04,2.29,3.53,4.61):
                led.pipe((x,v,h-.107),(x,v,h-.092),.052,16)
        for x in (45.76,50.23):
            bench(f,x,depth-.59 if key=="L1-LOBBY" else depth-.79)
        for x in (45.01,50.99):
            g=f.part("entry-portals","stone","column")
            g.slab(rounded(x,.43,.24,.48,.031),0.,h-.155)
        if key=="L1-LOBBY":
            stand=f.part("lobby-directory","desk_surface","furniture")
            screen=f.part("lobby-directory-screen","screen","equipment")
            stand.slab(rounded(50.20,2.82,.935,.58,.045),0.,.069)
            stand.slab(rounded(50.20,2.93,.67,.214,.037),.063,1.63)
            screen.slab(rounded(50.20,2.814,.591,.035,.014),.604,1.497)
            cabinet(f,44.72,45.90,3.31,tall=.91)
        ids=f.save(rig,key,source)
        items.append({"id":key,"level":"L1","name":lobby_name,"use":"circulation","state":"inferred","fixture_ids":ids})
    return items

