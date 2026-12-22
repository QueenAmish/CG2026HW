"""Continuous room, stair and entry footprints for Building 507."""

from geometry import EAVE_Z, Face, GALLERY, Mesh, NORTH, P0, P1, PLAN, SOUTH, SRC_N
from geometry import SRC_PLAN, SRC_S, U0, U1, V0, V1, VP, Z, lerp, world
from furnishings_507 import furnish
from site_507 import NORTH_TREADS, SOUTH_TREADS

CIRC=PLAN["circulation"]
BOTTOM_V=CIRC["lower_tread_v_m"]
TURN_V=CIRC["upper_tread_v_m"]
LAND_V=CIRC["midlanding_back_v_m"]
FLIGHTS=tuple(tuple(value) for value in CIRC["flight_u_m"])
WEST_STAIR=(FLIGHTS[0][0]+FLIGHTS[0][1])/2
EAST_STAIR=(FLIGHTS[1][0]+FLIGHTS[1][1])/2
HOLE_LEFT=FLIGHTS[0][0]-.027
HOLE_RIGHT=FLIGHTS[1][1]+.029
GALLERY_WALK_V=2.04
STAIR_REF=("507-HIST-PLAN","507-N26","507-S26")


def floors(b):
    for index,z in enumerate(Z):
        level=f"L{index+1}"
        deck=Mesh().box(U0,U1,V0,GALLERY+.015,z-.247,z,"floor")
        b.add(f"507-{level}-SOUTH-GALLERY-DECK",deck,"floor",SRC_S+SRC_PLAN,level=level,group=level,walk="support")
        slab=Mesh()
        if not index:
            slab.box(U0,U1,GALLERY+.015,V1-.295,z-.247,z,"floor")
        else:
            # Keep clear through the full switchback well, with the upper flight
            # joining the near side of the finished floor rather than a filler.
            for a,c in ((U0,HOLE_LEFT),(HOLE_RIGHT,U1)):
                slab.box(a,c,GALLERY+.015,V1-.295,z-.247,z,"floor")
            slab.box(HOLE_LEFT,HOLE_RIGHT,GALLERY+.015,BOTTOM_V,z-.247,z,"floor")
            slab.box(HOLE_LEFT,HOLE_RIGHT,LAND_V,V1-.295,z-.247,z,"floor")
        if index<2:
            # Floor edges enter the masonry, leaving the external brick courses visible.
            slab.box(P0+.216,P1-.216,V1-.295,VP-.279,z-.247,z,"floor")
        if not index:
            slab.box(NORTH-1.067,NORTH+1.067,VP-.279,VP+.018,z-.247,z,"floor")
        b.add(f"507-{level}-STRUCTURAL-SLAB",slab,"floor",SRC_PLAN,level=level,group=level,walk="support")
        trim=Mesh()
        for s in range(100):
            u=U0+.015+s*(U1-U0-.03)/100
            for j,(a,c) in enumerate(((V0+.12,1.17),(1.177,1.96),(1.967,2.74),(2.747,GALLERY-.07))):
                trim.box(u+.004,u+(U1-U0-.03)/100-.003,a,c,z+.0007,z+.0064,
                         "paving_alt" if (s*2+j)%9 in (2,4) else "paving")
        b.add(f"507-{level}-GALLERY-STONE-SETS",trim,"floor_finish",SRC_S,level=level,group=level)
        h=Z[index+1]-.267 if index<2 else EAVE_Z-.48
        lining=Mesh()
        lining.box(U0+.348,HOLE_LEFT,GALLERY+.25,V1-.38,h-.082,h,"interior")
        lining.box(HOLE_RIGHT,U1-.33,GALLERY+.25,V1-.38,h-.082,h,"interior")
        lining.box(HOLE_LEFT,HOLE_RIGHT,GALLERY+.25,BOTTOM_V-.046,h-.082,h,"interior")
        lining.box(HOLE_LEFT,HOLE_RIGHT,LAND_V+.034,V1-.39,h-.082,h,"interior")
        b.add(f"507-{level}-INTERIOR-CEILING-SECTIONS",lining,"ceiling",SRC_PLAN,level=level,group=level)


