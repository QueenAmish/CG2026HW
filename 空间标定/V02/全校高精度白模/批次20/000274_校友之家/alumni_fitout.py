"""Inferred fit-out for the documented alumni gathering and exhibition uses."""
from math import cos, pi, sin
from alumni_geometry import Solids

EXHIBIT=["PROGRAM-2024-EXHIBITION"]
ALUMNI=["PROGRAM-2026-SALON","RENT-2024-371"]

def fixture(p,component,label,geometry,room,material,src,role="furniture",obstacle=True,bevel=.012):
    return p.object(component,label,geometry,"Furnishings",role,material,src,state="inferred",
                    room=room,walk="obstacle" if obstacle else None,bevel=bevel)

def block(p,component,label,bounds,room,material,src,role="furniture",obstacle=True,bevel=.012):
    geom=Solids();geom.box(bounds)
    return fixture(p,component,label,geom,room,material,src,role,obstacle,bevel)

def circular(geometry,x,y,z,w,d,height,n=20):
    path=[(x+w*.5*cos(2*pi*i/n),y+d*.5*sin(2*pi*i/n)) for i in range(n)]
    geometry.prism(path,z,z+height)

def table(geometry,x,y,z,w,d,height=.735,leg=.06):
    lx,ly=x-w/2,y-d/2
    rx,ry=x+w/2,y+d/2
    geometry.box((lx,ly,z+height-.055,rx,ry,z+height))
    for xx in (lx+.073,rx-.073):
        for yy in (ly+.073,ry-.073):
            geometry.box((xx-leg/2,yy-leg/2,z,xx+leg/2,yy+leg/2,z+height-.052))

def seat(p,code,x,y,z,room,src):
    frame=Solids();wood=Solids()
    for dx in (-.19,.16):
        for dy in (-.176,.176):
            frame.rod((x+dx,y+dy,z),(x+dx+.014,y+dy,z+.446),.021,7)
    for dy in (-.178,.178):
        frame.rod((x-.175,y+dy,z+.431),(x-.209,y+dy,z+.84),.025,8)
        frame.rod((x-.17,y+dy,z+.28),(x+.17,y+dy,z+.28),.016,8)
    wood.box((x-.208,y-.214,z+.434,x+.207,y+.215,z+.488))
    wood.box((x-.234,y-.199,z+.669,x-.177,y+.199,z+.851))
    fixture(p,code+"-frame","Moveable chair steel frame",frame,room,"hardware",src,bevel=.004)
    fixture(p,code+"-seat","Curved-edge plywood seat and back",wood,room,"wood_high",src,bevel=.02)

def bench_mesh(x,y,z,w,d):
    g=Solids()
    for dx in (-w*.39,w*.39):
        g.box((x+dx-.033,y-d*.42,z,x+dx+.033,y+d*.42,z+.434))
    for row in range(5):
        yy=y-d*.5+(row+.5)*d/5
        g.box((x-w/2,yy-d*.087,z+.413,x+w/2,yy+d*.088,z+.479))
    for dx in (-w*.37,w*.37):
        g.rod((x+dx,y+d*.45,z+.38),(x+dx,y+d*.48,z+.772),.027,8)
    for zz in (z+.593,z+.704):
        g.box((x-w*.48,y+d*.42,zz,x+w*.48,y+d*.52,zz+.085))
    return g

