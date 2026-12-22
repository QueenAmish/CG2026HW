"""Continuous mesh-supported entry, landings and public stair flights."""

from geometry_496 import Parts


STAIR_HOLE = [(17.86,27.42),(22.94,27.42),(22.94,34.14),(17.86,34.14)]
STAIR_SOURCES = ["496-PAPER15","496-GZ19","496-LAYOUT"]


def stair_flight(parts, u0, u1, start_v, end_v, bottom, top, steps, finish="slab"):
    run = (end_v-start_v)/steps
    rise = (top-bottom)/steps
    section = [(start_v,bottom-.21),(end_v,top-.21),(end_v,top)]
    for j in range(steps,0,-1):
        z=bottom+j*rise
        a=start_v+j*run
        b=start_v+(j-1)*run
        if section[-1]!=(a,z):
            section.append((a,z))
        section.append((b,z))
    section += [(start_v,bottom)]
    # Side faces and extrusion use the same closed stair cross-section.
    n=len(section)
    if run < 0:
        section.reverse()
    faces=[tuple(reversed(range(n))),tuple(range(n,n*2))]
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    parts.mesh([(u,v,z) for u in (u0,u1) for v,z in section],faces,finish)
    return [((u0+u1)/2,start_v+(j-.5)*run,bottom+j*rise) for j in range(1,steps+1)]


def ramp_guard(p,u,start_v,end_v,z0,z1,vertical=True):
    count=5
    for j in range(count+1):
        t=j/count
        v,z=start_v+(end_v-start_v)*t,z0+(z1-z0)*t
        p.tube((u,v,z),(u,v,z+1.02),.024,"frame",10)
        p.tube((u,v,z),(u,v,z+.065),.045,"steel",10)
    p.tube((u,start_v,z0+1.03),(u,end_v,z1+1.03),.041,"steel",12)
    if vertical:
        p.tube((u,start_v,z0+.20),(u,end_v,z1+.20),.017,"steel",8)
        for mark in range(1,20):
            t=mark/20
            v,z=start_v+(end_v-start_v)*t,z0+(z1-z0)*t
            p.tube((u,v,z+.21),(u,v,z+1.02),.011,"frame",8)


def one_stair(builder, lower, upper):
    bottom,top=builder.floors[lower],builder.floors[upper]
    midpoint=(bottom+top)*.5
    p=Parts()
    steps=10 if top-bottom>3 else 9
    up=stair_flight(p,17.88,20.26,27.42,32.63,bottom,midpoint,steps)
    down=stair_flight(p,20.56,22.92,32.63,27.42,midpoint,top,steps)
    # Landing has its own monolithic slab and carries the top of the lower flight.
    p.box(17.88,32.63,midpoint-.211,22.92,34.12,midpoint,"slab")
    staged=Parts()
    nosing_offset=.024
    for points, direction, limits, a, b in ((up,1,(17.88,20.26),27.42,32.63),
                                             (down,-1,(20.56,22.92),32.63,27.42)):
        run=abs(b-a)/steps
        for _,v,z in points:
            nose=v-direction*(run/2-.030)
            staged.box(limits[0]+.026,nose-.012,z-.005,limits[1]-.025,nose+.017,z+.001,"band")
    builder.add(f"496.Stair.{lower}.{upper}.TreadsLanding",p,"stairs","stair","inferred",STAIR_SOURCES,level=lower,walk="both")
    builder.add(f"496.Stair.{lower}.{upper}.Nosing",staged,"stairs","stair_trim","inferred",STAIR_SOURCES,level=lower,walk="support")
    rails=Parts()
    ramp_guard(rails,17.98,27.43,32.62,bottom+.04,midpoint)
    ramp_guard(rails,20.14,27.43,32.62,bottom+.04,midpoint)
    ramp_guard(rails,20.68,32.62,27.43,midpoint+.045,top)
    ramp_guard(rails,22.83,32.62,27.43,midpoint+.045,top)
    for u in (18.0,18.8,19.6,20.4,21.2,22.,22.8):
        rails.tube((u,34.0,midpoint),(u,34.0,midpoint+1.032),.023,"frame",10)
    rails.tube((17.98,34.0,midpoint+1.03),(22.84,34.0,midpoint+1.03),.042,"steel",12)
    builder.add(f"496.Stair.{lower}.{upper}.Railings",rails,"stairs","guardrail","inferred",STAIR_SOURCES,level=lower,walk="obstacle")
    landing_y=33.35
    return [(up[0][0],26.78,bottom),*up,(up[-1][0],landing_y,midpoint),
            (down[0][0],landing_y,midpoint),*down,(down[-1][0],26.77,top)]


