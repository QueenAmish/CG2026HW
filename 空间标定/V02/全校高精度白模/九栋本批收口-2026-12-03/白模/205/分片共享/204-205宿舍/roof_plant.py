"""Photo-estimated roof equipment and physical supports for the East Gate dormitories."""

from math import tau, cos, sin
from pathlib import Path
import json
from white_mesh import Geometry


def tank_cylinder(x, y, bottom, height_scale=1.0):
    cylinder = Geometry()

    def height(old_offset):
        return bottom + (old_offset - .485) * height_scale

    cylinder.tube((x,y,height(.485)), (x,y,height(.575)), .614, 32, rad_top=.652)
    cylinder.tube((x,y,height(.567)), (x,y,height(1.802)), .652, 40)
    cylinder.tube((x,y,height(1.789)), (x,y,height(1.882)), .652, 40, rad_top=.525)
    cylinder.tube((x,y,height(1.878)), (x,y,height(1.932)), .27, 28)
    for offset in (.68,.91,1.15,1.39,1.63,1.76):
        z = height(offset)
        path = [(x+.665*cos(tau*i/32), y+.665*sin(tau*i/32), z) for i in range(32)]
        for a,b in zip(path, path[1:]+path[:1]):
            cylinder.tube(a,b,.012,6)
    return cylinder, height(1.932)


def tank(project,center):
    x,y,z=center
    g,pipes=Geometry(),Geometry()
    for a in (-.44,.44):
        for v in (-.39,.39):
            g.chamfer_box(x+a-.145,x+a+.145,y+v-.131,y+v+.131,z,z+.180,.023)
            g.box(x+a-.066,x+a+.066,y+v-.065,y+v+.065,z+.163,z+.477)
        g.box(x+a-.098,x+a+.098,y-.69,y+.69,z+.425,z+.472)
    for v in (-.45,.45):
        g.box(x-.679,x+.679,y+v-.057,y+v+.057,z+.450,z+.491)
    d,_=tank_cylinder(x,y,z+.485)
    for tx,h in ((x-.47,.69),(x+.42,1.71)):
        points=[(tx,y+.408,z+h),(tx,y+.793,z+h),(tx,y+.793,z+.11),(tx,y+1.39,z+.11)]
        for a,b in zip(points,points[1:]):
            pipes.tube(a,b,.027,12)
        pipes.tube((tx,y+.77,z+h-.068),(tx,y+.77,z+h+.048),.054,12)
    src=[project.b.tag+"-AERIAL-2024",project.b.tag+"-DESIGN"]
    for name,geom,role,mat in (("water-tank-bearing-frame",g,"foundation","structure"),
                               ("water-tank",d,"equipment","pane"),("water-tank-pipes",pipes,"equipment","metal")):
        obj,positions=project.b.add("roof-"+name,geom,role,mat,layer=project.b.roof,src=src,state="photo_estimated")
        if name=="water-tank-bearing-frame":project.b.add_checks(obj,positions,[0,7,16])
    return [{"id":"roof-tank-"+str(i),"xyz_local":[x+ox,y+oy,z],"component_id":"roof-water-tank-bearing-frame"}
            for i,(ox,oy) in enumerate(((-.44,-.39),(-.44,.39),(.44,-.39),(.44,.39)),1)]


