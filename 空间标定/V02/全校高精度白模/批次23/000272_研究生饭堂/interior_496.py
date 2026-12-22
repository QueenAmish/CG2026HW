"""Editable food-service, dining and staff spaces of the 496 candidate."""

from geometry_496 import Opening, Parts, clear_wall, joined_box


SUPPLY = ["496-PAPER15","496-ZWC19","496-GZ19","496-LAYOUT"]
COUNTER = ["496-COUNTER19","496-ZWC19","496-GZ19","496-LAYOUT"]


def register(builder,key,p,level,room,role="equipment",sources=None,state="inferred"):
    return builder.add(f"496.{key}",p,level,role,state,sources or ["496-LAYOUT"],level=level,room=room,walk="obstacle")


def dining_table(p,u,v,z,top_length=1.54):
    a,b=top_length/2,.365
    p.box(u-a,v-b,z+.731,u+a,v+b,z+.778,"wood")
    p.box(u-a+.035,v-b+.052,z+.708,u+a-.035,v+b-.052,z+.732,"frame")
    for x in (u-a+.15,u+a-.15):
        for y in (v-b+.11,v+b-.11):
            p.box(x-.023,y-.023,z,x+.023,y+.023,z+.71,"frame")
    for x in (u-a*.48,u+a*.48):
        for sign in (-1,1):
            y=v+sign*.659
            p.box(x-.208,y-.212,z+.423,x+.208,y+.212,z+.475,"seat")
            for xx in (x-.157,x+.157):
                for yy in (y-.162,y+.162):
                    p.tube((xx,yy,z),(xx,yy,z+.432),.017,"frame",8)
                p.tube((xx,y+sign*.182,z+.449),(xx,y+sign*.211,z+.827),.017,"frame",8)
            back=sorted((y+sign*.181,y+sign*.226))
            p.box(x-.18,back[0],z+.704,x+.18,back[1],z+.819,"seat")


def seats(builder,level,room,key,xs,ys):
    z=builder.floors[level]
    for row,v in enumerate(ys,1):
        group=Parts()
        for u in xs:
            dining_table(group,u,v,z)
        register(builder,f"{level}.{key}.Row{row:02d}",group,level,room,"furniture",SUPPLY)
    return 4*len(xs)*len(ys)


def stainless_table(p,u,v,z,length=1.9,depth=.78):
    p.box(u,v,z+.85,u+length,v+depth,z+.895,"steel")
    p.box(u+.05,v+.048,z+.20,u+length-.05,v+depth-.048,z+.232,"steel")
    for x in (u+.086,u+length-.086):
        for y in (v+.084,v+depth-.084):
            p.tube((x,y,z),(x,y,z+.85),.028,"frame",10)


def shelving(p,u,v,z,length=1.7,depth=.61):
    for height in (.16,.57,1.02,1.45,1.84):
        p.box(u,v,z+height,u+length,v+depth,z+height+.037,"steel")
    for x in (u+.035,u+length-.035):
        for y in (v+.037,v+depth-.037):
            p.box(x-.023,y-.023,z,x+.023,y+.023,z+1.90,"frame")
    for n in range(4):
        a=u+.10+n*(length-.23)/4
        p.box(a,v+.09,z+.61,a+.22,v+.54,z+.831,"prep")
        p.box(a-.015,v+.078,z+.835,a+.235,v+.551,z+.853,"accent")


def sink(p,u,v,z,n=3):
    length=.65*n+.26
    for i in range(n):
        x=u+.14+i*.65
        p.box(x,v+.055,z+.671,x+.53,v+.62,z+.7,"steel")
        for a,b in ((v+.039,v+.081),(v+.604,v+.649)):
            p.box(x,a,z+.699,x+.53,b,z+.885,"steel")
        for a,b in ((x,x+.042),(x+.482,x+.53)):
            p.box(a,v+.081,z+.699,b,v+.604,z+.890,"steel")
        p.tube((x+.27,v+.365,z+.67),(x+.27,v+.365,z+.700),.059,"filter",12)
        p.tube((x+.262,v+.63,z+.889),(x+.262,v+.63,z+1.13),.016,"steel",10)
        p.tube((x+.262,v+.63,z+1.12),(x+.262,v+.491,z+1.12),.016,"steel",10)
    for x in (u+.1,u+length-.11):
        for y in (v+.08,v+.57):
            p.tube((x,y,z),(x,y,z+.668),.033,"frame",10)
    p.box(u+.03,v+.644,z+.85,u+length,v+.707,z+1.041,"steel")