def circulation(builder):
    from_basement=one_stair(builder,"B1","L1")
    to_second=one_stair(builder,"L1","L2")
    z=builder.floors
    headwall=Parts()
    bracing=Parts()
    for level in ("B1","L1","L2"):
        builder.room(f"{level}-STAIR",level,"公共折返梯和层站","stair",sources=STAIR_SOURCES)
        floor=z[level]
        cap=floor+(2.55 if level=="B1" else 2.99)
        headwall.box(17.55,27.14,floor,17.704,34.49,cap,"wall")
        headwall.box(23.11,27.14,floor,23.265,34.49,cap,"wall")
        headwall.box(17.705,34.347,floor,23.108,34.49,cap,"wall")
        headwall.box(17.55,26.81,floor,18.28,27.13,cap,"wall")
        headwall.box(22.82,26.81,floor,23.265,27.13,cap,"wall")
        headwall.box(18.28,26.81,floor+2.196,22.82,27.13,cap,"wall")
        bracing.box(17.18,27.18,cap-.34,17.55,34.46,cap,"wall")
        bracing.box(23.265,27.18,cap-.34,23.62,34.46,cap,"wall")
    # At the two slab openings the unused lane meets a level guard.
    final_rails=Parts()
    for floor,limit in ((z["L1"],22.84),(z["L2"],22.84)):
        if floor==z["L2"]:
            for u in (17.97,18.60,19.26,19.91):
                final_rails.tube((u,27.39,floor),(u,27.39,floor+1.025),.022,"frame",10)
            final_rails.tube((17.97,27.39,floor+1.04),(20.22,27.39,floor+1.04),.036,"steel",12)
        for v in (28.0,29.62,31.24,32.86,34.03):
            final_rails.tube((limit,v,floor),(limit,v,floor+1.025),.022,"frame",10)
        final_rails.tube((limit,27.45,floor+1.04),(limit,34.00,floor+1.04),.035,"steel",12)
    builder.add("496.Stair.EnclosureWithOpenLandings",headwall,"stairs","wall","inferred",STAIR_SOURCES,walk="obstacle")
    builder.add("496.Stair.HorizontalVoidGuards",final_rails,"stairs","guardrail","inferred",STAIR_SOURCES,walk="obstacle")
    builder.add("496.Stair.OpeningSupportBeams",bracing,"stairs","beam","inferred",STAIR_SOURCES,walk="obstacle")

    # Two continuous routes share the ground entry path in the model manifest.
    l1_access=[(12.65,42.86,z["L1"]),(12.65,36.90,z["L1"]),(15.90,35.25,z["L1"]),
               (16.48,32.70,z["L1"]),(16.48,25.48,z["L1"])]
    u_floor=to_second[0][0]
    builder.path("main_lobby_to_L2","L2",l1_access+[(u_floor,25.48,z["L1"])]
                 +to_second+[(to_second[-1][0],25.15,z["L2"]),(15.61,25.15,z["L2"]),
                             (10.54,25.15,z["L2"]),(10.54,29.23,z["L2"]),(7.46,29.23,z["L2"])],.19)
    descent=list(reversed(from_basement))
    xl=descent[0][0]
    builder.path("main_lobby_to_B1","B1",l1_access+[(xl,25.48,z["L1"])]
                 +descent+[(descent[-1][0],25.43,z["B1"]),(13.50,25.43,z["B1"]),
                           (13.50,19.8,z["B1"]),(13.50,.75,z["B1"])],.19)
    builder.path("service_corridor_L1","L1",[(16.48,24.80,z["L1"]),(6.45,24.80,z["L1"]),
                 (6.45,17.95,z["L1"]),(6.45,6.08,z["L1"]),(22.29,6.08,z["L1"])],.20)
