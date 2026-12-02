"""Editable casework, actually counted seats, and functional teaching equipment."""

import math

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box

from zhongwen_base import (
    SEATS, cuboid, eased_box, loft, prism, rectangle, sphere, transform_add, tube, turned,
)


def turned_in_plan(add, x, y, angle):
    c,s=math.cos(angle),math.sin(angle)
    return transform_add(add,lambda u,v,z:(x+c*u-s*v,y+s*u+c*v,z))


def seat(add,x,y,z,*,width=.51,angle=0.,fixed=False):
    obj=turned_in_plan(add,x,y,angle)
    h=width*.5
    if fixed:
        # Independent cast floor plate, pedestal, exposed hinge bosses, upholstering and profiled arms.
        rectangle(obj,"metal",(-.096,-.095,.096,.092),z,z+.032,.018)
        rectangle(obj,"metal",(-.048,-.036,.047,.043),z+.03,z+.436,.011)
        rectangle(obj,"wall_band",(-h+.027,-.192,h-.027,.153),z+.401,z+.456,.022)
        rectangle(obj,"upholstery",(-h+.047,-.183,h-.047,.151),z+.434,z+.496,.043)
        bands=[(-.182,z+.448,.034),(-.208,z+.517,.034),(-.224,z+.796,.041),(-.213,z+.896,.028)]
        rings=[[(x,off+sign*thick*.5,z0) for x,sign in
                 ((-h+.055,-1),(h-.055,-1),(h-.055,1),(-h+.055,1))] for off,z0,thick in bands]
        obj("upholstery",loft(rings),True)
        for side in (-1,1):
            r=side*(h-.026)
            rectangle(obj,"metal",(r-.016,-.154,r+.016,-.12),z+.416,z+.594,.008)
            rectangle(obj,"oak",(r-.030,-.165,r+.030,.128),z+.581,z+.619,.012)
    else:
        rectangle(obj,"upholstery",(-h+.038,-.167,h-.038,.176),z+.418,z+.469,.034)
        rectangle(obj,"upholstery",(-h+.035,-.22,h-.035,-.158),z+.523,z+.841,.031)
        for x in (-h+.063,h-.063):
            for y in (-.138,.123):
                rectangle(obj,"metal",(x-.017,y-.017,x+.017,y+.017),z,z+.427,.007)
            rectangle(obj,"metal",(x-.015,-.20,x+.015,-.161),z+.403,z+.626,.006)
        rectangle(obj,"wall_band",(-h+.048,-.139,h-.048,.141),z+.392,z+.426,.014)


def desk(add,x,y,z,w,d,*,drawers=False):
    rectangle(add,"oak",(x-w*.5,y-d*.5,x+w*.5,y+d*.5),z+.715,z+.757,.014)
    for dx in (-w*.5+.055,w*.5-.055):
        for dy in (-d*.5+.044,d*.5-.044):
            rectangle(add,"metal",(x+dx-.022,y+dy-.018,x+dx+.022,y+dy+.018),z,z+.72,.006)
    rectangle(add,"wall_band",(x-w*.5+.041,y+d*.32,x+w*.5-.041,y+d*.43),z+.558,z+.717,.008)
    if drawers:
        left=x+w*.5-.452; right=x+w*.5-.075
        rectangle(add,"oak",(left,y-d*.34,right,y+d*.34),z+.047,z+.694,.016)
        for base in (z+.083,z+.292,z+.492):
            rectangle(add,"wall_band",(left+.013,y-d*.38,right-.013,y-d*.335),base,base+.176,.009)
            rectangle(add,"metal",(left+.112,y-d*.405,right-.112,y-d*.374),base+.102,base+.125,.005)


def computer(add,x,y,z):
    rectangle(add,"metal",(x-.14,y-.14,x+.14,y+.11),z+.753,z+.782,.012)
    rectangle(add,"metal",(x-.037,y+.021,x+.036,y+.068),z+.778,z+.981,.006)
    rectangle(add,"mullion",(x-.247,y+.018,x+.247,y+.064),z+.944,z+1.231,.015)
    rectangle(add,"display",(x-.229,y+.013,x+.230,y+.019),z+.963,z+1.218,.004)
    rectangle(add,"paper",(x-.177,y-.231,x+.169,y-.114),z+.758,z+.779,.005)


