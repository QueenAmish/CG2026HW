"""Sports equipment and editable furniture for every programmed 302 room."""
from __future__ import annotations

import math

import numpy as np

from gym_shell import HALL, L1, L2
from mesh_tools import Geometry

TEAM=("TEAM-21","NEW-PLAN")
PP=("INT-26-PP","INT-16-PP","RULE-COURTS")
TOOL=("NEW-PLAN",)
RULE=(*HALL,"RULE-COURTS")


def fixture(m,room,key,code,material,shape,sources,*,state="inferred",walk=None):
    layer="L1_fittings" if room.startswith("L1") else "L2_fittings"
    return m.save_mesh("302-"+key,shape,code,material,layer,sources,state=state,room=room,fixture=True,walk=walk)


def hoops(m):
    frame,glazing,rims,net=Geometry(),Geometry(),Geometry(),Geometry()
    for v,s in [(13.73,1),(-13.73,-1)]:
        for u in (-8.76,8.76):
            profile=v+s*.04
            for x in [u-.53,u+.53]:
                frame.tube((x,s*15.21,20.02),(x,profile,20.02),.043,8)
                frame.tube((x,s*15.21,21.07),(x,profile,20.30),.046,8)
            for a,b,z0,z1 in [(u-.95,u+.95,19.735,19.797),(u-.95,u+.95,20.826,20.888),
                               (u-.95,u-.889,19.79,20.855),(u+.889,u+.95,19.79,20.855)]:
                frame.box(a,b,profile-.04,profile+.039,z0,z1)
            frame.box(u-.13,u+.13,profile-.21,profile+.095,19.604,19.679)
            glazing.box(u-.899,u+.899,profile-.005,profile+.019,19.788,20.837)
            cy=profile-s*.26
            r=.233
            ring=[(u+r*math.cos(math.tau*k/34),cy+r*math.sin(math.tau*k/34),19.65) for k in range(34)]
            for a,b in zip(ring,ring[1:]+ring[:1]):
                rims.tube(a,b,.015,8)
            for k in range(14):
                t=math.tau*k/14
                a=(u+r*math.cos(t),cy+r*math.sin(t),19.637)
                b=(u+.137*math.cos(t+.185),cy+.137*math.sin(t+.185),19.247)
                net.tube(a,b,.004,6)
    for name,shape,mat in [("BASKET-BACKBOARDS",frame,"frame"),("BASKET-PANELS",glazing,"glass"),
                           ("BASKET-RIMS",rims,"steel"),("BASKET-NETS",net,"light")]:
        fixture(m,"L1-HALL","HALL-"+name,"equipment",mat,shape,RULE,state="photo_estimated")