def fridge(p,u,v,z,width=1.32):
    p.box(u,v,z+.052,u+width,v+.805,z+1.99,"steel")
    p.box(u+.04,v-.032,z+.16,u+width*.49,v+.002,z+1.80,"prep")
    p.box(u+width*.51,v-.032,z+.16,u+width-.041,v+.002,z+1.80,"prep")
    for x in (u+width*.40,u+width*.60):
        p.tube((x,v-.065,z+1.01),(x,v-.065,z+1.234),.019,"frame",12)
    for k in range(4):
        p.box(u+.13,v-.014,z+1.835+k*.029,u+width-.128,v+.002,z+1.848+k*.029,"filter")
    for x in (u+.10,u+width-.11):
        for y in (v+.096,v+.712):
            p.tube((x,y,z),(x,y,z+.052),.048,"frame",10)


def food_line(p, u, v, z, count, pitch=1.19, facing=1):
    front=sorted((v,v-facing*.82))
    deep=v-facing*.08
    rear=v-facing*.66
    for j in range(count):
        x=u+j*pitch
        p.box(x+.055,front[0]+.045,z+.113,x+pitch-.045,front[1]-.035,z+.847,"steel")
        p.box(x,front[0]+.014,z+.85,x+pitch,front[1]-.006,z+.92,"steel")
        k0,k1=sorted((v+facing*.012,v+facing*.091))
        p.box(x+.03,k0,z+.812,x+pitch-.03,k1,z+.867,"frame")
        for offset in (.081,.65):
            for k in range(3):
                yy=v-facing*(.15+.236*k)
                p.hollow(x+offset+.202,yy,z+.920,.112,.104,.035,sides=16)
            p.box(x+offset+.055,k1-.035,z+.865,x+offset+.362,k1+.005,z+.900,"plaster")
        for uu in (x+.055,x+pitch-.058):
            p.tube((uu,rear,z+.92),(uu,rear,z+1.42),.022,"frame",10)
            p.tube((uu,rear,z+1.415),(uu,deep,z+1.28),.023,"frame",10)
        h0,h1=sorted((rear,deep))
        p.box(x+.045,h0,z+1.414,x+pitch-.045,h1,z+1.449,"plaster")
        for h in (1.362,1.404):
            p.box(x+.06,h0-.013,z+h,x+pitch-.06,h0+.007,z+h+.014,"steel")
    # A warm plate ledge and removable rail run along the serving edge.
    ledge=sorted((v+facing*.026,v+facing*.205))
    p.box(u+.013,ledge[0],z+.768,u+count*pitch-.015,ledge[1],z+.803,"steel")


def fryer_and_hood(p,u,v,z,count=2):
    length=1.0+count*.68
    p.box(u,v,z+.11,u+length,v+.88,z+.833,"steel")
    p.box(u-.015,v-.031,z+.836,u+length+.014,v+.90,z+.892,"steel")
    for i in range(count):
        x=u+.55+i*.70
        p.tube((x,v+.45,z+.889),(x,v+.45,z+.938),.228,"frame",18)
        p.hollow(x,v+.45,z+.937,.193,.178,.132,"steel",20,.65)
        p.tube((x,v+.123,z+.787),(x,v-.040,z+.787),.035,"filter",12)
    p.frustum(u-.12,v-.112,u+length+.14,v+1.0,z+1.95,z+2.34,.16,"steel")
    for i in range(count+1):
        x=u+.14+i*.54
        p.box(x,v+.053,z+1.933,x+.438,v+.72,z+1.959,"filter")
        for j in range(5):
            p.box(x+.028+j*.077,v+.091,z+1.914,x+.046+j*.077,v+.69,z+1.939,"steel")
    p.box(u+.46,v+.35,z+2.337,u+length-.42,v+.72,z+2.55,"steel")
    clearance=2.629 if z<12. else 3.29 if z<16. else 3.12
    p.box(u-.03,v+.63,z+2.535,u+length-.42,v+.977,z+min(clearance,2.75),"steel")
    if clearance>2.75:
        p.box(u+length-.78,v+.65,z+2.746,u+length-.43,v+.958,z+clearance,"steel")
    for x in (u+.086,u+length-.06):
        for y in (v+.001,v+.88):
            p.tube((x,y,z+2.037),(x,y,z+clearance),.012,"steel",8)
            p.tube((x,y,z+clearance-.024),(x,y,z+clearance+.001),.039,"steel",10)
    for x in (u+.13,u+length-.14):
        p.tube((x,v+.114,z),(x,v+.114,z+.112),.036,"frame",10)
        p.tube((x,v+.774,z),(x,v+.774,z+.112),.036,"frame",10)


