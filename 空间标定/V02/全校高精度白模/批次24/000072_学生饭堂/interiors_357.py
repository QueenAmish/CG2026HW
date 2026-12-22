"""Individual dining, kitchen and maintenance rooms for the 357 east hall."""
import math

import numpy as np

from architecture_357 import hinged_portal, segment_wall
from geometry_357 import (
    HISTORY, HYGIENE, INF, OPERATIONS, PLAN, STALLS, VENTILATION, Geometry, vec,
)

def furniture_group(lv):
    return f"357 · {lv} furnishings"

def partition_group(lv):
    return f"357 · {lv} partitions"
from plant_357 import add_mechanical_room


def partition(proj,lv,key,axis,const,span, openings=()):
    thickness=.16
    start,end=span
    p=vec((start,const-thickness/2) if axis=="h" else (const+thickness/2,start))
    d=vec((1.,0.) if axis=="h" else (0.,1.))
    z=proj.z[lv]
    above={"L1":"L2","L2":"L3","L3":"L3_roof"}[lv]
    use=[]
    for entry in openings:
        place,width,kind=entry
        base,head=(1.04,2.42) if kind=="serving" else (0.,2.36)
        use.append([place-start-width/2,place-start+width/2,base,head,kind])
    use.sort()
    g=segment_wall(p,d,end-start,z,proj.z[above]-.265,thickness,use)
    proj.add(f"{lv}.inner.{key}",g,"wall",partition_group(lv),source=(PLAN,INF),walk="obstacle",level=lv)
    for n,(a,b,base,head,kind) in enumerate(use,1):
        if kind=="serving":
            g=Geometry()
            g.run(p,d,a-.05,b+.05,-.17,thickness+.195,z+base-.081,z+base,"counter")
            g.run(p,d,a,a+.063,-.015,thickness+.04,z+base,z+head,"metal")
            g.run(p,d,b-.063,b,-.015,thickness+.04,z+base,z+head,"metal")
            g.run(p,d,a+.063,b-.063,.001,thickness+.018,z+head-.065,z+head,"metal")
            g.run(p,d,a+.064,b-.064,.03,.05,z+base+.229,z+base+.603,"glass")
            for xx in (a+.17,(a+b)/2,b-.17):
                g.cylinder(*(p+d*xx),z+base,z+base+.62,.021,"metal",10)
            role="window"
        else:
            g=hinged_portal(p,d,a,b,z,z+head,"entry" if kind=="glass" else "opaque",thickness,False)
            role="door"
        proj.add(f"{lv}.inner.{key}.{role}.{n}",g,role,partition_group(lv),source=(PLAN,INF),walk="obstacle",level=lv)