def volleyball(m):
    mats,lines=Geometry(),Geometry()
    for i,(u0,u1,v0,v1) in enumerate(m.design["hall_program"]["volleyball_rects_uv_m"],1):
        mats.box(u0,u1,v0,v1,L1-.002,L1+.006)
        for x in (u0+.025,u1-.025):
            lines.box(x-.025,x+.025,v0+.025,v1-.025,L1+.004,L1+.010)
        for y in (v0+.025,-3.00,0.,3.00,v1-.025):
            lines.box(u0+.049,u1-.049,y-.025,y+.025,L1+.004,L1+.010)
        posts,sockets,padding,cord,thread,antenna=Geometry(),Geometry(),Geometry(),Geometry(),Geometry(),Geometry()
        for x in (u0-.585,u1+.585):
            sockets.tube((x,0,L1-.008),(x,0,L1+.061),.158,18)
            posts.tube((x,0,L1+.038),(x,0,L1+2.60),.053,16)
            padding.tube((x,0,L1+.09),(x,0,L1+1.725),.126,16)
            padding.tube((x,0,L1+1.725),(x,0,L1+1.793),.112,16)
        for x in (u0,u1):
            antenna.tube((x,0,L1+2.03),(x,0,L1+3.20),.011,8)
        low,high=L1+1.439,L1+2.435
        cord.tube((u0-.57,0,high),(u1+.57,0,high),.019,8)
        cord.tube((u0-.57,0,low),(u1+.57,0,low),.011,8)
        for x in np.linspace(u0-.35,u1+.35,100):
            thread.tube((float(x),0,low),(float(x),0,high),.0032,4)
        for z in np.linspace(low,high,12):
            thread.tube((u0-.355,0,float(z)),(u1+.355,0,float(z)),.0032,4)
        for tag,shape,material in [("POSTS",posts,"steel"),("PADDED-POSTS",padding,"equipment"),("SOCKETS",sockets,"frame"),
                                   ("NET-BANDS",cord,"light"),("NET-MESH",thread,"frame"),("ANTENNA",antenna,"light")]:
            fixture(m,"L1-HALL",f"VB-{i}-{tag}","equipment",material,shape,RULE,state="photo_estimated",
                    walk="obstacle" if tag in ("PADDED-POSTS",) else None)
        x=u1+1.26 if i==2 else u0-1.26
        ref,steps,seat=Geometry(),Geometry(),Geometry()
        for y in (-.41,.36):
            ref.tube((x-.37,y,L1),(x-.26,y,L1+1.67),.022)
            ref.tube((x+.39,y,L1),(x+.23,y,L1+1.67),.022)
            ref.tube((x-.26,y,L1+1.67),(x+.23,y,L1+1.67),.021)
        for z in [.26,.54,.84,1.12]:
            steps.box(x-.30,x+.255,.200,.36,L1+z-.044,L1+z)
        seat.box(x-.29,x+.27,-.39,.365,L1+1.24,L1+1.30)
        seat.box(x-.28,x+.26,-.375,-.31,L1+1.30,L1+1.70)
        for tag,shape,material in [("FRAME",ref,"steel"),("RUNG",steps,"frame"),("SEAT",seat,"wood")]:
            fixture(m,"L1-HALL",f"VB-{i}-REFEREE-{tag}","equipment",material,shape,RULE,state="photo_estimated",
                    walk="obstacle")
    fixture(m,"L1-HALL","HALL-SPORT-PANELS","sport_floor","playing",mats,RULE,state="photo_estimated",walk="support")
    fixture(m,"L1-HALL","HALL-COURT-MARKINGS","sport_marking","line",lines,RULE,state="documented")


def spectator_chair(seats,feet,x,y,z,rotation=0):
    angle=math.radians(rotation)
    c,s=math.cos(angle),math.sin(angle)
    def xyz(a,b,h):
        return x+c*a-s*b,y+s*a+c*b,z+h
    seats.oriented_box(xyz(0,0,.443),(.44,.421,.071),rotation)
    seats.oriented_box(xyz(0,.174,.64),(.436,.074,.383),rotation)
    for a in (-.158,.158):
        for b in (-.141,.151):
            feet.tube(xyz(a,b,.424),xyz(a*1.12,b*1.21,.022),.018,8)
            feet.tube(xyz(a*1.12,b*1.21,.002),xyz(a*1.12,b*1.21,.034),.024,7)
        feet.tube(xyz(a,-.154,.388),xyz(a,.164,.388),.014,8)


def bench(wood,base,x,y,z,length=1.55,rotation=0):
    angle=math.radians(rotation)
    c,s=math.cos(angle),math.sin(angle)
    def xyz(a,b,h):
        return x+c*a-s*b,y+s*a+c*b,z+h
    wood.oriented_box(xyz(0,0,.443),(length,.33,.075),rotation)
    for x0 in (-length*.39,length*.39):
        for y0 in (-.125,.125):
            base.tube(xyz(x0,y0,.019),xyz(x0,y0,.433),.024,8)


def ball_rack(shape,balls,x,y,z,width=1.02,deep=.55):
    d=deep*.5
    w=width*.5
    for a,b in [(-w,-d),(w,-d),(w,d),(-w,d)]:
        shape.tube((x+a,y+b,z+.035),(x+a,y+b,z+.85),.018,8)
        shape.tube((x+a,y+b,z+.015),(x+a,y+b,z+.049),.047,12)
    for zz in (.12,.40,.83):
        for a,b,c,e in [(-w,-d,w,-d),(w,-d,w,d),(w,d,-w,d),(-w,d,-w,-d)]:
            shape.tube((x+a,y+b,z+zz),(x+c,y+e,z+zz),.013,8)
    for a in np.linspace(-w,w,11):
        shape.tube((x+a,y-d,z+.41),(x+a,y-d,z+.81),.008,6)
        shape.tube((x+a,y+d,z+.41),(x+a,y+d,z+.81),.008,6)
    for a in (-.30,-.1,.10,.30):
        for c in (-.125,.123):
            balls.ball((x+a,y+c,z+.525+.03*math.cos(a*6)),.103,12,6)