def reception(p):
    f=p.f;r="L1-RECEPTION"
    desk=Solids()
    table(desk,1.52,6.80,f,1.59,.61,.87)
    desk.box((.735,6.52,f+.13,.815,7.06,f+.82))
    desk.box((.81,6.519,f+.10,2.27,6.557,f+.82))
    desk.box((1.90,6.558,f+.053,2.26,7.07,f+.82))
    fixture(p,"reception-main-desk","Reception desk with front and cabinet",desk,r,"wood_high",ALUMNI)
    sign=Solids()
    sign.box((1.09,6.63,f+.87,1.56,6.97,f+.899))
    sign.box((1.22,6.70,f+.899,1.48,6.73,f+1.094))
    sign.box((1.64,6.71,f+.871,1.83,6.91,f+.9))
    fixture(p,"reception-sign-in","Check-in sign and registration materials",sign,r,"paper",ALUMNI,role="equipment")
    fixture(p,"reception-west-bench","Waiting bench beside the reception",bench_mesh(5.12,6.39,f,1.23,.37),r,"wood",ALUMNI)
    notice=Solids()
    notice.box((.76,9.12,f,1.47,9.50,f+.055))
    for xx in (.83,1.40):
        notice.rod((xx,9.28,f+.035),(xx,9.28,f+1.62),.023,8)
    notice.box((.79,9.26,f+.94,1.44,9.34,f+1.63))
    fixture(p,"reception-directory","Freestanding reception notice panel",notice,r,"metal",ALUMNI,role="equipment")

def gallery(p):
    f=p.f;r="L1-GALLERY"
    fixed=Solids();frames=Solids();panels=Solids()
    fixed.box((5.82,.70,f+2.14,5.88,5.57,f+2.173))
    for index,v in enumerate((.99,1.76,2.53,3.30,4.07,4.84)):
        z=f+1.38 if index%2 else f+1.30
        dh=.553 if index%3 else .64
        width=.56 if index%3 else .58
        frames.box((5.797,v-width/2,z-.034,5.878,v+width/2,z+dh+.035))
        panels.box((5.784,v-width/2+.032,z-.004,5.797,v+width/2-.032,z+dh+.005))
        for side in (-1,1):
            yy=v+side*.182
            fixed.rod((5.843,yy,z+dh+.035),(5.843,yy,f+2.139),.010,6)
    fixture(p,"gallery-hanging-rail","East-wall gallery hanging rail and suspension",fixed,r,"hardware",EXHIBIT,role="equipment")
    fixture(p,"gallery-frame-series","Six mounted picture frames",frames,r,"wood",EXHIBIT)
    fixture(p,"gallery-frame-insets","Six plain framed exhibit inserts",panels,r,"paper",EXHIBIT,role="exhibit")
    for index,(x,y) in enumerate(((1.38,2.13),(3.98,2.18)),1):
        supports=Solids();board=Solids();pdf=Solids()
        for dx in (-.56,.56):
            supports.box((x+dx-.042,y-.34,f,x+dx+.042,y+.34,f+.060))
            supports.rod((x+dx,y,f+.056),(x+dx,y,f+1.73),.035,8)
        board.box((x-.56,y-.043,f+.69,x+.56,y+.043,f+1.742))
        for side in (-1,1):
            yy=y+side*.044
            bb=sorted((yy,yy+side*.008))
            pdf.box((x-.463,bb[0],f+.77,x+.463,bb[1],f+1.66))
        fixture(p,f"gallery-display-{index}-support","Self-supporting steel display panel",supports,r,"hardware",EXHIBIT)
        fixture(p,f"gallery-display-{index}-frame","Double-sided timber display panel",board,r,"wood_high",EXHIBIT)
        fixture(p,f"gallery-display-{index}-sample","Plain mounted display insert",pdf,r,"paper",EXHIBIT,role="exhibit")
    plinth=Solids(); book=Solids()
    plinth.box((.67,4.57,f,.91,4.93,f+.82))
    plinth.box((.56,4.48,f,.99,5.0,f+.058))
    plinth.patch([(.50,4.52,f+.862),(1.03,4.52,f+.96),(1.03,4.99,f+.96),(.50,4.99,f+.862)],
                 [(.50,4.52,f+.824),(1.03,4.52,f+.923),(1.03,4.99,f+.923),(.50,4.99,f+.824)])
    book.patch([(.55,4.60,f+.880),(.99,4.60,f+.963),(.99,4.91,f+.963),(.55,4.91,f+.880)],
               [(.55,4.60,f+.86),(.99,4.60,f+.943),(.99,4.91,f+.943),(.55,4.91,f+.86)])
    fixture(p,"gallery-reading-lectern","Angled mount for a reading object",plinth,r,"wood_high",EXHIBIT)
    fixture(p,"gallery-reading-object","Book display block on lectern",book,r,"paper",EXHIBIT,role="exhibit")

