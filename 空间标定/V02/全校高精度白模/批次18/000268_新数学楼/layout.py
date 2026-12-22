"""Room partitions, real doorways and independent stair and corridor geometry for 266."""
from math import atan2, ceil, hypot

from mathutils import Vector

from external import frame, panel
from mesh_parts import DESIGN, Shape
from room_fixtures import furnish


def wall_transform(begin,end):
    a,b=Vector(begin),Vector(end)
    delta=b-a
    d=delta.length
    t=delta/d
    return d,frame(a,t,(-t.y,t.x)),t


def door_set(result,a,b,z,h,is_stair=False):
    top=z+h
    result.box(a,a+.048,-.131,.135,z,top,"frame")
    result.box(b-.048,b,-.131,.135,z,top,"frame")
    result.box(a,b,-.13,.13,top-.056,top,"frame")
    leaf=b-.106
    leaf_depth = .783 if is_stair else .94
    result.box(leaf-.025,leaf+.026,.083,leaf_depth,z+.019,top-.065,"wood")
    result.box(leaf-.039,leaf+.035,.5,.747,z+.936,z+.978,"metal")
    result.rod((leaf-.05,leaf_depth-.19,z+1.041),(leaf-.05,leaf_depth-.11,z+1.041),.019,"metal",9)
    result.rod((leaf+.05,leaf_depth-.19,z+1.041),(leaf+.05,leaf_depth-.11,z+1.041),.019,"metal",9)


def room_shell(m,record,level,z,top,stair=False):
    kind = "stair" if stair else "partition"
    key=f"266-{level}-{record['id']}"
    state="documented" if record.get("source_ids") else "inferred"
    pos=Vector(record["door"]["point"])
    side=record["door_side"]
    width=1.39 if record["id"] in ("209","415","416","406") else (1.39 if stair else 1.14)
    door_height=2.53 if stair else 2.31
    for direction,segments in record["edges"].items():
        for k,(a,b) in enumerate(segments):
            d,tr,tangent=wall_transform(a,b)
            holes=[]
            joins=Shape()
            door_centers=[]
            if direction==side and min(d-((pos-Vector(a)).dot(tangent)),(pos-Vector(a)).dot(tangent))>.55:
                door_centers.append((pos,width,True,record["door"]["normal"]))
            if "foyer_entry" in record and direction=="w":
                door_centers.append((Vector(record["foyer_entry"]),1.58,False,(-1.,0.)))
            if "second_door" in record and direction=="e":
                door_centers.append((Vector(record["second_door"]),1.13,False,(1.,0.)))
            for center,opening_width,primary,normal in door_centers:
                s=(center-Vector(a)).dot(tangent)
                a1,b1=s-opening_width/2,s+opening_width/2
                if not (0.05<a1<b1<d-.045):
                    continue
                holes.append((a1,b1,z,z+door_height))
                door_set(joins,a1,b1,z,door_height,stair)
                pwynt=m.world(*list(center),z)
                wout=(m.u[0]*normal[0]+m.v[0]*normal[1],m.u[1]*normal[0]+m.v[1]*normal[1],0.)
                m.openings.append({"id":key+"-door"+("-main" if primary else "-secondary"),
                                  "frame":key+f"-{direction}{k}-door","point":pwynt,"outward":wout,
                                  "width_m":opening_width,"clear_height_m":door_height-.055,"floor":level})
            w=panel(Shape(),0,d,z,top,holes,-.076,.076,"wall")
            if not holes:
                w.box(0,d,-.096,-.076,z,z+.11,"plinth")
            m.add(key+f"-{direction}{k}","wall",w.reframe(tr),level,f"{record['id']} partition {direction}",
                  "inferred",record.get("source_ids") or DESIGN,level=level,walk="obstacle",view=kind)
            if joins.faces:
                m.add(key+f"-{direction}{k}-door","door",joins.reframe(tr),level,
                      state="inferred",sources=record.get("source_ids") or DESIGN,level=level,walk="obstacle",view="fitout")
    if not stair:
        zs = [(*row,z) for row in record["door"]["path"]]
        m.path(key+"-door-route",level,zs,.225)
    return key,state


