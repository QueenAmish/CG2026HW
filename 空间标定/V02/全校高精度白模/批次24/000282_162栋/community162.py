"""162 首层围蔽图、知行社区实景与服务空间。"""
from dataclasses import dataclass
import math
from circulation162 import W,E,C
from geo162 import (AERIAL,CORRIDOR,DRAFT,LEVELS,LIFT_CENTERS,LIFT_STARTS,PLAN,SPEC,U0,U1,V0,V1,MeshParts,
                    aperture_frame,strip_open,swing_door)

Z=LEVELS["L1"]
TOP=LEVELS["L2"]-.22
COMMUNITY="D162-COMMUNITY-2026"
BASE_PLAN=(PLAN,COMMUNITY,DRAFT)

@dataclass(frozen=True)
class Space:
    key: str
    name: str
    function: str
    bounds: tuple
    side: str
    entry: float

SPACES=(
    Space("HALL","多功能活动室","assembly",(-38.76,-8.55,-30.35,11.91),"E",.62),
    Space("CIVIC","思政教育基地","education",(-30.35,1.93,-22.38,11.91),"N",-27.66),
    Space("STUDY","学生自习室","study",(-22.38,1.93,-13.87,11.91),"N",-18.21),
    Space("KITCHEN","社区服务中心与共享厨房","kitchen",(-13.87,1.93,-6.70,11.91),"N",-10.10),
    Space("WELLNESS","阳光加油站","counselling",(-30.35,-8.55,-23.20,-.72),"S",-26.88),
    Space("ART","博雅美育室","art",(-23.20,-8.55,-15.89,-.72),"S",-19.62),
    Space("PARTY","党团活动室","meeting",(-15.89,-8.55,-6.70,-.72),"S",-11.71),
    Space("ACCESS","社区公共卫生间","washroom",(13.92,1.93,21.17,11.91),"N",18.2),
    Space("TEAM","开放研讨用房","study",(21.17,1.93,30.99,11.91),"N",25.16),
    Space("SERVICE","东侧物业和设备室","service",(37.6,1.93,46.9,11.91),"N",41.2),
    Space("SAFETY","安全文化体验中心","education",(15.12,-8.55,29.97,-.72),"S",19.2),
    Space("SPORT","综合运动室","fitness",(29.97,-8.55,46.85,-.72),"S",35.30),
)

def chair(p,x,y,z=Z,angle=0,width=.47):
    c,s=math.cos(angle),math.sin(angle)
    def position(u,v):
        return (x+u*c-v*s,y+u*s+v*c)
    p.rotated_box(x,y,z+.427,width,.454,z+.479,angle,"wood")
    for dx in (-width*.377,width*.377):
        for dy in (-.163,.163):
            u,v=position(dx,dy)
            p.rotated_box(u,v,z,.048,.043,z+.440,angle,"frame")
    for dx in (-width*.369,width*.369):
        u,v=position(dx,.182)
        p.rotated_box(u,v,z+.452,.042,.045,z+.877,angle,"frame")
    u,v=position(0,.182)
    p.rotated_box(u,v,z+.671,width-.032,.052,z+.877,angle,"wood")

def table(p,x,y,w,d,z=Z,height=.754,top="wood",ell=False):
    p.box(x-w/2,y-d/2,z+height-.047,x+w/2,y+d/2,z+height,top)
    for u in (x-w/2+.096,x+w/2-.096):
        for v in (y-d/2+.093,y+d/2-.093):
            p.box(u-.032,v-.035,z,u+.032,v+.035,z+height-.046,"frame")
    if ell:
        p.box(x-w/2+.11,y-d/2+.12,z+height-.29,x+w/2-.11,y+d/2-.12,z+height-.06,"wood")

def bookcase(p,x,y,w,d,z=Z,h=1.99,face=-1):
    p.box(x-w/2,y-d/2,z,x-w/2+.065,y+d/2,z+h,"wood")
    p.box(x+w/2-.065,y-d/2,z,x+w/2,y+d/2,z+h,"wood")
    for rise in (.12,.48,.84,1.20,1.56,h-.05):
        p.box(x-w/2+.063,y-d/2,z+rise,x+w/2-.063,y+d/2,z+rise+.047,"wood")
    edge=y+face*d/2
    p.box(x-w/2+.059,edge-.022,z+.12,x+w/2-.057,edge+.022,z+h-.046,"wood_dark")