def walls(proj):
    ground=[
      ("vestibule_rear","h",4.13,(3.39,11.65),[(7.71,1.76,"glass")]),
      ("vestibule_side","v",11.65,(.95,11.17),[(2.70,1.72,"glass")]),
      ("stair_back","h",11.17,(3.39,11.65),[]),
      ("receiving_rear","h",.50,(35.03,46.38),[(44.11,1.55,"door")]),
      ("receiving_west","v",35.03,(-5.0,5.40),[(-2.20,1.29,"door")]),
      ("prep_staff_side","v",42.20,(.50,21.70),[(2.80,1.22,"door"),(7.01,1.17,"door"),
          (10.22,1.17,"door"),(13.47,1.17,"door"),(16.72,1.17,"door"),(20.00,1.17,"door")]),
      ("food_prep_divider","h",5.40,(33.70,42.2),[]),
      ("food_end","h",21.70,(33.70,42.20),[]),
      ("stall_front","v",33.70,(5.40,21.70),[(6.99,2.43,"serving"),(10.21,2.38,"serving"),
          (13.47,2.44,"serving"),(16.73,2.43,"serving"),(20.06,2.36,"serving")]),
      ("wash_north","h",22.15,(35.03,43.91),[(40.42,1.35,"door")]),
      ("wash_front","v",35.03,(22.15,28.03),[(24.70,1.4,"door"),(26.75,1.47,"serving")]),
      ("wash_rear","v",43.91,(22.15,28.03),[]),
      ("wc_north","h",28.03,(34.32,43.91),[]),
      ("wc_front","v",34.32,(28.03,33.78),[(30.55,1.24,"door")]),
      ("wc_south","h",33.78,(34.32,43.91),[]),
      ("wc_rear","v",43.91,(28.03,33.78),[]),
    ]
    upper=[
      ("stair_front","h",4.13,(3.38,11.65),[(8.30,1.22,"glass")]),
      ("stair_to_dining","v",11.65,(4.13,11.17),[(5.06,1.62,"glass")]),
      ("stair_back","h",11.17,(3.39,11.65),[]),
      ("noodle_west","v",31.34,(-5.02,7.68),[]),
      ("noodle_staff","v",42.90,(-5.02,7.68),[(3.34,1.37,"door")]),
      ("noodle_ticket_front","h",7.68,(31.34,42.90),[(33.51,2.45,"serving"),(37.0,3.24,"serving"),(40.93,2.88,"serving")]),
      ("wash_north","h",21.85,(35.05,43.95),[(40.58,1.35,"door")]),
      ("wash_front","v",35.05,(21.85,28.50),[(24.91,1.38,"door"),(27.23,1.39,"serving")]),
      ("wash_rear","v",43.95,(21.85,28.50),[]),
      ("wc_boundary","h",28.50,(35.05,43.92),[]),
      ("wc_front","v",35.05,(28.50,34.35),[(31.2,1.20,"door")]),
      ("wc_south","h",34.35,(35.05,43.92),[]),
      ("wc_rear","v",43.92,(28.50,34.35),[]),
    ]
    mep=[
      ("stair_north","h",4.13,(3.7,11.65),[]),
      ("stair_east","v",11.65,(4.13,11.17),[(5.35,1.61,"glass")]),
      ("stair_south","h",11.17,(3.7,11.65),[]),
      ("admin_west","v",11.75,(1.46,4.85),[]),
      ("admin_store_div","v",18.12,(1.45,4.85),[]),
      ("admin_front","h",4.85,(11.75,24.5),[(14.87,1.18,"glass"),(20.75,1.16,"door")]),
      ("plant_west","v",24.5,(1.39,7.44),[(6.17,1.41,"door")]),
      ("plant_south","h",7.44,(24.50,30.38),[]),
      ("back_rooms_front","h",12.00,(3.76,24.58),[(10.96,1.23,"door"),(17.80,1.26,"door")]),
      ("back_rooms_separator","v",13.85,(12.00,16.84),[]),
    ]
    for lv,layout in [("L1",ground),("L2",upper),("L3",mep)]:
        for key,axis,p,span,openings in layout:
            partition(proj,lv,key,axis,p,span,openings)
    # Short separator piers and service partitions are built per kitchen operation.
    for i,y in enumerate((8.58,11.86,15.11,18.38),1):
        partition(proj,"L1",f"individual.bay.{i}","h",y,(33.74,42.11),[(40.93,1.26,"door")])
    partition(proj,"L1","cold_store","v",43.14,(-5.02,.49),[(-2.46,1.17,"door")])


def table(geo,x,y,z,length,width,long_axis=True,places=4):
    # x-axis tables: occupants face the long faces; furniture comes in individual sets.
    u=vec((1.,0.) if long_axis else (0.,1.))
    p=vec((x,y))
    top=z+.746
    geo.run(p,u,-length/2,length/2,-width/2,width/2,top-.050,top,"oak")
    geo.run(p,u,-length/2+.04,length/2-.04,-width/2+.035,width/2-.035,z+.61,top-.046,"cabinet")
    for a in [-length/2+.107,length/2-.107]:
        for b in [-width/2+.095,width/2-.095]:
            geo.run(p,u,a-.023,a+.023,b-.023,b+.023,z,z+.65,"metal")
    half=places//2
    for q in np.linspace(-length/2+.32,length/2-.32,half):
        for s in [-1,1]:
            seat=p+u*q+vec((-u[1],u[0]))*(width/2+.318)*s
            chair(geo,seat,u,s,z)
    for q in np.linspace(-length*.33,length*.33,min(half,3)):
        p2=p+u*q
        geo.cylinder(*p2,top,top+.022,.097,"ceramic",20)
        geo.cylinder(*p2,top+.021,top+.035,.086,"ceramic",20,top_radius=.093)


