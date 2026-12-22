"""Room-specific fitted teaching furniture modeled from the 389 photographs."""

from math import ceil, cos, pi, sin

from forms_389 import FACE_SIDES, rounded


def multi_ring(geom, outlines):
    count = len(outlines[0])
    faces = [tuple(reversed(range(count)))]
    for layer in range(len(outlines)-1):
        a, b = layer*count, (layer+1)*count
        faces += [(a+i,a+(i+1)%count,b+(i+1)%count,b+i) for i in range(count)]
    faces.append(tuple(range((len(outlines)-1)*count,len(outlines)*count)))
    geom.push([p for ring in outlines for p in ring], faces)


def seat(parts, u, v, level=0., style="classroom", turn=0.):
    soft = style in {"lecture", "lecture_106", "meeting", "office"}
    stool = style == "stool"
    w = .473 if soft else .418 if stool else .423
    d = .432 if soft else .343 if stool else .389
    height = .477 if soft else .459
    color = "upholstery" if soft else "desk_surface"
    pads = parts.part("seat-pads", color)
    backs = parts.part("seat-backs", color)
    chair_mount = parts.part("chair-mounts", "metal")
    chair_frame = parts.part("stool-frames" if stool else "chair-frames", "steel")
    arm = parts.part("armrests", "desk_surface")
    c, s = cos(turn), sin(turn)

    def pt(x,y,z):
        return (u+c*x-s*y,v+s*x+c*y,level+z)

    def tube(geo, a,b,r):
        geo.pipe(pt(*a),pt(*b),r,10)

    ring_rows = [(height-.062, .87, .86), (height-.042, 1.,1.), (height-.017,1.,1.), (height,.93,.92)]
    multi_ring(pads, [[pt(x,y,z) for x,y in rounded(0,0,w*wide,d*deep,.064 if soft else .031)]
                      for z,wide,deep in ring_rows])
    if not stool:
        rows = [(height+.071,.76,-d*.43,.052), (height+.130,.95,-d*.53,.077),
                (height+.303,1.,-d*.63,.071), (height+(.418 if soft else .310),.87,-d*.66,.047)]
        multi_ring(backs, [[pt(x,y,z) for x,y in rounded(0,y0,w*wide,thick,.027)]
                           for z,wide,y0,thick in rows])
    if style in {"lecture", "lecture_106"}:
        tube(chair_frame,(-.181,0,.421),(.181,0,.421),.021)
        for x in (-.171,.171):
            outline = [pt(a,b,0)[:2] for a,b in rounded(x,0,.107,.43,.032)]
            chair_mount.slab(outline,level,level+.030)
            tube(chair_frame,(x,0,.025),(x,-.017,.40),.032)
            tube(chair_frame,(x,-.019,.41),(x,-d*.55,.62),.022)
            tube(chair_frame,(x,-.178,.627),(x,.125,.627),.024)
            arm.slab([pt(a,b,0)[:2] for a,b in rounded(x,0,.065,.354,.023)],level+.636,level+.684)
            tube(chair_mount,(x,.14,.022),(x,.14,.040),.016)
            if style == "lecture_106":
                side = parts.part("106-upholstered-side-panels", "upholstery")
                multi_ring(side,[[pt(a,b,z) for a,b in rounded(x*(1.+off),-.009,.064,d*length,.023)]
                                 for z,off,length in ((.225,0.,.68),(.345,.053,.96),(.575,.104,1.02),(.636,.116,.89))])
    elif style == "office":
        tube(chair_frame,(0,0,.106),(0,.0,.422),.038)
        for i in range(5):
            a=2*pi*i/5
            x,y=.267*cos(a),.267*sin(a)
            tube(chair_frame,(0,0,.145),(x,y,.096),.022)
            tube(chair_frame,(x-.021,y,.048),(x+.021,y,.048),.046)
        for x in (-.188,.188):
            tube(chair_frame,(x,-.15,.416),(x,-.23,.681),.022)
            tube(chair_frame,(x,-.01,.395),(x,.01,.624),.022)
            arm.slab([pt(a,b,0)[:2] for a,b in rounded(x,.025,.054,.251,.024)],level+.625,level+.658)
    else:
        for x in (-1,1):
            side=.163*x
            for y in (-1,1):
                start=(side*1.21,y*d*.44,.015)
                end=(side,y*d*.39,height-.050)
                tube(chair_frame,start,end,.016 if not soft else .021)
                tube(chair_mount,(start[0],start[1],.0),start,.022)
            if not stool:
                tube(chair_frame,(side,-d*.33,height-.052),(side,-d*.61,height+.24),.016)
            if style in {"seminar","meeting"}:
                tube(chair_frame,(side,.05,.39),(side+.038*x,.099,.62),.016)
                arm.slab([pt(a,b,0)[:2] for a,b in rounded(side+.038*x,-.019,.058,.30,.022)],level+.613,level+.651)
        if stool:
            for dy in (-d*.33,d*.33):
                tube(chair_frame,(-.18,dy,.147),(.18,dy,.147),.013)
        else:
            tube(chair_frame,(-.168,-.025,height-.064),(.168,-.025,height-.064),.015)