def walls(b,room):
    a,y,A,Y=room.bounds
    p=MeshParts()
    d=MeshParts()
    th=.115
    if room.side=="E":
        opening=(room.entry-.83,room.entry+.83,Z,Z+2.32)
        strip_open(p,"v",(y,Y),(A-th,A+th),Z,TOP,[opening],"paint")
        swing_door(d,"v",*opening[:2],A,Z,Z+2.32,-1,leaf=False)
        p.box(a-th,y,Z,a+th,Y,TOP,"paint")
        zdoor=(a+.45,a+1.70,Z,Z+2.22)
        strip_open(p,"u",(a+th,A-th),(Y-.145,Y),Z,TOP,[zdoor,(a+2.26,A-.23,Z+.83,Z+3.1)],"paint")
    else:
        sign=1 if room.side=="N" else -1
        v=y if sign==1 else Y
        strip_open(p,"u",(a+th,A-th),(v-th,v+th),Z,TOP,
                   [(room.entry-.71,room.entry+.71,Z,Z+2.29)],"paint")
        swing_door(d,"u",room.entry-.71,room.entry+.71,v,Z,Z+2.29,sign)
        for u in (a,A):
            p.box(u-th if u==a else u,y,Z,u if u==a else u+th,Y,TOP,"paint")
    rid="L1-"+room.key
    b.new(rid+"-PARTITIONS",p,"wall","L1",sources=BASE_PLAN,walk="obstacle",room=rid)
    b.new(rid+"-DOOR",d,"door","L1",sources=BASE_PLAN,walk="obstacle",room=rid)

def theater(b,room,p):
    a,y,A,Y=room.bounds
    cx=(a+A)/2
    p.box(a+.14,y+.26,Z,A-.13,y+2.53,Z+.238,"wood")
    for j in range(2):
        p.box(cx-1.28,y+2.53+j*.27,Z,cx+1.28,y+2.80+j*.27,Z+.175-j*.074,"stone")
    p.box(a+1.08,y+.53,Z+.30,A-1.08,y+.69,Z+3.37,"frame")
    p.box(a+1.19,y+.691,Z+.61,A-1.19,y+.735,Z+3.28,"linen")
    p.box(cx+.65,y+1.75,Z+.236,cx+1.22,y+2.26,Z+1.43,"wood_dark")
    for u in (a+.75,A-.76):
        p.box(u-.145,y+.78,Z+2.75,u+.145,y+1.12,Z+3.47,"rail")
    for v in (-4.74,-3.83,-2.92,-2.01,-1.10,2.16,3.07,3.98,4.89,5.80,6.71,7.62,8.53):
        for side in (-1,1):
            for j in range(4):
                u=cx+side*(.96+j*.643)
                chair(p,u,v,angle=0.0,width=.465)
    for u in (cx-2.18,cx+2.18):
        table(p,u,9.73,3.41,.68)
    for u in (a+.41,A-.40):
        p.box(u-.06,y+.35,Z+3.37,u+.06,Y-.39,Z+3.44,"lamp")
    p.box(cx-.71,10.80,Z+3.31,cx+.71,11.37,Z+3.43,"screen")
    b.metrics["community_multiuse_seats"]=104

