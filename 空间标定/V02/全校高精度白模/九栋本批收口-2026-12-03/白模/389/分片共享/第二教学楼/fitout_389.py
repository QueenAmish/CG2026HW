"""Seminar, meeting, utility, and ceiling fit-out for the second teaching building."""

from math import ceil, cos, pi, sin

from office301_389 import office_301
from forms_389 import Fittings, rounded
from teaching_389 import console, lecture_hall, microphone, screen, seat, teaching_rows, teaching_wall, writing_bench


def seminar(parts,count,code):
    room = parts.room
    cols = 3 if count == 36 else 4
    chairs = count//(cols*2)
    left, right = room.lo+1.99, room.hi-.39
    group_width = (right-left)/cols
    tops = parts.part("table-top", "desk_surface")
    legs = parts.part("table-bases", "steel")
    outlet = parts.part("group-table-outlets", "metal", "equipment")
    for row in range(2):
        v = (1.88 if row == 0 else room.depth-1.76)
        for col in range(cols):
            u = left+(col+.5)*group_width
            radius=min(.537,group_width*.237)
            # The screen end is straight. The discussion end has a semicircular edge.
            outline=[(u+radius,v+.68),(u-radius,v+.68)]
            outline.extend((u+radius*cos(pi+k*pi/12),v-.18+radius*sin(pi+k*pi/12)) for k in range(13))
            tops.slab(outline,.727,.775)
            legs.slab(rounded(u,v+.06,radius*1.45,.73,.07),.00,.032)
            legs.slab(rounded(u,v+.09,.33,.60,.070),.029,.726)
            legs.box(u-.18,u+.18,v+.425,v+.652,.654,.75)
            legs.box(u-.093,u+.093,v+.64,v+.738,.381,1.38)
            for x in (u-.41,u+.41):
                legs.pipe((x,v+.61,1.18),(x,v+.61,1.54),.016,12)
            legs.pipe((u-.41,v+.61,1.54),(u+.41,v+.61,1.54),.016,12)
            screen(parts,u,v+.603,.813,min(.91,radius*1.86),.561,"group-screens")
            outlet.slab(rounded(u,v+.04,.175,.081,.017),.776,.797)
            outlet.box(u-.204,u+.129,v-.16,v-.077,.776,.792)
            side = min(radius+.31,group_width*.5-.256)
            if chairs==6:
                stations=[(-side,-.26,-pi/2),(-side,.30,-pi/2),(side,-.26,pi/2),(side,.30,pi/2),
                          (-.275,-.88,-.33),(.275,-.88,.33)]
            else:
                stations=[(-side,-.25,-pi/2),(-side,.31,-pi/2),(side,-.25,pi/2),(side,.31,pi/2),(0.,-.88,0.)]
            for du,dv,phi in stations:
                seat(parts,u+du,v+dv,style="seminar",turn=phi)
    if code == "213":
        x, d = room.lo+.115, room.depth
        panel = parts.part("wall-interactive-panel", "screen", "equipment")
        carrier = parts.part("wall-interactive-carrier", "steel", "equipment")
        carrier.box(x,x+.082,1.36,d-.72,.96,2.59)
        panel.box(x+.079,x+.106,1.42,d-.79,1.015,2.533)
        for y in (1.38, d-.74):
            carrier.box(x+.098,x+.126,y-.023,y+.023,.974,2.577)
        console(parts,room.lo+1.08,d-.675)
    else:
        console(parts,room.lo+.91,room.depth-.73)
        teaching_wall(parts,"interactive")
    return count


