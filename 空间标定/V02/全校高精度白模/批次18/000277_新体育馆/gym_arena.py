"""The 369 stadium bowl, court equipment, steel space frame and acoustic panels."""
from __future__ import annotations

import math

from gym_exterior import handrail,openings_wall
from gym_mesh import Solid,facade_place,rect_points

PANO="GYM369-PANO"
SEAT="GYM369-FIXED"
COVER="GYM369-CANOPY"
ARENA="GYM369-ARENA"
GDES="GYM369-SECTION"

# Registry groups follow the photographed perimeter. Row pitches and detailed counts are model estimates.
GROUPS=[
    (1,"E",18.65,32.10),(2,"E",7.32,17.35),(3,"E",-4.62,6.01),
    (4,"E",-16.18,-5.91),(5,"E",-25.8,-17.47),(6,"SE",-3.70,3.72),
    (7,"S",12.4,16.0),(8,"S",7.04,11.30),(9,"S",1.02,5.92),
    (10,"S",-5.98,-.42),(11,"S",-11.30,-7.15),(12,"S",-16.0,-12.43),
    (13,"SW",-3.72,3.74),
    (14,"W",-25.80,-19.83),(15,"W",-18.47,-8.80),(16,"W",-7.35,3.56),
    (17,"W",4.97,15.24),(18,"W",16.47,25.23),(19,"W",26.59,32.46),
]

def seat_frame(side,t,r,z):
    if side=="E": return (21.80+r,t,z),-math.pi*.5
    if side=="W": return (-21.80-r,t,z),math.pi*.5
    if side=="S": return (t,-29.93-r,z),math.pi
    if side=="SE": return (19.05+.72*t+.707*r,-28.5+.69*t-.707*r,z),-math.pi*.75
    return (-19.05+.72*t-.707*r,-28.5-.69*t-.707*r,z),math.pi*.75

def deck(g,side,a,b,r0,r1,z0,z1):
    points=[seat_frame(side,t,r,z0)[0][:2] for t,r in [(a,r0),(b,r0),(b,r1),(a,r1)]]
    g.prism(points,z0,z1)

def seat(g,pos,angle,material):
    c,s=math.cos(angle),math.sin(angle)
    def pose(v):
        x,y,z=v
        return pos[0]+c*x-s*y,pos[1]+s*x+c*y,pos[2]+z
    panel=[(-.202,-.22),(.202,-.22),(.231,-.19),(.229,.143),(.193,.196),
           (-.193,.196),(-.229,.143),(-.231,-.19)]
    def extrude(coords,builder,thick, mat):
        n=len(coords)
        verts=[pose(builder(x,y,thick*q)) for q in (0,1) for x,y in coords]
        faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
        faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
        g.append(verts,faces,mat)
    # Seat pan and leaning profiled back are distinct editable islands.
    extrude(panel,lambda x,y,d:(x,y,.385+d+.027*min(0,y)),.056,material)
    back=[(-.185,.435),(.185,.435),(.219,.51),(.223,.675),(.181,.791),
          (.124,.815),(-.124,.815),(-.181,.791),(-.223,.675),(-.219,.51)]
    extrude(back,lambda x,z,d:(x,.142+.26*(z-.43)+d,z),.047,material)
    for x in (-.147,.147):
        g.bar(pose((x,.03,0)),pose((x,.09,.406)),.022,6,3)
        g.bar(pose((x,.09,.125)),pose((x,-.103,.38)),.016,5,3)