def shared_lounge(p,room,party=False):
    a,y,A,Y=room.bounds
    x=(a+A)/2
    v=(y+Y)/2
    if party:
        table(p,x,v,3.42,2.25,ell=True)
        for u in (x-1.23,x-.42,x+.42,x+1.23):
            chair(p,u,v-1.54,angle=math.pi)
            chair(p,u,v+1.54)
        for sv in (v-.53,v+.53):
            chair(p,x-2.04,sv,angle=math.pi/2)
            chair(p,x+2.04,sv,angle=-math.pi/2)
        p.box(a+.29,y+1.17,Z+.94,a+.94,Y-1.04,Z+2.46,"linen")
        p.box(a+.25,y+2.53,Z+1.21,a+.294,y+4.98,Z+2.21,"screen")
    else:
        for s in (-1,1):
            u=x+s*1.58
            p.box(u-1.10,y+1.0,Z,u+1.10,y+1.72,Z+.53,"linen")
            p.box(u-1.10,y+1.003,Z+.53,u+1.10,y+1.16,Z+.89,"linen")
            table(p,u,y+2.55,1.36,.72,height=.458)
        table(p,x+.86,y+4.58,1.10,.66,height=.736)
        for dx in (-.52,.59):
            chair(p,x+.86+dx,y+5.23)
    for u in (a+1.06,A-1.07):
        bookcase(p,u,y+.32,1.21,.49,face=-1)

def study(p,room,art=False):
    a,y,A,Y=room.bounds
    x=(a+A)/2
    front="N" if room.side=="N" else "S"
    vv=Y-1.51 if front=="N" else y+1.48
    if art:
        table(p,x-.85,vv,2.52,1.28,ell=True)
        for u in (x-1.65,x-.83,x-.0):
            chair(p,u,vv-.91,angle=math.pi)
            chair(p,u,vv+.91)
        bookcase(p,A-.58,(y+Y)/2,1.18,.48)
        p.box(x+1.05,y+1.1,Z+.83,x+2.49,y+1.34,Z+2.27,"frame")
        p.box(x+1.15,y+1.34,Z+.98,x+2.44,y+1.404,Z+2.15,"linen")
        return
    for v in (vv,Y-4.32):
        for u in (x-1.76,x+1.72):
            table(p,u,v,2.58,1.16)
            for dx in (-.81,0,.81):
                chair(p,u+dx,v-1,angle=math.pi,width=.45)
                chair(p,u+dx,v+1,width=.45)
            for dx in (-.41,.40):
                p.box(u+dx-.017,v-.558,Z+.754,u+dx+.017,v+.557,Z+1.07,"linen")
                p.cylinder((u+dx+.28,v+.19,Z+.754),(u+dx+.28,v+.19,Z+1.045),.023,"hardware",10)
                p.box(u+dx+.17,v+.102,Z+1.033,u+dx+.39,v+.26,Z+1.066,"lamp")
    for u in (a+1.0,A-1.0):
        bookcase(p,u,Y-.365,1.52,.50)

def gallery(p,room,safety=False):
    a,y,A,Y=room.bounds
    north=room.side=="N"
    start=Y-1.15 if north else y+1.24
    for j in range(3 if not safety else 5):
        x=a+1.00+j*min(2.62,(A-a-1.72)/(2 if not safety else 4))
        p.box(x-.68,start-.30,Z,x+.68,start+.30,Z+1.02,"wood")
        p.box(x-.63,start-.27,Z+1.02,x+.63,start+.27,Z+1.335,"glazing_high")
        p.box(x-.47,start-.198,Z+1.095,x+.47,start+.185,Z+1.127,"linen")
        oy=start-1.09 if north else start+1.06
        p.box(x-.59,oy-.045,Z+1.24,x+.59,oy+.045,Z+2.32,"frame")
        p.box(x-.52,oy-.056,Z+1.30,x+.52,oy+.054,Z+2.255,"linen")
        for dx in (-.39,-.11,.17):
            p.box(x+dx,oy-.060,Z+1.65,x+dx+.16,oy-.055,Z+1.94,"screen")
    if safety:
        for x in (a+1.64,A-1.89):
            p.cylinder((x,start+2.72,Z),(x,start+2.72,Z+.66),.11,"hardware",16)
            p.cylinder((x,start+2.72,Z+.66),(x,start+2.72,Z+.78),.034,"rail")
            p.box(x+.31,start+2.51,Z,x+.94,start+2.94,Z+.42,"wood_dark")
            p.box(x+.40,start+2.54,Z+.429,x+.78,start+2.89,Z+.49,"linen")
    else:
        table(p,(a+A)/2,start-3.32,2.1,1.2,height=.78)
        chair(p,(a+A)/2-.55,start-4.22,angle=math.pi)
        chair(p,(a+A)/2+.55,start-4.22,angle=math.pi)