def divider(m):
    bottom,top=L1+.145,23.66
    cloth,curtain_strips,mesh,rail=Geometry(),Geometry(),Geometry(),Geometry()
    y0,y1=-12.52,12.35
    ys=np.linspace(y0,y1,270)
    points=[]
    for y in ys:
        x=.038*math.sin(y*13.5)+.015*math.sin(y*26.)
        sag=.012*math.sin(y*2.0)
        points.extend([(x,y,bottom+sag),(x*.92,y,top)])
    faces=[]
    for i in range(len(ys)-1):
        faces.append((i*2,i*2+2,i*2+3,i*2+1))
    cloth.add(points,faces)
    for y in np.linspace(y0,y1,13):
        curtain_strips.tube((.012,float(y),bottom+.025),(.012,float(y),top-.021),.012,6)
    for y in np.linspace(y0,y1,82):
        y=float(y)
        mesh.tube((0.,y,top), (0.,y,25.86),.0083,6)
    for z in np.linspace(top,25.86,17):
        mesh.tube((0.,y0,float(z)),(0.,y1,float(z)),.006,5)
    rail.tube((0.,y0,25.880),(0.,y1,25.880),.045,10)
    for y in np.linspace(y0,y1,14):
        rail.tube((0.,float(y),25.88),(.0,float(y),26.055),.018,8)
    for key,shape,mat in [("FABRIC",cloth,"textile"),("HEMS",curtain_strips,"equipment"),
                          ("UPPER-BALL-NET",mesh,"light"),("OVERHEAD-RIG",rail,"steel")]:
        fixture(m,"L1-HALL","HALL-DIVIDER-"+key,"sports_divider",mat,shape,HALL,state="photo_estimated",
                walk="obstacle" if key=="FABRIC" else None)


def wall_pads(m):
    pads=Geometry()
    for code,v in [("N",15.043),("S",-15.043)]:
        cuts=[(-1.19,1.19),(13.31,15.59)] if code=="N" else []
        n0,n1=sorted((v,v*.992))
        for x in np.linspace(-17.328,17.328,30):
            a,b=float(x)-.538,float(x)+.538
            if not any(a<b1+.008 and b>a1-.008 for a1,b1 in cuts):
                m.bar(pads,"u",a,b,n0,n1,L1+.040,19.046)
    for side,s in [("E",1),("W",-1)]:
        p=s*17.99
        n0,n1=sorted((p,p*.994))
        for y in np.linspace(-14.67,14.65,26):
            cuts=m.window_openings[f"302-A-{side}-INNER-STRUCTURE"]
            a,b=float(y)-.548,float(y)+.548
            if not any(b>l-.04 and a<r+.04 and z<19.12 for l,r,z,t in cuts):
                m.bar(pads,"v",a,b,n0,n1,L1+.036,19.051)
    fixture(m,"L1-HALL","HALL-IMPACT-PADS","equipment","cushion",pads,HALL,state="photo_estimated",walk="obstacle")


def court_furnishings(m):
    hoops(m)
    volleyball(m)
    divider(m)
    wall_pads(m)
    cabinets,chairs,legs,benches,ball_frames,balls=Geometry(),Geometry(),Geometry(),Geometry(),Geometry(),Geometry()
    for s in (-1,1):
        for y in np.arange(-5.8,5.10,.95):
            if (s<0 and -.16<y<3.1) or (s>0 and y>3.4):
                continue
            spectator_chair(chairs,legs,s*16.37,float(y),L1,-90*s)
        for y in (-7.98,5.68):
            bench(benches,legs,s*16.72,y,L1,length=1.55,rotation=90)
        ball_rack(ball_frames,balls,s*13.89,13.08,L1)
    for x in (-16.43,16.47):
        cabinets.box(x-.59,x+.59,13.86,14.39,L1,L1+.86)
        cabinets.box(x-.54,x+.54,13.80,13.92,L1+.78,L1+.91)
    for tag,shape,mat,role in [
        ("MOVABLE-SEATS",chairs,"coping","furniture"),("SEAT-LEGS-AND-BENCH-SUPPORTS",legs,"steel","furniture"),
        ("SIDELINE-BENCHES",benches,"wood","furniture"),("BALL-CARTS",ball_frames,"frame","equipment"),
        ("BALLS",balls,"trim","equipment"),("SCORER-TABLES",cabinets,"wood","furniture"),
    ]:
        fixture(m,"L1-HALL","HALL-"+tag,role,mat,shape,HALL,state="photo_estimated",walk="obstacle" if tag in ("MOVABLE-SEATS","SIDELINE-BENCHES") else None)
    score=Geometry()
    score.box(17.913,18.030,7.54,9.56,21.62,22.57)
    score.box(-18.044,-17.910,-10.42,-8.42,21.51,22.43)
    fixture(m,"L1-HALL","HALL-TIME-AND-SCORE","equipment","black",score,HALL,state="photo_estimated")