def build_seating(m):
    row_count={"lower":8,"higher":8}
    total=0
    per_zone=[]
    kinds={"E":"E","SE":"S","S":"S","SW":"S","W":"W"}
    for zone,wall,start,stop in GROUPS:
        other=wall in ("S","SE","SW")
        counts={}
        for upper,lvl in [(False,"L2"),(True,"L3")]:
            pitch=(.74 if other else .87) if not upper else (.66 if other else .755)
            setback=(7.60 if other else 9.72) if upper else 0.
            bottom=15.12 if upper else 11.24
            riser=.463 if upper else .410
            count=row_count["higher" if upper else "lower"]
            rows,finished,rails=Solid(),Solid(),Solid()
            n_seats=0
            for i in range(count):
                ra=setback+i*pitch
                rb=ra+pitch
                z=bottom+i*riser
                s0,s1=start,stop
                if wall in ("SE","SW"):
                    s0+=.10*i
                    s1-=.055*i
                deck(rows,wall,s0,s1,ra,rb,z-.38,z)
                # A steel tread nosing leaves the row wall and stair run legible.
                a,b=[seat_frame(wall,t,ra+.108,z+.014)[0] for t in (s0+.04,s1-.04)]
                rows.bar(a,b,.019,5)
                span=s1-s0-0.30
                capacity=max(1,int(span/.535))
                if not upper and i in (4,5) and zone in (2,4,8,11,15,17):
                    # The portals rise through seat blocks, as in the published panoramas.
                    clear_lo=(s0+s1)/2-1.0
                    clear_hi=(s0+s1)/2+1.0
                else:
                    clear_lo,clear_hi=1e8,-1.e8
                for j in range(capacity):
                    t=.5*(s0+s1)+(j-(capacity-1)*.5)*.535
                    if clear_lo<t<clear_hi:
                        continue
                    p,angle=seat_frame(wall,t,ra+.43*pitch,z)
                    if upper:
                        material=0
                    elif i<3 and zone in (2,3,4,8,9,10,11,16,17):
                        material=2
                    else:
                        material=1
                    seat(finished,p,angle,material)
                    n_seats+=1
                # Split each aisle riser into a pair of ordinary size footings.
                low=a[2]-.004
                for halfstep in range(2):
                    dd=ra+halfstep*pitch*.5
                    tt=bottom-riser+(i+.5*(halfstep+1))*riser
                    aisle=.15 if zone in (6,13) else .22 if zone==7 else .91
                    deck(rows,wall,s1,s1+aisle,dd,dd+pitch*.5,tt-.42,tt)
            if upper:
                edge=setback+count*pitch
                raw=[seat_frame(wall,t,edge-.06,bottom+(count-1)*riser)[0] for t in [start+.07,stop-.07]]
                if wall in ("E","W"):
                    handrail(rails,raw,.96,1.19)
            else:
                edge=.035
                raw=[seat_frame(wall,t,edge,bottom)[0] for t in [start+.07,stop-.07]]
                handrail(rails,raw,.98,1.16)
            v="up" if upper else "low"
            layer="BOWL_UPPER" if upper else "BOWL"
            room=f"{lvl}-STANDS-{kinds[wall]}"
            m.create(f"369-zone-{zone:02}-{v}-risers",f"{zone:02}区{'上段' if upper else '下段'}混凝土踏台",
                     "stair",layer,rows,["plinth"],"photo_estimated",[PANO,SEAT],walk="support")
            m.create(f"369-zone-{zone:02}-{v}-seats",f"{zone:02}区 {n_seats} 个可编辑固定席","furniture",layer,
                     finished,["seat_high","seat_mid","seat_low","metal"],"photo_estimated",[PANO,SEAT],room=room,
                     tags={"seat_count":n_seats,"seat_type":"fixed","seat_zone":zone})
            if rails.faces:
                m.create(f"369-zone-{zone:02}-{v}-rails",f"{zone:02}区夹层与看台栏杆","railing",layer,rails,["metal"],
                         "photo_estimated",PANO)
            totals=counts.setdefault("upper" if upper else "lower",n_seats)
            total+=totals
        per_zone.append({"zone":zone,"candidate_orientation":wall,"fixed_low":counts["lower"],"fixed_upper":counts["upper"]})
    m.meta["seating"]={"public_design_count":6500,"public_opening_people":"近 8000 人，活动容量",
                  "foundation_map_zone_count":19,"fixed_model_count":total,"fixed_zone_detail":per_zone,
                  "position_basis":"2021 donation panorama, three-sided fixed U bowl; zone geometry, counts and row pitches photo-estimated"}

def court_mark(g,x0,y0,x1,y1,z,width=.044,index=0):
    g.bar((x0,y0,z),(x1,y1,z),width/2,sides=4,mat=index)