def cupboard(add,a,b,y,depth,z,*,books=False,top=1.92):
    for x in (a,b-.032):
        rectangle(add,"oak",(x,y-depth,x+.032,y),z,z+top,.01)
    rectangle(add,"wall_band",(a,y-.033,b,y),z,z+top,.008)
    for j,h in enumerate(np.linspace(.066,top,5)):
        rectangle(add,"oak",(a,y-depth,b,y-.01),z+h-.029,z+h,.007)
        if j<4:
            if books:
                for k,x in enumerate(np.arange(a+.064,b-.13,.127)):
                    ht=.155+(k*3+j*5)%7*.020
                    rectangle(add,("paper","relief","wall_band")[(j+k)%3],
                              (x,y-depth+.048,x+.084+(k%3)*.008,y-.078),z+h,z+h+ht,.006)
            else:
                for k,x in enumerate(np.linspace(a+.045,b-.302,max(1,round((b-a)/.55)))):
                    rectangle(add,"wall_band",(x,y-depth-.017,x+.244,y-depth+.010),z+h+.007,z+h+.395,.007)
                    rectangle(add,"metal",(x+.106,y-depth-.038,x+.187,y-depth-.014),z+h+.194,z+h+.234,.004)


def screen(add,a,b,y,z,height=1.48,closed=False):
    hi=z+height
    rectangle(add,"mullion",(a-.036,y-.014,b+.036,y+.042),z-.044,hi+.035,.017)
    rectangle(add,"display",(a,y-.049,b,y-.015),z,hi,.006)
    if closed:
        rectangle(add,"roof_band",(a-.043,y+.038,b+.043,y+.068),z-.050,hi+.047,.015)


def door_case(add,a,b,z,head):
    for x in (a-.036,b):
        rectangle(add,"oak",(x,-.124,x+.038,.139),z,head+.036,.005)
    rectangle(add,"oak",(a-.035,-.124,b+.037,.139),head,head+.049,.005)
    # True open leaf parked perpendicular to the aperture, with a blank lock stile and bent handle.
    rectangle(add,"oak",(a+.006,.027,a+.054,.94),z+.015,head-.046,.009)
    rectangle(add,"wall_band",(a+.045,.21,a+.060,.825),z+.397,head-.31,.005)
    add("metal",tube([(a+.050,.838,z+1.02),(a+.098,.838,z+1.02),(a+.098,.762,z+1.02)],.013,11),True)


def fittings(room):
    add=room.fixture("equipment","ceiling_fittings")
    z=room.ceiling-.114
    n=max(1,round(room.width/3.28))
    m=max(1,round(room.depth/3.5))
    for x in np.linspace(room.width/(2*n),room.width-room.width/(2*n),n):
        for y in np.linspace(room.depth/(2*m),room.depth-room.depth/(2*m),m):
            rectangle(add,"metal",(x-.568,y-.132,x+.568,y+.133),z-.037,z+.006,.018)
            rectangle(add,"light",(x-.536,y-.104,x+.536,y+.104),z-.049,z-.035,.01)
    for x in np.linspace(.56,room.width-.56,2):
        y=room.depth-.40
        rectangle(add,"plaster",(x-.23,y-.152,x+.23,y+.15),z-.026,z+.093,.016)
        for u in np.linspace(x-.19,x+.19,8):
            rectangle(add,"mullion",(u-.012,y-.107,u+.012,y+.106),z-.034,z-.024)


