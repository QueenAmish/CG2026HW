"""West entry geometry identified in the two 259 photographs."""
from build_zijing import BAY_CAP, SOUTH_ANNEX, WEST_BAY, WEST_RESTAURANT_ROOM, WEST_RESTAURANT_ROOF, WEST_RESTAURANT_TOP
from zijing_geometry import SOURCES
from zijing_interiors import Furnish, add_room


def projecting_room(build):
    level=build.level
    key=f"L{level}-W-projecting-room"
    source=SOURCES["bay-r02"]
    z=build.base
    west,south,east,north=WEST_BAY
    end=(BAY_CAP-.18 if level==5 else build.top-.19)
    build.facade(key+"-west","v",south,north,west+.12,-1,
                 [(south+.115,north-.19,.67,1.91,"baywindow",4)],source,top=end)
    build.facade(key+"-south-return","u",west+.24,0.105,south+.12,-1,
                 [(west+.30,-.155,.67,1.91,"baywindow",2)],source,top=end)
    build.facade(key+"-north","u",west+.23,east,north-.12,1,[],source,top=end,state="inferred")
    build.facade(key+"-east-small-return","v",11.78,north-.24,east-.12,1,[],source,top=end,
                 state="inferred")

    shell=build.mesh
    opts={"source":source,"state":"photo_estimated"}
    shell.box(key+"-joint-west-belt",west-.12,west+.021,south-.045,north+.026,
              z+.018,z+.115,"trim","finish",**opts)
    shell.box(key+"-joint-south-belt",west-.112,.066,south-.070,south+.032,
              z+.018,z+.115,"trim","finish",**opts)
    shell.box(key+"-solid-lower-west-spandrel",west-.036,west+.008,south+.11,north-.015,
              z+.13,z+.59,"stucco","finish",**opts)
    shell.box(key+"-corner-window-post",west-.044,west+.125,south-.036,south+.135,
              z+.66,z+1.912,"metal","window",**opts)
    shell.box(key+"-room-floor-exterior-nose",west-.055,west+.040,south+.093,north-.03,
              z-.064,z+.010,"stone","finish",**opts)


def projecting_room_roof(build):
    source=SOURCES["bay-r02"]
    opts={"source":source,"state":"photo_estimated","scope":"roof"}
    shell=build.mesh
    w,s,e,n=WEST_BAY
    eave=(w-.16,s-.135,e+.08,n+.16)
    a,b,c,d=eave
    slab_top=BAY_CAP-.25
    shell.box("roof-west-projecting-room-deck",a,c,b,d,slab_top-.17,slab_top,"roof","roof",**opts)
    shell.box("roof-west-projecting-room-nose",a-.045,a+.118,b-.017,d+.025,slab_top-.205,slab_top+.026,
              "trim","roof",**opts)
    rail=.13
    pieces=[
        ("west",(a,a+rail,b,d)),
        ("south",(a+rail,c,b,b+rail)),
        ("north",(a+rail,c,d-rail,d)),
    ]
    for key,(x0,x1,y0,y1) in pieces:
        shell.box("roof-west-projecting-room-parapet-"+key,x0,x1,y0,y1,slab_top,BAY_CAP-.060,
                  "stone","roof",**opts)
        shell.box("roof-west-projecting-room-cap-"+key,x0-.037,x1+.037,y0-.027,y1+.027,
                  BAY_CAP-.061,BAY_CAP,"trim","roof",**opts)
    shell.box("roof-west-projecting-room-wall-flashing",.133,.341,b+.018,d-.022,
              slab_top-.055,slab_top+.12,"metal","roof",**opts)
    build.control_point("roof-west-projecting-room-deck",4,(a,b,slab_top))


