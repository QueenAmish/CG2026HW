"""The 259 entry corner, stepped south body, east return, north service wing and roofs."""
from build_zijing import BASES, WEST_TOP, SOUTH_DEPTH, SOUTH_LENGTH, WEST_TALL, EXT_D, EAST, NORTH, N_END
from build_zijing import FOOT, SECOND, UPPER, TOP_WING, WIDE_VOID, REAR_VOID, TIMBER_BANDS, NORTH_BANDS
from build_zijing import WEST_BAY, SOUTH_ANNEX, WEST_STAIR_WELL, WEST_RESTAURANT_ROOM
from zijing_west import projecting_room, projecting_room_roof, south_annex_shell, south_annex_roof
from zijing_west import restaurant_recess_ground, restaurant_front_upper, restaurant_front_roof
from zijing_geometry import SOURCES


def generate_shell(build):
    for n in range(1,6):
        build.level=n
        build.switch(f"L{n} building envelope",n)
        shape=(FOOT,SECOND,UPPER,UPPER,TOP_WING)[n-1]
        if n>1:
            shape=shape+[WEST_BAY]
        holes=[WIDE_VOID] if n>1 else []
        if 2<=n<=4:
            holes.append(REAR_VOID)
        if n==2:
            holes.append(WEST_STAIR_WELL)
        build.mesh.plates(f"L{n}-slab",shape,holes,build.base-.20,build.base,walk="support",
                          source=SOURCES["roof"],state="photo_estimated" if n==1 else "inferred",scope="slab")
        south_body(build)
        if n==1:
            ground_wings(build)
            south_annex_shell(build)
            restaurant_recess_ground(build)
        else:
            projecting_room(build)
        if n==2:
            second_wings(build)
            restaurant_front_upper(build)
    roofs(build)
    projecting_room_roof(build)
    south_annex_roof(build)
    restaurant_front_roof(build)


def south_body(build):
    n=build.level
    width=WEST_TALL if n==5 else SOUTH_LENGTH
    if n==1:
        south_window=[
            (8.02,9.71,.64,2.61,"hotelwindow",3),(10.18,11.09,0,2.25,"door",2),
            (11.70,13.91,.62,2.61,"hotelwindow",3),(15.19,18.24,.76,2.39,"ribbon",3),
            (19.31,22.40,.76,2.39,"ribbon",3),(23.45,26.62,.76,2.39,"ribbon",3),
            (27.84,30.89,.76,2.39,"ribbon",3),(33.92,35.94,.42,2.66,"stairs",2),
            (38.97,41.35,.70,2.37,"ribbon",3),
        ]
    else:
        south_window=[]
        for a,b in zip(TIMBER_BANDS,TIMBER_BANDS[1:]):
            if b>width+.01:
                break
            if a==31.45:
                south_window.extend([(32.81,35.14,.22,2.77,"stairs",3),(35.60,37.90,.80,2.25,"ribbon",3)])
            else:
                gap=.58 if a==0 else .37
                south_window.append((a+gap,b-.34,.76,2.42,"ribbon",4 if b-a>4 else 3))
    south_start=SOUTH_ANNEX[2] if n==1 else 0.0
    build.facade(f"L{n}-S-main","u",south_start,width,.12,-1,south_window,SOURCES["south"])
    if n==1:
        build.control_point("L1-S-main",0,(SOUTH_ANNEX[2],0,BASES[0]))
    west_open=[(1.64,6.96,0,2.78,"hotel",3)] if n==1 else []
    west_end=11.78 if n==1 else WEST_BAY[1]
    build.facade(f"L{n}-W-main","v",.238,west_end,.12,-1,west_open,SOURCES["foyer-r02"])
    band=build.base+(.42 if n==1 else .66)
    lengths=((.14,1.43),(7.14,11.70)) if n==1 else ((.14,8.15),)
    for i,(a,b) in enumerate(lengths):
        build.mesh.box(f"L{n}-W-seam-{i}",-.055,.015,a,b,band,band+.065,"trim","finish",
                       source=SOURCES["west"],state="photo_estimated")
    if n>1:
        build.mesh.box(f"L{n}-S-shadow-band",.10,width-.01,-.070,.028,build.base+.58,build.base+.66,
                       "trim","finish",source=SOURCES["south"],state="photo_estimated")
    if n==1:
        build.facade("L1-W-foyer-offset","u",0.0,1.39,SOUTH_DEPTH-.12,1,[],SOURCES["foyer-r02"])
    if n in (3,4,5):
        court_windows=[]
        bands=[q for q in NORTH_BANDS if q<width]+[width]
        for a,b in zip(bands,bands[1:]):
            if b-a<1.12:
                continue
            if a==6.95:
                court_windows.append((a+.58,b-1.17,.37,2.66,"stairs",3))
            else:
                mid=(a+b)*.5
                span=min(2.68,b-a-.65)
                court_windows.append((mid-span*.5,mid+span*.5,.83,2.36,"hotelwindow",3))
        build.facade(f"L{n}-N-main","u",.50,width,SOUTH_DEPTH-.12,1,court_windows,SOURCES["garden"])
        east_windows=[(5.54,6.69,0,2.17,"service",1)] if n==5 else [
            (1.65,2.66,1.15,2.30,"stairs",2),(7.33,8.47,.88,2.13,"hotelwindow",2),
        ]
        build.facade(f"L{n}-E-main","v",.24,SOUTH_DEPTH-.24,width-.12,1,east_windows,
                     SOURCES["back"],state="inferred")
        if n==5:
            for z0 in (build.base+.58,build.base+2.51):
                build.mesh.box(f"L{n}-E-top-return-{z0:.2f}",width-.020,width+.042,.22,SOUTH_DEPTH-.24,
                               z0,z0+.078,"trim","finish",source=SOURCES["roof"],state="photo_estimated")