def kitchen(p,room):
    a,y,A,Y=room.bounds
    for i in range(4):
        u=a+.98+i*1.35
        p.box(u-.62,Y-.87,Z,u+.62,Y-.209,Z+.83,"wood")
        p.box(u-.646,Y-.90,Z+.83,u+.645,Y-.184,Z+.889,"stone")
        p.box(u-.597,Y-.912,Z+.10,u+.597,Y-.887,Z+.811,"wood_dark")
        p.box(u-.62,Y-.581,Z+1.39,u+.62,Y-.278,Z+2.17,"wood")
    u=a+2.31
    p.box(u-.43,Y-.848,Z+.886,u+.44,Y-.314,Z+.916,"hardware")
    p.box(u-.33,Y-.771,Z+.917,u+.35,Y-.69,Z+.964,"linen")
    p.cylinder((u,Y-.40,Z+.90),(u,Y-.4,Z+1.24),.026,"hardware")
    p.cylinder((u,Y-.4,Z+1.24),(u,Y-.67,Z+1.24),.026,"hardware")
    p.box(A-.96,Y-2.54,Z,A-.18,Y-1.73,Z+1.94,"equipment")
    p.box(A-.95,Y-2.568,Z+.866,A-.27,Y-2.538,Z+1.865,"frame")
    x=(a+A)/2
    table(p,x,Y-4.30,2.36,1.29,ell=True)
    for u in (x-.72,x,x+.72):
        chair(p,u,Y-5.34,angle=math.pi)
    table(p,a+1.08,y+2.45,1.38,.75,ell=True)
    chair(p,a+1.08,y+2.97)

def fitness(p,room):
    a,y,A,Y=room.bounds
    for i in range(4):
        x=a+2.08+2.3*i
        v=y+2.05
        p.box(x-.47,v-1.13,Z,x+.47,v+1.13,Z+.12,"frame")
        p.box(x-.36,v-.92,Z+.12,x+.36,v+1.02,Z+.157,"rail")
        for u in (x-.42,x+.42):
            p.cylinder((u,v+.83,Z+.14),(u,v+.61,Z+1.20),.052,"rail")
            p.cylinder((u,v+.72,Z+1.16),(u,v+.12,Z+1.16),.038,"rail")
        p.rotated_box(x,v+.55,Z+1.115,.65,.28,Z+1.261,0,"screen")
    for i in range(3):
        x=A-1.83-i*2.32
        v=Y-2.15
        p.box(x-.96,v-.49,Z,x+.96,v+.49,Z+.13,"frame")
        p.cylinder((x,v-.72,Z+.87),(x,v+.72,Z+.87),.043,"hardware")
        for u in (x-.72,x+.68):
            p.cylinder((u,v,Z+.1),(u,v,Z+.431),.085,"rail")
        p.box(x-.83,v-.327,Z+.427,x+.74,v+.337,Z+.531,"linen")
        for side in (-1,1):
            for delta in (.36,.49,.63):
                p.cylinder((x+.65,v+delta*side,Z+.87),(x+.65,v+(delta+.065)*side,Z+.87),.124,"frame")

def service(p,room,wash=False):
    a,y,A,Y=room.bounds
    if wash:
        for i in range(3):
            x=a+.88+i*1.51
            p.box(x-.58,Y-1.01,Z+.042,x+.58,Y-.37,Z+.76,"linen")
            p.box(x-.62,Y-1.043,Z+.759,x+.62,Y-.32,Z+.839,"tile")
            p.box(x-.38,Y-.364,Z+.93,x+.38,Y-.33,Z+1.83,"glazing_high")
            p.cylinder((x,Y-.59,Z+.83),(x,Y-.59,Z+1.013),.028,"hardware")
            p.box(x-.59,Y-2.67,Z,x-.52,Y-1.38,Z+2.14,"linen")
            p.cylinder((x,Y-2.47,Z),(x,Y-2.47,Z+.39),.185,"linen")
    else:
        for u in (a+1.05,a+3.2,A-1.04):
            bookcase(p,u,Y-.46,1.28,.66,h=2.08)
            p.box(u-.46,Y-.816,Z+.54,u+.46,Y-.777,Z+1.95,"equipment")
            p.box(u-.31,Y-.826,Z+.98,u+.34,Y-.819,Z+1.61,"screen")
        table(p,A-1.51,y+2.52,1.31,.75)
        chair(p,A-1.51,y+3.08)