def one_flight(shape,rise,run,start,tread,walk,rail,id_side):
    x0,y0,z0=start
    direction=id_side
    height=rise/tread
    depth=run/tread
    for i in range(tread):
        a=x0+direction*i*depth
        b=x0+direction*(i+1)*depth
        h=z0+(i+1)*height
        shape.box(min(a,b),max(a,b),y0,y0+walk,h-.249,h,"concrete")
        if i%2==0:
            for y in (y0+.039,y0+walk-.039):
                rail.rod(((a+b)/2,y,h),((a+b)/2,y,h+.91),.021,"metal",8)
        # Each tread is a physical station on the supporting mesh.
    for y in (y0+.062,y0+walk-.062):
        rail.rod((x0+direction*.03,y,z0+.90),
                 (x0+direction*(run-.025),y,z0+rise+.92),.029,"metal",9)
    floorplate = Shape().rod((x0,y0+.15,z0-.18),(x0+direction*run,y0+.15,z0+rise-.20),.121,"plinth")
    floorplate.rod((x0,y0+walk-.15,z0-.18),(x0+direction*run,y0+walk-.15,z0+rise-.20),.121,"plinth")
    shape.append(floorplate)
    return [(x0+direction*(i+.5)*depth,y0+walk/2,z0+(i+1)*height) for i in range(tread)]