def fan_box(p,u,v,z):
    p.box(u,v,z+.18,u+.89,v+.72,z+1.22,"steel")
    p.box(u+.15,v-.09,z+.39,u+.74,v-.003,z+.94,"filter")
    for j in range(6):
        p.box(u+.173,v-.115,z+.412+j*.079,u+.719,v-.086,z+.439+j*.079,"steel")
    p.box(u+.24,v+.21,z+1.22,u+.67,v+.61,z+2.45,"steel")
    p.box(u+.24,v+.39,z+2.38,u+.67,v+1.20,z+2.71,"steel")
    p.box(u-.11,v-.065,z,u+.97,v+.78,z+.18,"band")


def sanitation(p,u,v,z):
    p.hollow(u+.53,v+.58,z+.22,.251,.21,.238,"porcelain",22,.74)
    p.tube((u+.53,v+.65,z),(u+.53,v+.65,z+.229),.161,"porcelain",18)
    p.box(u+.28,v+.815,z+.36,u+.79,v+1.065,z+.80,"porcelain")
    sink(p,u+1.14,v+.42,z,1)


def tray_return(p,u,v,z):
    for i in range(3):
        x=u+.65*i
        p.box(x,v,z+.04,x+.49,v+.603,z+.78,"frame")
        p.box(x-.026,v-.029,z+.775,x+.52,v+.63,z+.822,"steel")
        p.box(x+.014,v+.069,z+.824,x+.477,v+.564,z+.862,"filter")
    stainless_table(p,u,v+.77,z,1.8,.63)


def enclosure(builder,level,room,box,entry,*,height=2.75):
    x0,y0,x1,y1=box
    side,center,width=entry
    z=builder.floors[level]
    thickness=.112
    walls=Parts()
    for name,axis,start,end,fixed in (("S","u",x0,x1,y0),("N","u",x0,x1,y1),
                                       ("W","v",y0+thickness,y1-thickness,x0),
                                       ("E","v",y0+thickness,y1-thickness,x1)):
        low,high=center-width/2,center+width/2
        slots=[Opening(low,high,z,z+2.13,"door")] if name==side else []
        fix0,fix1=fixed-thickness/2,fixed+thickness/2
        clear_wall(walls,axis,(start,end),fix0,fix1,z,z+height,slots,"wall")
        if slots:
            for left,right in ((low,low+.049),(high-.049,high)):
                joined_box(walls,axis,fix0-.045,fix1+.046,left,right,z+.007,z+2.129,"frame")
            joined_box(walls,axis,fix0-.044,fix1+.045,low+.049,high-.049,z+2.085,z+2.129,"frame")
            inset=1 if side in ("S","W") else -1
            d0,d1=sorted((fixed+.064*inset,fixed+.907*inset))
            joined_box(walls,axis,d0,d1,low+.055,low+.102,z+.024,z+2.079,"wood")
    builder.add(f"496.{room}.Partitions",walls,level,"wall","inferred",["496-LAYOUT"],level=level,walk="obstacle")
    return box


def register_room_path(builder,room,level,uv):
    z=builder.floors[level]
    builder.path(f"access_{room.lower()}",level,[(*p,z) for p in uv],.17,room)


def assign_service_rooms(builder,level,rooms):
    z=builder.floors[level]
    for key,name,use,bounds,entry,fixtures,path in rooms:
        room=builder.room(f"{level}-{key}",level,name,use,sources=SUPPLY)
        enclosure(builder,level,room,bounds,entry,height=2.58 if level=="B1" else 2.76)
        p=Parts()
        for build,args in fixtures:
            build(p,*args[:2],z,*args[2:])
        register(builder,f"{room}.FunctionalFittings",p,level,room,"equipment")
        register_room_path(builder,room,level,path)