def shelving(s,x,y,z,w=.9,d=.37,h=1.8):
    for leg in (-1,1):
        for l in (-1,1):
            a,b=x+leg*(w*.5-.018),y+l*(d*.5-.018)
            s.box(a-.018,a+.018,b-.018,b+.018,z,z+h)
    for n in range(4):
        height=z+.115+n*(h-.22)/3
        s.box(x-w*.5,x+w*.5,y-d*.5,y+d*.5,height,height+.032)


def storage_cases(s,doors,x,y,z,width=2.2,d=.50,n=4):
    for i in range(n):
        left=x-width*.5+i*(width/n)
        right=left+width/n-.014
        s.box(left,right,y-d*.50,y+d*.50,z+.065,z+1.77)
        doors.box(left+.012,right-.012,y-d*.50-.031,y-d*.50+.004,z+.111,z+1.71)
        handle=right-.085
        doors.tube((handle,y-d*.50-.054,z+.876),(handle,y-d*.50-.054,z+1.052),.013,8)


def padded_stack(c,x,y,z):
    for i in range(6):
        oy=y+.012*math.cos(i*.7)
        c.box(x-.65,x+.65,oy-.34,oy+.34,z+i*.055,z+i*.055+.047)


def desk(top,leg,x,y,z,w=1.50,d=.69,height=.775):
    top.box(x-w/2,x+w/2,y-d/2,y+d/2,z+height-.047,z+height)
    for p in [-1,1]:
        for q in [-1,1]:
            a,b=x+p*(w*.5-.075),y+q*(d*.5-.057)
            leg.box(a-.025,a+.025,b-.025,b+.025,z,z+height-.035)


def door_lobby(m,room,x,y,z):
    s,b,legs,desk_top=Geometry(),Geometry(),Geometry(),Geometry()
    bench(b,legs,x,y+.7,z,length=2.17)
    shelving(s,x-.86,y+1.45,z,w=1.27,h=1.1)
    if room=="L1-E-FOY":
        desk(desk_top,legs,27.25,-12.72,z,w=2.15,d=.77,height=1.06)
        s.box(26.20,26.37,-12.94,-12.55,z+1.05,z+1.34)
        s.box(25.99,26.48,-12.90,-12.81,z+1.30,z+1.56)
    else:
        desk(desk_top,legs,-27.80,-13.01,z,w=1.64,d=.57,height=.83)
    for tag,g,ma in [("RACKS",s,"frame"),("BENCHES",b,"wood"),("SUPPORTS",legs,"steel"),("SERVICE",desk_top,"wood")]:
        fixture(m,room,room[3:]+"-"+tag,"furniture",ma,g,("USE-DESK","NEW-PLAN"),walk="obstacle" if tag=="BENCHES" else None)


