"""Footprint-specific room fitout, counted lecture seating and symposium equipment."""
from math import cos, exp, pi, sin

from mesh_parts import DESIGN, Shape


def furniture_desk(s,x,y,z,w=1.42,d=.61,h=.73):
    s.box(x-w/2,x+w/2,y-d/2,y+d/2,z+h,z+h+.047,"wood")
    for px in (x-w/2+.061,x+w/2-.061):
        for py in (y-d/2+.059,y+d/2-.059):
            s.box(px-.028,px+.028,py-.027,py+.027,z,z+h,"metal")
    s.box(x-w/2+.047,x+w/2-.05,y+d/2-.081,y+d/2-.034,z+.31,z+h,"wood")


def chair(edit,quality="student"):
    seat = Shape()
    depth=.47 if quality=="fixed" else .444
    width=.57 if quality=="fixed" else .454
    if quality=="fixed":
        seat.box(-.218,.217,-.13,.20,0,.051,"metal")
        for k in (-.224,.224):
            seat.box(k-.031,k+.031,-.063,.069,0,.51,"metal")
            seat.box(k-.036,k+.036,-.171,.178,.586,.638,"metal")
    else:
        for x in (-width/2+.045,width/2-.045):
            for y in (-depth/2+.051,depth/2-.052):
                seat.rod((x,y,0),(x,y,.479),.020,"metal",8)
    thick=.091 if quality=="fixed" else .063
    seat.box(-width/2+.026,width/2-.026,-depth/2+.018,depth/2-.016,.444-thick/4,.444+thick,"seat")
    for x in (-width/2+.061,width/2-.061):
        seat.rod((x,-depth/2+.038,.43),(x,-depth/2-.010,.914),.024,"metal",9)
    seat.box(-width/2+.032,width/2-.032,-depth/2-.044,-depth/2+.031,.62,.945,"seat")
    if quality=="fixed":
        seat.box(-.180,.179,-depth/2-.086,-depth/2-.043,.718,.888,"wood")
        seat.box(-.065,.067,-depth/2-.100,-depth/2-.087,.788,.820,"metal")
    return seat


def low_console(s,x,y,z,w=1.44):
    s.box(x-w/2,x+w/2,y-.28,y+.29,z+.042,z+.742,"wood")
    s.box(x-w/2+.015,x+w/2-.015,y-.302,y+.306,z+.737,z+.791,"wood")
    for i in (-.35,0,.35):
        dx=x+i*w
        s.rod((dx-.055,y-.316,z+.435),(dx+.055,y-.316,z+.435),.015,"metal",8)


def storage(s,x,y,z,w=1.28,back=.37,h=1.87):
    for u in (x-w/2,x+w/2-.035):
        s.box(u,u+.035,y-back/2,y+back/2,z,z+h,"wood")
    s.box(x-w/2,x+w/2,y+back/2-.028,y+back/2,z,z+h,"wood")
    for i in range(6):
        k=z+.053+i*(h-.07)/5
        s.box(x-w/2+.035,x+w/2-.034,y-back/2,y+back/2-.029,k-.03,k,"wood")
        if i>=5:
            continue
        for j in range(8):
            u=x-w/2+.10+.124*j
            s.box(u,u+.07+.014*(j%3),y-back/2+.026,y+.003,k,k+.16+.041*((i+j)%3),
                  ("board","metal","wood")[(i+2*j)%3])


def screen(s,x,y,z,w,h,clear=.020):
    s.box(x-w/2-.049,x+w/2+.049,y-.036,y+.057,z-.051,z+h+.071,"frame")
    s.box(x-w/2,x+w/2,y-.074-clear,y-.042,z,z+h,"white")
    s.box(x-w/2-.052,x+w/2+.052,y-.101,y+.06,z+h,z+h+.081,"metal")


def projector(s,x,y,z,top):
    s.rod((x,y,z+.08),(x,y,top),.035,"metal",10)
    s.box(x-.227,x+.227,y-.17,y+.171,z-.044,z+.089,"white")
    s.rod((x+.11,y+.16,z+.014),(x+.11,y+.239,z+.014),.056,"frame",10)