def lunch_basement(builder):
    level="B1"
    z=builder.floors[level]
    hall=builder.room("B1-DINING",level,"负一层风味餐厅","dining","documented",SUPPLY)
    count=seats(builder,level,hall,"Dining",[4.4,7.22,10.1,16.85],[3.2,6.1,9.25,12.5,15.8,19.2,22.5])
    builder.rooms[hall]["modeled_seats"]=count
    back=Parts()
    tray_return(back,3.55,25.02,z)
    register(builder,"B1.TrayReturn",back,level,hall)
    p=Parts()
    for x in (5.0,8.0,11.0,14.7,17.7):
        for v in (8.35,14.1,20.7):
            p.box(x-.49,v-.075,z+2.448,x+.49,v+.075,z+2.486,"porcelain")
    register(builder,"B1.HallCeilingLightBatten",p,level,hall,"equipment")
    register_room_path(builder,hall,level,[(13.5,.73),(13.5,8.5),(13.5,22.8)])
    for i,name in enumerate(("面食","点心","炒饭","小炒","汤粉","蒸煮"),1):
        y=5.55+(i-1)*3.22
        room=builder.room(f"B1-STALL-{i:02d}",level,f"特色风味档 {i} · {name}","food_service","documented",SUPPLY)
        divider=Parts()
        divider.box(19.72,y,z,24.051,y+.104,z+2.3,"wall")
        divider.box(19.72,y+.10,z+1.86,19.832,y+3.22,z+2.30,"wall")
        builder.add(f"496.{room}.PartitionAndHeader",divider,level,"wall","inferred",SUPPLY,level=level,walk="obstacle")
        station=Parts()
        stainless_table(station,19.85,y+.12,z,1.17,.78)
        station.box(19.85,y+.085,z+.89,20.15,y+.913,z+1.23,"plaster")
        station.box(19.85,y+.11,z+1.28,20.06,y+.967,z+1.324,"steel")
        for j in range(3):
            station.hollow(20.10+.36*j,y+.44,z+.897,.143,.133,.035,sides=16)
        if i in (1,3,4,5):
            fryer_and_hood(station,22.24,y+.44,z,1)
        else:
            shelving(station,22.82,y+.50,z,.95,.59)
            sink(station,23.02,y+1.74,z,1)
        register(builder,f"{room}.WarmCounterCookerHood",station,level,room,"equipment",COUNTER)
        register_room_path(builder,room,level,[(18.48,y+2.46),(20.98,y+2.46),(22.0,y+2.46)])
    assign_service_rooms(builder,level,[
        ("WASH","负一层洗消","dishwashing",(-3.92,5.66,1.71,15.72),("E",10.25,1.16),
         [(sink,(-3.37,13.76,3)),(stainless_table,(-3.35,6.26,1.8,.70)),(shelving,(-3.32,8.14,1.18,.67))],
         [(2.46,10.25),(1.22,10.25),(-.78,10.25)]),
        ("PREP","风味档配料","food_preparation",(-7.86,18.08,1.68,24.35),("E",22.15,1.22),
         [(stainless_table,(-6.96,19.18,2.20,.92)),(sink,(-6.39,22.7,2)),(shelving,(-3.62,19.19,1.45,.60))],
         [(2.56,22.15),(1.24,22.15),(-.62,22.15)]),
        ("COLD","负一层冷藏","cold_storage",(-7.83,24.77,-2.55,30.62),("N",-5.04,1.13),
         [(fridge,(-7.18,26.1,1.64)),(fridge,(-6.92,27.72,1.58)),(shelving,(-4.6,26.08,1.51,.64))],
         [(-5.04,31.41),(-5.04,30.27),(-5.04,29.51)]),
        ("DRY","负一层干货仓","storage",(-2.18,24.77,1.69,30.62),("E",28.81,1.15),
         [(shelving,(-1.75,26.06,2.58,.66)),(shelving,(-1.70,27.31,1.32,.59))],
         [(2.66,28.81),(1.26,28.81),(.45,28.81)]),
    ])