def lavatory(m,room,x,y,z,*,shower=False):
    fittings,partitions,plumbing=Geometry(),Geometry(),Geometry()
    for i in range(2 if room=="L1-E-WC" else 1):
        xx=x+i*1.14
        cy=y+.28
        widths=[(.16,.215),(.193,.24),(.21,.261),(.135,.184),(.105,.148)]
        heights=[.18,.38,.445,.434,.24]
        rings=[]
        for (w,d),h in zip(widths,heights):
            rings.extend((xx+w*math.cos(math.tau*k/22),cy+d*math.sin(math.tau*k/22),z+h) for k in range(22))
        quads=[]
        for j in range(4):
            for k in range(22):
                p=j*22+k
                n=j*22+(k+1)%22
                quads.append((p,n,n+22,p+22))
        quads.append(tuple(range(88,110)))
        fittings.add(rings,quads)
        fittings.box(xx-.142,xx+.142,cy+.229,cy+.340,z+.24,z+.52)
        fittings.box(xx-.12,xx+.12,cy-.162,cy+.167,z,z+.21)
        partitions.box(xx-.49,xx-.442,cy-.80,cy+.54,z+.02,z+2.12)
        partitions.box(xx+.46,xx+.506,cy-.82,cy+.54,z+.02,z+2.12)
        plumbing.tube((xx-.39,cy-.17,z+.75),(xx-.39,cy+.31,z+.75),.020)
    bx=x+.02
    by=y-1.71
    fittings.box(bx-.42,bx+.42,by-.24,by+.24,z+.795,z+.84)
    fittings.box(bx-.387,bx+.387,by+.132,by+.21,z+.84,z+.896)
    fittings.box(bx-.386,bx-.303,by-.19,by+.15,z+.836,z+.882)
    fittings.box(bx+.302,bx+.386,by-.19,by+.15,z+.836,z+.882)
    fittings.box(bx-.302,bx+.302,by-.19,by-.13,z+.837,z+.879)
    plumbing.tube((bx,by+.155,z+.84),(bx,by+.155,z+1.005),.014)
    plumbing.tube((bx,by+.15,z+1.005),(bx,by+.005,z+1.005),.014)
    plumbing.tube((bx,by,z+.49),(bx,by,z+.805),.020)
    if shower:
        q=x+1.35
        fittings.box(q-.56,q+.56,y-.45,y+.72,z+.001,z+.084)
        partitions.box(q+.53,q+.587,y-.7,y+.75,z+.08,z+2.25)
        partitions.box(q-.56,q-.502,y-.7,y+.75,z+.08,z+2.25)
        plumbing.tube((q,y+.59,z+.18),(q,y+.59,z+2.005),.019)
        plumbing.tube((q,y+.59,z+2.005),(q,y+.37,z+2.035),.02)
        plumbing.tube((q,y+.37,z+2.032),(q,y+.37,z+2.010),.081)
        plumbing.tube((q-.55,y-.64,z+2.05),(q+.56,y-.64,z+2.05),.017)
    for key,piece,mat in [("CERAMICS",fittings,"light"),("PARTITIONS",partitions,"base"),("FITTINGS",plumbing,"steel")]:
        fixture(m,room,room[3:]+"-"+key,"sanitary_equipment",mat,piece,TEAM if room=="L1-W-WET" else TOOL)


def arena_wing_furnishings(m):
    door_lobby(m,"L1-E-FOY",27.77,-15.0,L1)
    door_lobby(m,"L1-W-FOY",-27.73,-15.0,L1)
    for room,x,y,s in [("L1-E-KIT",27.73,-2.53,1),("L1-W-KIT",-27.62,-1.09,-1),
                        ("L1-B-WORK",-6.98,21.88,-1),("L1-W-TEAM-KIT",-27.96,8.9,-1),
                        ("L2-E-STORE",26.95,-13.6,1)]:
        z=L2 if room.startswith("L2") else L1
        shelves,gear,balls=Geometry(),Geometry(),Geometry()
        shelving(shelves,x-1.03,y,z,w=1.55)
        shelving(shelves,x+1.07,y,z,w=1.6)
        padded_stack(gear,x,y-.59,z+.055)
        ball_rack(shelves,balls,x,y+1.08,z)
        src=TEAM if "TEAM" in room else ("INT-26-V","NEW-PLAN")
        for tag,g,ma in [("SHELVES",shelves,"frame"),("MATS",gear,"cushion"),("BALLS",balls,"coping")]:
            fixture(m,room,room[3:]+"-"+tag,"equipment",ma,g,src)
    lock,doors,b,metal=Geometry(),Geometry(),Geometry(),Geometry()
    storage_cases(lock,doors,27.85,5.26,L1,width=3.51,n=7)
    bench(b,metal,25.91,4.36,L1,length=2.26,rotation=90)
    for tag,g,mat in [("LOCKERS",lock,"wood"),("LOCKER-DOORS",doors,"frame"),("DRESSING-BENCH",b,"wood"),("BENCH-BASE",metal,"steel")]:
        fixture(m,"L1-E-LOCK","E-LOCK-"+tag,"furniture",mat,g,TOOL)
    lavatory(m,"L1-E-LOCK",26.35,7.24,L1,shower=True)
    lavatory(m,"L1-E-WC",27.17,13.78,L1)
    lavatory(m,"L1-W-WET",-28.61,13.86,L1,shower=True)
    shelf,fan,duct=Geometry(),Geometry(),Geometry()
    shelf.box(5.14,7.98,19.63,22.42,L1,L1+.177)
    shelf.box(5.28,7.83,19.82,22.28,L1+.164,L1+1.44)
    fan.tube((6.65,19.74,L1+.83),(6.65,19.46,L1+.83),.37,20)
    fan.tube((6.65,19.44,L1+.83),(6.65,19.39,L1+.83),.11,12)
    for a in range(12):
        t=a*math.tau/12
        fan.tube((6.65,19.43,L1+.83),(6.65+.34*math.cos(t),19.43,L1+.83+.34*math.sin(t)),.011,8)
    duct.tube((6.68,21.72,L1+1.37),(6.68,21.72,L1+2.58),.21,16)
    duct.tube((6.68,21.72,L1+2.58),(6.68,23.18,L1+2.58),.21,16)
    for key,g,mat in [("MEP-HOUSING",shelf,"equipment"),("MEP-FAN",fan,"frame"),("MEP-DUCTS",duct,"steel")]:
        fixture(m,"L1-B-MEP",key,"equipment",mat,g,("REPAIR-24","NEW-PLAN"))