def partitions_and_rooms(b):
    core_min,core_max=CIRC["stair_core_u_m"]
    for index,z in enumerate(Z):
        level=f"L{index+1}"
        high=Z[index+1]-.245 if index<2 else EAVE_Z-.48
        room_group=PLAN["rooms"][level]
        boundaries={core_min,core_max}
        boundaries.update(c for item in room_group for c in item["u_m"] if U0+.34<c<U1-.33)
        walls=Mesh()
        for x in sorted(boundaries):
            back=VP-.36 if index<2 and P0+.36<x<P1-.36 else V1-.39
            walls.box(x-.073,x+.072,GALLERY+.235,back,z,high,"interior")
            for dx in (-.079,.081):
                uu=x+dx
                walls.box(uu-.007,uu+.008,GALLERY+.251,back-.01,z+.004,z+.099,"trim")
        b.add(f"507-{level}-ROOM-PARTITIONS",walls,"wall",SRC_PLAN,level=level,group=level,walk="obstacle")
        for room in room_group:
            lo,hi=room["u_m"]
            x=(lo+hi)/2
            luminous=Mesh()
            for y in (5.63,8.44):
                luminous.box(x-.49,x+.49,y-.06,y+.06,high-.063,high+.012,"trim")
                luminous.box(x-.44,x+.44,y-.049,y+.049,high-.076,high-.061,"paper")
            b.add(f"507-{room['id']}-ROOM-LUMINAIRES",luminous,"equipment",SRC_PLAN,
                  group=level,level=level,room=room["id"])
            furnish(b,level,z,room)
            route_end=room["door_u_m"]
            b.rooms.append({"id":room["id"],"level":level,"name":room["name"],"use":room["use"],
                            "state":room["evidence_state"],"location_state":"inferred",
                            "layout_basis_ids":["507-105","507-IASH-USE"] if room["id"]=="L1-105" else list(SRC_PLAN),
                            "fixture_ids":b.fixture_ids[room["id"]],
                            "design_uv_bounds_m":[lo,hi,GALLERY,V1],
                            "door_xyz":list(world(route_end,GALLERY,z))})
        spine=Mesh()
        if index==0:
            spine.box(17.18,17.76,9.03,10.21,z,z+.416,"timber_light")
            spine.box(17.15,17.79,9.025,10.205,z+.405,z+.482,"fabric")
        else:
            spine.box(22.67,23.40,9.24,9.72,z,z+.91,"timber_light")
            spine.box(22.64,23.435,9.20,9.755,z+.884,z+.964,"trim")
        b.add(f"507-{level}-LOBBY-FITTING",spine,"furniture",SRC_PLAN,group=level,level=level,
              room=f"{level}-CORE",walk="obstacle")
        b.rooms.extend([
            {"id":f"{level}-CORE","level":level,"name":"中央梯间及平台","use":"circulation",
             "state":"inferred","fixture_ids":b.fixture_ids[f"{level}-CORE"]},
            {"id":f"{level}-GALLERY","level":level,"name":"南骑廊","use":"circulation",
             "state":"photo_estimated","fixture_ids":[]},
        ])


def flight(xleft,xright,y_start,y_end,base,rise,tag):
    width=abs(y_end-y_start)/9
    direction=(y_end-y_start)/abs(y_end-y_start)
    chain=[(y_start,base-.206),(y_start,base+rise)]
    for i in range(9):
        v=y_start+direction*(i+1)*width
        chain.append((v,base+(i+1)*rise))
        if i<8:
            chain.append((v,base+(i+2)*rise))
    chain.append((y_end,base+9*rise-.204))
    area=sum(a[0]*c[1]-a[1]*c[0] for a,c in zip(chain,chain[1:]+chain[:1]))
    if area<0:
        chain.reverse()
    mesh=Mesh().extrude([(xleft,y,z) for y,z in chain],(xright-xleft,0,0),"stone_dark")
    for i in range(9):
        va=y_start+direction*i*width
        vc=va+direction*.087
        z=base+(i+1)*rise
        mesh.box(xleft+.009,xright-.009,min(va,vc),max(va,vc),z-.035,z-.002,
                 "stone" if tag=="lower" else "trim")
    return mesh


