"""Room layout and saveable stair surfaces for the restaurant and hotel at 259."""
from build_zijing import BASES, WEST_TALL, SOUTH_LENGTH, NORTH, EAST, EXT_D, TIMBER_BANDS, NORTH_BANDS
from zijing_geometry import SOURCES
from zijing_interiors import Furnish, add_room, banquet, reception, room_band, support_room
from zijing_west import install_annex_furniture, install_bay_furniture


def generate_layout(build):
    for n in range(1,6):
        build.level=n
        build.switch(f"L{n} partitions and rooms",n)
        guest_rooms(build)
        if n>1:
            install_bay_furniture(build)
        build.inner_wall(f"L{n}-main-stair-walk-edge","u",6.95,13.16,7.11,[(7.07,8.28,2.30)])
        if n<=4:
            build.inner_wall(f"L{n}-east-stair-walk-edge","u",31.45,38.45,5.24,[(31.65,32.92,2.23)])
        if n==1:
            reception(build)
            banquet(build)
            service_level(build)
            install_annex_furniture(build)
        if n==2:
            secondary_dining(build)
        corridor_details(build)
        end=WEST_TALL-1.0 if n==5 else SOUTH_LENGTH-1.0
        build.path(f"L{n}-guest-corridor",[(7.59,6.18,build.base),(end,6.18,build.base)],.26)
    build_stairs(build)


def guest_rooms(build):
    n=build.level
    x_end=WEST_TALL if n==5 else SOUTH_LENGTH
    south=[q for q in TIMBER_BANDS if q<x_end]+[x_end]
    for a,b in zip(south,south[1:]):
        if (n==1 and a<14.60) or a==31.45:
            continue
        ind=TIMBER_BANDS.index(a)+1
        key=f"L{n}-S-GUEST-{ind:02d}"
        room_band(build,key,a,b,"south","king" if (ind+n)%3==0 else "twin")
    for x in south[1:-1]:
        if n==1 and x<14.60:
            continue
        build.inner_wall(f"L{n}-S-partition-{x:.2f}","v",.23,5.18,x)
    north=[x for x in NORTH_BANDS if x<x_end]+[x_end]
    if n==5:
        north.remove(21.56)
    for a,b in zip(north,north[1:]):
        if a==6.95 or (n==1 and a<13.16) or (n<=2 and a==38.16):
            continue
        if n==1 and a>=25.72:
            key=f"L{n}-LINEN-{a:g}"
            door=a+1.11
            build.inner_wall(key+"-front","u",a,b,7.11,[(door-.44,door+.44,2.10)])
            build.add_door(key+"-door","u",door,7.11,direction=1,width=.88)
            support_room(build,key,"布草和清洁","linen",(a,7.11,b,11.78),"linen")
            build.path(key+"-entry",[(door,6.18,build.base),(door,7.62,build.base)],.14)
        else:
            key=f"L{n}-N-GUEST-{NORTH_BANDS.index(a)+1:02d}"
            room_band(build,key,a,b,"north","king" if (int(a)+n)%3==0 else "twin")
    for x in north[1:-1]:
        build.inner_wall(f"L{n}-N-partition-{x:.2f}","v",7.175,11.53,x)
    if n<=2:
        doors=[(40.32,41.55,2.16)]
        build.inner_wall(f"L{n}-guest-return-buffer","u",.76,SOUTH_LENGTH-.21,11.78,doors)
        build.add_door(f"L{n}-east-connector-door","u",40.935,11.78,width=1.23,direction=1,height=2.16)
    if n==1:
        build.inner_wall("L1-service-lobby-bar-jamb","v",11.84,13.04,30.76)
    if n==2:
        build.path("L2-interior-hotel-to-dining",[(39.97,6.18,build.base),(40.92,6.18,build.base),
                   (40.92,15.79,build.base),(39.90,15.79,build.base)],.17)


def corridor_details(build):
    end=WEST_TALL if build.level==5 else SOUTH_LENGTH
    for i,x in enumerate([9.08,13.86,18.61,23.74,28.89,34.06,39.62]):
        if x>=end-.55:
            continue
        build.mesh.box(f"L{build.level}-corridor-light-{i}",x-.23,x+.23,5.98,6.35,
                       build.top-.31,build.top-.26,"light","equipment",source=SOURCES["rooms"])
    for i,x in enumerate([13.36,20.12,28.15,38.48]):
        if x>=end-.55:
            continue
        build.mesh.box(f"L{build.level}-corridor-room-sign-{i}",x-.13,x+.13,7.024,7.073,
                       build.base+1.59,build.base+1.75,"stone","finish",source=SOURCES["rooms"])


