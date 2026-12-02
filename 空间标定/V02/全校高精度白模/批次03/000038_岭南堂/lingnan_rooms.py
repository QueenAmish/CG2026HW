"""Room functions, three-floor circulation and the lecture-room inventory."""

import math

import numpy as np
from shapely.affinity import translate
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from lingnan_core import (
    ATRIUM_RADIUS, CAPACITY, COURT, FLOORS, HALL, SIDE, UPPER_FLAT,
    cuboid, disk, eased_box, loft, prism, rectangle, sphere, tube, turned,
)


MEETINGS = (
    ("101","L1","汪道涵会议室",(-13.99,-13.76,-3.27,-4.55),40,0,75),
    ("102","L1","黄华会议室",(-13.98,1.88,-7.18,9.62),12,0,75),
    ("103","L1","林植宣会议室",(7.76,4.13,13.98,13.79),14,6,98),
    ("104","L1","贵宾室",(7.79,-13.78,13.98,-5.05),12,6,75),
    ("106","L1","值班会议室",(7.79,-4.61,13.98,1.52),10,0,0),
    ("202","L2","叶葆定会议室",(-13.97,2.36,-7.32,9.12),12,6,75),
    ("203","L2","黄炳礼会议室",(-13.87,-13.78,-5.87,-5.18),14,10,98),
    ("204","L2","伍沾德会议室",(5.36,-13.78,13.91,-4.4),20,10,98),
    ("205","L2","伍舜德会议室",(7.32,3.8,13.96,13.80),12,7,98),
)


def oak_door(h,name,level,axis,where,opening,swing=1):
    z=FLOORS[level]
    a,b=opening
    f=h.group("door.interior."+level+"."+name,"door",CAPACITY,level=level,walk="obstacle")
    for p,q in ((a-.05,a),(b,b+.05)):
        f("oak",prism(box(p,z,q,z+2.22),-.118,.118,axis,where))
    f("oak",prism(box(a-.05,z+2.22,b+.05,z+2.28),-.11,.11,axis,where))
    x=a+.033
    if axis=="xz":
        lower,upper=sorted((where+swing*.08,where+swing*.91))
        rectangle(f,"oak",(x-.029,lower,x+.031,upper),z+.025,z+2.19,.009)
        f("metal",tube([(x+.035,upper-.14,z+1.025),(x+.102,upper-.14,z+1.025)],.013,12),True)
    else:
        lower,upper=sorted((where+swing*.08,where+swing*.91))
        rectangle(f,"oak",(lower,x-.029,upper,x+.029),z+.025,z+2.19,.012)
        f("metal",tube([(where+swing*.78,x-.026,z+1.025),(where+swing*.78,x-.101,z+1.025)],.013,12),True)


def wall(h,name,level,axis,where,side,opening=None,swing=1):
    z=FLOORS[level]; top={"L1":FLOORS["L2"]-.16,"L2":FLOORS["L3"]-.16,"L3":UPPER_FLAT-.32}[level]
    profile=box(side[0],z,side[1],top)
    if opening:
        a,b=opening
        profile=profile.difference(box(a,z-.04,b,z+2.22))
    f=h.group(f"interior.{level}.{name}","wall",CAPACITY,level=level,walk="obstacle")
    f("plaster",prism(profile,-.09,.09,axis,where))
    border=profile.intersection(box(side[0],z+.014,side[1],z+.132))
    f("oak",prism(border,-.102,.102,axis,where))
    if opening:
        oak_door(h,name,level,axis,where,opening,swing)


def room_walls(h,name,level,bounds,entry):
    x0,y0,x1,y1=bounds
    for face,axis,where,side in (("N","xz",y1,(x0,x1)),("S","xz",y0,(x0,x1)),
                                 ("E","yz",x1,(y0,y1)),("W","yz",x0,(y0,y1))):
        span = ((sum(side)*.5-.58,sum(side)*.5+.58) if face==entry else None)
        # Keep outer curtain panes readable from the room and outside.
        if span is None and abs(where)>13.5:
            continue
        swing=-1 if name=="302" or face in ("S","W") else 1
        wall(h,name+"."+face,level,axis,where,side,span,swing=swing)