def fitout(b,room):
    rid="L1-"+room.key
    b.room(rid,"L1",room.name,room.function,room.bounds,
           state="documented" if room.key in {"HALL","STUDY","PARTY","KITCHEN","SPORT"} else "inferred",
           sources=BASE_PLAN,fitout_state="photo_estimated" if room.key in {"HALL","STUDY","PARTY"} else "inferred")
    walls(b,room)
    p=MeshParts()
    if room.key=="HALL":
        theater(b,room,p)
    if room.key in {"WELLNESS","PARTY"}:
        shared_lounge(p,room,party=room.key=="PARTY")
    if room.key in {"ART","STUDY","TEAM"}:
        study(p,room,art=room.key=="ART")
    if room.key in {"CIVIC","SAFETY"}:
        gallery(p,room,safety=room.key=="SAFETY")
    if room.key=="KITCHEN":
        kitchen(p,room)
    if room.key=="SPORT":
        fitness(p,room)
    if room.key in {"ACCESS","SERVICE"}:
        service(p,room,wash=room.key=="ACCESS")
    a,y,A,Y=room.bounds
    for v in [y+.55+1.3*j for j in range(math.floor((Y-y-1.12)/1.3))]:
        p.box(a+.66,v,TOP-.44,A-.66,v+.095,TOP-.40,"ceiling")
    b.new(rid+"-FIXTURES",p,"furniture" if room.function in {"study","assembly","meeting","counselling","art"} else "equipment",
          "L1",evidence="photo_estimated" if room.key in {"HALL","STUDY","PARTY"} else "inferred",
          sources=BASE_PLAN,walk="obstacle",room=rid)
    if room.side in {"N","S"}:
        yentry=y if room.side=="N" else Y
        sign=1 if room.side=="N" else -1
        b.path(rid+"-ENTRY","L1",[(room.entry,.62,Z),(room.entry,yentry+sign*.62,Z)],.19,
               kind="community_room_access",room_id=rid)
    else:
        b.path(rid+"-ENTRY","L1",[(A+1.0,.62,Z),(A-2.05,.62,Z),((a+A)/2,.62,Z),
               ((a+A)/2,-3.35,Z)],.18,kind="community_room_access",room_id=rid)

def segment_arch(p,x0,x1,y,Y,z0,shoulder,top,mat):
    height=.39
    for j in range(14):
        a=x0+(x1-x0)*j/14
        b=x0+(x1-x0)*(j+1)/14
        s0=(2*(a-x0)/(x1-x0)-1)
        s1=(2*(b-x0)/(x1-x0)-1)
        lo0=shoulder+height*math.sqrt(max(0,1-s0*s0))
        lo1=shoulder+height*math.sqrt(max(0,1-s1*s1))
        verts=[(a,y,lo0),(a,Y,lo0)]
        verts.extend([(b,y,lo1),(b,Y,lo1),(a,y,top),(a,Y,top),(b,y,top),(b,Y,top)])
        p.add(verts,[(0,4,6,2),(1,3,7,5),(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3)],mat)