def rect_line(g,x0,y0,x1,y1,z,mat=0):
    for (a,b),(c,d) in zip([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],[(x1,y0),(x1,y1),(x0,y1),(x0,y0)]):
        court_mark(g,a,b,c,d,z,.047,mat)

def curve_line(g,x,y,r,z,a=0,b=math.tau, mat=0):
    n=max(12,int(abs(a-b)*r*3.4))
    verts=[(x+r*math.cos(a+(b-a)*k/n),y+r*math.sin(a+(b-a)*k/n)) for k in range(n+1)]
    for p,q in zip(verts,verts[1:]):
        court_mark(g,*p,*q,z,.043,mat)

def net(g,x,y,w,h,z):
    for sign in (-1,1):
        pos=x+sign*w*.5
        g.box(pos-.17,y-.21,z,pos+.17,y+.21,z+.10,2)
        g.bar((pos,y,z+.08),(pos,y,z+h+.08),.034,8,1)
    g.bar((x-w/2,y,z+h),(x+w/2,y,z+h),.015,6,0)
    g.bar((x-w/2,y,z+h-.70),(x+w/2,y,z+h-.70),.011,6,0)
    for i in range(1,37):
        pt=x-w/2+w*i/37
        g.bar((pt,y,z+h-.69),(pt,y,z+h-.011),.0035,5,0)
    for i in range(1,7):
        zz=z+h-i*.1
        g.bar((x-w/2,y,zz),(x+w/2,y,zz),.0035,5,0)

def baskets(g,sign,z,x=0):
    y=sign*14.0
    g.box(x-.91,y+sign*3 if sign>0 else y+sign*4,z,
          x+.91,y+sign*4 if sign>0 else y+sign*3,z+.32,2)
    yy=y+sign*3.9
    g.bar((x,yy,z+.32),(x,yy,z+2.8),.139,10,1)
    g.bar((x,yy,z+2.74),(x,y+sign*.86,z+3.61),.107,9,1)
    g.bar((x,yy,z+1.10),(x,y+sign*1.15,z+3.60),.062,8,1)
    pos=y-sign*1.18
    g.bar((x,y+sign*1.11,z+3.57),(x,pos,z+3.57),.078,7,1)
    g.box(x-.900,pos-.035,z+2.9,x+.9,pos+.035,z+3.97,0)
    g.box(x-.275,pos-sign*.048-.012,z+3.005,x+.275,pos-sign*.048+.012,z+3.044,2)
    hoop=pos-sign*.229
    g.ring((x,hoop,z+3.05),.229,.013,"xy",28,2)
    for j in range(12):
        a=math.tau*j/12
        p=(x+.226*math.cos(a),hoop+.226*math.sin(a),z+3.049)
        b=math.tau*(j+.5)/12
        q=(x+.174*math.cos(b),hoop+.174*math.sin(b),z+2.67)
        g.bar(p,q,.004,5,0)

