"""Editable dormitory furnishings shared by the two individually laid-out buildings."""

import math

from white_mesh import Geometry


def loft_set(variant):
    """Return four separate meshes for the furniture around one sleeping place."""
    bed,desk,cabinet,chair = Geometry(),Geometry(),Geometry(),Geometry()
    top = 1.78 if variant == "173 millwork" else 1.84
    for x in (.06,.91):
        for y in (.06,1.93):
            bed.tube((x,y,.008),(x,y,top+.32),.023)
            bed.tube((x,y,0.),(x,y,.013),.030)
    bed.chamfer_box(.030,.940,.035,1.970,top-.116,top-.045)
    bed.chamfer_box(.061,.899,.070,1.934,top-.045,top+.105,.045)
    bed.chamfer_box(.135,.813,.110,.500,top+.105,top+.178,.031)
    for y in (.07,1.91):
        for z in (top+.22,top+.34):
            bed.tube((.057,y,z),(.913,y,z),.017)
    for z in (top+.24,top+.34):
        bed.tube((.91,.58,z),(.91,1.92,z),.016)
    for y in (.59,1.23,1.91):
        bed.tube((.91,y,top-.04),(.91,y,top+.34),.013)
    for y in (.18,.52):
        bed.tube((.945,y,.025),(.945,y,top+.10),.021)
    for i in range(1,7):
        z=i*top/7.
        bed.tube((.944,.18,z),(.944,.52,z),.016)
    for y in (.21,.50,1.03,1.52,1.83):
        bed.box(.07,.90,y,y+.027,top-.137,top-.116)
    # Desk and shelves remain separately edit-able below the loft platform.
    desk.chamfer_box(.10,.867,.618,1.904,.735,.768,.019)
    desk.box(.10,.152,.622,1.898,.045,1.615)
    for y in (.629,1.845):
        desk.box(.153,.194,y,y+.035,.03,1.615)
        desk.box(.196,.851,y,y+.040,.045,.738)
        for x in (.164,.801):
            desk.chamfer_box(x,x+.061,y-.011,y+.054,0.,.056,.007)
    for z in (1.27,1.60):
        desk.chamfer_box(.15,.537,.665,1.869,z,z+.028,.016)
    for i in range(6):
        w=.042 + (i%3)*.009
        y = .76 + i*.069
        desk.box(.20,.384,y,y+w,1.298,1.44+(i%4)*.032)
    # Drawer, grommet and task light.
    desk.box(.655,.857,1.494,1.896,.597,.727)
    desk.tube((.861,1.580,.657),(.861,1.746,.657),.011)
    desk.tube((.310,1.756,.770),(.310,1.756,.858),.067,12,.037)
    desk.tube((.310,1.756,.858),(.397,1.752,1.129),.010)
    desk.tube((.385,1.752,1.129),(.536,1.752,1.191),.009)
    desk.chamfer_box(.471,.641,1.710,1.800,1.165,1.198)
    cabinet.chamfer_box(.105,.87,.091,.574,.051,1.641,.012)
    cabinet.chamfer_box(.873,.902,.108,.555,.088,1.605,.009)
    cabinet.tube((.918,.478,.72),(.918,.478,.909),.012)
    cabinet.box(.12,.835,.109,.556,0.,.051)
    chair.chamfer_box(.960,1.371,.963,1.384,.433,.474,.037)
    for x in (1.00,1.34):
        for y in (1.002,1.344):
            chair.tube((x,y,.013),(x,y,.436),.018)
            chair.tube((x,y,0.),(x,y,.022),.024)
    for y in (1.002,1.344):
        chair.tube((1.35,y,.429),(1.39,y,.830),.018)
    chair.chamfer_box(1.361,1.419,.976,1.367,.627,.819,.032)
    return [(bed,"bed","bed"),(desk,"desk","furniture"),
            (cabinet,"wardrobe","furniture"),(chair,"chair","furniture")]


def mirror_pos(geometry, x,y,z, sign):
    dest=Geometry()
    dest.add_mirrored(geometry, lambda p:(x + sign*p[0],y+p[1],z+p[2]), sign<0)
    return dest


def room_record(records, level, key, label, use, items, *, state="inferred", **fields):
    records.append({"id":key, "level":level, "name":label, "use":use, "state":state,
                    "fixture_ids":items, **fields})