def screen(parts, u, v, lower, w, height, suffix="display", hanging=None, front=-1):
    frame = parts.part(f"{suffix}-housings", "window", "equipment")
    panel = parts.part(suffix, "screen", "equipment")
    attach = parts.part(f"{suffix}-mount", "steel", "bracket")
    frame.slab(rounded(u,v,w,.088,.028),lower,lower+height)
    side = v + front*.049
    panel.box(u-w/2+.037,u+w/2-.037,side-.005,side+.005,lower+.041,lower+height-.033)
    if hanging is not None:
        attach.box(u-.14,u+.14,v-.016,v+.141,hanging-.047,hanging)
        attach.pipe((u,v+.062,hanging-.041),(u,v+.062,lower+height-.073),.034,12)
        attach.box(u-.21,u+.21,v+.034,v+.081,lower+height*.59,lower+height*.84)
    else:
        for d in (-w*.31,w*.31):
            attach.box(u+d-.03,u+d+.03,v+.030,v+.093,lower+.06,lower+height-.06)


def teaching_wall(parts, mode):
    room=parts.room
    d=room.depth
    center=(room.lo+room.hi)/2
    width=min(room.width*.65,5.35)
    a,b=center-width/2,center+width/2
    board=parts.part("writing-panels", "interior" if mode in {"interactive","lecture_interactive"} else "board", "equipment")
    track=parts.part("board-tracks", "steel", "equipment")
    backing=parts.part("board-carrier", "pilaster", "wall")
    if mode=="projection":
        frame=parts.part("projection-mast", "steel", "equipment")
        frame.slab(rounded(center,d-.115,width*.83,.155,.062),2.67,2.77)
        board.box(center-width*.394,center+width*.394,d-.174,d-.154,1.10,2.69)
        frame.pipe((center-width*.395,d-.168,1.09),(center+width*.395,d-.168,1.09),.015,12)
        return
    backing.box(a-.16,b+.16,d-.142,d-.048,.52,2.79)
    if mode == "lecture_interactive":
        panel_width=width*.40
        for l,r,h0,h1 in ((a+.04,a+width*.272,1.06,2.49),
                          (center-panel_width*.5,center+panel_width*.5,1.08,1.68),
                          (center-panel_width*.5,center+panel_width*.5,1.72,2.47),
                          (b-width*.273,b-.04,1.06,2.49)):
            board.box(l,r,d-.238,d-.176,h0,h1)
            for z0 in (h0,h1-.023):
                track.box(l-.012,r+.011,d-.248,d-.163,z0,z0+.025)
    elif mode=="interactive":
        for l,r in ((a+.045,a+width*.273),(a+width*.284,a+width*.718),(a+width*.73,b-.043)):
            board.box(l,r,d-.235,d-.176,1.12,2.40)
            for z in (1.114,2.397):
                track.box(l-.009,r+.009,d-.246,d-.162,z,z+.025)
    else:
        columns=3 if room.width>=9 else 2
        for i in range(columns):
            l=a+i*width/columns
            r=a+(i+1)*width/columns
            track.box(l-.018,l+.032,d-.249,d-.138,.92,2.24)
            for tier in range(2):
                low=.970+tier*.618+(i%2)*.083
                board.box(l+.037,r-.025,d-.267+.031*tier,d-.235+.031*tier,low,low+.592)
                track.box(l+.166,r-.14,d-.280+.035*tier,d-.260+.035*tier,low+.032,low+.066)
        track.box(b-.023,b+.029,d-.249,d-.138,.92,2.24)
        track.slab(rounded(center,d-.216,width+.08,.169,.023),.865,.913)
        track.slab(rounded(center,d-.21,width+.09,.127,.025),2.284,2.339)
        if mode=="sliding":
            rod=parts.part("projection-mast", "steel", "equipment")
            rod.slab(rounded(center,d-.287,width*.9,.125,.046),2.60,2.705)