def chair(geo,p,u,sign,z):
    r=.211
    depth=.19
    geo.run(p,u,-r,r,-depth,depth,z+.423,z+.468,"plastic")
    for du in (-.166,.166):
        for dv in (-.152,.152):
            geo.run(p,u,du-.020,du+.020,dv-.02,dv+.02,z,z+.43,"metal")
    back=.192*sign
    geo.run(p,u,-.204,.204,back-.031,back+.025,z+.600,z+.824,"plastic")
    for du in (-.167,.167):
        geo.run(p,u,du-.018,du+.018,back-.019,back+.02,z+.450,z+.775,"metal")


def bench_platform(g,x,y,z,w,h,material="stainless"):
    # x,y are center coordinates. The top has a turned front and drawer.
    g.box(x-w/2,y-h/2,x+w/2,y+h/2,z+.803,z+.867,material)
    g.box(x-w/2+.05,y-h/2+.05,x+w/2-.05,y+h/2-.05,z+.738,z+.805,"stainless")
    for a in [-1,1]:
        for b in [-1,1]:
            dx=x+a*(w/2-.083)
            dy=y+b*(h/2-.081)
            g.box(dx-.025,dy-.025,dx+.025,dy+.025,z,z+.743,"metal")
    g.box(x-w*.44,y-h*.40,x+w*.44,y+h*.4,z+.21,z+.252,"stainless")


def basin_run(g,x,y,z,w,h,number=2):
    left,right=x-w/2,x+w/2
    front,back=y-h/2,y+h/2
    g.box(left,front,right,front+.106,z+.82,z+.887,"stainless")
    g.box(left,back-.126,right,back,z+.82,z+.887,"stainless")
    for xx in (left+.075,right-.075):
        for yy in (front+.077,back-.075):
            g.box(xx-.025,yy-.025,xx+.025,yy+.025,z,z+.826,"metal")
    length=w/number
    for index in range(number):
        a=left+index*length
        b=a+length
        f,gap=front+.106,back-.126
        g.box(a,f,a+.089,gap,z+.727,z+.884,"stainless")
        g.box(b-.089,f,b,gap,z+.726,z+.884,"stainless")
        g.box(a+.089,f,b-.089,f+.025,z+.704,z+.826,"stainless")
        g.box(a+.089,gap-.024,b-.089,gap,z+.704,z+.826,"stainless")
        g.box(a+.089,f+.025,b-.089,gap-.024,z+.696,z+.723,"deep")
        center=a+length*.50
        g.cylinder(center,y,z+.722,z+.726,.046,"frame",16)
        g.cylinder(center,back-.051,z+.887,z+1.11,.024,"metal",13)
        g.rod((center,back-.051,z+1.102),(center,back-.264,z+1.102),.021,"metal")
        g.rod((center,back-.264,z+1.102),(center,back-.264,z+1.056),.021,"metal")


def shelf(g,x,y,z,w,h,tiers=4,crates=False):
    for dx in (-w/2+.028,w/2-.028):
        for dy in (-h/2+.028,h/2-.028):
            g.box(x+dx-.024,y+dy-.022,x+dx+.024,y+dy+.022,z,z+tiers*.39+.29,"metal")
    for i in range(tiers):
        zz=z+.23+i*.40
        g.box(x-w/2,y-h/2,x+w/2,y+h/2,zz,zz+.039,"stainless")
        if crates:
            for j in range(max(1,int(w/.67))):
                cx=x-w*.5+.29+j*.58
                cy=y+.026
                g.box(cx-.218,cy-.16,cx+.218,cy+.16,zz+.04,zz+.187,"cabinet")
                g.box(cx-.222,cy-.163,cx+.222,cy+.163,zz+.187,zz+.204,"beam")