def ground_wings(build):
    build.facade("L1-W-restaurant","v",11.78,16.35,1.42,-1,
                 [(12.76,15.53,0,2.70,"restaurant",3)],SOURCES["foyer-r02"])
    build.facade("L1-N-dining-bar","u",WEST_RESTAURANT_ROOM[2],EAST,EXT_D-.12,1,[
        (8.04,11.44,.60,2.42,"hotelwindow",4),(13.85,17.99,.57,2.42,"hotelwindow",4),
        (19.62,23.42,.54,2.42,"hotelwindow",4),(24.83,28.76,.54,2.42,"hotelwindow",4),
    ],SOURCES["garden"])
    build.facade("L1-E-service","v",.24,44.19,SOUTH_LENGTH-.12,1,[
        (2.21,3.64,.78,2.27,"hotelwindow",3),(7.15,8.85,.82,2.27,"hotelwindow",2),
        (13.32,14.40,0,2.20,"service",1),(17.82,19.9,1.12,2.14,"vent",2),
        (25.27,27.17,1.31,2.23,"vent",2),(36.90,38.02,0,2.19,"service",1),
        (40.11,41.69,1.01,2.15,"vent",2),
    ],SOURCES["back"],state="inferred")
    build.facade("L1-W-east-court","v",16.35,35.49,EAST+.12,-1,[
        (16.91,18.20,0,2.29,"door",2),(19.00,21.53,.52,2.53,"hotelwindow",3),
        (22.23,24.93,.52,2.53,"hotelwindow",3),(25.68,28.20,.52,2.53,"hotelwindow",3),
        (29.02,31.62,.52,2.53,"hotelwindow",3),(32.47,33.64,0,2.24,"door",2),
    ],SOURCES["garden"])
    build.facade("L1-N-short-wing","u",-.78,SOUTH_LENGTH,N_END-.12,1,[
        (3.19,4.56,0,2.21,"service",1),(7.82,9.28,1.17,2.29,"hotelwindow",2),
        (14.35,15.61,1.26,2.12,"vent",2),(20.07,23.08,1.22,2.28,"vent",2),
        (26.32,28.12,1.12,2.24,"hotelwindow",2),(37.41,39.04,1.09,2.23,"hotelwindow",2),
    ],SOURCES["back"],state="inferred")
    build.facade("L1-S-short-wing","u",-.78,EAST,NORTH+.12,-1,[
        (1.21,2.49,0,2.18,"door",2),(5.22,8.17,.75,2.32,"hotelwindow",3),
        (11.82,14.83,.71,2.34,"hotelwindow",3),(18.12,20.82,.83,2.15,"hotelwindow",3),
        (25.24,26.38,0,2.17,"door",2),
    ],SOURCES["garden"],state="inferred")
    build.facade("L1-W-short-wing","v",NORTH+.24,N_END-.24,-.66,-1,[
        (37.11,38.78,.74,2.2,"hotelwindow",2),(40.14,42.18,.86,2.37,"hotelwindow",3),
    ],SOURCES["back"],state="inferred")