def service_level(build):
    build.inner_wall("L1-lobby-boundary","v",7.17,11.55,1.03,[(8.89,9.93,2.24)])
    build.inner_wall("L1-dining-bar-split","u",.73,EAST,13.11,[(2.12,3.36,2.24),(11.65,12.64,2.15)])
    build.inner_wall("L1-banquet-south","u",EAST+.25,40.19,16.55,[(34.89,36.54,2.46)])
    build.inner_wall("L1-banquet-support-run","v",16.63,38.04,40.24,
                     [(22.72,24.10,2.33),(29.09,30.49,2.27),(34.01,35.03,2.15),(36.41,37.64,2.22)])
    build.inner_wall("L1-banquet-stage-end","u",EAST+.23,40.18,35.48)
    build.inner_wall("L1-dining-to-hall","v",EXT_D-3.08,EXT_D-.20,30.76,[(14.62,15.90,2.32)])
    f=Furnish(build,"L1-RESTAURANT-FOYER",SOURCES["dining"])
    f.box("greeting-stand",(1.02,12.18,1.72,12.69),.03,.97,"wood")
    f.box("service-sideboard",(9.40,11.92,11.55,12.63),0,.96,"wood")
    f.box("decorative-pier",(5.06,13.02,5.41,13.49),0,3.50,"stone","finish")
    f.disc("chandelier",1.8,14.66,3.11,3.57,.39,"trim","equipment")
    add_room(build,"L1-RESTAURANT-FOYER","餐厅前厅","restaurant",(6.12,14.62,build.base),SOURCES["dining"])
    build.path("L1-restaurant-foyer-to-hall",[(.78,14.9,build.base),(9.8,14.9,build.base),
               (16.3,15.12,build.base),(27.8,15.12,build.base),(31.46,15.12,build.base),
               (35.67,15.65,build.base),(35.67,17.89,build.base),(35.67,27.5,build.base)],.18)
    specs=[
        ("STORE","干货仓","store",(-.66,38.05,7.45,44.25),"store",5.38),
        ("PREP","配菜间","food_prep",(7.45,38.05,15.62,44.25),"prep",8.54),
        ("KITCHEN","热厨","kitchen",(15.62,38.05,24.72,44.25),"kitchen",18.03),
        ("WASH","洗消间","wash",(24.72,38.05,31.84,44.25),"wash",25.65),
        ("PUBLIC-WC","公共卫生间","bathroom",(31.84,38.05,39.96,44.25),"public_wc",34.12),
    ]
    build.inner_wall("L1-north-service-door-line","u",-.56,40.24,38.05,[(d-.53,d+.53,2.13) for *_,d in specs])
    for tag,name,use,box,kind,door in specs:
        key="L1-"+tag
        support_room(build,key,name,use,box,kind)
        build.add_door(key+"-corridor-door","u",door,38.05,direction=1,width=1.06,height=2.13)
        _,_,c,_=box
        build.inner_wall(key+"-partition-east","v",38.13,44.28,c)
        build.path(key+"-approach",[(door,37.015,build.base),(door,38.56,build.base)],.13)
    build.path("L1-food-service-corridor",[(40.93,17.66,build.base),(40.93,37.015,build.base),
               (34.20,37.015,build.base),(3.35,37.015,build.base)],.16)
    build.path("L1-central-hall-to-staff-route",[(35.67,23.41,build.base),(35.67,24.56,build.base),
               (39.60,24.56,build.base),(39.60,23.41,build.base),(40.93,23.41,build.base)],.15)
    build.add_door("L1-service-north-turn-door","v",37.025,40.24,width=1.23,direction=-1,height=2.22)
    build.path("L1-hotel-service",
               [(40.93,6.18,build.base),(40.93,17.68,build.base)],.16)


def secondary_dining(build):
    rooms=[
        ("TEA-ROOM","临西小茶厅","dining",(.79,11.96,7.71,14.68),"private_dining",3.93),
        ("DINING-2A","二层餐叙包房","dining",(7.71,11.96,14.17,14.68),"private_dining",10.24),
        ("DINING-2B","二层餐叙包房","dining",(14.17,11.96,20.52,14.68),"private_dining",16.56),
        ("DINING-SUPPORT","餐叙备物间","store",(20.52,11.96,28.64,14.68),"store",23.30),
    ]
    build.inner_wall("L2-room-row-north","u",.75,EAST,14.70,[(d-.43,d+.43,2.13) for *_,d in rooms])
    for suffix,name,use,box,kind,d in rooms:
        _,_,end,_=box
        key="L2-"+suffix
        support_room(build,key,name,use,box,kind)
        build.inner_wall(key+"-east","v",11.94,14.63,end)
        build.add_door(key+"-access","u",d,14.70,direction=-1,width=.86,height=2.13)
        build.path(key+"-approach",[(d,15.52,build.base),(d,14.32,build.base)],.13)
    build.inner_wall("L2-meeting-south","u",EAST+.26,40.13,17.48,[(34.09,35.30,2.14)])
    build.inner_wall("L2-meeting-north","u",EAST+.26,40.13,29.08,[(35.9,36.96,2.10)])
    build.inner_wall("L2-meeting-east","v",17.56,NORTH-.24,40.2,[(22.38,23.71,2.16),(32.19,33.25,2.13)])
    build.add_door("L2-meeting-east-door","v",23.04,40.20,width=1.33,direction=-1,height=2.16)
    build.add_door("L2-back-store","v",32.72,40.20,width=1.06,direction=-1,height=2.13)
    support_room(build,"L2-SMALL-MEETING","临庭会客室","meeting",(31.1,17.58,40.1,28.93),"meeting")
    support_room(build,"L2-SERVICE-BACK","会议家具与设备","store",(31.1,29.19,40.1,35.22),"store")
    build.path("L2-dining-direct-corridor",[(8.35,15.78,build.base),(27.8,15.78,build.base),
               (40.89,15.78,build.base),(40.89,23.04,build.base),(39.68,23.04,build.base)],.15)
    build.path("L2-service-back-entry",[(40.89,23.04,build.base),(40.89,32.72,build.base),
               (39.66,32.72,build.base)],.15)