def lunch_first(builder):
    level="L1"
    z=builder.floors[level]
    west=builder.room("L1-WEST-DINING",level,"西厅 · 大众伙食","dining","documented",SUPPLY)
    builder.rooms[west]["modeled_seats"]=seats(builder,level,west,"WestDining",
       [-8.8,-6.05,-3.3,-.45,2.31],[19.9,23.12,26.24,29.49,32.63,35.81,39.1,41.69])
    register_room_path(builder,west,level,[(9.6,35.92),(5.8,35.92),(4.38,35.92)])
    east=builder.room("L1-EAST-DINING",level,"东厅 · 取餐及散座","dining","documented",SUPPLY)
    builder.rooms[east]["modeled_seats"]=seats(builder,level,east,"NorthSeats",[21.65,18.69],[36.94,40.16])
    counters=Parts()
    food_line(counters,6.5,30.70,z,6,pitch=1.33)
    stainless_table(counters,7.22,28.01,z,1.89,.74)
    stainless_table(counters,10.27,28.01,z,2.1,.74)
    register(builder,"L1.MainHeatedCounterAndPlateRails",counters,level,east,sources=COUNTER)
    register_room_path(builder,east,level,[(14.2,36.4),(13.2,34.1),(11.8,32.3)])
    bakery=builder.room("L1-BAKERY",level,"面包饮品台","bakery_and_drinks","documented",SUPPLY+["496-ENTRY19"])
    p=Parts()
    x,y=6.13,38.19
    p.box(x,y,z,x+3.32,y+.88,z+.773,"wood")
    p.box(x-.038,y-.018,z+.773,x+3.36,y+.915,z+.845,"plaster")
    for xx in (x,x+1.11,x+2.21,x+3.32):
        p.tube((xx,y+.045,z+.84),(xx,y+.045,z+1.58),.017,"frame",8)
        p.tube((xx,y+.778,z+.84),(xx,y+.778,z+1.58),.017,"frame",8)
    for h in (.884,1.114,1.315,1.570):
        p.box(x+.01,y+.06,z+h,x+3.30,y+.795,z+h+.024,"steel")
        if h < 1.54:
            for i in range(8):
                a=x+.17+i*.388
                p.tube((a,y+.41,z+h+.029),(a,y+.41,z+h+.11),.115,"prep",12,top_radius=.099)
    p.box(x+3.50,y,z,x+4.95,y+.82,z+.933,"steel")
    p.box(x+3.65,y+.27,z+.93,x+4.17,y+.72,z+1.36,"frame")
    for k in range(3):
        p.tube((x+4.35+k*.145,y+.39,z+.935),(x+4.35+k*.145,y+.39,z+1.073),.054,"porcelain",12,top_radius=.075)
    register(builder,"L1.BreadDisplayAndDrinkDispenser",p,level,bakery,sources=["496-ENTRY19","496-ZWC19","496-LAYOUT"],state="photo_estimated")
    register_room_path(builder,bakery,level,[(11.72,41.37),(9.35,40.65),(9.35,39.60)])
    core=builder.room("L1-LOBBY",level,"北入口门厅与发餐廊","circulation","photo_estimated",
                      ["496-ENTRY19","496-DAY23","496-LAYOUT"])
    p=Parts()
    for x in (-8,-4,0,4,9,13,17,21):
        for y in (22.3,29.0,34.2,39.6):
            p.box(x-.6,y-.14,z+3.045,x+.6,y+.14,z+3.084,"porcelain")
    register(builder,"L1.HallLightPanels",p,level,core)
    assign_service_rooms(builder,level,[
        ("KITCHEN","大众饭菜热厨","production_kitchen",(8.01,14.3,23.88,23.96),("N",16.37,1.41),
         [(fryer_and_hood,(9.05,15.25,3)),(fryer_and_hood,(13.18,15.25,2)),
          (stainless_table,(11.25,19.11,2.50,.88)),(sink,(19.07,15.26,3)),
          (fridge,(21.88,17.20,1.42)),(fan_box,(21.64,15.02)),(stainless_table,(18.55,21.2,2.14,.87))],
         [(16.37,24.76),(16.37,23.3),(16.37,21.62)]),
        ("PREP","净菜切配","food_preparation",(-4.55,11.19,5.12,17.03),("E",13.64,1.2),
         [(stainless_table,(-3.48,12.01,2.52,.86)),(sink,(-3.32,15.62,3)),(shelving,(.22,15.58,1.60,.59))],
         [(6.12,13.64),(4.58,13.64),(3.39,13.64)]),
        ("WASH","洗碗洗消","dishwashing",(-4.56,5.24,1.7,10.71),("E",7.96,1.28),
         [(sink,(-3.94,9.51,3)),(tray_return,(-3.89,6.08))],
         [(2.4,7.96),(1.1,7.96),(.11,7.96)]),
        ("DRY","常温食材储藏","storage",(2.5,.72,6.4,5.00),("N",4.62,1.09),
         [(shelving,(3.04,1.32,2.66,.70)),(shelving,(3.02,2.43,1.04,.59))],
         [(4.62,5.77),(4.62,4.56),(4.62,3.72)]),
        ("COLD","一层冷藏间","cold_storage",(6.71,.72,11.32,5.0),("N",8.97,1.14),
         [(fridge,(7.09,1.9,1.5)),(fridge,(9.14,1.91,1.61))],
         [(8.97,5.72),(8.97,4.29),(8.97,3.55)]),
        ("STAFF","更衣及储物","staff_room",(11.65,.72,16.13,5.00),("N",14.1,1.1),
         [(shelving,(12.06,1.27,3.07,.53)),(stainless_table,(12.3,2.67,1.44,.54))],
         [(14.1,5.69),(14.1,4.39),(14.1,3.53)]),
        ("WASTE","分类与回收间","waste_collection",(16.5,.72,20.75,5.00),("N",18.95,1.16),
         [(tray_return,(16.76,1.29)),(sink,(18.64,1.5,2))],
         [(18.95,5.76),(18.95,4.36),(18.95,3.68)]),
        ("MEP","通风与配电","equipment_room",(21.06,.72,23.84,5.00),("N",22.31,1.09),
         [(fan_box,(21.62,1.37)),(shelving,(21.58,2.78,1.02,.49))],
         [(22.31,5.70),(22.31,4.39),(22.31,3.69)]),
        ("WC","后勤卫生间","lavatory",(12.22,7.47,23.84,12.58),("W",10.54,1.22),
         [(sanitation,(15.6,8.3)),(sanitation,(19.38,8.3))],
         [(11.45,10.54),(12.77,10.54),(14.3,10.54)]),
    ])