def cabinet(g,x0,y0,x1,y1,z,height,doors=2):
    g.box(x0,y0,x1,y1,z+.09,z+height,"cabinet")
    for x in np.linspace(x0+.09,x1-.09,doors+1)[1:-1]:
        g.box(x-.008,y0-.014,x+.008,y0+.009,z+.125,z+height-.022,"frame")
    for x in np.linspace(x0,x1,doors+1)[:-1]:
        g.rod((x+.20,y0-.034,z+height*.65),(x+.41,y0-.034,z+height*.65),.019,"metal")
    for x in [x0+.05,x1-.05]:
        for y in [y0+.05,y1-.05]:
            g.cylinder(x,y,z,z+.095,.040,"metal",10)


def hood(g,x,y,z,width):
    g.box(x-width/2,y-.431,x+width/2,y+.412,z+2.01,z+2.12,"metal")
    g.box(x-width/2+.045,y-.38,x+width/2-.043,y+.405,z+2.12,z+2.45,"stainless")
    g.box(x-.245,y-.24,x+.245,y+.241,z+2.45,z+3.28,"stainless")
    for dx in np.linspace(-width*.37,width*.37,8):
        g.box(x+dx-.045,y-.395,x+dx+.045,y+.335,z+2.001,z+2.025,"frame")


def working_pan(g,x,y,z,r=.175):
    g.cylinder(x,y,z,z+.085,r,"metal",24,r*.86)
    g.cylinder(x,y,z+.085,z+.11,r*.94,"stainless",24)
    g.cylinder(x,y,z+.11,z+.138,r*.89,"deep",24)


def cook_range(g,x,y,z,burners):
    cabinet(g,x-.54,y-.44,x+.54,y+.42,z,.824)
    g.box(x-.57,y-.48,x+.57,y+.44,z+.823,z+.889,"stainless")
    for index in range(burners):
        a=x+(index-(burners-1)*.5)*.44
        g.cylinder(a,y,z+.89,z+.946,.151,"rubber",20)
        working_pan(g,a,y,z+.949)
    for dx in [-.34,-.12,.12,.34]:
        g.rod((x+dx,y-.507,z+.752),(x+dx,y-.462,z+.752),.028,"metal",12)


def food_station(g,y,z,kind):
    # Large contact face and hot wells are separate geometry from its enclosing hatch.
    a,b=33.76,35.41
    g.box(a,y-1.12,b,y+1.12,z+.086,z+.971,"cabinet")
    g.box(a-.03,y-1.13,b+.075,y+1.13,z+.973,z+1.04,"counter")
    g.box(a+.12,y-1.11,a+.23,y+1.11,z+.99,z+1.043,"rubber")
    for j in range(4):
        cy=y-.86+j*.49
        g.box(a+.52,cy-.177,a+1.07,cy+.168,z+1.041,z+1.069,"stainless")
        g.box(a+.577,cy-.145,a+1.024,cy+.129,z+1.069,z+1.077,"deep")
        g.box(a+.602,cy-.119,a+.992,cy+.102,z+1.077,z+1.085,"ceramic")
    g.box(a+.06,y+.58,a+.39,y+1.00,z+1.04,z+1.245,"frame")
    g.box(a+.053,y+.617,a+.061,y+.973,z+1.095,z+1.23,"glass")
    if kind=="bread":
        cabinet(g,38.1,y-.64,39.25,y+.61,z,1.71)
        for zz in [z+.72,z+1.16,z+1.51]:
            g.box(38.11,y-.653,39.23,y-.627,zz,zz+.065,"metal")
        bench_platform(g,36.90,y+.403,z,1.40,.66)
        hood(g,38.73,y+.14,z,1.35)
    elif kind=="claypot":
        cook_range(g,38.4,y,z,2)
        for cx,cy in [(36.42,y-.58),(36.42,y+.18)]:
            working_pan(g,cx,cy,z+.87,.16)
        bench_platform(g,36.40,y-.187,z,1.44,.72)
        hood(g,38.49,y,z,1.66)
    else:
        cook_range(g,38.7,y,z,2)
        basin_run(g,40.62,y+.43,z,1.25,.71,1)
        hood(g,38.75,y,z,1.51)
        bench_platform(g,36.20,y-.34,z,1.23,.63)