def stair(build,key,lower,x0,x1,near,far,landing_end):
    base,top=BASES[lower-1],BASES[lower]
    count=11 if top-base>3.5 else 10
    run=(x1-x0)/count
    dz=(top-base)/(2*count)
    mesh=build.mesh
    source=SOURCES["rooms"]
    supports={"source":source,"walk":"support","scope":"stair"}
    y=sum(near)*.5
    yy=sum(far)*.5
    mid=base+count*dz
    mesh.box(key+"-mid-landing",x1,landing_end,near[0],far[1],mid-.20,mid,"stone","stair",**supports)
    path=[(x0-.38,y,base)]
    for direction,Y,(Y0,Y1),z in ((1,y,near,base),(-1,yy,far,mid)):
        a=x0 if direction==1 else x1
        b=x1 if direction==1 else x0
        for i in range(count):
            left,right=sorted((a+direction*run*i,a+direction*run*(i+1)))
            step=z+(i+1)*dz
            tag=f"{key}-flight-{direction}-tread-{i+1:02d}"
            mesh.box(tag,left,right,Y0,Y1,step-.23,step,"stone","stair",**supports)
            nose=left+.025 if direction==1 else right-.025
            mesh.box(tag+"-nosing",nose-.017,nose+.017,Y0+.04,Y1-.04,step,step+.003,
                     "trim","stair",source=source,scope="stair")
            path.append(((left+right)*.5,Y,step))
        for i,ys in enumerate((Y0+.095,Y1-.095)):
            mesh.beam(f"{key}-flight-{direction}-stringer-{i}",(a,ys,z-.155),
                      (b,ys,z+count*dz-.148),.10,.19,"slab","stair",source=source,scope="stair")
        handrail_y=Y0+.070 if direction==-1 else Y1-.074
        mesh.tube(f"{key}-{direction}-handrail",(a,handrail_y,z+.93),(b,handrail_y,z+count*dz+.93),
                  .031,"metal","finish",source=source,walk="obstacle",scope="stair")
        for i in range(0,count+1,2):
            X=a+direction*run*i
            Z=z+i*dz
            mesh.tube(f"{key}-{direction}-rail-post-{i}",(X,handrail_y,Z),(X,handrail_y,Z+.93),
                      .021,"metal","finish",source=source,walk="obstacle",scope="stair")
        if direction==1:
            return_x=x1+.43
            path.extend([(return_x,y,mid),(return_x,yy,mid)])
    path.append((x0-.38,yy,top))
    return path


def build_stairs(build):
    for n in range(1,5):
        build.level=n
        build.switch(f"Main stairs {n} to {n+1}",n)
        path=stair(build,f"A-{n}",n,8.35,11.375,(7.72,9.35),(9.62,11.51),13.16)
        walk=[(7.97,6.18,BASES[n-1]),(7.97,path[0][1],BASES[n-1])]+path
        walk += [(7.97,6.18,BASES[n])]
        build.path(f"A-L{n}-L{n+1}",walk,.21,level=n+1)
        build.stairs[f"A-{n}"]=walk
        if n<4:
            build.switch(f"Garden stairs {n} to {n+1}",n)
            path_b=stair(build,f"B-{n}",n,33.00,36.00,(.61,2.36),(2.63,4.56),38.27)
            walk_b=[(32.61,6.18,BASES[n-1]),(32.61,path_b[0][1],BASES[n-1])]+path_b
            walk_b.append((32.61,6.18,BASES[n]))
            build.path(f"B-L{n}-L{n+1}",walk_b,.18,level=n+1)
            build.stairs[f"B-{n}"]=walk_b