def team_suite(m):
    top,support,chairs,glass,balls,board=Geometry(),Geometry(),Geometry(),Geometry(),Geometry(),Geometry()
    desk(top,support,-23.04,8.22,L1,w=3.48,d=1.17,height=.769)
    for n in range(4):
        x=-24.27+n*.82
        spectator_chair(chairs,support,x,7.24,L1,180)
        spectator_chair(chairs,support,x,9.19,L1,0)
    spectator_chair(chairs,support,-25.20,8.21,L1,90)
    board.box(-25.72,-25.62,7.68,10.02,17.78,19.08)
    board.box(-25.63,-25.585,7.75,9.95,17.84,18.99)
    board.box(-22.20,-20.26,10.505,11.111,L1+.92,L1+1.04)
    board.box(-22.20,-20.26,10.505,11.111,L1+1.53,L1+1.62)
    board.box(-22.20,-20.26,11.043,11.111,L1+.995,L1+1.57)
    for x0 in (-22.20,-20.32):
        board.box(x0,x0+.062,10.51,11.104,L1+1.02,L1+1.59)
        support.tube((x0+.030,11.097,L1+.64),(x0+.030,10.57,L1+.951),.022,8)
    glass.box(-22.132,-20.326,10.495,10.513,L1+1.038,L1+1.541)
    for x in (-21.93,-21.48,-21.00,-20.57):
        balls.ball((x,10.77,L1+1.144),.104,16,9)
    for tag,g,mat,role in [
        ("TEAM-TABLE",top,"wood","furniture"),("TEAM-CHAIRS",chairs,"coping","furniture"),
        ("TEAM-LEGS",support,"steel","furniture"),("TEAM-TACTICS-CABINET",board,"base","furniture"),
        ("TEAM-DISPLAY-PANE",glass,"glass","furniture"),("TEAM-BALLS",balls,"trim","equipment"),
    ]:
        fixture(m,"L1-W-TEAM",tag,role,mat,g,TEAM,walk="obstacle" if tag in ("TEAM-TABLE","TEAM-CHAIRS") else None)
    r,legs,cabinets=Geometry(),Geometry(),Geometry()
    r.box(-24.55,-22.57,13.65,14.34,L1+.728,L1+.901)
    r.box(-24.55,-24.07,13.65,14.34,L1+.881,L1+1.038)
    for x in (-24.33,-22.80):
        for y in (13.82,14.18):
            legs.tube((x,y,L1+.028),(x,y,L1+.783),.027,9)
    r.box(-21.65,-20.99,13.5,14.12,L1+.245,L1+.32)
    for x in (-20.80,-20.30):
        for y in (13.70,13.99):
            legs.tube((x,y,L1),(x,y,L1+.44),.019)
    shelving(cabinets,-20.28,14.78,L1,w=1.44,d=.32,h=1.40)
    for name,g,mat in [("REHAB-TREATMENT",r,"cushion"),("REHAB-SUPPORTS",legs,"steel"),("REHAB-SUPPLY",cabinets,"wood")]:
        fixture(m,"L1-W-REHAB",name,"equipment",mat,g,TEAM)