def auditorium(room):
    add=room.fixture("furniture","front",room.arrangement)
    w,d,z=room.width,room.depth,room.z
    height=room.ceiling-z
    if room.code=="105":
        groups=(7,10,7)
        columns=np.r_[np.linspace(1.73,9.60,7),np.linspace(11.31,22.30,10),np.linspace(24.12,31.92,7)]
        if w!=33.86:
            columns *= w/33.86
        rows=16
        y_values=np.linspace(2.04,d-4.0,rows)
        stage=room.fixture("floor","shallow_platform",room.arrangement,walk="support")
        x0,x1=2.28,w-2.21
        apron=d-3.19
        profile=Polygon([(x0,apron+.26),(x0+.72,apron),(x1-.72,apron),(x1,apron+.26),(x1,d-.26),(x0,d-.26)])
        stage("terrazzo",prism(profile,z,z+.245))
        stage("stone",prism(LineString([(x0+.52,apron+.015),(x1-.52,apron+.015)]).buffer(.055,cap_style=2),
                            z+.218,z+.248))
        front=room.fixture("equipment","auditorium_ribbon",room.arrangement)
        screen(front,6.47,w-6.37,d-.68,z+.76,height=min(2.63,height-1.11))
        for x in (2.97,w-2.97):
            rectangle(front,"mullion",(x-.24,d-1.09,x+.24,d-.73),z+.62,z+3.28,.045)
            for t in np.arange(z+.99,z+3.13,.162):
                rectangle(front,"metal",(x-.205,d-1.103,x+.206,d-1.074),t,t+.016,.004)
        for p in (0,1,2):
            margin=2.52+1.19*p
            y0=.97+1.15*p
            y1=d-1.78-.85*p
            q=room.ceiling-.164-p*.095
            for x in (margin,w-margin):
                rectangle(front,"plaster",(x-.088,y0,x+.088,y1),q-.118,q+.092,.019)
                rectangle(front,"light",(x-.024,y0+.05,x+.024,y1-.05),q-.127,q-.115,.008)
            for y in (y0,y1):
                rectangle(front,"plaster",(margin,y-.089,w-margin,y+.089),q-.118,q+.092,.019)
                rectangle(front,"light",(margin+.022,y-.024,w-margin-.023,y+.024),q-.127,q-.115,.008)
        lectern=room.fixture("equipment","lectern_and_mic",room.arrangement)
        x=7.9; y=d-2.14; at=z+.245
        rectangle(lectern,"stone",(x-.48,y-.36,x+.48,y+.35),at+.003,at+.110,.026)
        rectangle(lectern,"oak",(x-.324,y-.235,x+.32,y+.245),at+.108,at+1.04,.034)
        rectangle(lectern,"oak",(x-.446,y-.306,x+.45,y+.313),at+1.04,at+1.14,.024)
        lectern("metal",tube([(x+.16,y+.083,at+1.13),(x+.16,y+.10,at+1.33),(x+.075,y-.018,at+1.44)],.016,13),True)
        guard=room.fixture("equipment","acoustic_facing",room.arrangement)
        for x in (.193,w-.204):
            for y in np.linspace(3.1,d-3.02,10):
                rectangle(guard,"wall_band",(x-.055,y-.51,x+.058,y+.508),z+.61,room.ceiling-.31,.026)
        seat_width=.525
        fixed=True
    else:
        floor_rows=[n for n in range(3,20) if d/n>.64 and math.ceil(SEATS[room.code]/n)*.524+1.43<w]
        rows=min(floor_rows) if floor_rows else 4
        per=math.ceil(SEATS[room.code]/rows)
        first=per//2
        second=per-first
        # Center aisle with independently space-calibrated table banks.
        columns=np.r_[np.linspace(.58,w*.5-.70,first),np.linspace(w*.5+.70,w-.58,second)]
        if d<7.0:
            y_values=np.linspace(1.54,d-1.58,rows)
        else:
            y_values=np.linspace(2.02,d-3.12,rows)
        q=d-.29
        center=w*.5
        add("oak",eased_box(.43,q-.116,w-.425,q+.13,z+.714,min(room.ceiling-.32,z+2.21),.021))
        screen(add,center-min(1.74,w*.22),center+min(1.74,w*.22),q-.129,z+1.01,
               height=min(1.05,height-1.30))
        if d>=7.0:
            desk(add,center-2.36,q-.94,z,1.26,.50,drawers=True)
            computer(add,center-2.46,q-.958,z)
        seat_width=min(.508,(w-2.1)/max(1,per)*.96)
        fixed=room.code in {"206","207","305"}
    positions=[(idx,x,y) for idx,y in enumerate(y_values) for x in columns]
    seats=SEATS[room.code]
    if len(positions)<seats:
        raise ValueError(f"{room.code} cannot fit {seats} documented seats")
    h=room.h
    for n,(row,x,y) in enumerate(positions[:seats],1):
        ob=room.fixture("furniture",f"seat.{n:03}",room.arrangement)
        seat(ob,x,y,z,width=seat_width,fixed=fixed)
        if not fixed:
            desk(add,x,y+.34,z,max(.28,seat_width-.024),.242)
    h.inventory[room.code]={"official_capacity":seats,"modeled_seats":seats,
                            "rows":rows,"fixture_layout_status":room.arrangement,
                            "room_name":room.title,"fixture_layout_estimated":True}
    if room.code=="105":
        spine=(columns[6]+columns[7])*.5
        aisle=[(spine,.88),(spine,d-3.46)]
    else:
        aisle=[(w*.5,.78),(w*.5,d-1.08 if d<7 else d-2.32)]
    return aisle