def desk_monitor(s,x,y,z):
    s.box(x-.224,x+.224,y-.06,y+.033,z+.145,z+.45,"frame")
    s.box(x-.196,x+.196,y-.067,y-.059,z+.172,z+.423,"glass")
    s.box(x-.034,x+.034,y-.030,y-.008,z+.023,z+.15,"metal")
    s.box(x-.13,x+.13,y-.074,y+.06,z+.006,z+.035,"metal")
    s.box(x-.203,x+.147,y-.292,y-.158,z+.007,z+.035,"frame")


def teatable(s,x,y,z,rad=.45,h=.72):
    for a in range(4):
        theta=pi*a/2+pi/4
        dx=.68*rad*cos(theta)
        dy=.68*rad*sin(theta)
        s.rod((x+dx,y+dy,z),(x+dx,y+dy,z+h),.028,"metal",8)
    s.rod((x,y,z+h),(x,y,z+h+.049),rad,"wood",20)


def planters(s,x,y,z):
    s.rod((x,y,z),(x,y,z+.48),.23,"concrete",14,.283)
    s.rod((x,y,z+.49),(x,y,z+.56),.256,"plinth",14)
    for i in range(7):
        phi=i*2*pi/7
        dx,dy=cos(phi)*.27,sin(phi)*.27
        tip=(x+dx,y+dy,z+.91+(i%3)*.077)
        s.rod((x,y,z+.56),tip,.019,"metal",6)
        s.ellipsoid(tip,(.125,.092,.096),"board",10,7)


def artifact_text_strokes(s,x,y,z,style=0):
    for j in range(3):
        offset=.058*j
        s.box(x-.09,x+.10,y-.013,y+.012,z+offset,z+offset+.014,"plinth")
    s.box(x-.015,x+.001,y-.013,y+.013,z-.009,z+.131,"plinth")
    if style%2:
        s.box(x-.081,x-.069,y-.013,y+.013,z+.006,z+.105,"plinth")


def portrait_loft(s, center, sections,mat,n=30):
    x,y,z=center
    vertices=[]
    for height, xr, yr, dx, dy in sections:
        for i in range(n):
            theta=2*pi*i/n
            vertices.append((x+dx+xr*cos(theta),y+dy+yr*sin(theta),z+height))
    faces=[tuple(reversed(range(n)))]
    for level in range(len(sections)-1):
        start=level*n
        faces.extend((start+i,start+(i+1)%n,start+(i+1)%n+n,start+i+n) for i in range(n))
    start=(len(sections)-1)*n
    faces.append(tuple(start+i for i in range(n)))
    s.add(vertices,faces,mat)