def table_tennis(m):
    for i,(x,y) in enumerate(m.design["hall_program"]["night_photo_table_centres_uv_m"],1):
        t,trim,stand,net=Geometry(),Geometry(),Geometry(),Geometry()
        for s in (-1,1):
            a,b=sorted((x+s*.014,x+s*1.370))
            t.box(a,b,y-.7625,y+.7625,L2+.725,L2+.760)
            for q in (-1,1):
                trim.box(a,b,y+q*.752-.010,y+q*.752+.010,L2+.759,L2+.765)
            trim.box(x+s*1.354-.012,x+s*1.354+.012,y-.746,y+.746,L2+.759,L2+.765)
            for yy in (y-.56,y+.56):
                stand.tube((x+s*.248,yy,L2+.06),(x+s*1.055,yy,L2+.726),.029,8)
                stand.tube((x+s*.958,yy,L2+.06),(x+s*.30,yy,L2+.726),.026,8)
                stand.tube((x+s*.265,yy-.028,L2+.065),(x+s*.265,yy+.028,L2+.065),.064,12)
                stand.tube((x+s*.939,yy-.029,L2+.065),(x+s*.939,yy+.029,L2+.065),.064,12)
            stand.tube((x+s*.33,y-.57,L2+.356),(x+s*.33,y+.57,L2+.356),.023,8)
        trim.box(x-1.33,x+1.33,y-.009,y+.009,L2+.759,L2+.765)
        for s in (-1,1):
            yy=y+s*.914
            stand.tube((x,yy,L2+.74),(x,yy,L2+.938),.015,10)
            stand.tube((x,y+s*.752,L2+.76),(x,yy,L2+.76),.015,8)
        for q in np.linspace(y-.909,y+.909,37):
            net.tube((x,q,L2+.760),(x,q,L2+.9125),.0027,5)
        net.tube((x,y-.915,L2+.914),(x,y+.915,L2+.914),.012,8)
        for n in range(1,7):
            z=L2+.763+n*.020
            net.tube((x,y-.911,z),(x,y+.911,z),.0029,5)
        for suffix,g,mat in [("TOP",t,"equipment"),("EDGE-LINES",trim,"line"),("UNDERCARRIAGE",stand,"steel"),("NET",net,"frame")]:
            fixture(m,"L2-E-PP",f"TT-{i:02d}-{suffix}","equipment",mat,g,PP,state="photo_estimated")
    cloth,tracks,boards,ac,things=Geometry(),Geometry(),Geometry(),Geometry(),Geometry()
    for a,b in [(-3.93,.36),(.88,6.63),(7.23,10.9),(11.53,14.9)]:
        pts=[]
        n=max(5,int((b-a)/.073))
        for y in np.linspace(a,b,n):
            x=29.77+.032*math.cos(y*39.)
            pts.extend([(x,float(y),21.43+.032*math.sin(y*24.)),(29.79,float(y),22.89)])
        cloth.add(pts,[(i*2,i*2+2,i*2+3,i*2+1) for i in range(n-1)])
        tracks.tube((29.74,a,22.933),(29.74,b,22.933),.028)
    for x,v in [(28.65,12.36),(27.37,13.98),(20.57,12.81)]:
        for side in (-1,1):
            boards.tube((x+side*.59,v-.20,L2+.023),(x+side*.59,v+.20,L2+.023),.021,8)
        boards.box(x-.58,x+.58,v-.037,v+.037,L2+.14,L2+.81)
    ac.box(28.99,29.61,14.06,14.65,L2,L2+1.90)
    for j in range(9):
        z=L2+1.22+j*.059
        ac.box(28.97,29.19,14.055,14.65,z,z+.020)
    padded_stack(things,28.69,14.0,L2+.03)
    shelving(things,19.65,14.48,L2,w=1.42,d=.38,h=1.56)
    for suffix,g,mat in [("PLEATED-CURTAINS",cloth,"textile"),("TRACKS",tracks,"steel"),
                          ("BARRIERS",boards,"equipment"),("AIR-CONDITIONER",ac,"coping"),("STORED-ACCESSORIES",things,"base")]:
        fixture(m,"L2-E-PP","TT-"+suffix,"equipment",mat,g,PP,state="photo_estimated")