def rail_on_flight(u,a,c,base,rise):
    rail=Mesh()
    direction=(c-a)/abs(c-a)
    top0=base+rise+.919
    top1=base+rise*9+.998
    rail.rod((u,a,top0),(u,c,top1),.028,"timber",11)
    for i in range(9):
        t=(i+.34)/9
        v=lerp(a,c,t)
        z=base+(i+1)*rise
        top=lerp(top0,top1,t)
        rail.rod((u,v,z+.006),(u,v,top-.009),.017,"metal",8)
        rail.rod((u,v,z+.005),(u,v,z+.053),.038,"stone_dark",8)
    rail.rod((u,a+direction*.034,base+rise+.462),(u,c-direction*.032,base+rise*9+.455),.014,"metal",8)
    return rail


def flat_rail(mesh,a,c,z):
    mesh.rod((*a,z+.994),(*c,z+.994),.029,"timber",11)
    for k in range(9):
        t=k/8
        u,v=lerp(a[0],c[0],t),lerp(a[1],c[1],t)
        mesh.rod((u,v,z+.006),(u,v,z+.982),.018,"metal",8)
    return mesh


def stairs(b):
    for index,(z,high) in enumerate(zip(Z[:-1],Z[1:]),1):
        low_level=f"L{index}"
        high_level=f"L{index+1}"
        dz=(high-z)/20
        middle=z+10*dz
        b.add(f"507-STAIR-{low_level}-LOWER-FLIGHT",flight(*FLIGHTS[0],BOTTOM_V,TURN_V,z,dz,"lower"),
              "stair",STAIR_REF,group="楼梯",spans=(low_level,high_level),walk="support")
        b.add(f"507-STAIR-{low_level}-UPPER-FLIGHT",flight(*FLIGHTS[1],TURN_V,BOTTOM_V,middle,dz,"upper"),
              "stair",STAIR_REF,group="楼梯",spans=(low_level,high_level),walk="support")
        mid=Mesh().box(FLIGHTS[0][0],FLIGHTS[1][1],TURN_V,LAND_V,middle-.218,middle,"stone")
        mid.box(FLIGHTS[0][0],FLIGHTS[1][1],TURN_V+.038,TURN_V+.163,middle-.023,middle-.003,"trim")
        b.add(f"507-STAIR-{low_level}-TURNING-LANDING",mid,"stair",STAIR_REF,
              group="楼梯",spans=(low_level,high_level),walk="support")
        rails=Mesh()
        for k,u in enumerate(FLIGHTS[0]):
            rails.combine(rail_on_flight(u+(.042 if k==0 else -.045),BOTTOM_V,TURN_V,z,dz))
        for k,u in enumerate(FLIGHTS[1]):
            rails.combine(rail_on_flight(u+(.047 if k==0 else -.046),TURN_V,BOTTOM_V,middle,dz))
        flat_rail(rails,(FLIGHTS[0][0]+.042,TURN_V),(FLIGHTS[0][0]+.042,LAND_V-.055),middle)
        flat_rail(rails,(FLIGHTS[0][0]+.042,LAND_V-.055),(FLIGHTS[1][1]-.04,LAND_V-.055),middle)
        flat_rail(rails,(FLIGHTS[1][1]-.04,LAND_V-.055),(FLIGHTS[1][1]-.04,TURN_V),middle)
        b.add(f"507-STAIR-{low_level}-RAILS",rails,"handrail",STAIR_REF,
              group="楼梯",spans=(low_level,high_level),walk="obstacle")
        edge=Mesh()
        flat_rail(edge,(HOLE_LEFT-.047,BOTTOM_V-.12),(HOLE_LEFT-.047,LAND_V+.070),high)
        flat_rail(edge,(HOLE_RIGHT+.044,BOTTOM_V-.11),(HOLE_RIGHT+.044,LAND_V+.070),high)
        flat_rail(edge,(HOLE_LEFT-.047,LAND_V+.070),(HOLE_RIGHT+.044,LAND_V+.070),high)
        flat_rail(edge,(HOLE_LEFT-.047,BOTTOM_V-.08),(FLIGHTS[0][1]+.17,BOTTOM_V-.08),high)
        b.add(f"507-{high_level}-STAIR-WELL-GUARD",edge,"guardrail",STAIR_REF,
              group="楼梯",level=high_level,walk="obstacle")