def microphone(part, u, v, z, toward=1.):
    part.slab(rounded(u,v,.112,.153,.025),z,z+.028)
    part.pipe((u,v,z+.02),(u+.013,v+.034*toward,z+.123),.012,10)
    part.pipe((u+.013,v+.034*toward,z+.123),(u+.020,v+.11*toward,z+.162),.009,10)
    part.pipe((u+.020,v+.11*toward,z+.162),(u+.021,v+.155*toward,z+.181),.014,12)


def console(parts,u,v,z=0.,height=.95):
    shell=parts.part("lectern", "desk_surface", "equipment")
    feet=parts.part("lectern-lift", "steel", "equipment")
    tech=parts.part("lectern-controls", "screen", "equipment")
    shell.slab(rounded(u,v,1.31,.68,.062),z+height-.055,z+height)
    shell.box(u-.60,u+.60,v+.267,v+.290,z+height-.286,z+height-.056)
    for x in (-.47,.47):
        feet.slab(rounded(u+x,v,.137,.63,.032),z,z+.042)
        feet.box(u+x-.052,u+x+.052,v-.052,v+.052,z+.037,z+height-.242)
        feet.box(u+x-.036,u+x+.036,v-.035,v+.035,z+height-.255,z+height-.05)
    feet.box(u-.54,u+.54,v-.08,v+.085,z+height-.126,z+height-.055)
    tech.box(u-.36,u+.15,v-.237,v-.087,z+height+.002,z+height+.023)
    for j in range(4):
        feet.box(u-.336,u+.125,v-.223+j*.029,v-.216+j*.029,z+height+.023,z+height+.026)
    feet.slab(rounded(u-.20,v+.107,.25,.21,.034),z+height,z+height+.024)
    feet.pipe((u-.20,v+.107,z+height+.025),(u-.20,v+.114,z+height+.275),.024,12)
    tech.box(u-.47,u+.069,v+.107,v+.159,z+height+.151,z+height+.489)
    microphone(tech,u+.45,v+.091,z+height,-1)


def writing_bench(parts,u,v,w):
    top=parts.part("desks", "desk_surface")
    frame=parts.part("desk-frames", "steel")
    top.slab(rounded(u,v,w,.418,.024),.705,.745)
    top.box(u-w/2+.083,u+w/2-.083,v+.126,v+.148,.529,.701)
    frame.box(u-w/2+.04,u+w/2-.04,v-.021,v+.021,.672,.705)
    for x in (u-w/2+.091,u+w/2-.091):
        frame.slab(rounded(x,v,.100,.36,.021),0.,.025)
        frame.pipe((x,v+.11,.02),(x,v+.053,.70),.027,8)
        frame.pipe((x,v-.11,.12),(x,v+.061,.49),.018,8)
        for dv in (-.10,.13):
            frame.pipe((x,v+dv,.019),(x,v+dv,.034),.016,10)


def drafting_unit(parts,u,v,w,tilt):
    boards=parts.part("drawing-boards", "desk_surface")
    chassis=parts.part("drawing-frames", "steel")
    hinge=parts.part("drawing-hardware", "metal", "equipment")
    d=.57
    base=.752
    ramp=lambda x,y: base+(y-v+d/2)*tilt/d
    path=rounded(u,v,w,d,.024)
    boards.edge_slab(path,ramp,lambda x,y:ramp(x,y)+.036)
    for x in (u-w/2+.103,u+w/2-.103):
        chassis.slab(rounded(x,v,.103,.51,.028),0.,.028)
        chassis.box(x-.034,x+.034,v-.040,v+.040,.025,.547)
        hinge.box(x-.022,x+.021,v-.027,v+.026,.526,.742)
        hinge.pipe((x,v+.131,.68),(x,v+.223,ramp(x,v+.223)-.007),.020,10)
        hinge.pipe((x-.043,v-.23,.753),(x+.043,v-.23,.753),.019,12)
    chassis.box(u-w/2+.057,u+w/2-.057,v+.13,v+.151,.45,.697)
    chassis.box(u-w/2+.06,u+w/2-.06,v-.143,v+.134,.698,.722)
    x=u+w/2-.062
    hinge.pipe((x,v+.08,.568),(x+.048,v+.08,.568),.014,10)
    hinge.pipe((x+.045,v+.08,.568),(x+.045,v+.079,.646),.013,10)
    hinge.pipe((x+.045,v+.079,.646),(x+.081,v+.078,.646),.019,10)
    hinge.pipe((u-w/2+.026,v-.247,base+.058),(u+w/2-.025,v-.247,base+.058),.009,10)