def cabinet(parts,u0,u1,v,z=.03,tall=1.24,glazed=False):
    body=parts.part("cabinet-carcass", "desk_surface")
    fronts=parts.part("cabinet-fronts", "door")
    pulls=parts.part("cabinet-pulls", "steel", "hardware")
    glass=parts.part("cabinet-glazing", "pane", "window")
    w = u1-u0
    for x in (u0+.05,u1-.05):
        for y in (v-.15,v+.14):
            pulls.pipe((x,y,0.),(x,y,z+.024),.023,10)
    for x in (u0,u1-.034):
        body.box(x,x+.034,v-.204,v+.205,z,z+tall)
    for h in (z,z+tall*.39,z+tall*.68,z+tall-.033):
        body.box(u0+.034,u1-.034,v-.197,v+.188,h,h+.033)
    body.box(u0+.028,u1-.029,v+.189,v+.206,z,z+tall)
    divisions=max(2,round(w/.59))
    for i in range(divisions):
        x=u0+i*w/divisions+.018
        q=u0+(i+1)*w/divisions-.018
        if i>0:
            body.box(x-.032,x-.004,v-.176,v+.187,z+.036,z+tall-.035)
        if glazed:
            for h in (.041,tall-.08):
                fronts.box(x,q,v-.242,v-.202,z+h,z+h+.037)
            for xx in (x,q-.04):
                fronts.box(xx,xx+.04,v-.242,v-.202,z+.078,z+tall-.08)
            glass.box(x+.040,q-.040,v-.223,v-.211,z+.078,z+tall-.080)
        else:
            fronts.slab(rounded((x+q)/2,v-.220,q-x,.035,.009),z+.036,z+tall-.037)
        pulls.pipe((q-.119,v-.268,z+.58*tall),(q-.045,v-.268,z+.58*tall),.010,10)
        for xx in (q-.119,q-.045):
            pulls.pipe((xx,v-.268,z+.58*tall),(xx,v-.230,z+.58*tall),.008,8)