def second_wings(build):
    build.facade("L2-N-dining-bar","u",WEST_RESTAURANT_ROOM[2],EAST,EXT_D-.12,1,[
        (7.81,9.01,0,2.20,"door",2),
        (9.12,12.37,.72,2.44,"hotelwindow",4),(14.14,17.55,.72,2.44,"hotelwindow",4),
        (19.10,22.92,.72,2.44,"hotelwindow",4),(24.81,28.99,.72,2.44,"hotelwindow",4),
    ],SOURCES["garden"],state="inferred")
    build.facade("L2-E-dining-back","v",.24,35.22,SOUTH_LENGTH-.12,1,[
        (2.12,4.04,.89,2.24,"hotelwindow",3),(6.88,9.01,.89,2.24,"hotelwindow",3),
        (13.36,15.27,.87,2.32,"hotelwindow",2),(21.34,23.80,.82,2.32,"hotelwindow",3),
        (27.9,30.25,.79,2.31,"hotelwindow",3),(32.42,34.08,1.10,2.18,"hotelwindow",2),
    ],SOURCES["back"],state="inferred")
    build.facade("L2-W-return-court","v",16.35,35.48,EAST+.12,-1,[
        (16.78,19.1,.67,2.37,"hotelwindow",3),(20.35,22.63,.67,2.37,"hotelwindow",3),
        (24.04,26.30,.67,2.37,"hotelwindow",3),(27.81,30.02,.67,2.37,"hotelwindow",3),
        (31.88,33.92,.67,2.37,"hotelwindow",3),
    ],SOURCES["garden"],state="inferred")
    build.facade("L2-N-return-back","u",EAST+.24,SOUTH_LENGTH,NORTH-.12,1,[
        (32.55,35.37,.83,2.27,"hotelwindow",3),(37.14,39.95,.87,2.27,"hotelwindow",3),
    ],SOURCES["back"],state="inferred")