def salon(p):
    f=p.f;r="L1-HALL"
    for row,x in enumerate((8.16,9.14,10.12,11.10),1):
        for column,y in enumerate((3.79,4.44,5.07,8.98,9.63,10.28),1):
            seat(p,f"salon-chair-{row:02d}-{column:02d}",x,y,f,r,ALUMNI)
    stand=Solids(); screen=Solids(); plane=Solids()
    for y in (4.22,6.37):
        stand.box((12.29,y-.072,f,13.43,y+.072,f+.065))
        stand.rod((13.014,y,f+.059),(13.014,y,f+2.45),.038,12)
    stand.rod((13.014,4.22,f+1.07),(13.014,6.37,f+1.07),.04,10)
    screen.box((12.977,4.15,f+1.05,13.024,6.44,f+2.44))
    plane.box((12.968,4.198,f+1.13,12.977,6.39,f+2.366))
    fixture(p,"salon-screen-stand","Supported mobile projection frame",stand,r,"metal",ALUMNI,role="equipment")
    fixture(p,"salon-screen-frame","Audio-visual screen frame",screen,r,"hardware",ALUMNI,role="equipment")
    fixture(p,"salon-projector-screen","Matte presentation screen",plane,r,"paper",ALUMNI,role="equipment")
    lectern=Solids()
    lectern.box((12.56,3.14,f,13.27,3.66,f+.07))
    lectern.box((12.73,3.24,f+.052,13.13,3.55,f+1.00))
    lectern.patch([(12.57,3.13,f+1.10),(13.3,3.13,f+1.21),(13.3,3.68,f+1.21),(12.57,3.68,f+1.10)],
                  [(12.57,3.13,f+1.04),(13.3,3.13,f+1.15),(13.3,3.68,f+1.15),(12.57,3.68,f+1.04)])
    lectern.rod((13.08,3.53,f+1.19),(13.02,3.47,f+1.35),.013,8)
    fixture(p,"salon-lectern","Presenter lectern and supported gooseneck microphone",lectern,r,"wood_high",ALUMNI)
    trolley=Solids()
    table(trolley,15.24,3.47,f,.94,.54,.783)
    trolley.box((14.82,3.255,f+.21,15.68,3.684,f+.245))
    for x in (14.87,15.64):
        for y in (3.28,3.66):
            circular(trolley,x,y,f+.005,.074,.074,.055,10)
    fixture(p,"salon-av-cabinet","AV trolley with lower equipment shelf",trolley,r,"metal",ALUMNI,role="equipment")
    projector=Solids()
    projector.box((14.93,3.29,f+.782,15.46,3.63,f+.925))
    projector.rod((14.887,3.47,f+.865),(14.96,3.47,f+.865),.052,14)
    for index in range(7):
        u=15.04+index*.042
        projector.box((u,3.60,f+.917,u+.014,3.633,f+.933))
    fixture(p,"salon-projector","Projector with physical lens and vents",projector,r,"hardware",ALUMNI,role="equipment")
    seminar=Solids()
    table(seminar,10.7,11.28,f,2.05,.81)
    fixture(p,"salon-back-consulting-table","Back wall seminar and sign-in table",seminar,r,"wood_high",ALUMNI)
    for x in (8.2,11.2,14.25):
        shell=Solids()
        shell.box((x-.88,10.97,f+2.594,x+.88,11.03,f+2.652))
        shell.rod((x-.68,11.0,f+2.645),(x-.68,11.0,f+2.849),.013,8)
        shell.rod((x+.68,11.0,f+2.645),(x+.68,11.0,f+2.849),.013,8)
        fixture(p,"salon-light-"+str(x),"Suspended hall luminaire",shell,r,"paper",ALUMNI,role="equipment",obstacle=False)