def meeting_301(room):
    w,d,z=room.width,room.depth,room.z
    contents=room.fixture("furniture","u_conference_joinery",room.arrangement)
    lamps=room.fixture("equipment","training_av",room.arrangement)
    module_w=1.11
    left,right=w*.34,w*.66
    y_desk=np.linspace(3.41,d-3.18,13)
    for x in (left,right):
        for y in y_desk:
            desk(contents,x,y,z,.64,.95)
    for x in np.linspace(left+.69,right-.68,9):
        desk(contents,x,d-2.36,z,(right-left-1.37)/9,.71)
    screen(lamps,w*.34,w*.66,d-.36,z+1.03,height=1.36)
    for a,b in ((.36,1.57),(w-1.61,w-.35)):
        cupboard(contents,a,b,d-.34,.43,z,books=True)
    positions=[]
    for y in y_desk:
        positions.extend(((left-.77,y,-math.pi/2),(right+.77,y,math.pi/2)))
    for x in np.linspace(left+.43,right-.43,8):
        positions.append((x,d-1.64,math.pi))
    for x in (1.1,2.05,w-2.05,w-1.1):
        for y in np.linspace(3.64,d-3.21,8):
            positions.append((x,y,0.))
    for i,(x,y,ang) in enumerate(positions,1):
        seat(room.fixture("furniture",f"seat.{i:03}",room.arrangement),x,y,z,width=.505,angle=ang)
    room.h.inventory["301"]={"official_capacity":66,"modeled_seats":len(positions),
                             "layout_age":"2019 photo; 2026 venue capacity", "fixture_layout_status":room.arrangement}
    return [(w*.5,.77),(w*.5,d-3.13)]


def sewing_or_reading(room):
    w,d,z=room.width,room.depth,room.z
    x=w*.51; y=d*.62+.24
    add=room.fixture("furniture","tables_and_joinery")
    setup=room.kind
    if setup in {"seminar","study","archive","workshop","reception"}:
        rad=min(1.65,w*.31)
        desk(add,x,y,z,rad*2,min(.89,d*.225),drawers=setup=="archive")
        for sg in (-1,1):
            for j,u in enumerate(np.linspace(x-.58*rad,x+.58*rad,3 if w>4.5 else 2)):
                seat(room.fixture("furniture",f"meeting.{sg}.{j}"),u,y+sg*.73,z,angle=math.pi if sg>0 else 0.)
        cupboard(add,.34,w-.34,d-.30,.41,z,books=setup in {"study","archive","workshop"})
        if setup=="seminar":
            screen(add,w*.25,w*.76,d-.756,z+1.16,height=.63)
        elif setup in {"archive","workshop","study"}:
            for i,u in enumerate(np.linspace(x-.47*rad,x+.47*rad,3)):
                rectangle(add,"paper",(u-.105,y-.124,u+.107,y+.097),z+.759,z+.781+.009*(i%2),.007)
    elif setup=="service":
        cupboard(add,.44,w-.42,d-.31,.57,z)
        desk(add,x,y,z,min(2.30,w*.64),.57)
        rectangle(add,"metal",(x-.36,y-.19,x+.33,y+.24),z+.753,z+1.047,.026)
        rectangle(add,"display",(x-.28,y-.208,x+.177,y-.189),z+.906,z+1.001,.007)
        for j in range(4):
            rectangle(add,"metal",(x+.27,y-.177+j*.077,x+.392,y-.119+j*.077),z+.757,z+.816,.010)
    elif setup=="toilet":
        for j,u in enumerate(np.linspace(.75,w-.75,max(1,min(4,int(w/1.20))))):
            ob=room.fixture("equipment",f"stall.{j:02}")
            rectangle(ob,"stone",(u-.193,d-1.13,u+.193,d-.63),z+.013,z+.23,.04)
            oval=Point(u,d-.96).buffer(.173,quad_segs=15)
            ob("plaster",prism(oval.difference(Point(u,d-.96).buffer(.103,quad_segs=14)),z+.221,z+.441))
            rectangle(ob,"plaster",(u-.214,d-.749,u+.214,d-.37),z+.31,z+.74,.019)
            if j:
                rectangle(ob,"oak",(u-.549,d-1.55,u-.51,d-.24),z+.051,z+2.05,.007)
        top=z+.842
        for i,u in enumerate(np.linspace(.71,w-.73,max(1,min(3,int(w/1.45))))):
            rectangle(add,"stone",(u-.29,d-2.45,u+.289,d-1.89),z+.714,top,.024)
            oval=Point(u,d-2.182).buffer(.183,quad_segs=18)
            add("limestone",prism(oval.difference(Point(u,d-2.182).buffer(.122,quad_segs=18)),top,top+.059))
            add("metal",tube([(u,d-2.02,top+.043),(u,d-2.02,top+.187),(u,d-2.128,top+.172)],.018,11),True)
    else:
        for j,u in enumerate(np.linspace(w*.27,w*.73,2 if w>4.13 else 1)):
            far=d-.94-(j%2)*.20
            desk(add,u,far,z,min(w*.38,1.54),.63,drawers=True)
            computer(add,u-.19,far,z)
            seat(room.fixture("furniture",f"task_chair.{j}"),u,far-.632,z,angle=0.)
        cupboard(add,.24,min(w*.62,2.92),d-.24,.39,z,books=(int(room.z*10)%3!=1))
        if d>4.35:
            seat(room.fixture("furniture","visitor_chair"),w-.69,1.58,z,angle=math.pi*.5)
    return [(x,.82),(x,min(1.44,d*.35))]