def stairs_geometry(m,data):
    keys=[deck["id"] for deck in data["floors"]]
    heights=[deck["floor_z_m"] for deck in data["floors"]]
    heights.append(38.65)
    ids={"ST-A":0,"ST-B":1}
    for design in m.plan["stairs"]:
        ident=design["id"]
        a,b,c,d=design["rect_uv_m"]
        if ident=="ST-A":
            place=lambda u,v,z:(a+u,b+v,z)
            depth=c-a
            span=d-b
            landing=1.17
        else:
            place=lambda u,v,z:(a+v,d-u,z)
            depth=d-b
            span=c-a
            landing=1.22
        n=len(keys) if ident=="ST-A" else len(keys)-1
        tread_len=depth-landing-.96
        y1=.34
        y2=span-1.75
        width=1.41
        for j in range(n):
            low,high=heights[j:j+2]
            deck=keys[j]
            upper=keys[j+1] if j+1<len(keys) else "RF"
            rises=max(14 if upper=='RF' else 18,ceil((high-low)/.18))
            sequence=(rises//2,rises-rises//2)
            middle=low+(high-low)*sequence[0]/rises
            step=Shape()
            rails=Shape()
            low_route=one_flight(step,middle-low,tread_len,(landing,y1,low),sequence[0],width,rails,1)
            high_route=one_flight(step,high-middle,tread_len,(landing+tread_len,y2,middle),sequence[1],width,rails,-1)
            step.box(landing+tread_len,depth-.095,.103,span-.105,middle-.22,middle,"concrete")
            step.box(.055,landing,.110,span-.110,low-.22,low,"concrete") if j==0 else None
            if upper=="RF":
                step.box(.059,landing,.18,span-.161,high-.22,high,"concrete")
                step.box(.059,landing,0,span-.16,high-.234,high-.22,"plinth")
            for x in (landing+tread_len+.05,depth-.116):
                for y in (1.87,span-1.90):
                    rails.rod((x,y,middle),(x,y,middle+.95),.031,"metal",8)
            for y in (span-.12,.12):
                rails.rod((landing+tread_len+.05,y,middle+.94),(depth-.115,y,middle+.94),.027,"metal",9)
            key=f"266-{ident}-{deck}-to-{upper}"
            m.add(key,"stair",step.reframe(place),deck,"U型双跑及中间平台",walk="support",
                  level=deck,view="stairs",anchors=(0,) if j==0 and ident=="ST-A" else ())
            m.add(key+"-handrails","rail",rails.reframe(place),deck,"连续扶手及平台立柱",
                  walk="obstacle",level=deck,view="stairs")
            door0=data["floors"][j]["stairs"][ids[ident]]["door"]
            door_path0=door0["path"]
            v0=(door_path0[-1][1]-b) if ident=="ST-A" else (door_path0[-1][0]-a)
            start=[place(.70,v0,low),place(1.035,v0,low),place(1.035,y1+width/2,low)]
            mid_run=[place(depth-.45,y1+width/2,middle),place(depth-.45,y2+width/2,middle)]
            end=[place(1.035,y2+width/2,high)]
            if upper!="RF":
                door1=data["floors"][j+1]["stairs"][ids[ident]]["door"]
                v1=(door1["path"][-1][1]-b) if ident=="ST-A" else (door1["path"][-1][0]-a)
                end.extend([place(1.035,v1,high),(*door1["path"][-1],high)])
                access1=[(*uv,high) for uv in reversed(door1["path"][:-1])]
            else:
                end.extend([place(1.035,span/2,high),place(.62,span/2,high)])
                access1=[]
            points=[(*uv,low) for uv in door_path0[:-1]] + start
            points.extend(place(*point) for point in low_route)
            points.extend(mid_run)
            points.extend(place(*point) for point in high_route)
            points.extend(end+access1)
            m.path(key+"-route",upper,points,.224)
            m.stair_records.append({"id":ident,"component_id":key,"upper_level":upper,
                                    "rise_count":rises,"lower_floor_z":low,"higher_floor_z":high,
                                    "landing_world":m.world(*place(depth-.45,span/2,middle))})
    roof_access=Shape().box(30.21,31.46,26.94,33.72,38.43,38.65,"concrete")
    m.add("266-RF-access-deck","floor",roof_access,"roof",level="RF",walk="support",view="roof_details")
    shell=Shape()
    shell.box(30.16,30.31,26.89,28.62,38.65,40.81,"wall")
    shell.box(30.16,30.31,30.05,33.77,38.65,40.81,"wall")
    shell.box(30.14,35.58,26.86,27.04,38.65,40.81,"wall")
    shell.box(30.14,35.58,33.60,33.78,38.65,40.81,"wall")
    shell.box(35.42,35.60,26.86,33.77,38.65,40.81,"wall")
    shell.box(30.07,35.67,26.83,33.85,40.81,41.03,"concrete")
    m.add("266-RF-access-turret","wall",shell,"roof",level="RF",walk="obstacle",view="roof_details")
    service=Shape().box(30.16,30.32,28.62,28.68,38.65,40.81,"frame")
    service.box(30.16,30.32,29.99,30.05,38.65,40.81,"frame")
    service.box(30.16,30.29,28.62,30.05,40.73,40.81,"frame")
    service.box(30.27,30.86,28.63,28.685,38.666,40.67,"wood")
    m.add("266-RF-access-door","door",service,"roof",level="RF",walk="obstacle",view="roof_details")
    stand=Shape().box(30.48,30.70,32.31,32.80,38.65,39.79,"metal")
    stand.box(30.43,30.75,32.27,32.84,38.65,38.72,"plinth")
    m.add("266-RF-access-console","equipment",stand,"roof",room="RF-CORE",level="RF",view="roof_details")
    m.rooms.append({"id":"RF-CORE","level":"RF","name":"屋面检修核心","use":"service",
                    "state":"inferred","fixture_ids":["266-RF-access-console"],"source_ids":DESIGN,
                    "bounds_local_m":[30.2,26.9,35.5,33.8]})


def corridor_elements(m, floor, z, height):
    level=floor["id"]
    corridors=[(7.4,10.5),(12.4,10.5),(25.25,14.4),(26.7,22.4),(26.8,34.0),(26.4,40.6)]
    equipment=Shape()
    for x,y in corridors:
        equipment.box(x-.44,x+.44,y-.16,y+.16,height-.098,height,"ceiling")
        equipment.box(x-.394,x+.394,y-.113,y+.113,height-.12,height-.096,"white")
        if level=="L1":
            equipment.rod((x-.70,y-.38,height-.083),(x+.74,y-.38,height-.083),.054,"metal")
    m.add(f"266-{level}-corridor-lights","equipment",equipment,level,level=level,view="ceiling")
    m.rooms.append({"id":level+"-PASSAGE","level":level,"name":"公共走廊与梯间前室","use":"circulation",
                    "state":"inferred","fixture_ids":[],"source_ids":DESIGN})


def build_room_levels(m,data):
    heights=[f["floor_z_m"] for f in data["floors"]]+[39.50]
    for j,floor in enumerate(data["floors"]):
        level=floor["id"]
        z=floor["floor_z_m"]
        top=heights[j+1]-.21
        plate=Shape().patch(floor["slab"],z-.235,z,"floor")
        m.add(f"266-{level}-slab","floor",plate,level,f"{level}楼板和真实梯洞",level=level,walk="support",
              view="slab",anchors=(0,) if j in (0,6) else ())
        for room in floor["rooms"]:
            room_top=min(top,38.44) if level=="L7" and room["id"] in ("7C","L7-WC") else top
            key,state=room_shell(m,room,level,z,room_top)
            fixtures=furnish(m,room,key,level,z,room_top)
            m.rooms.append({"id":room["id"],"level":level,"name":room["name"],"use":"functional_room",
                            "state":state,"source_ids":room.get("source_ids") or DESIGN,"fixture_ids":fixtures,
                            "bounds_local_m":room["rect_uv_m"],"door_uv":room["door"]["point"]})
        for stair in floor["stairs"]:
            stair_top=min(top,38.44) if level=="L7" and stair["id"]=="ST-A" else top
            room_shell(m,stair,level,z,stair_top,True)
            m.path(f"266-{level}-{stair['id']}-lobby",level,
                   [(*uv,z) for uv in stair["door"]["path"]],.222)
        corridor_elements(m,floor,z,min(top,38.44) if level=='L7' else top)
    path = data["entrance"]["route_foyer_uv"]
    m.path("266-entry-foyer-to-ground-corridor","L1",[(*row,heights[0]) for row in path],.214)
    stairs_geometry(m,data)
