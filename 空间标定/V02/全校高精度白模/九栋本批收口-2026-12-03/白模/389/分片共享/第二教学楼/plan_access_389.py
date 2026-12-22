"""Physical west approach, plan-aligned stairs and door paths for 389."""

from access_389 import gradient, railing, treads
from envelope_389 import slab
from geometry import Geometry
from layout_389 import MAIN_LINK, ring
from plan_389 import (SOURCE_PLAN, STAIRS, WEST_CLAD_FRONT, WEST_ENTRY_V, WEST_LOWER_GRADE,
                      WEST_STAIR_FRONT, WEST_UPPER_GRADE, WEST_WALL, u, v, xy)
from survey_389 import GROUND


ENTRY_SOURCE = [SOURCE_PLAN,"SSSE-2023","SYSU-2023","GP-REUNION-2024","GP-PORTAL-PRE2023"]


def portal_view(point):
    """Rotate a frontal-court reference into the west entrance world basis."""
    a,b,z = point
    return WEST_WALL + (b-49.30), WEST_ENTRY_V - (a-48.0), z


def approach(rig,site):
    walk,nose,rails,shoes,curbs,canopy,footings,lights,beds = (Geometry() for _ in range(9))
    # Build in local coordinates with the flights running along X and the entrance width along Y.
    front,back,level,grade = WEST_CLAD_FRONT,WEST_WALL,GROUND,WEST_UPPER_GRADE
    entry = WEST_ENTRY_V
    near = WEST_STAIR_FRONT
    apron_end = u(506)
    upper_end = u(534)
    lower_floor = WEST_LOWER_GRADE
    y0,y1 = v(702),v(454)
    lower_ramp_v=y0-.85
    run,yhat,hand,plates,sculpted = (Geometry() for _ in range(5))
    low_steps=treads(run,yhat,y0,y1,near,near+1.37,lower_floor,grade,3,base=6.88)
    run.box(y0,y1,near+1.37,apron_end,grade-.24,grade)
    stair_center=entry+.76
    first = treads(run,yhat,stair_center-2.75,stair_center+2.71,apron_end,upper_end,grade,level,6,base=grade-.25)
    run.box(entry-4.72,entry+6.97,upper_end,back+.11,level-.34,level)
    ramp_v = entry-3.76
    ramp_start = u(376)
    ramp_end = upper_end
    gradient(run,ramp_v-.77,ramp_v+.77,ramp_start,ramp_end,grade,level,grade-.26)
    for x in (ramp_v-.704,ramp_v+.704):
        railing(hand,plates,x,ramp_start+.10,ramp_end-.06,grade+.004,level-.009,pitch=1.03,top=.91,infill=1)
    for l,r in ((ramp_v-.77,ramp_v-.685),(ramp_v+.685,ramp_v+.77)):
        gradient(sculpted,l,r,ramp_start,ramp_end,grade+.044,level+.044,grade-.27)
    gradient(run,y0-1.70,y0,u(220),near+1.37,lower_floor,grade,lower_floor-.30)
    for x in (y0-1.61,y0-.08):
        railing(hand,plates,x,u(223),near+1.31,lower_floor+.003,grade-.006,pitch=.94,top=.89,infill=1)
    run.box(y0-1.70,y0,near+1.37,ramp_start,grade-.25,grade)
    for old,new in ((run,walk),(yhat,nose),(hand,rails),(plates,shoes),(sculpted,curbs)):
        new.add_mirrored(old,lambda p:(p[1],p[0],p[2]),mirror=True)

    lo,hi = v(826),v(505)
    right_heel,left_heel = lo+1.26,hi-3.95
    ground = grade
    soffit,cap = level+2.56,level+3.82
    pane=[(lo,ground),(lo,cap),(hi,cap),(hi,ground),(left_heel,ground),
          (left_heel,soffit),(right_heel,soffit),(right_heel,ground),(lo,ground)]
    portal=slab(pane,[],front,back+.065)
    canopy.add_mirrored(portal,lambda p:(p[2],p[0],p[1]))
    for a,b in ((lo,right_heel),(left_heel,hi)):
        footings.box(front+.029,back-.023,a+.028,b-.028,lower_floor-.32,ground+.006)
    for y in (lo+2.12,lo+4.23,entry-2.48,entry-.85,entry+1.20,entry+3.12,entry+5.11):
        for x in (front+.62,back-1.11):
            lights.tube((x,y,soffit-.023),(x,y,soffit+.003),.086,16)
    plots=((u(459),u(553),entry+3.12,entry+6.62,grade,.62),
           (u(460),u(555),entry-6.55,entry-4.68,grade,.64),
           (u(329),u(467),v(801),v(769),lower_floor,.62),
           (u(358),u(487),v(447),v(421),lower_floor,.62))
    for a,b,c,d,z,h in plots:
        wall=.217
        if d<c:
            c,d=d,c
        for x0,x1,y0,y1 in ((a,b,c,c+wall),(a,b,d-wall,d),(a,a+wall,c+wall,d-wall),(b-wall,b,c+wall,d-wall)):
            beds.box(x0,x1,y0,y1,z-.053,z+h-.054)
            curbs.box(x0-.01,x1+.01,y0-.01,y1+.01,z+h-.055,z+h)
        beds.box(a+wall,b-wall,c+wall,d-wall,z+.24,z+h-.118)
    for name,geom,role,mat,walk_role in [
        ("west-approach-decks",walk,"stair","paving","support"),
        ("west-approach-nosings",nose,"trim","stone",None),
        ("west-rail",rails,"rail","steel","obstacle"),("west-rail-fittings",shoes,"hardware","metal",None),
        ("west-planter-coping",curbs,"trim","stone","obstacle"),
        ("west-canopy",canopy,"canopy","stone","obstacle"),
        ("west-canopy-footings",footings,"foundation","base","obstacle"),
        ("west-canopy-luminaires",lights,"equipment","lamp",None),
        ("west-planters",beds,"site","base","obstacle"),
    ]:
        obj,points=rig.add(f"SITE-{name}",geom,role,mat,layer=rig.site,src=ENTRY_SOURCE,state="photo_estimated",walk=walk_role)
        if name in ("west-canopy","west-approach-decks"):
            rig.add_checks(obj,points,[0])
    trail=lambda stations:[(x,entry,z) for y,x,z in stations]
    path=[*site["approach_local"],*trail(low_steps),(apron_end-.19,entry,grade),*trail(first),
          (upper_end+.28,entry,level),(back+.50,entry,level),(*xy(640,631),level),
          (*xy(640,465),level),(*xy(586,465),level),(*xy(586,307),level),(*MAIN_LINK,level)]
    ramp=lambda x0,x1,y,z0,z1:[(x0+(x1-x0)*k/12,y,z0+(z1-z0)*k/12) for k in range(13)]
    paths=[("west_lower",ramp(u(220),near+1.37,lower_ramp_v,lower_floor,grade)),
           ("west_upper",ramp(ramp_start,ramp_end,ramp_v,grade,level))]
    return path,paths