def hall(proj,key,lv,coordinates,source):
    z=proj.z[lv]
    for i,(x,y,a,b,along,p) in enumerate(coordinates,1):
        geo=Geometry()
        table(geo,x,y,z,a,b,along,p)
        proj.add(f"{key}.table_set.{i:02d}",geo,"furniture",furniture_group(lv),source=source,
                 walk="obstacle",room=key,level=lv)
    return sum(t[-1] for t in coordinates)


def hall_layout(proj):
    living_1=[
       (x,y,1.52,.75,True,4) for x in [6.7,10.22,16.2,20.12,23.02] for y in [13.0,15.64,21.44,24.05]
    ]
    living_1.extend((x,y,1.45,.75,False,4) for x in [16.2,21.24] for y in [5.82,9.05])
    living_2=[
       (x,y,1.44,.73,True,4) for x in [6.42,10.13] for y in [12.67,15.31,21.52,24.25,26.78]
    ]
    living_2.extend((x,y,2.36,.88,True,6) for x in [17.30,22.28] for y in [13.25,16.03,21.52,24.30,26.97])
    living_2.extend((x,y,1.43,.76,False,4) for x in [16.14,20.6] for y in [3.05,6.51,9.71])
    east=[
       (x,y,1.47,.74,along,4) for x,along in ((34.22,False),(40.48,True),(44.06,False))
       for y in [10.75,14.57,17.02,20.16]
       if not (x<35 and y>16)
    ]
    counts={
        "L1-HALL":hall(proj,"L1-HALL","L1",living_1,(OPERATIONS,INF)),
        "L2-HALL":hall(proj,"L2-HALL","L2",living_2,(HISTORY,OPERATIONS,INF)),
        "L2-EASTHALL":hall(proj,"L2-EASTHALL","L2",east,(OPERATIONS,INF)),
    }
    return counts


def put(proj,lv,room,key,g,role="equipment",source=(OPERATIONS,INF),walk="obstacle"):
    proj.add(f"{room}.{key}",g,role,furniture_group(lv),level=lv,source=source,room=room,walk=walk)


def receiving_and_prep(proj):
    z=proj.z["L1"]
    g=Geometry()
    for a,b in [(37.3,-4.15),(39.75,-4.15),(41.69,-3.96)]:
        shelf(g,a,b,z,1.55,.66,4,True)
    cabinet(g,45.71,-4.94,46.43,-3.15,z,2.05)
    cabinet(g,40.41,-1.53,41.71,-.58,z,1.82)
    shelf(g,37.42,-.92,z,1.83,.61,3,True)
    put(proj,"L1","L1-RECEIVE","chilled-and-bulk-shelving",g,source=(HYGIENE,OPERATIONS,INF))
    g=Geometry()
    basin_run(g,37.3,1.34,z,2.83,.74,3)
    bench_platform(g,37.44,3.56,z,2.83,.85)
    bench_platform(g,39.9,4.44,z,1.57,.69)
    x,y=37.83,3.65
    g.cylinder(x,y,z+.86,z+1.17,.24,"stainless",20,.189)
    g.rod((x-.185,y,z+1.175),(x+.185,y,z+1.175),.034,"metal")
    for n in range(6):
        xx=36.45+n*.37
        g.box(xx-.147,3.48,xx+.147,3.73,z+.869,z+.895,"cabinet")
    put(proj,"L1","L1-PREP","raw-sort-and-mix",g,source=(HYGIENE,OPERATIONS,INF))