def teaching_rows(parts,count,drawing=False):
    room=parts.room
    l,r = room.lo+1.93,room.hi-.50
    available = r-l
    if drawing:
        cols=6
        pitch=min(.99,(available-.99)/cols)
    else:
        cols=min(12,max(4,2*int((available-.84)/1.38)))
        pitch=min(.69,(available-.84)/cols)
    rows=ceil(count/cols)
    u0=l+(available-(cols*pitch+.85))*.5
    stride=(room.depth-2.04)/rows
    seats=0
    for i in range(rows):
        v=1.00+stride*(i+.5)
        for j in range(min(cols,count-seats)):
            u=u0+(j+.5)*pitch+(.85 if j>=cols//2 else 0.)
            if drawing:
                seat(parts,u,v-.212,style="stool")
                drafting_unit(parts,u,v+.264,pitch-.065,.04 if i%3==0 else .16 if j%2==0 else .22)
            else:
                seat(parts,u,v-.208)
                first_of_zone=j in (0,cols//2)
                if (j+(1 if j>=cols//2 and cols//2%2 else 0))%2 == 0 or first_of_zone:
                    available_in_bank = min(cols//2 if j<cols//2 else cols, count-seats+j)-j
                    if available_in_bank>=2:
                        writing_bench(parts,u+pitch/2,v+.235,2*pitch-.08)
                    else:
                        writing_bench(parts,u,v+.235,pitch-.065)
            seats+=1
    teaching_wall(parts,"sliding")
    d=room.depth
    console(parts,room.lo+1.40,d-.64)
    suffix="side-display"
    screen(parts,room.hi-.86,d-.59,1.88,min(1.61,room.width*.24),.84,suffix=suffix,hanging=3.27)
    panel=parts.part("recording-camera", "steel", "equipment")
    panel.pipe((room.lo+room.width*.56,.31,3.23),(room.lo+room.width*.56,.31,2.95),.025,12)
    panel.slab(rounded(room.lo+room.width*.56,.34,.128,.142,.034),2.86,2.95)
    return seats


def curtains(parts, auditorium=False):
    room=parts.room
    lining=parts.part("acoustic-curtains", "cloth", "equipment")
    track=parts.part("curtain-tracks", "steel", "equipment")
    for u in (room.lo+.167,room.hi-.168):
        top=3.055 if auditorium else 2.941
        track.pipe((u,.85,top+.014),(u,room.depth-.39,top+.014),.020,12)
        intervals = ((.88,room.depth*.25),(room.depth*.263,room.depth*.49),
                     (room.depth*.511,room.depth*.73),(room.depth*.744,room.depth-.42)) if auditorium else (
                     (1.06,room.depth*.45),(room.depth*.48,room.depth-.42))
        for a,b in intervals:
            n=ceil((b-a)/.079)
            wave=[(u+.052*cos(2*pi*i/4),a+i*(b-a)/(n*4)) for i in range(n*4+1)]
            for (x,y),(xx,yy) in zip(wave,wave[1:]):
                if yy-y>.0001:
                    lining.slab([(x-.008,y),(x+.008,y),(xx+.008,yy),(xx-.008,yy)],.115,top)


def tiered_hall(parts):
    room=parts.room
    d=room.depth
    tiers=parts.part("tiers", "floor", "floor", "support")
    nosing=parts.part("tier-nosings", "stone", "trim", None)
    stage=parts.part("front-platform", "desk_surface", "floor", "support")
    track=parts.part("seat-floor-tracks", "metal", "bracket")
    rear=2.11
    stride=(d-4.29)/12
    center=(room.lo+room.hi)*.5
    rise=.113
    for i in range(12):
        y=rear+i*stride
        z=(11-i)*rise
        if z>0:
            tiers.box(room.lo+.15,room.hi-.15,y,y+stride,0.,z)
            nosing.box(room.lo+.17,room.hi-.17,y+stride-.071,y+stride-.017,z+.001,z+.008)
        amount = 10 if i<11 else 7
        middle=tuple((center+(j-(amount-1)/2)*.544,0.) for j in range(amount))
        ends=tuple((center+sign*(room.width*.5-offset),-sign*.165)
                   for sign in (-1,1) for offset in (.70,1.29))
        for x,angle in (*middle,*ends):
            yy=y+stride*.525 + (.20 if angle else 0.)
            seat(parts,x,yy,z,style="lecture_106",turn=angle)
            track.slab(rounded(x,yy-.016,.43,.38,.031),z,z+.017)
    for x in (room.lo+2.65,room.hi-2.65):
        for k in range(8):
            a=.74+k*(rear-.74)/8
            b=.74+(k+1)*(rear-.74)/8
            top=11*rise*(k+1)/8
            tiers.box(x-.46,x+.46,a,b,0.,top)
            nosing.box(x-.435,x+.435,a+.022,min(a+.061,b),top+.001,top+.007)
    stage.slab(rounded(center,d-.69,min(8.18,room.width-.65),1.17,.12),0.,.146)
    teacher_x,teacher_y=center-2.81,d-.76
    console(parts,teacher_x,teacher_y,.146)
    cabinet=parts.part("teacher-console-front", "desk_surface", "equipment")
    cabinet.box(teacher_x-.35,teacher_x+.38,teacher_y+.24,teacher_y+.277,.365,1.03)
    teaching_wall(parts,"lecture_interactive")
    # The stage-facing photograph puts these relay displays beyond the projectors.
    for fraction in (.25, .75):
        x = room.lo+room.width*fraction
        screen(parts,x,d*.598,2.245,1.48,.81,"relay-screens",hanging=3.15)
    curtains(parts,auditorium=True)
    return 165


def lecture_hall(parts,count,tiered):
    if tiered:
        return tiered_hall(parts)
    room=parts.room
    d=room.depth
    tiers=parts.part("tiers", "floor", "floor", "support")
    nosing=parts.part("tier-nosings", "stone", "trim", None)
    stage=parts.part("front-platform", "desk_surface", "floor", "support")
    rails=parts.part("aisle-rails", "steel", "rail")
    rows=6 if tiered else 5
    rise=.137 if tiered else 0.
    stride=(d-2.16)/rows
    rear=1.035
    seat_pitch=.595
    n=ceil(count/rows)
    left=room.lo+2.72
    seats=0
    for i in range(rows):
        v=rear+i*stride
        height=(rows-i-1)*rise
        if height>0:
            tiers.box(left-.33,room.hi-.43,v,v+stride,0.,height)
            nosing.box(left-.33,room.hi-.43,v+stride-.068,v+stride-.013,height+.001,height+.010)
        amount=min(n,count-seats)
        track=parts.part("seat-floor-tracks", "metal", "bracket")
        for start,end in ((0,min(3,amount)),(3,min(n-3,amount)),(n-3,amount)):
            if start<end:
                first=left+(start+.5)*seat_pitch+(.89 if start>=3 else 0.)+(.89 if start>=n-3 else 0.)
                last=first+seat_pitch*(end-start-1)
                for dv in (-.146,.146):
                    track.slab(rounded((first+last)*.5,v+stride*.47+dv,last-first+.433,.083,.021),height,height+.017)
        for j in range(amount):
            u=left+(j+.5)*seat_pitch+(.89 if j>=3 else 0.)+(.89 if j>=n-3 else 0.)
            seat(parts,u,v+stride*.47,height,style="lecture_106" if tiered else "lecture")
            seats+=1
    if tiered:
        for j in range(rows-1):
            a=left-.33-(rows-1-j)*.207
            tiers.box(a,a+.207,rear+.015,rear+.83,0.,(j+1)*rise)
        for x in (left-1.31,left-.32):
            rails.pipe((x,rear+.02,.14),(x,rear+.02,1.12),.023,12)
            rails.pipe((x,rear+.82,.14),(x,rear+.82,1.12),.023,12)
        for y in (rear+.02,rear+.82):
            rails.pipe((left-1.31,y,1.12),(left-.32,y,1.67),.027,12)
    stage.slab(rounded((room.lo+room.hi)/2,d-.63,room.width-.74,1.07,.11),0.,.118)
    console(parts,room.lo+3.31,d-.57,.118)
    teaching_wall(parts,"interactive" if tiered else "projection")
    for x in (room.lo+room.width*.26,room.lo+room.width*.69):
        screen(parts,x,d-2.06,2.285,1.37,.65,"relay-screens",hanging=3.05)
    curtains(parts)
    return seats


def lecture_circulation(room):
    """Two independently accessible tiered aisles from the rear landings."""
    rear=2.11
    stride=(room.depth-4.29)/12
    rise=.113
    for i,x in enumerate((room.lo+2.65,room.hi-2.65),1):
        entry = [(*room.xy(x,.62),0.)]
        entry += [(*room.xy(x,.74+(k+.5)*(rear-.74)/8),11*rise*(k+1)/8) for k in range(8)]
        stations = [(*room.xy(x,rear+stride*(k+.53)),rise*(11-k)) for k in range(12)]
        yield i, [*entry,*stations], .19