def south_annex_shell(build):
    opts=SOURCES["annex-r02"]
    w,s,e,n=SOUTH_ANNEX
    z=build.base
    top=19.16
    glazings=[
        (-17.89,-15.11,.40,2.57,"hotelwindow",3),
        (-14.71,-11.74,.40,2.57,"hotelwindow",4),
        (-11.35,-8.96,.40,2.57,"hotelwindow",3),
        (-8.53,-6.18,.41,2.58,"hotelwindow",3),
        (-5.72,-3.33,.41,2.58,"hotelwindow",3),
        (-2.88,-.36,.42,2.57,"hotelwindow",4),
    ]
    build.facade("L1-annex-west-glazed-wall","v",s,n,w+.12,-1,glazings,opts,top=top)
    build.facade("L1-annex-south-return","u",w+.24,e,s+.12,-1,
                 [(2.43,4.54,1.04,2.27,"hotelwindow",3)],opts,top=top,state="inferred")
    build.facade("L1-annex-east-return","v",s+.24,.23,e-.12,1,
                 [(-16.12,-13.71,.88,2.23,"hotelwindow",3),(-12.31,-10.93,.94,2.24,"hotelwindow",2),
                  (-10.38,-8.53,.85,2.28,"hotelwindow",3),(-6.92,-4.25,.85,2.28,"hotelwindow",3),
                  (-3.35,-1.14,.85,2.28,"hotelwindow",3)],opts,top=top,state="inferred")
    build.inner_wall("L1-main-to-annex-boundary","u",w+.24,e-.13,.125,[(4.987,6.30,2.31)],top=19.67,
                     thickness=.18)
    build.add_door("L1-main-to-annex-actual-door","u",5.6435,.125,width=1.313,direction=-1,height=2.31)
    mesh=build.mesh
    spec={"source":opts,"state":"photo_estimated"}
    mesh.box("L1-annex-continuous-west-plinth",w-.045,w+.034,s+.02,.04,z-.05,z+.33,"stone","finish",**spec)
    for i,v in enumerate((-14.92,-11.52,-8.74,-5.94,-3.10,-.22),1):
        mesh.box(f"L1-annex-pier-{i}",w-.047,w+.084,v-.116,v+.116,z+.335,19.183,"stucco","column",**spec)
        mesh.box(f"L1-annex-pier-base-{i}",w-.088,w+.078,v-.140,v+.142,z+.04,z+.34,"base","column",**spec)
        mesh.box(f"L1-annex-pier-head-{i}",w-.08,w+.074,v-.140,v+.140,19.06,19.206,"trim","column",**spec)


def south_annex_roof(build):
    mesh=build.mesh
    source=SOURCES["annex-r02"]
    known={"source":source,"state":"photo_estimated","scope":"roof"}
    u,v,x,y=SOUTH_ANNEX
    mesh.box("roof-annex-deck",-1.12,x+.20,v-.26,.063,19.105,19.333,"trim","roof",**known)
    mesh.box("roof-annex-west-fascia",-1.16,-.91,v-.275,.105,19.065,19.426,"trim","roof",**known)
    mesh.box("roof-annex-south-closure",-1.095,x+.187,v-.276,v-.164,19.07,19.394,"trim","roof",
             source=source,state="inferred",scope="roof")
    mesh.box("roof-annex-occupied-surface",-.90,x+.10,v+.025,-.065,19.325,19.379,"roof","roof",**known)
    mesh.box("roof-annex-lower-joint",-.18,.124,-.058,.305,19.18,19.403,"stone","finish",**known)
    boundary=(-1.088,19.405)
    for i,ys in enumerate((-10.90,-8.95,-6.92,-4.91,-2.92,-.63)):
        mesh.tube(f"roof-annex-fine-edge-post-{i}",(boundary[0],ys,boundary[1]),
                  (boundary[0],ys,boundary[1]+.212),.014,"metal","finish",sides=10,**known)
    for i,z in enumerate((19.53,19.604)):
        mesh.tube(f"roof-annex-edge-strip-{i}",(-1.088,-10.93,z),(-1.088,-.624,z),
                  .013,"metal","finish",sides=10,**known)
    build.control_point("roof-annex-deck",4,(-1.12,v-.26,19.333))


def install_bay_furniture(build):
    level=build.level
    key=f"L{level}-N-GUEST-01"
    f=Furnish(build,key,SOURCES["bay-r02"])
    existing=set(build.mesh.objects)
    f.box("bay-window-bench-base",(-1.58,9.44,-1.04,12.24),0,.38,"wood")
    f.box("bay-window-bench-seat",(-1.61,9.41,-1.00,12.27),.36,.455,"cloth",bevel=.035)
    f.box("bay-window-bench-back",(-1.61,9.42,-1.50,12.26),.42,.76,"cloth",bevel=.028)
    for i,v in enumerate((9.55,10.22,10.89,11.56)):
        f.box(f"bay-window-cushion-{i}",(-1.46,v,-1.04,v+.53),.43,.496,"linen",bevel=.019)
    f.box("bay-window-table",(-1.06,10.80,-.59,11.43),.025,.510,"wood",bevel=.030)
    f.disc("bay-window-table-base",-.83,11.12,.007,.12,.16,"stone")
    extra=[
        ob["component_id"] for name,ob in build.mesh.objects.items()
        if name not in existing and ob.get("room_id")==key and ob.get("role") in {"furniture","equipment"}
    ]
    room=next(row for row in build.rooms if row["id"]==key)
    room["fixture_ids"].extend(extra)
    room["bay_room_evidence_state"]="inferred"
    room["bay_description"]="西端凸出房室与此房相通，按同栋照片拟作窗边坐席"
    build.path(f"L{level}-R02-west-bay-room",
               [(.94,6.18,build.base),(.94,8.94,build.base),
                (0,8.94,build.base),(-.65,8.94,build.base)],.17)