def l1_shell(b):
    wall=MeshParts()
    stone=MeshParts()
    frames=MeshParts()
    col=MeshParts()
    south_wall_v=SPEC["l1_south_arcade_limit_v_m"]
    north_spans=((-54.98,-10.5),(10.5,54.98))
    north_windows=[]
    for xref,Xref in north_spans:
        n=round((Xref-xref)/4.0)
        step=(Xref-xref)/n
        for j in range(n):
            a=xref+j*step+.58
            A=xref+(j+1)*step-.58
            north_windows.append((a,A,Z+.27,Z+3.32))
    strip_open(wall,"u",(U0,-10.55),(11.90,12.15),Z,TOP,north_windows,"cladding")
    strip_open(wall,"u",(10.55,U1),(11.90,12.15),Z,TOP,north_windows,"cladding")
    for a,A,bottom,upper in north_windows:
        aperture_frame(frames,"u",a+.07,A-.07,11.915,12.027,bottom+.037,upper-.38,3,True,
                       "frame","glazing_high")
        segment_arch(stone,a,A,12.10,12.24,Z,upper-.42,upper+.008,"cladding")
        # Match the glass head to the real non-rectangular masonry opening.
        # The top of the pane is hidden in the deeper head reveal.
        frames.box(a+.072,12.009,upper-.435,A-.070,12.030,upper-.017,"glazing_high")
        stone.box(a-.09,11.88,bottom-.048,A+.10,12.25,bottom-.009,"stone")
    porch=MeshParts()
    porch.box(-10.62,11.80,TOP-.165,10.62,15.50,TOP+.128,"cladding")
    porch.box(-10.68,11.80,TOP+.128,10.68,15.53,TOP+.192,"stone")
    for x in (-9.55,-6.7,-3.48,3.48,6.7,9.55):
        for depth in (14.29,):
            porch.box(x-.34,depth-.32,Z,x+.34,depth+.32,Z+.245,"stone")
            porch.box(x-.277,depth-.26,Z+.245,x+.277,depth+.26,TOP-.286,"cladding")
            porch.box(x-.31,depth-.29,TOP-.286,x+.31,depth+.29,TOP-.158,"cladding")
    b.new("L1-N-PORCH-COLUMNS-ROOF",porch,"portal","L1",evidence="photo_estimated",
          sources=(PLAN,AERIAL),walk="obstacle",name="北正门门廊与承托")
    b.anchor("L1-N-PORCH-COLUMNS-ROOF",(-10.62,11.80,TOP-.165))
    north_middle=[(-1.82,1.82,Z,Z+2.76)]
    north_middle.extend((a,b,Z+.36,Z+3.57) for a,b in ((-9.54,-5.31),(-4.69,-2.02),(2.02,4.69),(5.31,9.54)))
    strip_open(wall,"u",(-10.55,10.55),(11.90,12.15),Z,TOP,north_middle,"cladding")
    for a,A,h,H in north_middle[1:]:
        aperture_frame(frames,"u",a,A,11.95,12.07,h,H,3,True,"frame","glazing_high")
    swing_door(frames,"u",-1.82,1.82,12.025,Z,Z+2.76,1,paired=True)
    openings=[]
    for a,A in ((U0,-46.0),(-45.0,-38.9),(-30.15,-23.35),(-22.94,-16.05),(-15.7,-6.9),
                (-6.25,-2.4),(2.4,6.52),(7.0,14.85),(15.28,29.8),(30.18,46.59),(47.0,U1)):
        n=max(1,int((A-a)/3.72+.3))
        step=(A-a)/n
        for j in range(n):
            q=a+j*step+.43
            Q=a+(j+1)*step-.43
            if Q-q>1.0:
                openings.append((q,Q,Z+.53,Z+3.23))
    openings.extend((a,A,Z,Z+2.66) for a,A in ((-48.24,-45.36),(-1.67,1.67),(48.60,51.22)))
    openings=[q for q in openings if q[2]==Z or not any(r[2]==Z and r[0]<q[1] and r[1]>q[0] for r in openings)]
    strip_open(wall,"u",(U0,U1),(south_wall_v-.125,south_wall_v+.125),Z,TOP,openings,"cladding")
    for a,A,h,H in openings:
        if h==Z:
            swing_door(frames,"u",a,A,south_wall_v,h,H,1,paired=True)
        else:
            aperture_frame(frames,"u",a,A,south_wall_v-.09,south_wall_v+.052,h,H,3,
                           True,"frame","glazing_high")
    for u in SPEC["l1_arcade_columns_u_m"]:
        v=-11.80
        col.box(u-.36,v-.305,Z,u+.36,v+.306,Z+.241,"stone")
        col.box(u-.265,v-.225,Z+.241,u+.265,v+.226,TOP-.17,"cladding")
        col.box(u-.326,v-.277,TOP-.17,u+.326,v+.28,TOP,"cladding")
    col.box(U0,-12.14,TOP-.295,U1,-11.43,TOP,"cladding")
    col.box(U0,-12.24,TOP-.15,U1,-12.144,TOP-.035,"stone")
    for side,xref in (("W",U0),("E",U1)):
        cross=sorted((xref,xref+(.26 if side=="W" else -.26)))
        openings=[(-7.23,-4.63,Z+.48,Z+3.19),(-.48,1.65,Z,Z+2.5),(4.64,8.18,Z+.66,Z+3.20)]
        strip_open(wall,"v",(V0,V1),cross,Z,TOP,openings,"cladding")
        for a,A,h,H in openings:
            if h==Z:
                swing_door(frames,"v",a,A,sum(cross)/2,h,H,1 if side=="W" else -1,leaf=False)
            else:
                aperture_frame(frames,"v",a,A,cross[0]+.058,cross[1]-.045,h,H,3,True,"frame","glass")
    b.new("L1-EXTERIOR-WALLS",wall,"wall","L1",evidence="documented",sources=(PLAN,AERIAL,DRAFT),
          walk="obstacle")
    b.new("L1-N-WINDOW-REVEALS",stone,"trim","L1",evidence="photo_estimated",sources=(PLAN,AERIAL))
    b.new("L1-ENTRY-AND-GLAZING",frames,"window","L1",sources=(PLAN,DRAFT),walk="obstacle")
    b.new("L1-SOUTH-ARCADE",col,"column","L1",evidence="documented",sources=(PLAN,"D162-PERMIT-PLAN",DRAFT),
          walk="obstacle")
    for name,face,feature in (
        ("L1-N-PORCH-COLUMNS-ROOF","north","向北门楼平篷、方柱与柱脚"),
        ("L1-N-WINDOW-REVEALS","north","分格套窗、实体窗台与拱头"),
        ("L1-SOUTH-ARCADE","south","架空骑楼柱、柱脚、柱头梁和伸檐收水")):
        b.facade_features.append({"component_id":name,"face":face,"feature":feature,"level":"L1"})

