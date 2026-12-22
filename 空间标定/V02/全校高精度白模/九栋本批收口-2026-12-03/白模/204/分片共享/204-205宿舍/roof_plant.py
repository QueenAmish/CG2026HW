"""Photo-estimated roof equipment and physical supports for the East Gate dormitories."""

from math import tau, cos, sin
from white_mesh import Geometry


def tank(project,center):
    x,y,z=center
    g,d,pipes=(Geometry() for _ in range(3))
    for a in (-.44,.44):
        for v in (-.39,.39):
            g.chamfer_box(x+a-.145,x+a+.145,y+v-.131,y+v+.131,z,z+.180,.023)
            g.box(x+a-.066,x+a+.066,y+v-.065,y+v+.065,z+.163,z+.477)
        g.box(x+a-.098,x+a+.098,y-.69,y+.69,z+.425,z+.472)
    for v in (-.45,.45):
        g.box(x-.679,x+.679,y+v-.057,y+v+.057,z+.450,z+.491)
    d.tube((x,y,z+.485),(x,y,z+.575),.614,32,rad_top=.652)
    d.tube((x,y,z+.567),(x,y,z+1.802),.652,40)
    d.tube((x,y,z+1.789),(x,y,z+1.882),.652,40,rad_top=.525)
    d.tube((x,y,z+1.878),(x,y,z+1.932),.27,28)
    for h in (.68,.91,1.15,1.39,1.63,1.76):
        path=[(x+.665*cos(tau*i/32),y+.665*sin(tau*i/32),z+h) for i in range(32)]
        for a,b in zip(path,path[1:]+path[:1]):
            d.tube(a,b,.012,6)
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


def rail_field(project,span,tag,panels):
    a,b,c,d=span
    z=project.top
    pads,frame,panes,tray=(Geometry() for _ in range(4))
    for i in range(5):
        x=a+(b-a)*i/4
        for y,height in ((c,.69),(d,1.22)):
            pads.chamfer_box(x-.165,x+.165,y-.146,y+.146,z,z+.106,.027)
            frame.box(x-.041,x+.041,y-.039,y+.039,z+.087,z+height)
            frame.box(x-.071,x+.071,y-.072,y+.072,z+.095,z+.123)
        frame.tube((x,c,z+.650),(x,d,z+1.186),.044,12)
        frame.tube((x,c+.041,z+.198),(x,d-.041,z+.919),.024,10)
    for y,h in ((c,.653),(d,1.184)):
        frame.box(a-.046,b+.046,y-.040,y+.040,z+h,z+h+.063)
        tray.tube((a,y+.076,z+h-.158),(b,y+.076,z+h-.158),.025,10)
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
    for name,geom,role,mat in (("bases",pads,"foundation","structure"),("raised-frame",frame,"equipment","metal"),
                               ("panels",panes,"equipment","pane"),("feeds-and-frames",tray,"equipment","window")):
        if geom.faces:
            project.b.create(f"roof-{tag}-{name}",geom,role,mat,layer=project.b.roof,src=src,state="photo_estimated")
    return [{"id":f"{tag}-outside-foot-{i}","xyz_local":[x,y,z],"component_id":f"roof-{tag}-bases"}
            for i,(x,y) in enumerate(((a,c),(b,c),(a,d),(b,d)),1)]


def roof_plant(project):
    z,l=project.top,project.l
    center=(26.58,3.18,z) if project.b.tag=="D204" else (30.65,2.49,z)
    contacts=tank(project,center)
    contacts.extend(rail_field(project,(1.65,11.26,1.27,4.64),"west-rack",True))
    if project.b.tag=="D205":
        contacts.extend(rail_field(project,(26.41,l-.91,1.04,4.73),"east-rack",False))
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