def portrait(m,room,key,level,z):
    x,y=10.9,21.25
    base=z+1.22
    pedestal=Shape().box(x-.61,x+.61,y-.465,y+.465,z,z+.092,"plinth")
    pedestal.box(x-.505,x+.505,y-.391,y+.391,z+.092,base-.038,"dark")
    pedestal.box(x-.53,x+.53,y-.419,y+.419,base-.039,base,"plinth")
    pedestal.box(x-.16,x+.16,y-.403,y-.389,z+.75,z+.855,"metal")
    m.add(key+"-portrait-plinth","fixture",pedestal,level,"姜立夫像深色台座","photo_estimated",
          ["SYSU-STATUE-2024","MATH-CENTENARY-2024"],room=room["id"],level=level,walk="obstacle",view="portrait")
    bust=Shape()
    portrait_loft(bust,(x,y,base),[(0,.395,.243,0,.008),(.102,.434,.245,0,.010),
        (.240,.429,.218,0,.027),(.365,.340,.192,-.004,.035),(.475,.245,.144,-.01,.021),
        (.522,.170,.130,-.008,.013),(.574,.119,.110,-.014,.009)],"sculpture")
    # Sculpt the front of the head as one surface so its cheeks, brow and nose join the face.
    n=64
    head=[]
    sections=[
        (.499,.104,.108,.017),(.552,.113,.121,.007),(.612,.135,.124,-.006),
        (.663,.169,.148,-.003),(.717,.196,.161,.009),(.772,.187,.158,.014),
        (.836,.175,.149,.019),(.881,.177,.145,.020),(.926,.184,.139,.019),
        (.965,.155,.117,.022),(.992,.098,.088,.024),(1.003,.035,.034,.026)
    ]
    def bump(sx,h,cx,cz,wx,wz):
        return exp(-((sx-cx)/wx)**2-((h-cz)/wz)**2)
    layers=[]
    for a,b in zip(sections,sections[1:]):
        for j in range(5):
            f=j/5
            layers.append(tuple(u+(v-u)*f for u,v in zip(a,b)))
    layers.append(sections[-1])
    for h,rx,ry,cy in layers:
        for i in range(n):
            theta=i*2*pi/n
            xx=rx*cos(theta)
            frontal=max(0.0,-sin(theta))**3
            relief=0.028*bump(xx,h,0,.729,.040,.083)+.043*bump(xx,h,0,.691,.043,.027)
            relief+=.017*bump(xx,h,0,.644,.100,.028)-.008*bump(xx,h,0,.623,.083,.006)
            for side in (-1,1):
                relief-=.017*bump(xx,h,side*.083,.752,.051,.035)
                relief+=.013*bump(xx,h,side*.093,.781,.065,.022)
                relief+=.018*bump(xx,h,side*.111,.700,.053,.042)
            head.append((x+xx-.011,y+cy+ry*sin(theta)-frontal*relief,base+h))
    faces=[tuple(reversed(range(n)))]
    for row in range(len(layers)-1):
        faces.extend((row*n+i,row*n+(i+1)%n,(row+1)*n+(i+1)%n,(row+1)*n+i) for i in range(n))
    faces.append(tuple((len(layers)-1)*n+i for i in range(n)))
    bust.add(head,faces,"sculpture")
    for sg in (-1,1):
        bust.ellipsoid((x-.012+sg*.187,y+.008,base+.726),(.028,.041,.066),"sculpture",20,12)
        rx,ry=.066,.043
        cx=x-.011+sg*.086
        points=[(cx+rx*cos(j*pi/16),y-.141-.015*cos(j*pi/16)**2,base+.747+ry*sin(j*pi/16)) for j in range(32)]
        for a,b in zip(points,points[1:]+points[:1]):
            bust.rod(a,b,.0048,"sculpture",6)
        bust.rod((cx+sg*.063,y-.143,base+.754),(x-.012+sg*.191,y-.073,base+.752),.0058,"sculpture",6)
        bust.rod((x-.012+sg*.096,y-.151,base+.508),(x-.011+sg*.181,y-.197,base+.254),.006,"sculpture",9)
        bust.rod((x-.011+sg*.181,y-.197,base+.254),(x-.011+sg*.083,y-.226,base+.304),.008,"sculpture",9)
    bust.rod((x-.039,y-.162,base+.757),(x+.022,y-.164,base+.758),.0053,"sculpture",8)
    portrait_loft(bust,(x-.012,y-.113,base+.49),
                  [(0,.008,.014,-.004,.026),(.036,.024,.036,-.004,.011),
                   (.076,.047,.052,-.001,0),(.131,.053,.053,0,.003),
                   (.158,.041,.040,.002,.009)],"sculpture",28)
    for i in range(7):
        sx=-.117+.035*i
        bust.rod((x+sx,y-.073,base+.925),(x+sx*.74,y-.024,base+.974),.006,"sculpture",8)
    bust.rod((x-.057,y-.163,base+.637),(x+.033,y-.170,base+.64),.0036,"sculpture",7)
    obj=m.add(key+"-portrait-candidate","exhibit",bust,"portrait_candidate","姜立夫半身像 · 同物正面拟合候选","photo_estimated",
              ["SYSU-STATUE-2024","MATH-CENTENARY-2024"],room=room["id"],level=level,view="portrait")
    obj["artifact_approval"]="candidate | frontal photographs only | rear forms inferred"
    for q in obj.data.polygons:
        q.use_smooth=True
    wall=Shape().box(7.97,13.26,22.49,22.68,z+.066,z+2.90,"concrete")
    for r in range(5):
        for c in range(8):
            if (c+r)%7==0:
                continue
            xx=8.25+c*.581
            zz=z+.48+r*.431
            dy=22.475-.017*((r+2*c)%4)
            wall.box(xx,xx+.42,dy,22.54,zz,zz+.285,"white")
            words={(2,1):"式",(3,5):"全",(3,7):"正"}
            if (r,c) in words:
                wall.engraved_label(words[r,c],(xx+.20,dy-.003,zz+.049),.196,"concrete")
    m.add(key+"-portrait-reliefwall","trim",wall,level,"浮凸字块及墙面压条","photo_estimated",
          ["SYSU-STATUE-2024"],room=room["id"],level=level,view="portrait")
    return [key+"-portrait-plinth",key+"-portrait-reliefwall"]