def roofs(build):
    build.switch("Parapets, terrace and roof plant")
    m=build.mesh
    segments=[
        ("roof-west",(-.34,-.39,WEST_TALL+.03,12.10),WEST_TOP),
        ("roof-east",(WEST_TALL+.03,-.35,42.53,12.00),BASES[4]),
        ("roof-dining",(.30,SOUTH_DEPTH,42.31,16.58),BASES[2]),
        ("roof-return",(30.55,16.58,42.32,35.69),BASES[2]),
        ("roof-north",(-.96,35.48,42.34,44.64),BASES[1]),
    ]
    detail={"source":SOURCES["roof"],"state":"photo_estimated","scope":"roof"}
    for key,box,z in segments:
        a,b,c,d=box
        if key=="roof-dining":
            higher=(a,b,WEST_RESTAURANT_ROOM[2],d)
            m.plates(key,[box],[WEST_BAY,higher],z-.20,z,"trim","roof",**detail)
            m.plates(key+"-fall",[(a+.09,b+.075,c-.075,d-.10)],[WEST_BAY,higher],z,z+.053,"roof","roof",**detail)
        else:
            m.box(key,a,c,b,d,z-.20,z,"trim","roof",**detail)
            m.box(key+"-fall",a+.09,c-.075,b+.075,d-.10,z,z+.053,"roof","roof",**detail)
        rim=.12
        top=z+(.52 if key in {"roof-west","roof-east"} else .34)
        sides={"s":(a,c,b,b+rim),"e":(c-rim,c,b+rim,d-rim),
               "n":(a,c,d-rim,d),"w":(a,a+rim,b+rim,d-rim)}
        if key=="roof-east":
            sides["w"]=(a,a+rim,b+rim,5.51)
        if key=="roof-dining":
            sides["n"]=(WEST_RESTAURANT_ROOM[2],30.52,d-rim,d)
            sides["s"]=(WEST_RESTAURANT_ROOM[2],c,b,b+rim)
            del sides["w"]
        if key=="roof-return":
            del sides["s"]
        for side,(x0,x1,y0,y1) in sides.items():
            m.box(f"{key}-parapet-{side}",x0,x1,y0,y1,z+.043,top,"stucco","roof",**detail)
            m.box(f"{key}-coping-{side}",x0-.027,x1+.027,y0-.028,y1+.028,top,top+.065,
                  "trim","roof",**detail)
    east=BASES[4]+.053
    for i,(x,y,length) in enumerate(((4.5,6.4,1.88),(30.0,6.72,2.06),(37.25,6.80,2.39))):
        z=WEST_TOP+.053 if x<20 else east
        m.box(f"roof-plant-plinth-{i}",x-.28,x+length+.28,y-.25,y+1.65,z,z+.20,"stone","roof",**detail)
        m.box(f"roof-plant-shed-{i}",x,x+length,y,y+1.27,z+.20,z+1.25,"stucco","roof",**detail)
        m.box(f"roof-plant-shed-cap-{i}",x-.085,x+length+.085,y-.085,y+1.355,z+1.25,z+1.39,"trim","roof",**detail)
        m.tube(f"roof-tank-{i}",(x-.05,y+.48,z+1.56),(x+length+.08,y+.48,z+1.56),.27,
               "appliance","equipment",sides=20,**detail)
        for j in (0,1):
            xx=x+.24+j*(length-.48)
            m.box(f"roof-tank-crib-{i}-{j}",xx-.075,xx+.075,y+.18,y+.76,z+1.39,z+1.42,"metal","equipment",**detail)
    for i,(x,y) in enumerate(((10.2,4.4),(27.1,4.8),(33.2,5.4))):
        z=WEST_TOP+.055 if x<20 else east+.005
        for j in range(3):
            xx=x+.69*j
            m.beam(f"roof-collector-{i}-{j}",(xx,y,z+.12),(xx,y+1.46,z+.70),.61,.058,"glass","equipment",**detail)
            m.tube(f"roof-collector-stand-{i}-{j}",(xx,y+1.41,z),(xx,y+1.41,z+.70),.033,"metal","equipment",**detail)
    for i,(x,y,z) in enumerate(((41.76,.04,BASES[4]),(23.67,.034,BASES[4]),(41.999,32.27,BASES[2]),
                                (-.77,43.88,BASES[1]),(41.986,42.3,BASES[1]))):
        m.tube(f"downspout-{i}",(x,y,15.62),(x,y,z+.035),.051,"metal","finish",
               source=SOURCES["roof"],state="photo_estimated")
    build.control_point("roof-west",4,(-.34,-.39,WEST_TOP))
    build.control_point("roof-east",6,(42.53,12.0,BASES[4]))