def foyer(room):
    w,d,z=room.width,room.depth,room.z
    fixtures=room.fixture("furniture","centenary_lobby")
    for x in (.63,w-.63):
        for y in np.linspace(1.01,d-.38,4):
            rectangle(fixtures,"mullion",(x-.042,y-.38,x+.041,y+.38),z+.25,z+1.98,.014)
            rectangle(fixtures,"paper",(x-.058,y-.343,x-.04,y+.342),z+.35,z+1.91,.01)
            rectangle(fixtures,"stone",(x-.228,y-.325,x+.227,y+.319),z,z+.091,.018)
    for x in (1.07,w-1.06):
        rectangle(fixtures,"oak",(x-.68,d-.71,x+.68,d-.27),z+.402,z+.471,.022)
        for xx in (x-.47,x+.47):
            rectangle(fixtures,"metal",(xx-.049,d-.678,xx+.049,d-.307),z,z+.410,.013)
    return [(w*.5,.75),(w*.5,d-.77)]


def museum(room):
    contents=room.fixture("furniture","chronology_and_archive",room.arrangement)
    labels=room.fixture("equipment","archive_cases",room.arrangement)
    w,d,z=room.width,room.depth,room.z
    for a,b in ((.35,w*.39),(w*.62,w-.35)):
        for x in np.linspace(a+.16,b-.18,max(3,round((b-a)/.65))):
            for hh in (.17,.991,1.75):
                rectangle(contents,"oak",(x-.261,d-.40,x+.259,d-.18),z+hh,z+hh+.745,.017)
                rectangle(contents,"paper",(x-.214,d-.421,x+.21,d-.398),z+hh+.065,z+hh+.654,.007)
                for k in (1,2,3):
                    rectangle(contents,"wall_band",(x-.16,d-.431,x+.15,d-.418),z+hh+.06+.11*k,z+hh+.074+.11*k,.004)
    for x in (w*.21,w*.79):
        for n,y in enumerate((1.65,d*.59)):
            rectangle(labels,"oak",(x-.92,y-.42,x+.92,y+.42),z+.02,z+.891,.021)
            rectangle(labels,"glass",(x-.927,y-.425,x+.927,y+.426),z+1.108,z+1.144,.015)
            for xx in (x-.90,x+.90):
                for yy in (y-.398,y+.398):
                    rectangle(labels,"metal",(xx-.018,yy-.018,xx+.018,yy+.018),z+.881,z+1.113,.007)
            for j,u in enumerate(np.linspace(x-.63,x+.63,4)):
                p=z+.909
                rectangle(labels,("relief","paper")[j%2],(u-.13,y-.215,u+.131,y+.197),p,p+.018+j*.011,.009)
    center=w*.5
    for r,h in ((.686,.038),(.610,.061),(.52,.076)):
        disc=Point(center,z+1.711).buffer(r,quad_segs=30)
        inner=Point(center,z+1.711).buffer(r-.041,quad_segs=30)
        labels("relief",prism(disc.difference(inner),-.042,h,"xz",d-.231,-1))
    for i,x in enumerate(np.linspace(center-.29,center+.29,6)):
        rectangle(labels,"relief",(x-.029,d-.272,x+.03,d-.216),z+1.47+(i%2)*.084,z+1.97-(i%2)*.087,.004)
    return [(center,.91),(center,d-1.15)]


def furnish(room):
    if room.kind=="auditorium":
        route=auditorium(room)
    elif room.kind=="conference":
        route=meeting_301(room)
    elif room.kind=="museum":
        route=museum(room)
    elif room.kind=="foyer":
        route=foyer(room)
    else:
        route=sewing_or_reading(room)
    if room.code!="105":
        fittings(room)
    return route