def lunch_second(builder):
    level="L2"
    z=builder.floors[level]
    hall=builder.room("L2-WEST-DINING",level,"二楼西自选餐厅","dining","documented",SUPPLY)
    builder.rooms[hall]["modeled_seats"]=seats(builder,level,hall,"WestDining",
       [-8.78,-5.95,-3.1,-.33,3.13,6.39],[19.7,22.75,26.02,32.42,35.47,38.59,41.76])
    register_room_path(builder,hall,level,[(10.5,29.27),(6.12,29.27),(-4.05,29.27)])
    south=builder.room("L2-SOUTH-DINING",level,"二楼南座席区","dining","inferred",SUPPLY)
    builder.rooms[south]["modeled_seats"]=seats(builder,level,south,"SouthDining",
       [-1.9,1.25,4.5,7.75],[9.19,12.40,15.60])
    register_room_path(builder,south,level,[(10.12,17.75),(7.3,17.75),(4.13,17.75)])
    line=builder.room("L2-EAST-LINE",level,"自选及地方风味档口","food_service","documented",SUPPLY)
    p=Parts()
    food_line(p,9.7,38.36,z,8,pitch=1.66,facing=-1)
    for x in (10.16,13.75,17.31,20.50):
        stainless_table(p,x,41.65,z,1.70,.65)
    register(builder,"L2.WideSelfServiceCounterAndServingBowls",p,level,line,sources=COUNTER)
    register_room_path(builder,line,level,[(13.7,34.64),(13.7,36.5),(16.82,36.5)])
    prep=builder.room("L2-TRAY",level,"二楼收残台","dish_return","inferred",SUPPLY)
    p=Parts()
    tray_return(p,8.48,22.07,z)
    register(builder,"L2.TrayReturnAndWasteSlots",p,level,prep)
    register_room_path(builder,prep,level,[(10.32,25.4),(10.32,24.39),(9.93,23.81)])
    assign_service_rooms(builder,level,[
        ("PREP","二楼备餐","food_preparation",(12.37,15.65,23.78,23.47),("N",17.37,1.22),
         [(stainless_table,(13.32,16.29,2.43,.75)),(fridge,(21.47,16.32,1.52)),
          (fryer_and_hood,(16.34,16.01,2)),(sink,(13.37,19.16,2)),(shelving,(21.04,20.45,2.06,.61))],
         [(17.37,24.55),(17.37,23.0),(17.37,21.45)]),
        ("WASH","二楼洗消","dishwashing",(12.37,7.90,17.82,14.20),("W",11.65,1.14),
         [(sink,(13.09,9.14,3)),(stainless_table,(13.16,12.87,2.28,.75)),(shelving,(16.53,12.95,1.05,.59))],
         [(11.34,11.65),(12.86,11.65),(14.13,11.65)]),
        ("WC","二楼卫生间","lavatory",(18.18,7.90,23.82,13.80),("N",21.11,1.28),
         [(sanitation,(19,8.52)),(sink,(19.22,11.67,2))],
         [(21.11,14.88),(21.11,13.43),(21.11,12.72)]),
    ])


def dining(builder):
    lunch_basement(builder)
    lunch_first(builder)
    lunch_second(builder)