def lobby(b):
    x=MeshParts()
    lifts=MeshParts()
    rid="L1-ATRIUM"
    b.room(rid,"L1","知行中庭展廊与宿舍大堂","circulation",[-6.68,-8.40,6.68,11.85],
           state="documented",sources=BASE_PLAN)
    for side in (-1,1):
        width=LIFT_CENTERS[0] if side<0 else LIFT_CENTERS[1]
        for v in LIFT_STARTS:
            lo,hi=sorted((width-.90,width+.90))
            lifts.box(lo,v,Z,hi,v+.134,Z+2.86,"concrete")
            lifts.box(lo,v+1.83,Z,hi,v+1.972,Z+2.86,"concrete")
            face=width-side*.92
            lifts.box(face-.058,v+.18,Z+.032,face+.058,v+1.72,Z+2.27,"frame")
            lifts.box(face-.062,v+.921,Z+.054,face+.062,v+.936,Z+2.238,"rail")
            lights=(-.084,.091) if side>0 else (-.09,.078)
            lifts.box(face+lights[0],v+1.75,Z+.94,face+lights[1],v+1.83,Z+1.47,"hardware")
        u=side*4.63
        x.box(u-.67,6.6,Z,u+.67,8.87,Z+.91,"wood")
        x.box(u-.69,6.53,Z+.91,u+.69,8.94,Z+.978,"stone")
        for j in range(4):
            v=3.37+j*1.28
            a,A=sorted((side*5.92,side*6.04))
            x.box(a,v-.55,Z+.08,A,v+.55,Z+2.40,"wood")
            a,A=sorted((side*5.872,side*5.917))
            x.box(a,v-.49,Z+.79,A,v+.47,Z+2.28,"linen")
            for k in range(3):
                x.box(a-.016,v-.37+.23*k,Z+1.64,A-.018,v-.21+.23*k,Z+1.96,"screen")
    for u in [v*.31 for v in range(-15,16)]:
        x.box(u-.035,2.0,TOP-.245,u+.035,9.93,TOP-.137,"wood")
    for u in (-3.91,0,3.91):
        x.box(u-.039,-2.1,TOP-.264,u+.039,9.90,TOP-.228,"lamp")
    x.box(5.63,10.0,Z+1.19,5.75,11.65,Z+2.51,"frame")
    x.box(5.59,10.08,Z+1.24,5.632,11.59,Z+2.46,"screen")
    b.new("L1-ATRIUM-RECEPTION-EXHIBIT",x,"exhibit","L1",sources=(COMMUNITY,PLAN,DRAFT),
          evidence="photo_estimated",room=rid,walk="obstacle")
    b.new("L1-LIFT-BANKS",lifts,"equipment","L1",evidence="documented",sources=(PLAN,DRAFT),
          room=rid,walk="obstacle")
    b.path("L1-THROUGH-NORTH-SOUTH","L1",[(0,11.4,Z),(0,.62,Z),(0,-7.5,Z),(0,-10.3,Z)],
           .25,kind="through_lobby",room_id=rid)
    b.path("L1-SOUTH-ARCADE-WALK","L1",[(52,-10.31,Z),(0,-10.31,Z),(-52,-10.31,Z)],
           .22,kind="arcade")
    b.path("L1-WING-EAST-WEST","L1",[(-29.14,.62,Z),(0,.62,Z),(52.7,.62,Z)],
           .22,kind="community_corridor")
    b.path("L1-ATRIUM-APPROACH","L1",[(0,9.99,Z),(0,4.81,Z),(2.78,4.81,Z)],.19,
           kind="exhibit_access",room_id=rid)