def suites_furnish(builder, bed_templates, key, left, right, balcony_v, c, z, ceiling, count):
    n_left = 2 if count==4 else 3
    items = []
    for sign,num,x in [(1,n_left,left+.158),(-1,count-n_left,right-.158)]:
        for ordinal in range(num):
            v = balcony_v + .358 + 2.025*ordinal
            slot = ordinal + (1 if sign==1 else n_left+1)
            state = "photo_estimated"
            for asset,kind,mat in bed_templates:
                asset_id=f"{key}-{kind}-{slot}"
                geom=mirror_pos(asset,x,v,z,sign)
                builder.create(asset_id,geom,"furniture",mat,state=state,
                               src=[builder.tag+"-FIT",builder.tag+"-ROOM"],
                               walk="obstacle",room=key,fixture=kind,bed_slot=slot)
                items.append(asset_id)
    x=(left+right)/2.
    vent, fan = Geometry(), Geometry()
    vent.chamfer_box(right-1.04,right-.18,balcony_v+.228,balcony_v+.453,z+2.42,z+2.74,.026)
    for i in range(6):
        y = balcony_v+.456
        vent.box(right-.996,right-.223,y,y+.009,z+2.467+i*.022,z+2.477+i*.022)
    vent.tube((right-.24,balcony_v+.235,z+2.42),(right-.24,balcony_v+.235,z+2.25),.013)
    fan.tube((x,(c+balcony_v)/2.,z+2.52),(x,(c+balcony_v)/2.,ceiling),.021)
    y=(c+balcony_v)/2.
    fan.tube((x,y,ceiling-.021),(x,y,ceiling),.057,12)
    fan.tube((x,y,z+2.47),(x,y,z+2.56),.115,16)
    for i in range(3):
        a = i*2*math.pi/3.
        outline = [(x+u*math.cos(a)-v*math.sin(a),y+u*math.sin(a)+v*math.cos(a))
                   for u,v in ((.08,-.052),(.488,-.092),(.562,.012),(.504,.095),(.08,.052))]
        fan.prism(outline,z+2.507,z+2.527)
    sockets=Geometry()
    for x0 in (left+.075,right-.088):
        sockets.box(x0,x0+.012,balcony_v+1.30,balcony_v+1.46,z+.872,z+.956)
    for asset, kind, mat in [(vent,"air_conditioner","ceramic"),(fan,"fan","metal"),(sockets,"utility_outlets","ceramic")]:
        fixture_id=key+"-"+kind
        builder.create(fixture_id,asset,"equipment",mat,state="documented",
                       src=[builder.tag+"-FIT"],room=key,fixture=kind)
        items.append(fixture_id)
    return items


def bathroom_furnish(builder, key, inner, right, c,z):
    assets=[]
    vanity=Geometry()
    vanity.chamfer_box(right-.69,right-.18,c-1.71,c-1.08,z+.76,z+.86,.048)
    vanity.chamfer_box(right-.651,right-.210,c-1.68,c-1.11,z+.385,z+.76,.032)
    vanity.box(right-.212,right-.063,c-1.675,c-1.124,z+.615,z+.752)
    vanity.tube((right-.39,c-1.14,z+.857),(right-.39,c-1.14,z+.974),.018)
    vanity.tube((right-.39,c-1.14,z+.974),(right-.39,c-1.27,z+.974),.013)
    vanity.box(right-.18,right-.167,c-1.73,c-1.10,z+1.07,z+1.64)
    assets.append((vanity,"wash_basin","ceramic"))
    toilet=Geometry()
    tx = right-.42
    ty = c-.478
    toilet.chamfer_box(tx-.224,tx+.224,ty-.191,ty+.100,z,z+.302,.05)
    toilet.tube((tx,ty-.09,z+.295),(tx,ty-.09,z+.437),.20,16,.226)
    toilet.chamfer_box(tx-.20,tx+.20,ty+.021,ty+.285,z+.256,z+.735,.045)
    toilet.tube((tx,ty+.17,z+.734),(tx,ty+.17,z+.753),.035,12)
    assets.append((toilet,"toilet","ceramic"))
    shower=Geometry()
    x = inner+.24
    shower.tube((x,c-1.785,z+1.12),(x,c-1.785,z+2.14),.013)
    shower.tube((x,c-1.785,z+2.14),(x,c-1.542,z+2.17),.013)
    shower.tube((x,c-1.542,z+2.145),(x,c-1.542,z+2.17),.058,16)
    shower.box(x-.09,x+.10,c-1.812,c-1.768,z+.975,z+1.055)
    shower.box(x-.073,x+.073,c-1.58,c-1.427,z+.001,z+.011)
    assets.append((shower,"shower_and_drain","metal"))
    ids=[]
    for g,k,mat in assets:
        item=key+"-"+k
        builder.create(item,g,"equipment",mat,state="documented",src=[builder.tag+"-FIT"],
                       room=key,walk="obstacle" if k!="shower_and_drain" else None,fixture=k)
        ids.append(item)
    return ids