def lounge(p):
    f=p.f;r="L1-LOUNGE"
    for code,(x,y,w,d) in (("west",(.80,10.83,.70,1.65)),("north",(2.44,11.70,1.62,.66))):
        frame=Solids();cushions=Solids()
        for dx in (-w*.385,w*.385):
            for dy in (-d*.38,d*.38):
                frame.box((x+dx-.034,y+dy-.034,f,x+dx+.033,y+dy+.033,f+.148))
        frame.box((x-w*.50,y-d*.50,f+.131,x+w*.50,y+d*.50,f+.375))
        cushions.box((x-w*.47,y-d*.465,f+.366,x+w*.47,y+d*.465,f+.476))
        if code=="west":
            cushions.box((x-w*.48,y-d*.47,f+.449,x-w*.32,y+d*.47,f+.783))
        else:
            cushions.box((x-w*.47,y+d*.30,f+.438,x+w*.47,y+d*.488,f+.784))
        fixture(p,"lounge-sofa-"+code+"-frame","Small upholstered couch support",frame,r,"wood",ALUMNI)
        fixture(p,"lounge-sofa-"+code+"-cushion","Individual couch cushions",cushions,r,"upholstery",ALUMNI,bevel=.055)
    side=Solids()
    circular(side,1.65,10.56,f,.48,.48,.049)
    circular(side,1.65,10.56,f+.047,.069,.069,.493,12)
    circular(side,1.65,10.56,f+.51,.62,.62,.062)
    fixture(p,"lounge-round-table","Round table with broad foot",side,r,"wood_high",ALUMNI,bevel=.01)
    book=Solids()
    book.box((3.20,10.87,f,3.49,11.74,f+.74))
    book.box((3.075,10.858,f+.745,3.497,11.759,f+.795))
    fixture(p,"lounge-side-cabinet","Wall-side low cabinet",book,r,"wood_high",ALUMNI)

def pantry(p):
    f=p.f;r="L1-PANTRY"
    cabinet=Solids();worktop=Solids(); sink=Solids();tap=Solids();urn=Solids()
    cabinet.box((3.78,11.49,f+.062,5.78,12.14,f+.848))
    for i in range(3):
        x=3.82+i*.648
        cabinet.box((x,11.47,f+.113,x+.594,11.491,f+.782))
        tap.rod((x+.48,11.444,f+.663),(x+.58,11.444,f+.663),.015,8)
    basin=(4.00,11.62,4.59,12.04)
    for a,b,c,d in ((3.74,11.42,5.85,basin[1]),(3.74,basin[3],5.85,12.18),
                    (3.74,basin[1],basin[0],basin[3]),(basin[2],basin[1],5.85,basin[3])):
        worktop.box((a,b,f+.848,c,d,f+.909))
    sink.box((4.02,11.67,f+.655,4.57,12.002,f+.675))
    for a,b,c,d in ((4.00,11.62,4.59,11.67),(4.00,12.002,4.59,12.04),
                    (4.00,11.667,4.025,12.002),(4.566,11.667,4.59,12.002)):
        sink.box((a,b,f+.668,c,d,f+.903))
    tap.rod((4.29,12.086,f+.90),(4.29,12.086,f+1.178),.021,12)
    tap.rod((4.29,12.086,f+1.178),(4.29,11.874,f+1.178),.021,12)
    tap.rod((4.29,11.874,f+1.178),(4.29,11.874,f+1.118),.021,12)
    circular(urn,5.32,11.77,f+.905,.315,.315,.05)
    circular(urn,5.32,11.77,f+.952,.265,.265,.369)
    circular(urn,5.32,11.77,f+1.321,.282,.282,.043)
    urn.rod((5.32,11.65,f+1.035),(5.32,11.55,f+1.035),.024,10)
    upper=Solids()
    for x,v in ((3.83,11.96),(5.53,11.96)):
        upper.box((x-.20,v-.181,f+1.69,x+.22,v+.185,f+2.205))
        upper.rod((x+.13,v-.205,f+1.815),(x+.13,v-.205,f+1.94),.014,8)
    for cid,label,geo,mat,role in (
        ("pantry-cabinet","Tea-prep base cabinets with fronts",cabinet,"wood_high","furniture"),
        ("pantry-worktop","Counter with sink opening",worktop,"stone","furniture"),
        ("pantry-sink","Inset sink bowl",sink,"metal","equipment"),
        ("pantry-tap","Tap and cabinet hardware",tap,"hardware","equipment"),
        ("pantry-kettle","Tea boiler with base and spout",urn,"metal","equipment"),
        ("pantry-wall-cupboards","Wall cupboards on either side of the north window",upper,"wood","furniture"),
    ):
        fixture(p,cid,label,geo,r,mat,ALUMNI,role=role)