def stair(rig,level,z0,z1,key):
    bounds,entry,reverse=STAIRS[key]
    a,b,c,d=bounds
    rotated = key == "court_link"
    if rotated:
        a,b,c,d=b,a,d,c
    mirror=reverse ^ rotated
    def to_world(point):
        x,y,z=point
        if reverse:
            y=b+d-y
        return (y,x,z) if rotated else (x,y,z)

    flights,nose,rail,rail_shoes,landing=(Geometry() for _ in range(5))
    margin=.12
    middle=(a+c)/2
    u0,u1,u2,u3=a+margin,middle-.164,middle+.164,c-margin
    south=b+1.23
    north=d-1.13
    zhalf=(z0+z1)/2
    bottom=treads(flights,nose,u0,u1,south,north,z0,zhalf,10)
    upper=treads(flights,nose,u2,u3,north,south,zhalf,z1,10)
    landing.box(a+.01,c-.01,b-.10,south+.022,z0-.29,z0)
    landing.box(a+.01,c-.01,b-.10,south+.022,z1-.29,z1)
    landing.box(a+.012,c-.012,north-.014,d+.022,zhalf-.24,zhalf)
    for x,f0,f1,lo,hi in ((u0+.067,south+.08,north-.11,z0+(zhalf-z0)/10,zhalf),
                           (u1-.061,south+.08,north-.11,z0+(zhalf-z0)/10,zhalf),
                           (u2+.059,north-.06,south+.09,zhalf+(z1-zhalf)/10,z1),
                           (u3-.066,north-.06,south+.09,zhalf+(z1-zhalf)/10,z1)):
        railing(rail,rail_shoes,x,f0,f1,lo,hi,top=.91,pitch=.74,infill=1)
    for name,geom,role,mat,walk in (("steps",flights,"stair","floor","support"),
       ("landing",landing,"stair","floor","support"),("nosings",nose,"trim","stone",None),
       ("rails",rail,"rail","steel","obstacle"),("fixings",rail_shoes,"hardware","steel",None)):
        final=Geometry()
        final.add_mirrored(geom,to_world,mirror=mirror)
        rig.create(f"L{level}-{key}-stair-{name}",final,role,mat,walk=walk,src=[SOURCE_PLAN,"389-DESIGN"])
    if key != "main":
        return []
    ax,bx=(u0+u1)/2,(u2+u3)/2
    station=v(307)
    points=[(*MAIN_LINK,z0),(c-.06,station,z0),(ax,station,z0),(ax,south-.14,z0),*bottom,
            (ax,north+.61,zhalf),(bx,north+.61,zhalf),*upper,
            (bx,south-.14,z1),(bx,station,z1),(c-.06,station,z1),(*MAIN_LINK,z1)]
    return points