def install_annex_furniture(build):
    key="L1-WEST-SOUTH-ANNEX"
    f=Furnish(build,key,SOURCES["annex-r02"])
    f.sofa("south-sofa",(1.19,-10.89,4.29,-10.04),back="south")
    f.sofa("window-sofa",(1.18,-6.98,4.21,-6.13))
    f.box("visitor-coffee",(1.68,-9.65,3.92,-8.96),.024,.48,"wood",bevel=.040)
    f.box("visitor-coffee-glass",(1.62,-9.68,3.98,-8.91),.472,.515,"glass",bevel=.016)
    f.worktop("meeting-console",(5.21,-9.38,6.20,-7.66))
    for i,(x,y) in enumerate([(2.86,-2.80),(3.36,-8.00)]):
        f.chair(f"visitor-chair-{i}",x,y,0,-1,seat=.44)
    f.table("small-group-round",2.87,-3.31,.50,4,setting=False)
    f.box("small-side-storage",(4.91,-11.4,6.20,-10.64),0,.91,"wood")
    f.sofa("far-end-sofa",(1.05,-17.39,4.30,-16.43),back="south")
    f.table("south-window-booking-table",2.09,-13.84,.57,5)
    f.box("far-end-sideboard",(5.60,-17.29,6.20,-15.08),0,.92,"wood")
    for i,y in enumerate((-2.67,-6.22,-9.02,-13.65,-16.15)):
        f.disc(f"annex-ceiling-light-{i}",3.60,y,2.74,2.89,.20,"light","equipment")
    add_room(build,key,"西入口南侧附房候座","lounge",(4.03,-5.10,build.base),SOURCES["annex-r02"])
    build.path("L1-R02-west-hotel-to-annex",[(1.89,5.35,build.base),(5.644,5.35,build.base),
               (5.644,.125,build.base),(5.644,-4.36,build.base),(4.64,-5.45,build.base),
               (4.67,-9.25,build.base),(4.47,-13.85,build.base),(4.74,-15.58,build.base)],.21)



def restaurant_recess_ground(build):
    u,v,x,y=WEST_RESTAURANT_ROOM
    source=SOURCES["foyer-r02"]
    build.facade("L1-west-restaurant-stair-recess","v",v,y,1.42,-1,
                 [(16.51,18.38,0,2.92,"porch",2)],source)
    build.facade("L1-west-restaurant-portal-north-return","u",u,x,y-.12,1,
                 [(2.67,4.75,.45,2.53,"hotelwindow",4)],source,state="inferred")
    build.facade("L1-west-restaurant-portal-east-return","v",v,y-.24,x-.12,1,
                 [(17.96,19.07,.86,2.44,"hotelwindow",2)],source,state="inferred")


def restaurant_front_upper(build):
    u,v,x,y=WEST_RESTAURANT_ROOM
    source=SOURCES["foyer-r02"]
    high=WEST_RESTAURANT_TOP-.205
    build.facade("L2-W-banquet-wing","v",12.88,y,.60,-1,
                 [(13.04,16.22,.61,3.84,"hotelwindow",5),(16.43,19.49,.61,3.84,"hotelwindow",5)],source,top=high)
    build.facade("L2-west-foyer-north","u",u+.22,x,y-.12,1,
                 [(1.20,3.76,.71,3.26,"hotelwindow",4),(4.16,7.26,.71,3.26,"hotelwindow",4)],
                 source,top=high,state="inferred")
    build.facade("L2-west-foyer-east-return","v",v,y-.24,x-.12,1,
                 [(16.81,18.08,0,2.44,"porch",2)],source,top=high,state="inferred")
    build.mesh.wall("L2-west-foyer-above-lower-roof","v",11.78,v,x-.12,.24,23.13,high,[],"stucco",
                    source=source,state="inferred",walk="obstacle")


def restaurant_front_roof(build):
    source=SOURCES["foyer-r02"]
    z=WEST_RESTAURANT_TOP
    a,b,c,d=WEST_RESTAURANT_ROOF
    m=build.mesh
    opts={"source":source,"state":"photo_estimated","scope":"roof"}
    m.plates("roof-west-restaurant-pavilion",[WEST_RESTAURANT_ROOF],[WEST_BAY],
             z-.226,z,"trim","roof",**opts)
    m.box("roof-west-restaurant-front-fascia",a-.08,a+.105,12.89,d+.05,z-.238,z+.087,"trim","roof",**opts)
    m.box("roof-west-restaurant-front-coping",a-.045,a+.159,12.91,d+.075,z+.085,z+.247,"stone","roof",**opts)
    m.box("roof-west-restaurant-north-return",a-.035,c+.029,d-.135,d+.043,z+.01,z+.252,"trim","roof",**opts)
    m.box("roof-west-restaurant-east-return",c-.15,c+.075,b+.03,d-.13,z+.000,z+.245,"trim","roof",**opts)