def toilet(p):
    f=p.f;r="L1-WC"
    fix=Solids();bowl=Solids();basin=Solids();mirror=Solids()
    circular(fix,15.48,7.43,f,.46,.46,.345)
    fix.box((15.31,7.57,f+.36,15.66,7.82,f+.842))
    fix.box((15.28,7.58,f+.822,15.69,7.835,f+.881))
    for j in range(28):
        a=j*(2*pi/28)
        b=(j+1)*(2*pi/28)
        bowl.prism([(15.48+.234*cos(a),7.31+.293*sin(a)),
                    (15.48+.234*cos(b),7.31+.293*sin(b)),
                    (15.48+.172*cos(b),7.31+.231*sin(b)),
                    (15.48+.172*cos(a),7.31+.231*sin(a))],
                   f+.335,f+.447)
    circular(bowl,15.48,7.31,f+.275,.30,.38,.067)
    basin.box((15.26,6.03,f+.40,15.91,6.563,f+.825))
    for a,b,c,d in ((15.23,5.994,15.97,6.117),(15.23,6.444,15.97,6.59),
                    (15.23,6.11,15.405,6.452),(15.79,6.11,15.97,6.452)):
        basin.box((a,b,f+.822,c,d,f+.878))
    basin.box((15.38,6.115,f+.803,15.81,6.449,f+.818))
    basin.rod((15.6,6.075,f+.87),(15.6,6.075,f+1.065),.018,9)
    basin.rod((15.6,6.075,f+1.065),(15.6,6.225,f+1.065),.019,9)
    mirror.box((15.27,5.997,f+1.119,15.91,6.022,f+1.685))
    fixture(p,"wc-pedestal-and-cistern","Toilet pedestal and cistern",fix,r,"paper",ALUMNI,role="equipment")
    fixture(p,"wc-bowl-and-seat","Physical toilet bowl and ring",bowl,r,"plaster",ALUMNI,role="equipment")
    fixture(p,"wc-washbasin-and-tap","Sink rim, pedestal and tap",basin,r,"paper",ALUMNI,role="equipment")
    fixture(p,"wc-mirror","Framed washroom mirror",mirror,r,"glass",ALUMNI,role="equipment")
    hardware=Solids()
    for y in (6.303,7.709):
        hardware.box((16.087,y-.11,f+2.19,16.145,y+.11,f+2.44))
        for i in range(5):
            z0=f+2.21+i*.04
            hardware.box((16.081,y-.086,z0,16.087,y+.086,z0+.018))
    fixture(p,"wc-exhaust-and-grille","Two internal ventilation grilles",hardware,r,"hardware",ALUMNI,role="equipment",obstacle=False)

def porch(p):
    floor=p.z["porch"];r="L1-S-PORCH"
    fixture(p,"porch-bench","Porch wood bench along the brick rail",bench_mesh(13.63,.60,floor,1.98,.37),
            r,"wood",["HERITAGE-P74-S"],bevel=.012)
    for x in (7.38,13.1):
        g=Solids()
        g.box((x-.19,.59,floor+3.17,x+.19,.815,floor+3.225))
        g.rod((x,.705,floor+3.218),(x,.705,floor+3.41),.025,9)
        fixture(p,"porch-lamp-"+str(x),"Fixture mounted beneath porch beam",g,r,"paper",["HERITAGE-P74-S"],
                role="equipment",obstacle=False)

def fit_out(model):
    reception(model)
    gallery(model)
    salon(model)
    lounge(model)
    pantry(model)
    toilet(model)
    porch(model)