def meeting(parts,count,code):
    room=parts.room
    top=parts.part("table-top", "desk_surface")
    bases=parts.part("table-bases", "steel")
    tray=parts.part("meeting-cable-tray", "board", "equipment")
    audio=parts.part("meeting-microphones", "screen", "equipment")
    sourced = code in {"405", "506"}
    l,r=room.lo+1.79,room.hi-1.58
    if sourced:
        center=(room.lo+room.hi)*.5
        half=min(5.43,(room.width-4.12)*.5)
        l,r=center-half,center+half
    span=r-l
    v=room.depth*.56
    u=(l+r)/2
    table_depth=min(1.86,room.depth*.31)
    # Two laminated leaves enclose a central connection trough.
    for sign in (-1,1):
        top.slab(rounded(u,v+sign*table_depth*.247,span,table_depth*.49,.159),.713,.769)
    tray.slab(rounded(u,v,span-.29,.203,.078),.765,.780)
    for k in range(max(3,int(span/2.02))):
        x=l+.38+(span-.76)*(k+.5)/max(3,int(span/2.02))
        bases.slab(rounded(x,v,.342,table_depth*.65,.086),.0,.060)
        bases.slab(rounded(x,v,.23,table_depth*.51,.067),.045,.716)
        tray.box(x-.087,x+.086,v-.075,v+.076,.780,.794)
    per_side = {"405":12,"506":13}.get(code, min((count-2)//2,int((span-.23)/.59)))
    for j in range(per_side):
        x=l+(span/per_side)*(j+.5)
        for sign in (-1,1):
            seat(parts,x,v+sign*(table_depth*.5+.32),style="meeting",turn=pi if sign>0 else 0.)
            microphone(audio,x,v+sign*table_depth*.30,.769,sign)
    remainder=count-per_side*2
    if sourced:
        for j in range(remainder):
            side, n = j % 2, (remainder+1-(j%2))//2
            x = l+.31+(span-.55)*(j//2+.5)/n
            seat(parts,x,room.depth-.59 if side else .61,style="meeting",turn=pi if side else 0.)
    else:
        for j in range(remainder):
            x=l+.29+(span-.58)*(j+.5)/remainder
            seat(parts,x,room.depth-.57,style="meeting",turn=pi)
    wall=parts.part("meeting-projection", "interior", "equipment")
    case=parts.part("meeting-screen-casing", "steel", "equipment")
    reverse = code == "506"
    edge = room.lo+.159 if reverse else room.hi-.159
    normal = 1 if reverse else -1
    screen_width = min(3.82 if sourced else 3.41,room.depth*.62)
    mount_x = sorted((edge + normal*.114,edge - normal*.052))
    face_x = sorted((edge + normal*.164,edge + normal*.128))
    case.box(*mount_x,v-screen_width*.54,v+screen_width*.54,2.635,2.731)
    wall.box(*face_x,v-screen_width*.51,v+screen_width*.51,1.04,2.635)
    case.pipe((edge+normal*.174,v-screen_width*.51,1.04),(edge+normal*.174,v+screen_width*.51,1.04),.018,12)
    if sourced:
        podium=parts.part("meeting-lectern-carcass", "desk_surface", "equipment")
        px = room.lo+2.05 if reverse else room.hi-1.15
        py = room.depth-.93 if code == "405" else .96
        podium.slab(rounded(px,py,.72,.58,.047),.019,.072)
        podium.slab(rounded(px,py,.51,.44,.043),.070,.97)
        podium.slab(rounded(px,py,.79,.65,.040),.965,1.022)
        microphone(audio,px-.086,py+.093,1.022,-1 if reverse else 1)
        drape=parts.part("meeting-window-curtains","cloth","equipment")
        rail=parts.part("meeting-curtain-track","steel","equipment")
        y0=room.depth-.139
        rail.pipe((room.lo+.16,y0,2.99),(room.hi-.11,y0,2.99),.017,10)
        for x0 in (room.lo+.31,room.lo+room.width*.35,room.lo+room.width*.65,room.hi-.66):
            for i in range(14):
                x0_i=x0+i*.027
                a=y0+.041*cos(i*pi*.5)
                b=y0+.041*cos((i+1)*pi*.5)
                drape.slab([(x0_i,a-.008),(x0_i+.027,b-.008),(x0_i+.027,b+.008),(x0_i,a+.008)],.57,2.98)
        if code == "405":
            cabinet(parts,room.lo+.31,room.lo+3.87,room.depth-.39,tall=1.80,glazed=True)
        else:
            cabinet(parts,room.hi-3.09,room.hi-.45,room.depth-.34,tall=.89,glazed=False)
    else:
        console(parts,room.hi-.83,.736,height=1.01)
        cabinet(parts,room.lo+.43,room.lo+min(3.78,room.width*.37),room.depth-.32,tall=1.74,glazed=True)
    return count


def sanitary(parts):
    room=parts.room
    bowls=parts.part("wc-bowls", "ceramic", "equipment")
    tanks=parts.part("wc-cisterns", "ceramic", "equipment")
    basins=parts.part("washbasins", "ceramic", "equipment")
    counters=parts.part("vanity", "stone")
    plumbing=parts.part("plumbing", "steel", "equipment")
    dividers=parts.part("stall-partitions", "door", "wall")
    mirrors=parts.part("washroom-mirrors", "pane", "equipment")
    end=room.depth-.30
    for j in range(4):
        u=room.lo+2.16+(j+.5)*1.19
        dividers.box(u-.593,u-.564,end-1.27,end+.056,.159,1.945)
        dividers.box(u+.553,u+.586,end-1.27,end+.056,.159,1.945)
        dividers.box(u-.555,u-.514,end-1.263,end-.319,.166,1.870)
        for q in (-.579,.571):
            plumbing.pipe((u+q,end-1.19,0.),(u+q,end-1.19,.184),.024,10)
        tank_y=end-.07
        tanks.slab(rounded(u,tank_y,.34,.19,.049),.388,.761)
        bowls.bowl(u,end-.41,[(0.,.231,.304,.045),(.25,.287,.387,.048),(.397,.381,.523,-.023),
                             (.425,.386,.515,-.036),(.426,.291,.42,-.048),(.323,.164,.274,-.028),
                             (.244,.105,.161,.008)],steps=18)
        plumbing.pipe((u,tank_y,.761),(u,tank_y,.776),.018,12)
    for j in range(3):
        u=room.hi-.84-j*.827
        v=end-.241
        basins.bowl(u,v,[(.719,.430,.337,0),(.806,.529,.411,0),(.855,.558,.429,0),
                         (.855,.470,.352,0),(.810,.409,.306,0),(.758,.225,.175,0)],steps=20)
        for x in (u-.317,u+.281):
            counters.box(x,x+.037,v-.207,v+.220,.234,.856)
        counters.box(u-.28,u+.28,v+.209,v+.273,.792,.856)
        counters.box(u-.28,u+.28,v-.239,v-.202,.792,.826)
        mirrors.slab(rounded(u,v+.249,.564,.026,.009),1.133,1.869)
        for a,b in (((u,v+.185,.854),(u,v+.185,.990)),((u,v+.185,.990),(u,v+.065,1.01)),
                    ((u,v+.065,1.01),(u,v+.041,.968))):
            plumbing.pipe(a,b,.013,12)
    for i in range(3):
        x=room.lo+2.29+i*.25
        plumbing.pipe((x,end-.32,.802),(x,end+.099,.802),.012,10)


def ordinary(parts, kind):
    room=parts.room
    if kind=="toilet":
        sanitary(parts)
        return
    if kind=="equipment":
        for i in range(min(5,max(2,int((room.width-2)/1.41)))):
            u=room.lo+2.14+i*.96
            v=room.depth-.75
            cabinet(parts,u,u+.72,v,tall=1.99)
            racks=parts.part("mechanical-racks", "metal", "equipment")
            for z in (.32,.69,1.06,1.39,1.63):
                racks.box(u+.075,u+.638,v-.253,v-.234,z,z+.058)
                for j in range(6):
                    x=u+.14+j*.082
                    racks.pipe((x,v-.261,z+.024),(x,v-.239,z+.024),.008,8)
        return
    if kind=="foyer":
        bench(parts,room.lo+4.64,room.depth-.52)
        cabinet(parts,room.lo+8.10,room.lo+10.80,room.depth-.37,tall=.76)
        return
    n=min(5,max(1,int((room.width-2.35)/1.62)))
    for i in range(n):
        u=room.lo+2.13+(i+.5)*1.53
        v=room.depth-.88
        writing_bench(parts,u,v,1.29)
        seat(parts,u,v-.57,style="office")
        monitor=parts.part("desktop-computers", "screen", "equipment")
        monitor.slab(rounded(u+.235,v+.03,.272,.245,.037),.745,.774)
        monitor.pipe((u+.235,v+.037,.772),(u+.235,v+.087,1.020),.024,12)
        monitor.box(u-.007,u+.483,v+.063,v+.123,.954,1.272)
        if kind=="lab":
            instruments=parts.part("bench-instruments", "metal", "equipment")
            instruments.slab(rounded(u-.341,v+.078,.34,.28,.026),.745,1.05)
            instruments.box(u-.461,u-.278,v-.078,v-.062,.854,.973)
            for factor in (-1,1):
                instruments.pipe((u-.237,v-.080,.839+factor*.046),(u-.237,v-.102,.839+factor*.046),.020,12)
    if kind == "property":
        counter=parts.part("reception-counter", "stone")
        frame=parts.part("reception-panels", "desk_surface")
        x=room.lo+3.10
        counter.slab(rounded(x,1.41,2.12,.57,.080),1.025,1.094)
        frame.slab(rounded(x,1.41,1.96,.43,.042),.008,1.025)
        frame.box(x-.91,x+.90,1.156,1.192,.149,.995)
    ends = ((room.lo+.24,room.door-.77),(room.door+.77,room.hi-.34))
    a,b = max(ends,key=lambda span:span[1]-span[0])
    if b-a>1.00:
        cabinet(parts,a,min(b,a+2.62),.48,tall=.82)


def bench(parts,u,v):
    trim=parts.part("bench-bases", "steel")
    body=parts.part("bench-seats", "desk_surface")
    body.slab(rounded(u,v,1.64,.48,.099),.415,.477)
    for xi in (u-.59,u+.59):
        trim.slab(rounded(xi,v,.106,.419,.029),0.,.039)
        trim.pipe((xi,v,.015),(xi,v,.429),.039,12)
    for k in range(3):
        trim.pipe((u-.79,v-.17+k*.16,.409),(u+.79,v-.17+k*.16,.409),.014,8)


def room_ceiling(parts, kind, h):
    room=parts.room
    beams=parts.part("ceiling-beams", "interior", "ceiling", None)
    mount=parts.part("ceiling-mounts", "steel", "ceiling", None)
    diffuser=parts.part("light-diffusers", "lamp", "ceiling", None)
    hvac=parts.part("ceiling-air", "metal", "ceiling", None)
    d=room.depth
    quiet=kind in {"lecture","meeting","drawing","toilet"}
    if kind == "lecture_tiered":
        # Same-room reverse and forward photographs show transverse soffits.
        fittings = parts.part("downlight-lenses", "lamp", "ceiling", None)
        projector_bodies = parts.part("suspended-projectors", "interior", "equipment", None)
        projector_lenses = parts.part("projector-lenses", "screen", "equipment", None)
        projector_mounts = parts.part("projector-mounts", "steel", "ceiling", None)
        left, right = room.lo+.047, room.hi-.047
        field = h-.123
        soffit = h-.273
        beams.box(left, right, .049, d-.052, field, h)
        # Normalize repeat spacing to the room because the photo has no ceiling dimension.
        lamp_counts = (6, 6, 7, 6, 7, 6, 6, 6)
        field_length = (d-1.24)/len(lamp_counts)
        for row, count in enumerate(lamp_counts):
            edge = .63+row*field_length
            center = edge+field_length*.53
            beams.box(left, right, edge-.145, edge+.115, soffit, field+.003)
            diffuser.box(left+.06, right-.06, edge+.113, edge+.159,
                         soffit+.022, soffit+.046)
            for i in range(count):
                u = left+(right-left)*(.092+.816*i/(count-1))
                mount.pipe((u,center,field-.019),(u,center,field+.012),.067,18)
                fittings.pipe((u,center,field-.027),(u,center,field-.016),.055,18)
        projector_y = .63+(len(lamp_counts)-1)*field_length+.30
        for u_fraction in (.366, .634):
            u = room.lo+room.width*u_fraction
            z = field-.448
            projector_bodies.slab(rounded(u,projector_y,.425,.317,.026),z,z+.119)
            projector_mounts.pipe((u,projector_y,z+.117),(u,projector_y,field+.013),.017,12)
            projector_mounts.box(u-.052,u+.052,projector_y-.055,projector_y+.055,z+.111,z+.133)
            projector_lenses.pipe((u-.089,projector_y+.133,z+.056),
                                  (u-.089,projector_y+.178,z+.056),.039,18)
    elif quiet:
        for row in range(4 if kind != "toilet" else 2):
            y0 = .12 + row*(d-.23)/(4 if kind!="toilet" else 2)
            step = (d-.23)/(4 if kind!="toilet" else 2)
            low=h-(.15 if row%2 else .23)
            beams.box(room.lo+.089,room.hi-.090,y0,y0+step-.027,low,h)
            for i in range(6 if room.width>11 else 4):
                n=6 if room.width>11 else 4
                u=room.lo+(i+.54)*room.width/n
                v=y0+step*.53
                lenses=parts.part("downlight-lenses", "lamp", "ceiling", None)
                mount.pipe((u,v,low-.020),(u,v,low+.015),.064,16)
                lenses.pipe((u,v,low-.026),(u,v,low-.019),.052,16)
    else:
        n=3 if room.width>9. else 2
        for i in range(n):
            u=room.lo+(i+.55)*room.width/n
            beams.box(u-.17,u+.17,.10,d-.13,h-.21,h)
            for v in (d*.265,d*.725):
                for shift in (-.47,.47):
                    mount.pipe((u+.27,v+shift,h-.01),(u+.27,v+shift,h-.260),.009,8)
                mount.slab(rounded(u+.27,v,.109,1.290,.031),h-.291,h-.242)
                diffuser.slab(rounded(u+.27,v,.080,1.219,.025),h-.298,h-.289)
        for v in (.375,d-.42):
            mount.pipe((room.lo+.13,v,h-.17),(room.hi-.151,v,h-.17),.023,12)
            for u in (room.lo+1.36,room.hi-1.37):
                mount.pipe((u,v,h),(u,v,h-.186),.009,8)
    y = d*.52
    x = room.lo+room.width*.61
    hvac.slab(rounded(x,y,.78,.78,.063),h-.261,h-.068)
    for dx in (-.277,.277):
        for dy in (-.277,.277):
            mount.pipe((x+dx,y+dy,h-.100),(x+dx,y+dy,h+.004),.011,8)
    for k in range(9):
        q = y-.282+k*.073
        mount.box(x-.28,x+.28,q,q+.019,h-.277,h-.258)


def furnish(rig,room,z,key,kind,count,source,headroom):
    parts=Fittings(room,z)
    placed=0
    if kind in {"classroom","drawing"}:
        placed=teaching_rows(parts,count,kind=="drawing")
    elif kind in {"lecture","lecture_tiered"}:
        placed=lecture_hall(parts,count,kind=="lecture_tiered")
    elif kind == "seminar":
        placed=seminar(parts,count,key.split("-")[-1])
    elif kind == "meeting":
        placed=meeting(parts,count,key.split("-")[-1])
    elif key == "L3-301":
        placed=office_301(parts)
    else:
        ordinary(parts,kind)
    room_ceiling(parts,kind,headroom)
    return placed,parts.save(rig,key,source)