def balcony_furnish(builder, key,left,right,b,z, style):
    g = Geometry()
    length = right-left
    if style == "panel":
        g.box(left+.107,right-.107,.014,.148,z+.017,z+.510)
        g.chamfer_box(left+.103,right-.103,.007,.173,z+.502,z+.565,.011)
    else:
        g.box(left+.115,right-.115,.024,.103,z+.015,z+.246)
        g.tube((left+.128,.065,z+.59),(right-.128,.065,z+.59),.012)
    for i in range(10):
        x = left+.145+(length-.29)*i/9
        g.tube((x,.072,z+(.54 if style=="panel" else .208)),(x,.072,z+1.084),.015 if i%3==0 else .011,8)
    g.tube((left+.087,.072,z+1.093),(right-.087,.072,z+1.093),.029,12)
    railing=key+"-rail"
    builder.create(railing,g,"railing","metal",state="inferred",src=[builder.tag+"-ROOF",builder.tag+"-DESIGN"],
                   room=key,walk="obstacle",fixture="balcony_rail")
    equipment=Geometry()
    equipment.chamfer_box(right-.887,right-.22,b-.395,b-.182,z+.095,z+.747,.027)
    for x in (right-.838,right-.358):
        equipment.chamfer_box(x,x+.082,b-.409,b-.156,z,z+.107,.016)
    ax, ay = right-.541,b-.404
    equipment.tube((ax,ay,z+.42),(ax,ay-.013,z+.42),.211,20,.211)
    equipment.tube((ax,ay-.014,z+.42),(ax,ay-.024,z+.42),.155,20,.155)
    equipment.tube((left+.334,.43,z+2.381),(right-.34,.43,z+2.381),.015)
    for x in (left+.345,right-.348):
        equipment.tube((x,.43,z+2.384),(x,.43,z+2.71),.013)
    key2=key+"-condensing-unit-and-drying-rod"
    builder.create(key2,equipment,"equipment","structure",state="inferred",src=[builder.tag+"-FIT",builder.tag+"-DESIGN"],
                   room=key,walk="obstacle",fixture="balcony_services")
    return [railing,key2]


def service_room(builder, key,left,right,b,c,z, use):
    fixtures=[]
    if use=="reception":
        desk=Geometry()
        desk.chamfer_box(left+.29,left+1.03,(b+c)/2.-.94,(b+c)/2.+.95,z,z+1.08,.055)
        desk.box(left+1.03,left+1.20,(b+c)/2.-.93,(b+c)/2.+.94,z+.76,z+.819)
        for i in range(3):
            q=(b+c)/2.-.82+i*.60
            desk.box(left+1.205,left+1.218,q,q+.4,z+.49,z+.515)
        desk.box(left+.48,left+.86,(b+c)/2.-.45,(b+c)/2.-.14,z+1.079,z+1.102)
        desk.chamfer_box(left+.45,left+.498,(b+c)/2.-.56,(b+c)/2.-.035,z+1.101,z+1.43,.016)
        seat=Geometry()
        for i in range(3):
            y=b+.57+i*.65
            seat.chamfer_box(right-.71,right-.18,y,y+.59,z+.42,z+.49,.041)
            seat.chamfer_box(right-.24,right-.18,y,y+.59,z+.490,z+.835,.026)
            for xx in (right-.66,right-.23):
                seat.tube((xx,y+.075,z),(xx,y+.075,z+.425),.025)
                seat.tube((xx,y+.522,z),(xx,y+.522,z+.425),.025)
        for a,k in [(desk,"reception_desk"),(seat,"waiting_seats")]:
            ident=key+"-"+k
            builder.create(ident,a,"furniture","furniture",walk="obstacle",room=key,fixture=k)
            fixtures.append(ident)
    else:
        a=Geometry()
        for y in (b+.52,b+1.88):
            a.chamfer_box(left+.18,left+.94,y,y+1.19,z,z+.836,.016)
            a.chamfer_box(left+.18,left+.945,y,y+1.19,z+.837,z+.878,.012)
            a.tube((left+.50,y+.59,z+.879),(left+.50,y+.59,z+.894),.259,16)
            a.chamfer_box(left+.639,left+.869,y+.901,y+1.13,z+.879,z+.932,.014)
        for y in (b+.67,b+3.09):
            a.box(right-.72,right-.16,y,y+1.51,z,z+1.74)
            for r in range(3):
                yy=y+.22+r*.52
                a.tube((right-.73,yy,z+.96),(right-.73,yy,z+1.112),.009)
        basin=Geometry()
        basin.chamfer_box(left+.175,left+.831,c-1.59,c-.58,z,z+.925,.019)
        basin.tube((left+.20,c-1.12,z+.925),(left+.20,c-1.12,z+1.176),.018)
        basin.tube((left+.20,c-1.12,z+1.176),(left+.52,c-1.12,z+1.171),.014)
        for a,k in [(a,"laundry_and_storage"),(basin,"service_sink")]:
            ident=key+"-"+k
            builder.create(ident,a,"equipment","structure",walk="obstacle",room=key,fixture=k)
            fixtures.append(ident)
    return fixtures