def step_samples(z,high):
    dz=(high-z)/20
    mv=(BOTTOM_V+TURN_V)/2
    middle=z+10*dz
    lower=[(WEST_STAIR,lerp(BOTTOM_V,TURN_V,(k+.5)/9),z+(k+1)*dz) for k in range(9)]
    upper=[(EAST_STAIR,lerp(TURN_V,BOTTOM_V,(k+.5)/9),middle+(k+1)*dz) for k in range(9)]
    turn=[(WEST_STAIR,TURN_V+.37,middle),(WEST_STAIR,TURN_V+.74,middle),
          (EAST_STAIR,TURN_V+.74,middle),(EAST_STAIR,TURN_V+.36,middle)]
    return [(WEST_STAIR,BOTTOM_V-.24,z),*lower,*turn,*upper,(EAST_STAIR,BOTTOM_V-.24,high)]


def route_points(b, approach, exit_walk):
    entry=[*approach[:-1]]
    entry += [(SOUTH,(a+c)/2,z) for a,c,z in SOUTH_TREADS]
    entry += [(SOUTH,1.06,Z[0]),(SOUTH,GALLERY_WALK_V,Z[0])]
    b.path("SOUTH-CAMPUS-TO-L1", "L1", entry, source_ids=list(SRC_S))
    core1=[(SOUTH,2.49,Z[0]),(SOUTH,4.12,Z[0]),(WEST_STAIR,4.12,Z[0])]
    l2=[*entry,*core1,*step_samples(Z[0],Z[1]),(EAST_STAIR,3.56,Z[1]),
        (EAST_STAIR,2.53,Z[1]),(EAST_STAIR,GALLERY_WALK_V,Z[1])]
    b.path("SOUTH-CAMPUS-TO-L2","L2",l2,clearance=.138,source_ids=list(STAIR_REF))
    l3=[*l2[:-3],(EAST_STAIR,3.65,Z[1]),(WEST_STAIR,3.65,Z[1]),
        *step_samples(Z[1],Z[2]),(EAST_STAIR,3.57,Z[2]),
        (EAST_STAIR,2.52,Z[2]),(EAST_STAIR,GALLERY_WALK_V,Z[2])]
    b.path("SOUTH-CAMPUS-TO-L3","L3",l3,clearance=.138,source_ids=list(STAIR_REF))
    side=23.0
    north=[*entry,(SOUTH,2.55,Z[0]),(SOUTH,4.13,Z[0]),(side,4.13,Z[0]),
           (side,9.42,Z[0]),(NORTH,9.42,Z[0]),(NORTH,10.66,Z[0]),(NORTH,11.52,Z[0]),
           *[(NORTH,(a+c)/2,z) for a,c,z in NORTH_TREADS],*exit_walk[1:]]
    b.path("SOUTH-HALL-THROUGH-NORTH-ENTRY","L1",north,clearance=.151,source_ids=list(SRC_S+SRC_N))
    for index,z in enumerate(Z):
        level=f"L{index+1}"
        start=SOUTH if index==0 else EAST_STAIR
        for room in PLAN["rooms"][level]:
            x=room["door_u_m"]
            b.path("GALLERY-TO-"+room["id"],level,[(start,GALLERY_WALK_V,z),(x,GALLERY_WALK_V,z),
                    (x,2.59,z),(x,3.53,z),(x,4.24,z)],clearance=.175,room_id=room["id"])


def interior(building,approach,exit_walk):
    floors(building)
    partitions_and_rooms(building)
    stairs(building)
    route_points(building,approach,exit_walk)