def kitchen_lines(proj):
    z=proj.z["L1"]
    for i,(y,kind) in enumerate([(6.99,"bread"),(10.21,"soup"),(13.47,"claypot"),(16.73,"wok"),(20.06,"wok")],1):
        g=Geometry()
        food_station(g,y,z,kind)
        put(proj,"L1","L1-COUNTERS",f"service_window_{i:02d}.{kind}",g,source=(STALLS,VENTILATION,INF))
    zz=proj.z["L2"]
    g=Geometry()
    for i,x in enumerate([33.51,37.0,40.93]):
        g.box(x-1.15,6.45,x+1.15,7.58,zz+.085,zz+.991,"cabinet")
        g.box(x-1.18,6.39,x+1.18,7.64,zz+.991,zz+1.055,"counter")
        for j in range(3):
            xx=x-.75+j*.53
            g.box(xx-.192,6.82,xx+.178,7.29,zz+1.06,zz+1.087,"stainless")
            g.box(xx-.150,6.86,xx+.144,7.25,zz+1.088,zz+1.103,"ceramic")
    for x in [33.71,36.31]:
        cook_range(g,x,1.86,zz,2)
        hood(g,x,1.86,zz,1.80)
    for x in [34.41,37.64,40.35]:
        bench_platform(g,x,4.46,zz,2.0,.90)
        for j in range(3):
            g.box(x-.64+j*.51,4.28,x-.31+j*.51,4.67,zz+.868,zz+.91,"oak")
    basin_run(g,41.41,-1.92,zz,1.67,.77,2)
    shelf(g,36.12,-3.99,zz,2.21,.63,4,True)
    shelf(g,39.24,-4.01,zz,1.47,.63,4,True)
    cabinet(g,32.09,-4.73,33.17,-3.74,zz,1.63)
    put(proj,"L2","L2-NORTHWEST-FOOD","wheat-bench-noodle-cook-and-trays",g,source=(STALLS,VENTILATION,INF))


def washing(proj,lv,room):
    z=proj.z[lv]
    g=Geometry()
    # Side intake, rinse and drying run. Loads move through a real wash line.
    x,y=39.9,26.94
    g.box(x-1.20,y-.50,x+1.20,y+.48,z+.08,z+.842,"cabinet")
    g.box(x-1.22,y-.53,x+1.22,y+.52,z+.842,z+.901,"stainless")
    g.box(x-.56,y-.39,x+.53,y+.39,z+.902,z+1.83,"stainless")
    g.box(x-.46,y-.398,x+.46,y-.369,z+1.19,z+1.72,"glass")
    g.rod((x-.44,y-.43,z+1.10),(x+.43,y-.43,z+1.10),.036,"metal")
    basin_run(g,38.30,23.28,z,2.78,.68,3)
    shelf(g,42.51,26.59,z,1.54,.64,4,False)
    for j in range(3):
        cx=36.28+j*.53
        g.cylinder(cx,26.74,z+.09,z+.53,.216,"rubber",16)
        g.cylinder(cx,26.74,z+.53,z+.559,.235,"metal",16)
    for x,y in [(36.47,26.03),(37.44,26.04)]:
        bench_platform(g,x,y,z,.71,.68,"stainless")
        for off in [-.26,.26]:
            for yoff in [-.22,.22]:
                g.cylinder(x+off,y+yoff,z,z+.05,.062,"rubber",12)
    put(proj,lv,room,"all-stages-of-tray-return",g,source=(HYGIENE,OPERATIONS,INF))