def parquet_and_equipment(m):
    z=m.z["l1"]
    board=Solid()
    for i in range(214):
        x=-21.5+i*.201
        shift=.67*(i%3)
        for j in range(32):
            a=max(-30,-31.03+j*1.96+shift)
            b=min(30,-31.03+(j+1)*1.96+shift-.008)
            xx=min(x+.193,21.5)
            if b>a and xx>x:
                board.box(x,a,z-.012,xx,b,z+.013,(i*7+j*11)%3>0)
    m.create("369-court-hardwood","中央运动木地板分缝与边缘","floor","PLAY",board,["court","floor"],
             "photo_estimated",[ARENA,GDES],walk="support")
    lines=Solid()
    rect_line(lines,-7.5,-14,7.5,14,z+.018)
    court_mark(lines,-7.5,0,7.5,0,z+.019)
    curve_line(lines,0,0,1.8,z+.019)
    for sign in (-1,1):
        start,stop=sorted((sign*14,sign*8.2))
        rect_line(lines,-2.45,start,2.45,stop,z+.019)
        curve_line(lines,0,sign*8.20,1.8,z+.019,0 if sign<0 else math.pi,math.pi if sign<0 else math.tau)
        theta=.31
        curve_line(lines,0,sign*12.425,6.75,z+.019,(theta if sign<0 else math.pi+theta),
                   (math.pi-theta if sign<0 else math.tau-theta))
    for x in (-15.75,-5.25,5.25,15.75):
        for y in (-22.30,-7.43,7.43,22.30):
            rect_line(lines,x-3.05,y-6.70,x+3.05,y+6.70,z+.021,1)
            for dy in (-4.72,-.76,.76,4.72):
                court_mark(lines,x-2.59,y+dy,x+2.59,y+dy,z+.019,.048,1)
            court_mark(lines,x,y-6.70,x,y-.76,z+.019,.039,1)
            court_mark(lines,x,y+.76,x,y+6.70,z+.019,.039,1)
    rect_line(lines,-4.50,-9.00,4.50,9.00,z+.017,2)
    m.create("369-playing-court-lines","篮、羽、排组合嵌线","equipment","PLAY",lines,["line","alternate","alternate2"],
             "photo_estimated",[PANO,ARENA],room="L1-ARENA")
    g=Solid()
    for s in (-1,1):
        baskets(g,s,z)
    m.create("369-competition-hoops","两套可移动篮球架、保护底座、篮框和网","equipment","L1_FURN",g,
             ["trim","metal","recess"],"photo_estimated",[ARENA,"GYM369-L1"],room="L1-ARENA",walk="obstacle")
    g=Solid()
    # A photographed teaching layout is preserved as equipment on the outer parts of the playing floor.
    for px,py in [(-15.75,-22.3),(15.75,-22.3),(-15.75,22.3),(15.75,22.3)]:
        net(g,px,py,6.10,1.55,z+.014)
    for x in [-8.8,-4.8,4.8,8.8]:
        y=31.50
        g.box(x-.23,y-.62,z,x+.23,y+.62,z+.23,2)
        g.bar((x,y+.47,z+.11),(x,y+.47,z+1.12),.05,8,1)
        g.bar((x,y-.38,z+.28),(x,y-.38,z+1.04),.041,8,1)
        for k in range(3):
            g.bar((x-.14+k*.14,y-.50,z+.42),(x-.14+k*.14,y+.50,z+.42),.044,7,1)
    m.create("369-badminton-net-sets","四组教学羽毛球网与场边球柱推车","equipment","L1_FURN",g,
             ["fabric","metal","seat_temp"],"photo_estimated",[PANO,"GYM369-L1"],room="L1-ARENA",walk="obstacle")
    m.scene["arena_render_note"]="Basketball competition court with non-overlapping outer training nets and permanent line marking."
    g=Solid()
    total=0
    for side in ("E","W","S","N"):
        is_x=side in ("E","W")
        centers=[-27.1,-20.39,-13.68,-7.04,7.06,13.77,20.48,27.19] if is_x else [-15.10,-8.4,0,8.4,15.10]
        for j,t in enumerate(centers):
            p=facade_place(side,20.87 if is_x else 31.5)
            height=.37
            width=5.55 if j!=0 else 5.25
            for k in range(5):
                zt=z+k*.26
                setback=k*.166
                g.face_prism([(t-width/2,zt),(t+width/2,zt),(t+width/2,zt+height),(t-width/2,zt+height)],
                             -1.16+setback,-.79+setback,p,0)
                if j%3==0:
                    for i in range(10):
                        xx=t+(i-4.5)*.449
                        g.bar(p(xx,-1.17+setback,zt+.222),p(xx,-.785+setback,zt+.222),.022,5,1)
                        total+=1
                else:
                    for i in range(10):
                        xx=t+(i-4.5)*.449
                        g.bar(p(xx,-1.164+setback,zt+.206),p(xx,-1.164+setback,zt+.325),.031,6,0)
                        total+=1
            for x in (t-width*.52,t+width*.52):
                g.bar(p(x,-.92,z),p(x,-.24,z+1.36),.039,7,1)
    m.create("369-folded-seating","主馆周边独立伸缩看台实体模块","equipment","L1_FURN",g,
             ["seat_temp","metal"],"photo_estimated",[PANO,ARENA],room="L1-ARENA",
             tags={"seat_count":total,"seat_type":"telescopic_folded_not_event_chairs"})
    m.meta["seating"]["telescopic_modeled_positions"]=total
    m.meta["seating"]["event_chairs_in_saved_scene"]=0
    m.meta["seating"]["temporary_during_ceremonies"]="Supported by school event images, not part of reference sports setup"