def raised_east_tank(project):
    data = json.loads(Path(__file__).with_name("roof_205_r02.json").read_text("utf-8"))
    deck_z = project.top
    x0,y0,x1,y1 = data["seat_local_bounds_m"]
    x,y = data["tank_center_uv_m"]
    housing_z = deck_z + data["housing_height_m"]
    bearing_z = deck_z + data["bearing_height_m"]
    foundation, pipes, pipe_shoes = Geometry(), Geometry(), Geometry()

    # A broad closed upstand and raised tank seat are visible in the northeast frame.
    foundation.chamfer_box(x0-.06,x1+.06,y0-.06,y1+.06,deck_z,deck_z+.168,.034)
    foundation.chamfer_box(x0,x1,y0,y1,deck_z+.156,housing_z,.037)
    foundation.chamfer_box(x0-.052,x1+.052,y0-.052,y1+.052,housing_z-.018,housing_z+.099,.035)
    for dy in (-.45,.45):
        rail_y = y+dy
        foundation.box(x-.70,x+.70,rail_y-.073,rail_y+.073,housing_z+.092,bearing_z)
    cylinder, top_z = tank_cylinder(x,y,bearing_z-.006,data["tank_height_scale"])

    # The three isolated uprights touch their roof shoes. Two meet the nearby rack feeders.
    support_checks = []
    for i,row in enumerate(data["uprights"], 1):
        ux,uy,pz = row["uv_height_m"]
        r = row["radius_m"]
        pipe_shoes.chamfer_box(ux-.13,ux+.13,uy-.13,uy+.13,deck_z,deck_z+.117,.019)
        pipes.tube((ux,uy,deck_z+.109),(ux,uy,deck_z+pz),r,18)
        collar = deck_z + row["feeder_z_m"]
        pipes.tube((ux,uy,collar-.045),(ux,uy,collar+.043),r+.022,18)
        tx,ty = row["feeder_endpoint_uv_m"]
        pipes.tube((ux,uy,collar),(tx,ty,collar),r*.62,16)
        support_checks.append({
            "id": f"roof-tank-pipe-shoe-{i}",
            "xyz_local": [ux,uy,deck_z],
            "component_id": "roof-water-tank-pipe-shoes",
        })
    # The near white line is supported directly against the broad side of the upstand.
    ux,uy,_ = data["uprights"][2]["uv_height_m"]
    for height in (1.37,2.96):
        pipes.tube((x1-.012,uy,deck_z+height),(ux,uy,deck_z+height),.033,12)

    src = ["D205-AERIAL-2024","D205-ROOF-R02-READBACK"]
    components = (
        ("roof-water-tank-bearing-frame",foundation,"foundation","base"),
        ("roof-water-tank",cylinder,"equipment","pane"),
        ("roof-water-tank-pipes",pipes,"equipment","pilaster"),
        ("roof-water-tank-pipe-shoes",pipe_shoes,"foundation","structure"),
    )
    for key,geom,role,mat in components:
        item,positions = project.b.add(key,geom,role,mat,layer=project.b.roof,
                                      src=src,state="photo_estimated")
        if key == "roof-water-tank-bearing-frame":
            project.b.add_checks(item,positions,[0,7,16])

    for i,(u,v) in enumerate(((x0+.10,y0+.10),(x0+.10,y1-.10),
                               (x1-.10,y0+.10),(x1-.10,y1-.10)), 1):
        support_checks.append({
            "id":f"roof-tank-{i}",
            "xyz_local":[u,v,deck_z],
            "component_id":"roof-water-tank-bearing-frame",
        })
    project.tank_assembly = {
        "source_ids":src,
        "state":"photo_estimated",
        "deck_elevation_m":deck_z,
        "seat_local_bounds_m":[x0,y0,x1,y1],
        "bearing_height_above_deck_m":bearing_z-deck_z,
        "highest_elevation_m":top_z,
        "bearing_contacts_local_m":[[x-.26,y-.45,bearing_z],[x+.26,y+.45,bearing_z]],
        "uprights":[row["uv_height_m"] for row in data["uprights"]],
        "east_rack_clear_span_local_u_m":data["rack_clear_span_local_u_m"],
    }
    return support_checks