def toilets(proj,lv,room):
    z=proj.z[lv]
    guides=Geometry()
    for x in [38.16,39.66,41.17,42.73]:
        guides.box(x-.037,29.05,x+.036,31.44,z+.082,z+2.02,"cabinet")
    for i,x in enumerate([38.90,40.42,41.95],1):
        guides.box(x-.73,31.36,x-.636,31.47,z+.082,z+2.02,"frame")
        guides.box(x+.66,31.36,x+.74,31.47,z+.082,z+2.02,"frame")
        guides.box(x-.62,31.02,x-.538,31.43,z+.082,z+1.99,"cabinet")
        guides.rod((x-.58,31.12,z+1.12),(x-.49,31.12,z+1.12),.024,"metal")
        guides.box(x-.18,29.47,x+.18,29.69,z+.070,z+.789,"ceramic")
        guides.cylinder(x,29.94,z+.044,z+.356,.115,"ceramic",18,.177)
        guides.cylinder(x,29.99,z+.32,z+.472,.193,"ceramic",26,.208)
        guides.cylinder(x,29.99,z+.471,z+.489,.189,"deep",26)
        guides.cylinder(x,29.99,z+.483,z+.51,.168,"ceramic",26)
    basin_run(guides,37.44,32.65,z,2.18,.54,2)
    guides.box(36.39,32.91,38.50,32.958,z+1.10,z+1.94,"glass")
    cabinet(guides,42.60,32.76,43.44,33.51,z,1.01)
    put(proj,lv,room,"cubicles-washbasins-and-cleaning-locker",guides,"fixture",source=(HYGIENE,INF))


def upper_workrooms(proj):
    z=proj.z["L3"]
    g=Geometry()
    for x,y in [(13.53,2.67),(16.45,2.68)]:
        g.box(x-.68,y-.32,x+.68,y+.32,z+.742,z+.799,"oak")
        g.box(x-.61,y-.279,x-.15,y+.28,z+.063,z+.744,"cabinet")
        for q in [.09,.36,.56]:
            g.box(x+q-.026,y+.22,x+q+.024,y+.272,z,z+.747,"metal")
        g.box(x+.08,y-.10,x+.40,y+.111,z+.799,z+.825,"metal")
        g.box(x+.17,y-.022,x+.64,y+.020,z+.827,z+1.192,"frame")
        g.box(x+.20,y-.025,x+.612,y-.021,z+.879,z+1.162,"glass")
        chair(g,vec((x+.13,y+.72)),vec((1.,0.)),1,z)
    cabinet(g,16.82,1.56,17.92,2.13,z,1.80)
    put(proj,"L3","L3-ADMIN","monitor-desks-and-records",g,"furniture")

    for key,points in [("L3-DRYSTORE",[(19.65,2.19),(22.34,2.20),(22.82,3.84)]),
                       ("L3-SPARES",[(15.38,16.04),(18.0,16.02),(20.62,16.04),(22.94,15.79)])]:
        g=Geometry()
        for x,y in points:
            shelf(g,x,y,z,1.95,.65,4,True)
        put(proj,"L3",key,"labeled-racks-and-stock",g)

    g=Geometry()
    for x in [4.60,6.14,7.73]:
        cabinet(g,x-.65,15.69,x+.66,16.55,z,1.82,3)
    g.box(9.05,14.17,12.56,14.69,z+.35,z+.49,"oak")
    for x in [9.20,12.40]:
        g.box(x-.047,14.21,x+.047,14.64,z,z+.36,"metal")
    g.box(9.03,14.59,12.58,14.69,z+.50,z+1.03,"oak")
    put(proj,"L3","L3-STAFF","lockers-and-full-length-bench",g,"furniture")

    add_mechanical_room(proj,cabinet)