def west_training(m):
    piste,line,targets,benches,legs,rack,mirror=Geometry(),Geometry(),Geometry(),Geometry(),Geometry(),Geometry(),Geometry()
    piste.box(-26.18,-24.15,-2.38,11.62,L2+.0008,L2+.018)
    for vv in (-2.38,-.38,3.62,4.62,5.62,9.62,11.62):
        line.box(-26.16,-24.16,vv-.020,vv+.020,L2+.017,L2+.025)
    for y in (1.55,6.08,10.91):
        targets.tube((-28.45,y,L2+.035),(-28.45,y,L2+1.37),.035,9)
        targets.tube((-28.45,y,L2+1.36),(-28.29,y,L2+1.36),.159,14)
        targets.tube((-28.80,y,L2+.037),(-28.09,y,L2+.037),.032,8)
    for y in (4.57,11.74):
        bench(benches,legs,-21.51,y,L2,length=1.91,rotation=90)
    shelving(rack,-28.32,13.40,L2,w=1.57,d=.57,h=1.53)
    mirror.box(-29.76,-29.715,-2.22,1.44,21.35,22.82)
    for key,g,mat in [("PISTE",piste,"equipment"),("PISTE-MARKS",line,"line"),("TARGETS",targets,"steel"),
                      ("TRAINING-BENCHES",benches,"wood"),("TRAINING-SUPPORTS",legs,"steel"),("EQUIPMENT-RACK",rack,"frame"),
                      ("WALL-MIRROR",mirror,"glass")]:
        fixture(m,"L2-W-FLEX",key,"equipment",mat,g,("USE-SPORT","NEW-PLAN"))
    bars,weights,foam=Geometry(),Geometry(),Geometry()
    for y in (-13.68,-11.94):
        bars.tube((-28.51,y,L2+.056),(-27.65,y,L2+.056),.048)
        bars.tube((-28.20,y,L2+.077),(-27.81,y,L2+.91),.04)
        bars.tube((-27.87,y,L2+.79),(-27.53,y,L2+1.1),.03)
        bars.tube((-27.54,y-.20,L2+1.1),(-27.54,y+.20,L2+1.1),.029)
        weights.tube((-27.82,y-.08,L2+.35),(-27.82,y+.08,L2+.35),.26,20)
        weights.box(-28.17,-27.83,y-.126,y+.125,L2+.897,L2+.951)
    padded_stack(foam,-20.12,-12.48,L2)
    shelving(bars,-20.34,-14.15,L2,w=1.26,d=.43,h=1.32)
    for key,g,mat in [("WARMUP-PEDAL-FRAMES",bars,"steel"),("WARMUP-PEDESTAL-GEARS",weights,"equipment"),("WARMUP-MATS",foam,"cushion")]:
        fixture(m,"L2-W-WARM",key,"equipment",mat,g,("USE-SPORT","NEW-PLAN"))


def next_to_doors(m):
    for room, x,y,z in [
        ("L1-E-LINK",19.12,5.37,L1),("L1-W-LINK",-19.59,-4.10,L1),("L1-B-PASS",-1.71,22.14,L1),
        ("L1-W-VEST",-27.8,4.4,L1),
        ("L1-E-STAIR",28.9,-5.3,L1),("L1-W-STAIR",-28.9,-5.61,L1),
        ("L2-E-STAIR",21.77,-8.52,L2),("L2-W-STAIR",-20.62,-8.96,L2),
    ]:
        g=Geometry()
        g.tube((x,y,z+.015),(x,y,z+.529),.067,14)
        g.tube((x,y,z+.505),(x,y,z+.57),.032,10)
        g.tube((x,y,z+.55),(x+.088,y,z+.592),.014,8)
        fixture(m,room,room+"-FIRE-EQUIPMENT","equipment","frame",g,TOOL)


def build_fitout(m):
    court_furnishings(m)
    arena_wing_furnishings(m)
    team_suite(m)
    table_tennis(m)
    west_training(m)
    next_to_doors(m)