def inward_wall(m):
    z=m.z["l1"]
    g=Solid()
    for wall in ("E","W","S"):
        is_x=wall!="S"
        half=21.81 if is_x else 29.96
        p=facade_place(wall,half)
        lo,hi=(-29.9,29.9) if is_x else (-21.81,21.81)
        if is_x:
            openings=[(y,z,z+2.27,2.48,False) for y in (-20.16,0.,20.16)]
        else:
            openings=[(y,z,z+2.27,2.3,False) for y in (-14.5,0,14.5)]
        wing=openings_wall(lo,hi,z,z+2.49,openings,p,.01,.30)
        g.extend(wing)
    m.create("369-bowl-front-acoustic-walls","L1 围场挡墙与双侧真通口","wall","SOUND",g,
             ["wall_inside"],"photo_estimated",[PANO,ARENA],walk="obstacle")
    center=35.3
    width=35.5
    p=facade_place("N",center)
    openings=[(a,z,z+2.62,2.40,False) for a in (-18.75,18.75)]
    g=openings_wall(-width,width,z,25.68,openings,p,.01,.47)
    for i in range(424):
        a=-35.35+i*.167
        base=z+.18
        if any(abs(a-o[0])<1.28 for o in openings):
            base=z+2.65
        g.box(a,center-.15,base,a+.053,center+.033,25.69,1)
    m.create("369-north-screen-acoustic-wall","北端通高吸声实墙、竖条与首层通门","wall","SOUND",g,
             ["wall_inside","floor"],"photo_estimated",["GYM369-SCREEN",PANO],walk="obstacle")
    d=Solid()
    d.box(-7.22,center-.41,17.66,7.22,center-.16,23.55,0)
    d.box(-7.08,center-.462,17.81,7.08,center-.407,23.41,1)
    for x in [-6.89,-4.62,-2.31,0,2.31,4.62,6.89]:
        d.box(x-.007,center-.463,17.82,x+.007,center-.461,23.33,0)
    for xx in [-8.45,8.45]:
        d.box(xx-.45,center-.64,16.4,xx+.45,center-.2,17.33,0)
        for k in range(6):
            d.box(xx-.37,center-.675,16.50+k*.114,xx+.37,center-.640,16.534+k*.114,1)
    m.create("369-display-hall","北端比赛屏、箱体及两侧设备","equipment","SOUND",d,["structure","screen"],
             "photo_estimated",["GYM369-SCREEN",PANO],room="L1-ARENA")