def common_fittings(proj):
    for lv in ["L1","L2"]:
        z=proj.z[lv]
        g=Geometry()
        for yy in [5.6,10.5,14.9,19.1,24.3]:
            for x in [5.8,10.6,16.2,21.8]:
                if x<11.1 and yy<11.5:
                    continue
                g.box(x-.79,yy-.082,x+.79,yy+.082,z+3.24,z+3.284,"beam")
                g.box(x-.73,yy-.072,x+.73,yy+.072,z+3.217,z+3.24,"light")
        for xx in [32.25,37.22,42.89]:
            for yy in [1.06,8.73,13.27,18.62,24.39,30.29]:
                g.box(xx-.58,yy-.073,xx+.58,yy+.073,z+3.236,z+3.288,"beam")
                g.box(xx-.53,yy-.065,xx+.53,yy+.065,z+3.216,z+3.237,"light")
        proj.add(f"{lv}.suspended.lights",g,"equipment",furniture_group(lv),source=(OPERATIONS,INF),level=lv,cut="overhead")
    for lv in ["L1","L2"]:
        z=proj.z[lv]
        g=Geometry()
        for v in [8.9,12.1,15.3,18.53]:
            # Vertical open duct cover along the staff-side circulation line.
            g.box(44.18,v-.075,44.32,v+.075,z+2.70,z+3.30,"stainless")
        for x,y in [(3.62,12.20),(3.62,19.17),(3.62,27.15),(32.67,21.30)]:
            # Solid square pier and layered capital, with matching lower plinth.
            g.box(x-.153,y-.216,x+.27,y+.216,z,z+.185,"stone")
            g.box(x-.139,y-.183,x+.249,y+.184,z+.185,z+3.23,"plaster")
            g.box(x-.172,y-.225,x+.286,y+.225,z+3.23,z+3.47,"beam")
        proj.add(f"{lv}.piers.and.service.hangers",g,"column",partition_group(lv),source=(PLAN,INF),walk="obstacle",level=lv)


def routes(proj):
    # Segment stations remain inside door apertures and clear furniture.
    path_specs=[
      ("first_main_hall_and_well","L1",[(7.72,2.68),(11.86,2.70),(12.95,3.18),(12.95,11.66),(12.95,18.85),
                                     (26.94,18.85),(31.72,18.85),(31.72,24.70),(35.49,24.70)]),
      ("ground_staff_and_receiving","L1",[(45.88,2.20),(44.11,2.20),(44.11,-.70),(44.11,-2.06)]),
      ("ground_to_prep_door","L1",[(45.65,2.80),(43.61,2.80),(41.73,2.80)]),
      ("ground_to_counter_back","L1",[(44.11,10.22),(42.61,10.22),(41.78,10.22)]),
      ("ground_to_wc","L1",[(32.28,29.75),(32.28,30.55),(34.82,30.55)]),
      ("second_hall_and_counter","L2",[(11.88,5.06),(12.93,5.06),(12.93,12.54),(12.93,18.66),(31.73,18.66),
                                     (36.66,18.66),(36.66,10.01),(36.66,8.19)]),
      ("second_to_food_back","L2",[(44.06,6.12),(44.06,3.34),(42.39,3.34)]),
      ("second_wash","L2",[(32.38,23.37),(32.38,24.91),(35.46,24.91)]),
      ("second_wc","L2",[(32.32,31.2),(35.39,31.2)]),
      ("third_staff_corridor","L3",[(11.88,5.35),(14.12,5.89),(19.08,6.30),(23.62,6.29),(24.87,6.17)]),
      ("third_office","L3",[(15.56,6.20),(14.87,5.82),(14.87,4.52)]),
      ("third_stock","L3",[(20.75,6.11),(20.75,4.49)]),
      ("third_spares","L3",[(19.53,6.38),(18.10,8.85),(17.80,11.22),(17.80,12.43)]),
      ("third_staff","L3",[(12.65,9.73),(12.50,11.59),(10.96,11.59),(10.96,12.43)]),
    ]
    for key,lv,stations in path_specs:
        proj.route(key,lv,[(x,y,proj.z[lv]) for x,y in stations],.19)


def populate(proj):
    walls(proj)
    counts=hall_layout(proj)
    receiving_and_prep(proj)
    kitchen_lines(proj)
    for lv in ["L1","L2"]:
        washing(proj,lv,f"{lv}-WASH")
        toilets(proj,lv,f"{lv}-WC")
    upper_workrooms(proj)
    common_fittings(proj)
    routes(proj)
    return counts