def first_floor_stairs(b):
    for stair,bounds,side,door in (
        (W,(-43.15,1.93,-38.8,11.91),"N",-41.08),
        (E,(31.10,1.93,37.60,11.91),"N",31.95),
        (C,(6.80,-8.55,15.03,-.72),"S",7.62),
    ):
        a,y,A,Y=bounds
        rid="L1-STAIR-"+stair.name
        b.room(rid,"L1","楼梯公共前室","stairwell",bounds,state="documented",sources=(PLAN,DRAFT))
        w=MeshParts()
        portal=MeshParts()
        v=y if side=="N" else Y
        for u in (a,A):
            w.box(u-.114,y,Z,u+.115,Y,TOP,"paint")
        strip_open(w,"u",(a+.115,A-.115),(v-.11,v+.11),Z,TOP,[(door-.71,door+.71,Z,Z+2.34)],"paint")
        swing_door(portal,"u",door-.71,door+.71,v,Z,Z+2.34,1 if side=="N" else -1,leaf=False)
        portal.box(A-.66,Y-.63,Z+.98,A-.228,Y-.365,Z+1.62,"equipment")
        b.new(rid+"-WALLS",w,"wall","L1",sources=(PLAN,DRAFT),walk="obstacle",room=rid)
        b.new(rid+"-DOOR",portal,"door","L1",sources=(PLAN,DRAFT),walk="obstacle",room=rid)
        e=stair.entrance(Z)
        q=(door,v+.61 if side=="N" else v-.63,Z)
        b.path(rid+"-ENTRY","L1",[(door,.62,Z),q,(e[0],q[1],Z),e],.16,
               kind="stair_access")
    b.path("L1-WEST-STAIR-FROM-ARCADE","L1",[(0,-10.31,Z),(-46.8,-10.31,Z),
            (-46.8,.62,Z),(-41.08,.62,Z)],.18,kind="west_alternate_circulation")

def first_floor(b):
    l1_shell(b)
    lobby(b)
    for room in SPACES:
        fitout(b,room)
    first_floor_stairs(b)
    b.metrics["community_primary_functions"]=["HALL","CIVIC","STUDY","KITCHEN","WELLNESS",
                                            "ART","PARTY","SAFETY","SPORT","ATRIUM"]