def truss_and_sound(m):
    frame,ceiling,lighting,vents,susp=Solid(),Solid(),Solid(),Solid(),Solid()
    def profile(x,y):
        t=max(abs(x)/35.8,abs(y)/40.7)
        ideal=33.92 if t<=.53 else 33.92-5.77*min(1,(t-.53)/.47)
        outside=max((abs(x)-31.60)/(43.75-31.60),(abs(y)-34.3)/(47.25-34.3))
        if outside>0:
            return min(ideal,30.60-2.60*outside-.34-2.34)
        uphill=max((abs(x)-17.7)/(33.1-17.7),(abs(y)-22.25)/(36.1-22.25))
        clear_roof=38.55-5.80*max(0,uphill)-.30
        return min(ideal,clear_roof-2.34)
    ux=[-36.9+3.69*i for i in range(21)]
    vy=[-41.7+3.475*i for i in range(25)]
    for i,x in enumerate(ux):
        for j,y in enumerate(vy):
            z=profile(x,y)+.46
            node=(x,y,z)
            upper=(x,y,z+1.62)
            frame.bar((x,y,z-.06),(x,y,z+.07),.133,7)
            frame.bar((x,y,z),(x,y,z+1.62),.054,6)
            if i+1<len(ux):
                bx=ux[i+1]
                q=profile(bx,y)+.46
                frame.bar(node,(bx,y,q),.073,7)
                frame.bar(upper,(bx,y,q+1.62),.060,6)
                frame.bar((bx,y,q+1.62),node,.053,6)
            if j+1<len(vy):
                by=vy[j+1]
                q=profile(x,by)+.46
                frame.bar(node,(x,by,q),.073,7)
                frame.bar(upper,(x,by,q+1.62),.060,6)
                frame.bar(upper,(x,by,q),.050,6)
                if i+1<len(ux):
                    bx=ux[i+1]
                    t=profile(bx,by)+.46
                    frame.bar(node,(bx,by,t+1.62),.038,5)
    for x in [-36.9,36.9]:
        for y in [-40,-32,-23,-13.8,-4.6,4.6,13.8,23,32,40]:
            g=profile(x,y)
            susp.box(x-.18,y-.18,26.13,x+.18,y+.18,g+.62)
            susp.box(x-.34,y-.34,g+.63,x+.34,y+.34,g+.81)
    for y in [-41.7,41.7]:
        for x in [-29.5,-22.14,-14.76,-7.38,0,7.38,14.76,22.14,29.5]:
            g=profile(x,y)
            susp.box(x-.165,y-.15,26.11,x+.165,y+.15,g+.62)
    for ix in range(31):
        x=-34.4+ix*2.285
        if ix in (5,15,25):
            continue
        for j in range(46):
            y=-39.2+j*1.74
            if j in (7,15,23,31,39):
                continue
            pts=[(a,b,profile(a,b)-.03) for a,b in [(x,y),(x+1.96,y),(x+1.96,y+1.52),(x,y+1.52)]]
            ceiling.append(pts+[(a,b,c-.073) for a,b,c in pts],
              [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],0)
    for x in [-26.85,-15.02,15.02,26.85]:
        for j in range(24):
            y=-38.5+j*3.27
            h=profile(x,y)-.47
            lighting.box(x-.25,y-.25,h,x+.25,y+.25,h+.155,0)
            lighting.box(x-.206,y-.205,h-.005,x+.205,y+.204,h+.016,1)
            lighting.bar((x,y,h+.11),(x,y,h+.84),.034,7,0)
    for side in ("E","W","N","S"):
        is_x=side in ("E","W")
        p=facade_place(side,37.30 if is_x else (34.75 if side=="N" else 41.30))
        span=40.58 if is_x else 33.36
        for a,b in [(-span,-2.05),(2.05,span)]:
            h=25.72 if side=="N" else 26.36
            vents.bar(p(a,0,h),p(b,0,h),.55,18,0)
            batches=math.ceil((b-a)/.91)
            for j in range(batches):
                t=a+.42+j*(b-a-.84)/max(1,batches-1)
                vents.bar(p(t,-.495,h-.26),p(t,-.524,h-.27),.051,8,1)
                vents.bar(p(t,-.464,h-.31),p(t,-.491,h-.334),.038,7,1)
                vents.bar(p(t,0,h+.406),p(t,0,h+1.23),.019,6,1)
    m.create("369-roof-space-frame","73.8 米跨度钢网架与交节点","structure","TRUSS",frame,
             ["structure"],"documented",[GDES,COVER])
    m.create("369-structure-bearing-lines","钢网架框柱和柱顶节点","column","TRUSS",susp,["plinth"],
             "inferred",[GDES,COVER])
    m.create("369-acoustic-tile-canopy","中心声学板带、过渡斜片及台边分缝","ceiling","TRUSS",ceiling,["wall_inside"],
             "photo_estimated",COVER)
    m.create("369-lighting-truss","悬吊体育场馆灯和有独立外框的灯面","equipment","TRUSS",lighting,
             ["structure","line"],"photo_estimated",COVER)
    m.create("369-soft-ducts","四面软送风管、短悬架及散布风口","equipment","SOUND",vents,["fabric","structure"],
             "photo_estimated",[GDES,COVER])

def build_arena(m):
    build_seating(m)
    parquet_and_equipment(m)
    inward_wall(m)
    truss_and_sound(m)