def auditorium(m,room,key,level,z,top):
    a,b,c,d=room["rect_uv_m"]
    scene=Shape()
    audience=Shape()
    chairshape=chair(True,"fixed")
    rows=10
    height_step=.112
    row_pitch=1.055
    first_row=b+3.10
    stage_center=(a+c)/2
    seat_ids=[]
    for row in range(rows):
        y=first_row+row_pitch*row
        tier=z+(rows-row)*height_step
        audience.box(a+.75,c-.74,y-.526,y+.529,z+.005,tier,"concrete")
        for column in range(15):
            if (row,column)==(0,14):
                continue
            x=a+1.45+.686*column+1.006*(column//5)
            name=f"{key}-seat-{row+1:02d}-{column+1:02d}"
            geometry=Shape().append(chairshape,(x,y),tier)
            obj=m.add(name,"seat",geometry,level,state="photo_estimated",sources=["VENUES-2026","MATH-CENTENARY-2024"],
                      room="209",level=level,view="furniture")
            obj["seat_class"]="fixed";obj["seat_row"]=row+1;obj["seat_number"]=column+1
            seat_ids.append(name)
    aisles=(a+5.04,a+9.476)
    first_tier=first_row-.526
    risers=7
    run=(first_tier-(b+.98))/risers
    for x in aisles:
        for i in range(risers):
            y=b+.98+i*run
            audience.box(x-.522,x+.522,y,y+run,z+.004,z+1.12*(i+1)/risers,"concrete")
    stage_floor=Shape().box(a+.69,c-.71,d-3.37,d-.22,z,z+.375,"wood")
    stage_steps=[]
    for i in range(3):
        y=d-4.04+.225*i
        tread_top=z+.125*(i+1)
        stage_floor.box(a+2.38,a+3.88,y,y+.225,z,tread_top,"wood")
        stage_steps.append((a+3.1,y+.113,tread_top))
    door=room["door"]["point"]
    x=aisles[0]
    front_row=first_row+row_pitch*(rows-1)
    route=[(door[0],b+.70,z),(x,b+.70,z)]
    route.extend((x,b+.98+(i+.48)*run,z+1.12*(i+1)/risers) for i in range(risers))
    route.extend((x,first_row+row_pitch*i,z+(rows-i)*height_step) for i in range(rows))
    route.extend([(x,front_row+.69,z),(x,d-4.63,z),(a+3.10,d-4.63,z)])
    route.extend(stage_steps)
    route.extend([(a+3.1,d-3.05,z+.375),(a+4.81,d-3.02,z+.375)])
    m.path(key+"-real-aisle-to-stage",level,route,.206)
    low_console(scene,a+2.94,d-1.46,z+.375,.96)
    scene.box(a+2.64,a+3.21,d-1.68,d-1.15,z+1.18,z+1.44,"wood")
    scene.rod((a+2.93,d-1.45,z+1.40),(a+2.96,d-1.36,z+1.70),.013,"metal",9)
    screen(scene,stage_center,d-.38,z+1.36,5.58,2.24)
    screen(scene,c-2.60,d-.38,z+1.51,2.42,1.91)
    for x in (stage_center,c-2.66):
        projector(scene,x,d-6.9,z+3.62,top)
    for x in (a+.38,c-.42):
        side=1 if x<stage_center else -1
        for h in (1.92,2.65,3.37):
            root=x+side*.011
            scene.box(root-.14,root+.14,d-2.06,d-1.75,z+h,z+h+.33,"frame")
        for i in range(15):
            y=b+1.32+i*1.02
            scene.box(x-.05,x+.05,y-.32,y+.30,z+1.05,z+3.67,"wood")
            if i%3==0:
                scene.box(x-.06,x+.060,y-.016,y+.025,z+.92,z+3.72,"white")
    for y in [b+2.5,b+5.85,b+10.0,d-2.0]:
        for x in (stage_center-3.7,stage_center,stage_center+3.7):
            scene.box(x-.24,x+.24,y-.147,y+.147,top-.069,top,"white")
    m.add(key+"-tiered-floor","floor",audience,level,"报告厅固定排座高差及侧通道",
          "photo_estimated",["MATH-209-2019","MATH-CENTENARY-2024"],room="209",level=level,walk="support",
          view="furniture")
    m.add(key+"-stage-floor","stage",stage_floor,level,"舞台实际地板和三级踏步",
          "photo_estimated",["MATH-209-2019","MATH-CENTENARY-2024"],room="209",level=level,walk="support",view="furniture")
    m.add(key+"-stage-and-av","equipment",scene,level,"舞台主副幕、扩声和吊投影",
          "photo_estimated",["VENUES-2026","MATH-CENTENARY-2024"],room="209",level=level,view="furniture")
    return [*seat_ids,key+"-tiered-floor",key+"-stage-floor",key+"-stage-and-av"]


def classroom(m,room,key,level,z,top):
    a,b,c,d=room["rect_uv_m"]
    east=room["id"]=="415"
    flip=1 if east else -1
    face=c if east else a
    seats=[]
    regular=chair(True)
    tables=Shape()
    height=top-z
    for row in range(6):
        x=face-flip*(2.70+row*1.17)
        for col in range(8):
            y=b+1.8+col*.722+1.28*(col//4)
            name=f"{key}-seat-{row+1:02d}-{col+1:02d}"
            form=Shape().append(regular,(x,y),z,-pi/2 if east else pi/2)
            obj=m.add(name,"seat",form,level,state="photo_estimated" if east else "inferred",
                      sources=room["source_ids"],room=room["id"],level=level,view="furniture")
            obj["seat_class"]="classroom";obj["seat_row"]=row+1;obj["seat_number"]=col+1
            seats.append(name)
            if col%2==0:
                pair=Shape()
                furniture_desk(pair,0.,0.,0.,1.36,.594)
                tables.append(pair,(x+flip*.495,y+.359),z,-pi/2 if east else pi/2)
    cy=(b+d)/2-.18
    front=Shape()
    front.box(-3.12,3.22,-.18,-.075,1.04,2.43,"board")
    front.box(-3.16,3.25,-.207,-.066,1.01,1.08,"metal")
    screen(front,.10,-.30,1.12,2.95,1.86)
    low_console(front,3.25,-1.31,0,.91)
    desk_monitor(front,3.26,-1.25,.793)
    for side in (-1,1):
        x=side*4.08
        front.box(x-.19,x+.19,-.186,.065,2.37,2.66,"frame")
        front.box(x-.11,x+.11,-.107,.113,2.68,2.83,"white")
    front.box(-4.1,-3.58,-.668,-.216,0,1.83,"ceramic")
    for i in range(5):
        f=1.31+i*.067
        front.box(-4.058,-3.631,-.695,-.669,f,f+.021,"frame")
    projector(front,.03,-4.03,height-.42,height)
    for y in (-2.8,-5.0,-7.21):
        for x in (-2.75,0,2.75):
            front.box(x-.66,x+.66,y-.21,y+.21,height-.066,height,"white")
    for x in (-3.1,3.1):
        for y in (-1.95,-4.28,-6.31):
            front.box(x-.71,x+.71,y-.71,y+.71,height-.034,height,"ceiling")
    zone=Shape().append(front,(face-flip*.27,cy),z,-pi/2 if east else pi/2)
    m.add(key+"-long-desks","furniture",tables,level,room=room["id"],level=level,view="furniture",
          state="photo_estimated" if east else "inferred",sources=room["source_ids"])
    m.add(key+"-blackboard-and-instruments","equipment",zone,level,room=room["id"],level=level,view="furniture",
          state="photo_estimated" if east else "inferred",sources=room["source_ids"])
    return [*seats,key+"-long-desks",key+"-blackboard-and-instruments"]


def basic_fixture(m,room,key,level,z,top):
    a,b,c,d=room["rect_uv_m"]
    x,y=(a+c)/2,(b+d)/2
    w,h=c-a,d-b
    ident=room["id"]
    door=room["door"]["point"]
    seat=chair(True)
    shape=Shape()
    if ident.endswith("-WC") or ident=="1E":
        for i in range(2):
            xx=a+.70+i*min(1.35,w*.31)
            yy=d-.53
            shape.box(xx-.42,xx+.44,yy+.21,yy+.51,z,z+.69,"ceramic")
            shape.ellipsoid((xx,yy-.06,z+.35),(.276,.377,.194),"ceramic")
            shape.ellipsoid((xx,yy-.04,z+.503),(.207,.274,.046),"dark")
            shape.box(xx+.51,xx+.55,yy-1.11,yy+.47,z+.09,z+1.98,"wall")
        low_console(shape,x,b+.56,z,1.22)
        shape.ellipsoid((x,b+.58,z+.808),(.301,.223,.073),"ceramic")
        shape.rod((x,b+.69,z+.83),(x,b+.69,z+.99),.027,"metal")
        shape.box(x-.37,x+.37,b+.27,b+.302,z+1.02,z+1.72,"glass")
    elif ident=="305":
        low_console(shape,c-.83,d-.57,z,1.3)
        shape.box(a+.27,a+1.06,d-.83,d-.23,z,z+1.54,"ceramic")
        shape.box(a+.32,a+1.02,d-.868,d-.822,z+.24,z+1.47,"metal")
        shape.box(a+1.16,a+2.07,d-.88,d-.29,z+.81,z+1.49,"ceramic")
        shape.box(a+1.22,a+1.97,d-.919,d-.878,z+.95,z+1.36,"glass")
        teatable(shape,x,y,z,.42,.51)
        shape.append(seat,(x-1.05,y),z,pi/2)
        shape.append(seat,(x+1.05,y),z,-pi/2)
        storage(shape,a+.85,b+.43,z,1.12,.36,1.35)
    elif ident=="5MEET":
        cy=y+.35
        shape.ellipsoid((x,cy,z+.777),(1.86,3.27,.058),"wood",36,14)
        for sx in (-1,1):
            for sy in (-1,1):
                shape.box(x+sx*.94-.11,x+sx*.94+.11,cy+sy*1.77-.10,cy+sy*1.77+.10,z,z+.736,"wood")
        for i in range(7):
            yy=cy-2.72+i*.88
            for sx in (-1,1):
                shape.append(chair(True,"fixed"),(x+sx*2.12,yy),z,-sx*pi/2)
        screen(shape,x,d-.17,z+1.25,3.,1.75)
        projector(shape,x,d-3.78,z+2.71,top)
        for sx in (-1,1):
            xx=x+sx*1.87
            shape.box(xx-.113,xx+.113,d-.255,d-.073,z+1.06,z+1.94,"frame")
        for k in range(8):
            shape.box(c-.21,c-.181,b+.36+k*.396,b+.67+k*.396,z+1.74,z+2.61,"concrete")
    elif ident=="3EX":
        for h1,v in enumerate((y-.78,y+1.04)):
            for u in (x-2.22,x+2.32):
                shape.box(u-.54,u+.54,v-.35,v+.35,z,z+.77,"wood")
                shape.box(u-.551,u+.551,v-.355,v+.355,z+.77,z+.83,"frame")
                shape.box(u-.54,u+.54,v-.344,v-.322,z+.83,z+1.26,"glass")
                shape.box(u-.54,u+.54,v+.322,v+.344,z+.83,z+1.26,"glass")
                shape.box(u-.55,u+.55,v-.345,v+.345,z+1.26,z+1.286,"glass")
                shape.box(u-.24,u+.24,v-.15,v+.15,z+.835,z+.862,"ceramic")
                for i in range(4):
                    artifact_text_strokes(shape,u-.143+i*.088,v-.01,z+.87,i)
        for i in range(4):
            xx=a+1.13+i*(c-a-1.25)/4.2
            shape.box(xx-.49,xx+.49,d-.20,d-.086,z+.51,z+2.11,"white")
    elif ident in ("1A","1B","1F","2A","4A","7A"):
        for ptx,pty in [(x+min(.9,w*.16),y-.29),(a+.91,d-.97)]:
            if (ptx-door[0])**2+(pty-door[1])**2<2.75:
                continue
            teatable(shape,ptx,pty,z)
            shape.append(seat,(ptx-.66,pty),z,pi/2)
            shape.append(seat,(ptx+.68,pty),z,-pi/2)
        low_console(shape,c-1.12,d-.72,z,1.23)
        if ident in ("1A","1B"):
            for xx in (a+.74,c-.75):
                planters(shape,xx,d-.74,z)
            for v in (b+.77,d-.62):
                shape.rod((a+.28,v,top-.21),(c-.19,v,top-.21),.043,"metal",9)
            for xx in (x-1.25,x+1.2):
                shape.box(xx-.58,xx+.58,y-.18,y+.18,top-.07,top,"white")
    else:
        side=room["door_side"]
        xx=c-1.2 if side=="w" else a+1.38 if side=="e" else x
        yy=d-1.03 if side=="s" else b+1.04 if side=="n" else y
        if min(w,h)<4.4:
            xx=a+.9 if side!="w" else c-.91
        furniture_desk(shape,xx,yy,z,min(1.8,w*.55))
        shape.append(seat,(xx,yy-.66),z)
        desk_monitor(shape,xx,yy+.1,z+.78)
        yy2=b+.33 if side!="s" else d-.29
        xx2=c-.82 if side!="e" else a+.79
        storage(shape,xx2,yy2,z,min(1.41,w*.46),.53,1.91)
        if w>8 and h>6:
            for i in range(3):
                xx=a+1.2+i*1.55
                yy=y-.15
                if (xx-door[0])**2+(yy-door[1])**2>3.0:
                    furniture_desk(shape,xx,yy,z,1.2)
                    shape.append(seat,(xx,yy-.65),z)
                    desk_monitor(shape,xx,yy+.12,z+.78)
    suffix=key+"-functional-fittings"
    m.add(suffix,"furniture",shape,level,"具体房间家具与设备",state="photo_estimated" if ident in ("1A","1B","5MEET") else "inferred",
          sources=room.get("source_ids") or DESIGN,room=ident,level=level,view="furniture")
    refs=[suffix]
    if ident=="1A":
        refs.extend(portrait(m,room,key,level,z))
    return refs


def furnish(m,room,key,level,z,top):
    ident=room["id"]
    if ident=="209":
        return auditorium(m,room,key,level,z,top)
    if ident in ("415","416"):
        return classroom(m,room,key,level,z,top)
    return basic_fixture(m,room,key,level,z,top)