def rail_field(project,span,tag,panels,clear_span=None):
    a,b,c,d=span
    z=project.top
    pads,frame,panes,tray=(Geometry() for _ in range(4))
    stations = [a+(b-a)*i/4 for i in range(5)]
    runs = [(a,b)]
    if clear_span:
        left,right = clear_span
        stations = sorted([x for x in stations if x<left or x>right] + [left,right])
        runs = [(a,left),(right,b)]
    for x in stations:
        for y,height in ((c,.69),(d,1.22)):
            pads.chamfer_box(x-.165,x+.165,y-.146,y+.146,z,z+.106,.027)
            frame.box(x-.041,x+.041,y-.039,y+.039,z+.087,z+height)
            frame.box(x-.071,x+.071,y-.072,y+.072,z+.095,z+.123)
        frame.tube((x,c,z+.650),(x,d,z+1.186),.044,12)
        frame.tube((x,c+.041,z+.198),(x,d-.041,z+.919),.024,10)
    for y,h in ((c,.653),(d,1.184)):
        for start,end in runs:
            frame.box(start-.046,end+.046,y-.040,y+.040,z+h,z+h+.063)
            tray.tube((start,y+.076,z+h-.158),(end,y+.076,z+h-.158),.025,10)
    for i in range(4):
        x=a+(b-a)*(i+.20)/4
        q=a+(b-a)*(i+.78)/4
        if panels:
            for index in range(3):
                s=c+(d-c)*(index+.065)/3
                t=c+(d-c)*(index+.925)/3
                h0=z+.702+.531*(s-c)/(d-c)
                h1=z+.702+.531*(t-c)/(d-c)
                pts=[(x,s,h0),(q,s,h0),(q,t,h1),(x,t,h1)]
                panes.push([(xx,yy,zz-.039) for xx,yy,zz in pts]+pts,
                           [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
                for start,end in zip(pts,pts[1:]+pts[:1]):
                    tray.tube(start,end,.014,8)
    src=[project.b.tag+"-AERIAL-2024",project.b.tag+"-DESIGN"]
    if clear_span:
        src.append("D205-ROOF-R02-READBACK")
    for name,geom,role,mat in (("bases",pads,"foundation","structure"),("raised-frame",frame,"equipment","metal"),
                               ("panels",panes,"equipment","pane"),("feeds-and-frames",tray,"equipment","window")):
        if geom.faces:
            project.b.create(f"roof-{tag}-{name}",geom,role,mat,layer=project.b.roof,src=src,state="photo_estimated")
    contacts = [(a,c),(b,c),(a,d),(b,d)]
    if clear_span:
        contacts.extend((x,y) for x in clear_span for y in (c,d))
    return [{"id":f"{tag}-outside-foot-{i}","xyz_local":[x,y,z],"component_id":f"roof-{tag}-bases"}
            for i,(x,y) in enumerate(contacts,1)]


def roof_plant(project):
    z,l=project.top,project.l
    if project.b.tag == "D205":
        contacts = raised_east_tank(project)
    else:
        contacts = tank(project,(26.58,3.18,z))
    contacts.extend(rail_field(project,(1.65,11.26,1.27,4.64),"west-rack",True))
    if project.b.tag == "D205":
        contacts.extend(rail_field(project,(26.41,l-.91,1.04,4.73),"east-rack",False,
                                   clear_span=project.tank_assembly["east_rack_clear_span_local_u_m"]))
    mech,heads,trays,walk=(Geometry() for _ in range(4))
    x,y=(20.64,3.43) if project.b.tag=="D204" else (18.94,3.24)
    base=z
    mech.chamfer_box(x-1.94,x+1.71,y-1.185,y+1.170,base-.018,base+1.166,.031)
    mech.chamfer_box(x-2.01,x+1.78,y-1.249,y+1.23,base+1.135,base+1.267,.046)
    mech.chamfer_box(x-.85,x+.67,y-.410,y+.410,base+1.255,base+1.412,.030)
    for j in range(9):
        h=base+.39+j*.069
        heads.box(x-1.46,x-.08,y+1.164,y+1.223,h,h+.033)
    for x in (14.55,18.6,26.0,31.8,35.24):
        for y in (.74,5.22):
            trays.chamfer_box(x-.116,x+.116,y-.106,y+.106,z,z+.138,.02)
            trays.box(x-.050,x+.047,y-.070,y+.071,z+.112,z+.209)
        for y in (.72,.83,5.14,5.25):
            trays.tube((x-1.14,y,z+.174),(x+1.26,y,z+.174),.027,12)
        trays.tube((x+.035,5.158,z+.183),(x+.035,5.158,z+.551),.040,10)
        walk.box(x-.31,x+.28,1.57,2.37,z,z+.024)
    if project.b.tag=="D204":
        for x0 in (12.49,31.8):
            heads.chamfer_box(x0-.41,x0+.41,4.30,4.98,z-.006,z+.447,.027)
            heads.tube((x0,4.65,z+.446),(x0,4.65,z+.73),.075,16)
    src=[project.b.tag+"-AERIAL-2024",project.b.tag+"-DESIGN"]
    for key,geo,role,mat in [("service-headhouse",mech,"equipment","structure"),("headhouse-vents",heads,"trim","metal"),
                             ("pipe-trays",trays,"equipment","metal"),("service-pavers",walk,"trim","paving")]:
        project.b.create(f"roof-{key}",geo,role,mat,layer=project.b.roof,src=src,state="photo_estimated")
    contacts.append({"id":"roof-headhouse","xyz_local":[((20.64 if project.b.tag=="D204" else 18.94)),3.35,z],"component_id":"roof-service-headhouse"})
    return contacts