def chair(h,key,room,level,x,y,z,angle=0,conference=True):
    add=h.group(key,"furniture",CAPACITY,level=level,room=room,walk="obstacle")
    ct,st=math.cos(angle),math.sin(angle)
    def piece(material,coords,lo,hi,radius):
        a,b,c,d=coords
        m=eased_box(a,b,c,d,lo,hi,radius)
        m["vertices"]=[(x+aa*ct-bb*st,y+aa*st+bb*ct,z+cc) for aa,bb,cc in m["vertices"]]
        return add(material,m)
    piece("upholstery",(-.22,-.205,.22,.205),.424,.494,.041)
    piece("upholstery",(-.205,.129,.205,.231),.507,.938,.047)
    for s in (-1,1):
        for t in (-1,1):
            u,v=s*.173,t*.157
            piece("metal",(u-.017,v-.017,u+.017,v+.017),.004,.434,.009)
        if conference:
            u=.237*s
            piece("metal",(u-.013,-.064,u+.013,-.020),.485,.647,.009)
            piece("oak",(u-.029,-.126,u+.029,.162),.627,.686,.014)


def table(add,x,y,z,width,depth,*,cross=False):
    rectangle(add,"oak",(x-width*.5,y-depth*.5,x+width*.5,y+depth*.5),z+.698,z+.755,.027)
    for x0 in (x-width*.5+.11,x+width*.5-.11):
        for y0 in (y-depth*.5+.10,y+depth*.5-.10):
            rectangle(add,"metal",(x0-.026,y0-.026,x0+.026,y0+.026),z+.003,z+.709,.011)
        if cross:
            rectangle(add,"metal",(x0-.031,y-depth*.5+.075,x0+.031,y+depth*.5-.075),z+.17,z+.206,.009)


def screen(add,x,y,z,inch):
    diagonal=inch*.0254
    width=diagonal*16/math.sqrt(337)
    height=width*9/16
    rectangle(add,"metal",(x-width*.5-.046,y-.088,x+width*.5+.046,y+.025),z,z+height+.092,.018)
    rectangle(add,"display",(x-width*.5,y-.099,x+width*.5,y-.080),z+.046,z+.046+height,.010)


def oak_case(add, x,y,z,width=1.30):
    rectangle(add,"oak",(x,y,x+width,y+.35),z+.009,z+1.92,.026)
    for k in range(4):
        f=z+.132+k*.429
        rectangle(add,"stone",(x+.038,y-.032,x+width-.038,y+.021),f,f+.037,.009)
        for i in range(7):
            a=x+.063+i*(width-.13)/7
            v=.244+(i%3)*.037
            rectangle(add,("paper","oak","display")[i%3],(a,y-.036,a+.073,y+.042),f+.044,f+.044+v,.009)


def meeting(h, spec):
    code,lev,name,bounds,inner,outer,size=spec
    x0,y0,x1,y1=bounds; z=FLOORS[lev]; x=(x0+x1)/2; y=(y0+y1)/2
    facing=("E" if x<0 else "W") if code not in {"101","203","204"} else "N"
    room_walls(h,code,lev,bounds,facing)
    total=inner+outer
    fittings=h.group("meeting."+code+".fittings","equipment",CAPACITY,level=lev,room=code,walk="obstacle")
    decor=h.group("meeting."+code+".ceiling","equipment",CAPACITY,level=lev,room=code)
    if code=="101":
        spots=[]
        for r,cy in enumerate(np.linspace(y0+1.30,y1-.93,5)):
            for j,cx in enumerate(np.linspace(x0+.97,x1-.93,8)):
                spots.append((cx,cy,math.pi,"inside"))
            for u in (x-3.20,x-.94,x+1.18,x+3.55):
                table(fittings,u,cy+.54,z,1.29,.61)
    else:
        length=min(y1-y0-2.15,6.25)
        width=min(2.19,x1-x0-2.32)
        for ii,cy in enumerate(np.linspace(y-length/2+.56,y+length/2-.56,max(2,round(length/1.20)))):
            table(fittings,x,cy,z,width,length/max(2,round(length/1.20)),cross=True)
            if ii%2==0:
                rectangle(fittings,"paper",(x-.19,cy-.18,x+.24,cy+.10),z+.756,z+.774,.007)
        n=inner//2
        spots=[(x+s*(width*.5+.46),float(v),s*math.pi/2,"inside") for s in (-1,1)
               for v in np.linspace(y-length*.47,y+length*.47,n)]
        if inner%2:
            spots.append((x,y-length*.50-.50,math.pi,"inside"))
        for i in range(outer):
            s=-1 if i%2==0 else 1
            row=(outer+(1 if s==-1 else 0))//2
            sequence=np.linspace(y0+.61,y1-.65,row)
            u=x0+.49 if s<0 else x1-.47
            spots.append((u,float(sequence[i//2]),s*math.pi/2,"outside"))
    if size:
        screen(fittings,x,y1-.24,z+1.16,size)
        rectangle(fittings,"metal",(x-.32,y1-.66,x+.32,y1-.39),z+.39,z+.45,.025)
        rectangle(fittings,"display",(x-.16,y1-.74,x+.16,y1-.71),z+.80,z+1.016,.011)
    for i,(xx,yy,angle,subset) in enumerate(spots):
        chair(h,f"room.{code}.seat.{i+1:03}.{subset}",code,lev,xx,yy,z,angle,conference=code!="101")
    for yy in np.linspace(y0+.75,y1-.72,4):
        for xx in (x0+.98,x1-.98):
            rectangle(decor,"light",(xx-.24,yy-.063,xx+.24,yy+.064),z+3.10,z+3.145,.016)
    h.inventory[code]={"count":total,"source":"LN-CAP26","display_diameter_in":size or None}
    h.label("marker."+code,code+"  "+name,(x,y1-.285,z+2.51),.21,"S",CAPACITY,lev)
    h.room(code,lev,name,"conference","documented")


def stairs(h):
    for low,upper in zip(("L1","L2"),("L2","L3")):
        lo=FLOORS[low];hi=FLOORS[upper];mid=(lo+hi)*.5
        u0,u1=-12.75,-7.40
        dy=(-2.90,-.64,1.64);n=11
        dx=(u1-u0)/n
        step=h.group("stair.west."+low,"stair",COURT,level=low,walk="support")
        hand=h.group("stair.west_rail."+low,"handrail",COURT,level=low,walk="obstacle")
        rectangle(step,"limestone",(-13.99,dy[0],u0,dy[2]),mid-.22,mid)
        rectangle(step,"limestone",(u1,dy[0],-6.62,dy[2]),lo-.21,lo)
        rectangle(step,"limestone",(u1,dy[0],-6.62,dy[2]),hi-.21,hi)
        w=[]
        for f,y0,y1,b0,b1 in ((1,dy[0],dy[1],lo,mid),(-1,dy[1],dy[2],mid,hi)):
            mids=[]
            for i in range(n):
                x=u1-(i+1)*dx if f>0 else u0+i*dx
                zz=b0+(b1-b0)*(i+1)/n
                rectangle(step,"limestone",(x,y0,x+dx,y1),zz-.33,zz)
                mids.append((x+dx*.50,(y0+y1)*.5,zz))
            for yy in (y0+.080,y1-.085):
                line=[(x,yy,zz+.965) for x,_,zz in mids]
                hand("oak",tube(line,.061,14),True)
                for x,_,zz in mids[::2]:
                    hand("metal",tube([(x,yy,zz+.017),(x,yy,zz+.949)],.024,12),True)
            if f>0:
                w.extend([(-6.86,(y0+y1)*.5,lo),*mids,(-13.24,(y0+y1)*.5,mid),(-13.24,.46,mid)])
            else:
                w.extend([*mids,(-6.89,.46,hi),(-6.60,.46,hi),(-5.40,.46,hi)])
        h.path("clockwise_west_"+low+"_"+upper,upper,w)
        if low=="L2":h.path("west_ground_to_stairs","L1",[(-4.43,1.41,FLOORS['L1']),(-5.53,-.52,FLOORS['L1']),
                                                       (-6.78,-1.77,FLOORS['L1'])])


def floor_system(h):
    for lev,z in FLOORS.items():
        shell=h.plan.buffer(-.055)
        if lev=="L1":
            shell=shell.difference(h.entry_intersection)
        else:
            keep=disk(ATRIUM_RADIUS) if lev=="L2" else disk(ATRIUM_RADIUS-.18)
            shell=shell.difference(keep).difference(box(-14.10,-3.0,-7.38,1.69))
        floor=h.group("slab."+lev,"floor",COURT,level=lev,walk="support")
        floor("floor_tile",prism(shell,z-.20,z))
        if lev=="L1":
            pattern=h.group("atrium.terrazzo_radial_marks","trim",COURT,level=lev)
            lines=disk(4.84).difference(disk(4.66)).union(disk(3.18).difference(disk(3.10)))
            pattern("terrazzo",prism(lines,z-.002,z+.002))
            for a in np.linspace(0,math.tau,8,endpoint=False):
                p=np.array([math.cos(a),math.sin(a)]);q=np.array([-p[1],p[0]])
                diamond=[p*2.6,p*3.12+q*.27,p*4.55,p*3.12-q*.27]
                pattern("terrazzo",prism(Polygon(diamond),z-.003,z+.0017))
        else:
            rail=h.group("atrium.guard."+lev,"handrail",COURT,level=lev,state="photo_estimated",walk="obstacle")
            rr=ATRIUM_RADIUS+.06 if lev=="L2" else ATRIUM_RADIUS-.11
            rail("wall_band",prism(disk(rr+.10).difference(disk(rr-.032)),z-.001,z+.87))
            for k in (.91,1.081):
                rail("oak",tube([(rr*math.cos(a),rr*math.sin(a),z+k)
                                 for a in np.linspace(0,math.tau,241)],.044,12),True)
            for a in np.linspace(0,math.tau,60,endpoint=False):
                rail("metal",tube([(rr*math.cos(a),rr*math.sin(a),z+.84),(rr*math.cos(a),rr*math.sin(a),z+1.08)],.022,10),True)
    columns=h.group("atrium.columns","column",COURT,state="photo_estimated",walk="obstacle")
    z=FLOORS["L1"]
    for a in np.linspace(math.pi/8,math.tau+math.pi/8,8,endpoint=False):
        x=4.57*math.cos(a);y=4.57*math.sin(a)
        columns("limestone",turned(x,y,[(z,.405),(z+.10,.405),(z+.17,.344),(CROWN_LIMIT,.344),(CROWN_LIMIT+.18,.385)],72),True)


CROWN_LIMIT=24.71


def cafe(h):
    lev="L2";z=FLOORS[lev];bounds=(-13.90,9.28,-3.4,13.78)
    room_walls(h,"201",lev,bounds,"S")
    add=h.group("cafe.201.counter","equipment",CAPACITY,level=lev,room="201",walk="obstacle")
    desk=h.group("cafe.201.tables","furniture",CAPACITY,level=lev,room="201",walk="obstacle")
    rectangle(add,"oak",(-13.51,12.80,-9.61,13.54),z,z+1.073,.059)
    rectangle(add,"limestone",(-13.56,12.74,-9.57,13.60),z+1.04,z+1.105,.027)
    rectangle(add,"metal",(-12.08,12.96,-11.38,13.48),z+1.103,z+1.561,.039)
    rectangle(add,"display",(-12.06,12.939,-11.40,12.965),z+1.31,z+1.448,.008)
    for rx in (-12.77,-12.40):
        add("metal",turned(rx,13.17,[(z+1.10,.116),(z+1.19,.114),(z+1.43,.087),(z+1.55,.117)],24))
        add("glass",turned(rx,13.17,[(z+1.53,.109),(z+1.59,.113),(z+1.668,.107)],28))
    for i,x in enumerate(np.linspace(-9.03,-4.25,4)):
        table(desk,x,12.,z,1.08,.72)
        for j,yy in enumerate((11.0,11.68,12.33,12.94,9.88,10.39)):
            chair(h,f"room.201.seat.{6*i+j+1:03}.inside","201","L2",x+(-.27 if j%2 else .27),yy,z,
                  0. if j%2 else math.pi,False)
    for i,xx in enumerate(np.linspace(-1.82,6.82,6)):
        cx=float(xx)
        desk("oak",turned(cx,11.58,[(z+.603,.06),(z+.73,.06),(z+.73,.38),(z+.777,.38)],25))
        desk("metal",turned(cx,11.58,[(z+.006,.30),(z+.052,.30),(z+.052,.07),(z+.733,.07)],25))
        offsets=[(-.52,0,-math.pi/2),(.52,0,math.pi/2),(0,.63,math.pi)]
        if i==5: offsets.append((0,-.54,0))
        for j,(dx,dy,a) in enumerate(offsets):
            chair(h,f"room.201.seat.{i*3+j+25:03}.outside","201","L2",cx+dx,11.58+dy,z,a,False)
    screen(add,-11.28,13.49,z+1.724,70)
    rectangle(add,"metal",(-13.39,13.38,-12.99,13.73),z+1.104,z+1.28,.021)
    h.inventory["201"]={"count":43,"source":"LN-CAP26","display_diameter_in":70}
    h.room("201","L2","咖啡厅及相邻外席","cafe","documented")


def grand_piano(h):
    z=FLOORS["L1"]; add=h.group("atrium.grand_piano","furniture",("LN-FOYER17",),level="L1",
                                room="L1-ATRIUM",walk="obstacle",state="photo_estimated")
    x,y=1.87,1.82
    outline=[(-.731,-.70),(.709,-.70)]
    for controls in (
        ((.746,-.70),(.755,-.68),(.755,-.64)),
        ((.755,-.33),(.785,-.13),(.697,.04)),
        ((.580,.25),(.289,.34),(.255,.66)),
        ((.233,.853),(.332,1.098),(.137,1.279)),
        ((-.078,1.48),(-.590,1.52),(-.710,1.285)),
        ((-.762,1.175),(-.749,1.052),(-.748,.90)),
        ((-.748,.45),(-.749,-.32),(-.748,-.67)),
        ((-.748,-.69),(-.742,-.70),(-.731,-.70)),
    ):
        start,a,b,end=np.array([outline[-1],*controls])
        for t in np.linspace(0,1,23)[1:]:
            outline.append(tuple((1-t)**3*start+3*t*(1-t)**2*a+3*t*t*(1-t)*b+t**3*end))
    plan=translate(Polygon(outline),x,y)
    hollow=plan.buffer(-.045)
    add("oak",prism(plan,z+.681,z+.766))
    add("oak",prism(plan.difference(hollow),z+.760,z+.968))
    add("paper",prism(hollow,z+.766,z+.792))
    plate=box(x-.645,y-.585,x+.662,y-.475).union(
        LineString([(x-.585,y-.545),(x-.347,y+.04),(x-.13,y+.59),(x-.438,y+1.21)]).buffer(.044))
    add("metal",prism(plate,z+.792,z+.824))
    for i in range(56):
        f=i/55
        end_x=x+.460-1.034*f
        end_y=y+.027+1.206*f**1.35
        add("metal",tube([(x-.584+1.162*i/55,y-.527,z+.829),(end_x,end_y,z+.825)],.00165,6))
    ct,st=math.cos(math.radians(32)),math.sin(math.radians(32))
    hinge_x=x-.713
    def raise_lid(u,v,thickness):
        return (hinge_x+(u-hinge_x)*ct-thickness*st,v,z+.968+(u-hinge_x)*st+thickness*ct)
    lid=prism(plan.buffer(-.011).intersection(box(x-1,y-.447,x+1,y+1.5)),0,.028)
    lid["vertices"]=[raise_lid(*p) for p in lid["vertices"]]
    add("mullion",lid)
    for yy in (y-.26,y+.47,y+1.02):
        add("metal",tube([(hinge_x,yy-.083,z+.969),(hinge_x,yy+.083,z+.969)],.009,12),True)
    prop_end=raise_lid(x+.495,y+.135,0)
    add("oak",tube([(x+.41,y+.095,z+.792),prop_end],.0135,16),True)
    for xx,yy in ((x-.593,y-.56),(x+.595,y-.56),(x-.37,y+1.08)):
        add("oak",turned(xx,yy,[(z+.07,.056),(z+.105,.060),(z+.154,.041),
                                (z+.32,.048),(z+.56,.063),(z+.695,.072)],30),True)
        for dx in (-.025,.023):
            add("metal",tube([(xx+dx-.011,yy,z+.039),(xx+dx+.011,yy,z+.039)],.039,26),True)
    rectangle(add,"metal",(x-.734,y-.897,x+.736,y-.631),z+.747,z+.825,.022)
    for xx in (x-.728,x+.636):
        rectangle(add,"oak",(xx,y-.892,xx+.09,y-.615),z+.816,z+.897,.016)
    for i in range(52):
        u=x-.626+i*.024
        rectangle(add,"paper",(u,y-.875,u+.0222,y-.646),z+.823,z+.852,.004)
        if i<51 and i%7 in (0,2,3,5,6):
            rectangle(add,"mullion",(u+.015,y-.770,u+.029,y-.645),z+.847,z+.879,.003)
    rectangle(add,"oak",(x-.132,y-.46,x+.133,y-.344),z+.102,z+.176,.016)
    rectangle(add,"oak",(x-.051,y-.441,x+.054,y-.347),z+.16,z+.697,.018)
    for xx in (-.10,.0,.10):
        rectangle(add,"metal",(x+xx-.026,y-.55,x+xx+.029,y-.32),z+.114,z+.144,.009)
        add("metal",tube([(x+xx,y-.392,z+.133),(x+xx*.42,y-.393,z+.195)],.012,10),True)
    rectangle(add,"oak",(x-.40,y-1.71,x+.42,y-1.35),z+.474,z+.539,.032)
    for dx in (-.31,.32):
        for dy in (-1.65,-1.42):
            add("oak",turned(x+dx,y+dy,[(z+.002,.037),(z+.447,.034),(z+.475,.039)],20))
    counter=h.group("reception.north.guide","equipment",CAPACITY,level="L1",room="L1-ATRIUM",walk="obstacle")
    rectangle(counter,"limestone",(-3.92,9.85,-1.74,10.56),z,z+1.13,.057)
    rectangle(counter,"oak",(-3.99,9.78,-1.69,10.61),z+1.10,z+1.164,.026)
    oak_case(counter,-5.63,10.74,z,1.56)
    for side in (-1,1):
        f=h.group("atrium.sofa."+str(side),"furniture",COURT,level="L1",room="L1-ATRIUM",walk="obstacle")
        x=side*5.67;y=7.85
        rectangle(f,"oak",(x-.90,y-.41,x+.90,y+.42),z+.014,z+.405,.061)
        for idx in range(3):
            u=x-.57+.57*idx
            rectangle(f,"upholstery",(u-.265,y-.36,u+.265,y+.395),z+.401,z+.485,.036)
            rectangle(f,"upholstery",(u-.265,y+.297,u+.265,y+.449),z+.485,z+.863,.036)
    h.room("L1-ATRIUM","L1","圆厅、钢琴与前台","lobby","documented")
    h.path("round_lobby_from_north","L1",[(0,13.2,z),(0,8.5,z),(0,6.17,z),(0,1.22,z),(-2.58,1.25,z)])
    h.path("inner_balcony_L2","L2",[(-5.45,2.31,FLOORS['L2']),(-4.33,3.42,FLOORS['L2']),
                                     (-3.81,4.49,FLOORS['L2']),(-2.81,5.9,FLOORS['L2']),
                                     (0,6.17,FLOORS['L2']),(3.77,6.17,FLOORS['L2']),(5.27,5.05,FLOORS['L2'])])
    h.path("entrance_floor_104","L1",[(x,y,z) for x,y in [(0,-11.90),(1.65,-9.43),(4.1,-9.32),(6.8,-9.42),
                                                          (7.72,-9.415),(7.98,-9.415),(8.04,-9.41)]])


def presentation(h):
    z=FLOORS["L3"]; code="302"; lev="L3"
    bounds=(-12.34,-13.96,12.34,-5.59)
    x0,y0,x1,y1=bounds
    room_walls(h,code,lev,bounds,"N")
    add=h.group("lecture.302.visible_fittings","equipment",HALL,level=lev,room=code,walk="obstacle",
                state="photo_estimated")
    roof=h.group("lecture.302.suspended_grid","equipment",HALL,level=lev,room=code,state="photo_estimated")
    rect=rectangle
    rect(roof,"plaster",(x0+.052,y0+.053,x1-.052,y1-.052),z+3.362,z+3.46)
    rect(add,"oak",(-10.19,-13.96,-8.42,-5.32),z+.01,z+.205,.031)
    # Calibrated front face perpendicular to the dominant seating aisle.
    rect(add,"mullion",(-9.87,-13.22,-9.710,-6.54),z+.59,z+3.044,.020)
    rect(add,"display",(-9.7095,-13.18,-9.685,-6.58),z+.616,z+2.9785)
    for y in (-13.56,-6.18):
        rect(add,"metal",(-9.68,y-.159,-9.44,y+.162),z+1.20,z+1.93,.029)
    rect(add,"oak",(-9.39,-7.00,-8.79,-6.396),z+.203,z+1.283,.036)
    add("metal",tube([(-9.03,-6.71,z+1.29),(-9.03,-6.71,z+1.50),(-8.86,-6.75,z+1.566)],.016,13),True)
    for x in np.linspace(-8.02,11.72,14):
        for y in (-13.48,-12.47,-11.46,-10.45,-9.39,-8.33,-7.32,-6.30):
            if (round((x+8.02)/1.52)+round(y-y0))%3==0:
                rect(roof,"light",(x-.23,y-.25,x+.23,y+.25),z+3.32,z+3.345,.011)
    for x in np.linspace(-12.1,12.1,37):
        rect(roof,"plaster",(x-.012,y0+.08,x+.012,y1-.07),z+3.357,z+3.378)
    for y in np.linspace(y0+.12,y1-.12,14):
        rect(roof,"plaster",(x0+.04,y-.008,x1-.04,y+.008),z+3.351,z+3.376)
    for yy in (-12.18,-7.35):
        rect(roof,"metal",(-3.72,yy-.06,-3.61,yy+.06),z+3.03,z+3.43,.008)
        rect(roof,"plaster",(-3.94,yy-.14,-3.39,yy+.14),z+2.91,z+3.04,.027)
        roof("glass",tube([(-3.956,yy,z+2.969),(-4.088,yy,z+2.969)],.06,18),True)
    for xx in (-8.65,-2.35,4.1,9.32):
        for yy in (-11.75,-7.90):
            rect(roof,"metal",(xx-.26,yy-.26,xx+.26,yy+.26),z+3.329,z+3.388,.018)
            for t in np.linspace(-.205,.205,8):
                rect(roof,"plaster",(xx-.222,yy+t-.008,xx+.222,yy+t+.008),z+3.311,z+3.343)
    for i,x in enumerate(np.linspace(-7.42,10.77,12)):
        for j,y in enumerate((-13.23,-12.53,-11.83,-11.13,-10.43,-9.18,-8.48,-7.78,-7.08,-6.38)):
            chair(h,f"room.302.seat.{i*10+j+1:03}.inside","302","L3",float(x),y,z, -math.pi/2,False)
        if i==0:
            for y in (-12.45,-8.40):
                table(add,x-.51,y,z,.60,2.28,cross=True)
    for xx in np.linspace(-8.0,11.5,12):
        rect(add,"oak",(xx-.34,y0+.10,xx+.34,y0+.14),z+.18,z+2.85)
    for a,b in ((-13.8,-13.17),(-6.57,-5.67)):
        for y in np.arange(a,b,.07):
            rect(add,"oak",(-9.76,y-.018,-9.54,y+.019),z+.213,z+3.09,.022)
    for x in np.linspace(-5.49,11.9,10):
        if abs(x)>.82:
            rect(add,"oak",(x-.62,y1-.152,x+.62,y1-.101),z+.109,z+2.31,.021)
    for y in (-13.3,-6.41):
        rect(add,"plaster",(11.60,y-.147,11.90,y+.153),z,z+3.33,.020)
    h.inventory["302"]={"count":120,"source":"LN-CAP26","led_face_size_m":[6.60,2.3625]}
    h.label("marker.302","302 陈荣捷讲学厅",(0.,-5.492,z+2.67),.30,"N",HALL,lev)
    h.room(code,lev,"陈荣捷讲学厅","lecture","documented")

    # The lobby has furniture but preserves the axis to the atrium and the stair head.
    lobby=h.group("lobby.L3.arrangements","furniture",CAPACITY,level=lev,room="L3-LOBBY",walk="obstacle")
    for i,x in enumerate((-4.02,-1.38,1.35,3.92)):
        table(lobby,x,10.0,z,1.5,.66)
        for yy in (9.11,10.77):
            chair(h,f"lobby.L3.move.{i}.{yy}","L3-LOBBY",lev,x-.34,yy,z,math.pi if yy<10 else 0,False)
            chair(h,f"lobby.L3.moveb.{i}.{yy}","L3-LOBBY",lev,x+.34,yy,z,math.pi if yy<10 else 0,False)
    h.room("L3-LOBBY","L3","三楼大堂","lobby","documented")
    for tag,x,y in (("301",-12.6,9.18),("303",8.68,9.48),("304",11.74,2.13)):
        f=h.group("school.support."+tag,"equipment",CAPACITY,level="L3",room=tag,walk="obstacle")
        table(f,x,y,z,1.55,.67)
        chair(h,f"school.support_chair.{tag}",tag,"L3",x,y+.79,z,0,False)
        oak_case(f,x-.76,y+1.25,z)
        h.room(tag,"L3",{"301":"会务工作台","303":"设备备品区","304":"会议准备与文档"}[tag],"office")
    h.path("third_floor_to_lecture","L3",[(x,y,z) for x,y in [
        (-6.61,.47),(-5.84,-.24),(-5.64,-2.07),(-5.50,-4.07),(-5.53,-4.89),
        (-4.53,-5.18),(-3.32,-5.189),(0.0,-5.190),(0.0,-5.40),(0.0,-5.68),(0.0,-5.94)]],.22)


def interior(h):
    floor_system(h)
    stairs(h)
    for spec in MEETINGS:
        meeting(h,spec)
    cafe(h)
    grand_piano(h)
    presentation(h)
    for lev in FLOORS:
        h.room(lev+"-C",lev,"公共环廊和楼梯","circulation")
