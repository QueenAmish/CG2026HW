"""Editable instruments, auditorium furniture, and learning-room equipment."""
import math

from geometry import Mesh, Z, lerp


def placed(mesh, x, y, z, angle=0.0):
    c, s = math.cos(angle), math.sin(angle)
    return mesh.transform(lambda v: (x + c*v[0] - s*v[1], y + s*v[0] + c*v[1], z + v[2]))


def fixture(b, room, tag, mesh, role="furniture", state="inferred", sources=None, **properties):
    level = int(room["level"][1:]) - 1
    return b.piece(room["id"] + "-" + tag, mesh, role, room["level"], state, sources or room["source_ids"],
                   walk="obstacle", room=room, level=level, properties=properties)


def chair(auditorium=False):
    w = .474 if auditorium else .44
    d = .47 if auditorium else .43
    mesh = Mesh()
    if auditorium:
        foot = [(-.22,-.045), (.19,-.045), (.19,.045), (-.22,.045)]
        mesh.prism(foot, 0, .057, "frame")
        mesh.box(-.181, .022, -.035, .035, .053, .462, "frame")
        mesh.box(-.218, .216, -.199, .199, .402, .472, "fabric")
        for sign in (-1, 1):
            y = sign * (.5 * w - .029)
            mesh.box(-.226, -.176, y - .017, y + .017, .12, .63, "frame")
            mesh.box(-.20, .177, y - .021, y + .021, .615, .661, "wood")
        curve = [(-w/2 + .037, .475), (w/2 - .037, .475), (w/2 - .037, .783)]
        curve += [(.5*w*.835*math.cos(j*math.pi/12), .783 + .105*math.sin(j*math.pi/12))
                  for j in range(1, 12)]
        curve.append((-w/2 + .037, .784))
        mesh.extrude([(-.227 - .21*(z-.475), y, z) for y,z in curve], (.044,0,0), "wood")
        mesh.extrude([(-.198 - .19*(z-.475), y*.95, z+.015) for y,z in curve], (.036,0,0), "fabric")
    else:
        for x in (-d/2+.035, d/2-.035):
            for y in (-w/2+.032, w/2-.032):
                mesh.box(x-.018, x+.018, y-.018, y+.018, 0, .45, "frame")
        mesh.box(-d/2,d/2,-w/2,w/2,.438,.485,"fabric")
        for y in (-w/2+.033,w/2-.033):
            mesh.rod((-.183,y,.439),(-.223,y,.785),.022,"frame",8)
        mesh.box(-.236,-.186,-w/2,w/2,.672,.843,"fabric")
    return mesh


def table(sx=1.32, sy=.71, height=.755, material="wood"):
    m = Mesh().box(-sx/2,sx/2,-sy/2,sy/2,height-.052,height,material)
    for x in (-sx/2+.086,sx/2-.086):
        for y in (-sy/2+.075,sy/2-.075):
            m.box(x-.026,x+.026,y-.026,y+.026,0,height-.042,"frame")
    return m


def shelves(sx=1.45, depth=.37, height=1.93, books=True):
    m = Mesh()
    a, c = -depth/2, depth/2
    for x in (-sx/2, sx/2-.041):
        m.box(x,x+.041,a,c,0,height,"wood")
    m.box(-sx/2,sx/2,c-.021,c,0,height,"wood")
    for i in range(5):
        z = lerp(.065,height-.038,i/4)
        m.box(-sx/2+.04,sx/2-.04,a,c,z,z+.037,"wood")
        if i < 4 and books:
            for j in range(int((sx-.13)/.074)):
                x = -sx/2+.057+j*.074
                h = .22 + ((i + j*7) % 8)*.018
                m.box(x,x+.061,a+.045,c-.06,z+.037,z+.037+h,
                      ("paper","deck","fabric","reveal")[j % 4])
    return m


def keyboard(master=False):
    m = Mesh()
    width = 1.51 if master else 1.34
    for y in (-width/2+.06, width/2-.06):
        m.box(-.252,.218,y-.031,y+.031,0,.732,"frame")
        m.box(-.264,.231,y-.091,y+.092,0,.038,"frame")
    m.box(-.265,.239,-width/2,width/2,.685,.778,"equip")
    m.box(.043,.252,-width/2,width/2,.772,.846,"equip")
    m.box(.144,.19,-.30,.30,.846,1.023,"frame")
    useful = width - .21
    for i in range(52):
        y = -useful/2 + i*useful/52
        m.box(-.237,.058,y,y+useful/52-.003,.775,.800,"paper")
        if i % 7 not in (2,6):
            m.box(-.122,.051,y+useful/52*.74,y+useful/52*1.19,.800,.826,"frame")
    m.box(-.039,.063,-.075,.075,0,.042,"frame")
    for y in (-.055,0,.055):
        m.box(-.117,.039,y-.012,y+.012,.041,.062,"stone")
    if master:
        m.box(.121,.225,-.242,.242,.850,.877,"glass")
        for sy in (-.52,.52):
            m.box(.10,.18,sy-.10,sy+.10,.84,.86,"frame")
    return m


def grand():
    m = Mesh()
    outline = [(-.71,-.72),(.2,-.72),(.72,-.61),(1.13,-.35),(1.27,-.06),
               (1.2,.20),(.97,.36),(.63,.47),(.37,.66),(.09,.72),(-.71,.72)]
    m.prism(outline,.745,.989,"equip")
    m.prism(outline,.989,1.021,"frame")
    m.box(-.836,-.267,-.725,.725,.686,.818,"equip")
    m.box(-.42,-.196,-.304,.304,.985,1.168,"frame")
    for j in range(52):
        y=-.62+j*.024
        m.box(-.802,-.516,y,y+.0218,.809,.836,"paper")
        if j % 7 not in (2,6):
            m.box(-.69,-.516,y+.017,y+.028,.836,.861,"frame")
    for x,y in ((-.565,-.59),(-.565,.59),(.93,-.08)):
        m.rod((x,y,.033),(x+.028,y,.745),.063,"equip",8)
        m.rod((x,y,0),(x,y,.042),.062,"frame",10)
    m.box(-.524,-.385,-.1,.1,.096,.694,"frame")
    for y in (-.067,0,.067):
        m.rod((-.62,y,.085),(-.409,y,.126),.014,"stone",8)
    return m


def music_stand():
    m=Mesh()
    m.rod((0,0,.04),(0,0,1.24),.016,"frame",8)
    for i in range(3):
        ang=i*math.tau/3
        m.rod((0,0,.08),(.24*math.cos(ang),.24*math.sin(ang),.018),.015,"frame",8)
    m.extrude([(-.12,-.255,1.02),(-.12,.255,1.02),(.065,.255,1.37),(.065,-.255,1.37)],
              (.022,0,0),"frame")
    m.box(-.153,-.072,-.275,.275,1.008,1.041,"frame")
    return m


def monitor_kit():
    m=Mesh().box(-.23,.23,-.12,.12,0,.028,"equip")
    m.box(-.043,.043,-.043,.043,.025,.155,"frame")
    m.box(-.285,.285,-.036,.036,.133,.470,"frame")
    m.box(-.267,.267,-.037,-.027,.149,.452,"glass")
    m.box(-.19,.20,-.253,-.146,0,.025,"paper")
    return m


def piano_room(b, room, bounds, z):
    x1,x2,y1,y2=bounds
    y = (y1+y2)/2
    fixture(b,room,"PIANO",placed(grand(),x2-1.5,y,z,math.pi/2),"equipment")
    fixture(b,room,"BENCH",placed(table(.72,.46,.475,"fabric"),x2-1.5,y-1.08,z))
    fixture(b,room,"STAND",placed(music_stand(),x1+1.0,y1+.68,z,math.pi/2),"equipment")
    fixture(b,room,"SCORE-SHELF",placed(shelves(1.25,.29,1.5),x2-.23,y1+.82,z,math.pi/2))


def stockroom(b, room, bounds, z):
    x1,x2,y1,y2=bounds
    for k,x in enumerate((x1+1.03,x2-1.07),1):
        fixture(b, room, f"CABINET-{k}", placed(shelves(1.55,.43,1.9,k==1),x,y1+.26,z))
    m=Mesh().box(x2-.79,x2-.17,y2-1.55,y2-.25,z,z+.064,"frame")
    for k in range(3):
        a=z+.063+k*.39
        m.box(x2-.755,x2-.195,y2-1.52,y2-.30,a,a+.356,"wood")
        m.box(x2-.775,x2-.747,y2-1.32,y2-.81,a+.20,a+.254,"frame")
    fixture(b, room, "CLOSED-PROPS-LOCKER",m)


def studio(b, room, bounds, z, lab=False):
    x1,x2,y1,y2=bounds
    y_mid=(y1+y2)/2
    yy = y1+.9
    fixture(b,room,"WORKBENCH",placed(table(min(2.24,x2-x1-.85),.71),x2-1.48,yy,z))
    fixture(b,room,"INSTRUCTOR",placed(chair(),x2-1.5,yy+.58,z,-math.pi/2))
    fixture(b,room,"WORKBENCH-TOOLS",placed(monitor_kit() if lab else music_stand(),
                                            x2-1.5,yy,z+.755 if lab else z),"equipment")
    for i in range(3):
        x=x1+.78
        y=lerp(y_mid,y2-.62,i/2)
        fixture(b,room,f"STUDENT-{i+1}",placed(chair(),x,y,z,0))
    fixture(b,room,"EQUIPMENT-SHELF",placed(shelves(min(1.26,y2-y1-.7),.37,1.78),x2-.24,y2-.95,z,math.pi/2))


def office(b, room, bounds, z, public=False):
    x1,x2,y1,y2=bounds
    across=max(.75,min(1.46,(x2-x1)-.75))
    x=x2-.74
    center_y=(y1+y2)/2
    for i,y in enumerate((y1+.75,y2-.76),1):
        xx=x if i==1 else x1+1.05
        fixture(b,room,f"DESK-{i}",placed(table(across,.68),xx,y,z))
        shift=.58 if i==1 else -.58
        fixture(b,room,f"CHAIR-{i}",placed(chair(),xx,y+shift,z,-math.copysign(math.pi/2,shift)))
        fixture(b,room,f"DISPLAY-{i}",placed(monitor_kit(),xx,y,z+.753),"equipment")
    fixture(b,room,"FILING-SHELF",placed(shelves(min(1.32,(y2-y1)*.46),.36,1.80),x2-.19,center_y,z,math.pi/2))
    if public:
        fixture(b,room,"WAITING-BENCH",placed(table(1.38,.43,.475,"fabric"),x1+.31,center_y,z,math.pi/2))


def meeting(b, room, bounds, z):
    x1,x2,y1,y2=bounds
    x,y=(x1+x2)/2,(y1+y2)/2
    half=min((x2-x1)/2-.62,1.72)
    fixture(b,room,"SEMINAR-TABLE",placed(table(2*half,1.13),x,y,z))
    for side in (-1,1):
        for i in range(3):
            fixture(b,room,f"SEAT-{side:+d}-{i+1}",placed(chair(),x+lerp(-half+.23,half-.23,i/2),
                                                         y+.83*side,z,-side*math.pi/2))
    near = y2-.129 if room["primary_door_side"] == "S" else y1+.052
    face = near-.018 if room["primary_door_side"] == "S" else near+.065
    board=Mesh().box(x-.98,x+.98,near,near+.065,z+1.03,z+2.20,"frame")
    board.box(x-.92,x+.92,face,face+.018,z+1.09,z+2.14,"paper")
    fixture(b,room,"PINBOARD",board,"equipment")


def exhibition(b, room, bounds, z):
    x1,x2,y1,y2=bounds
    for i in range(2):
        x=lerp(x1+1.23,x2-1.17,i)
        y=y1+.96
        plinth=Mesh().box(x-.37,x+.37,y-.32,y+.32,z,z+.83,"stone")
        plinth.box(x-.39,x+.39,y-.34,y+.34,z+.83,z+.87,"trim")
        fixture(b,room,f"PLINTH-{i+1}",plinth)
        item=Mesh()
        if i==0:
            item.rod((x,y,z+.87),(x,y,z+1.34),.165,"wood",18)
            item.rod((x,y,z+1.20),(x+.21,y+.18,z+1.54),.082,"wood",16)
        else:
            item.rod((x,y,z+.87),(x-.15,y,z+1.34),.125,"reveal",16)
            item.rod((x-.15,y,z+1.34),(x+.09,y-.115,z+1.48),.089,"reveal",16)
        fixture(b,room,f"STUDY-{i+1}",item,"equipment")
    panels=Mesh()
    near = y2-.100 if room["primary_door_side"] == "S" else y1+.040
    face = near-.012 if room["primary_door_side"] == "S" else near+.055
    for i in range(3):
        x=lerp(x1+.94,x2-.94,i/2)
        panels.box(x-.36,x+.36,near,near+.055,z+1.14,z+1.89,"frame")
        panels.box(x-.31,x+.31,face,face+.012,z+1.19,z+1.84,"paper")
    fixture(b,room,"DISPLAY-PANELS",panels,"equipment")


def toilet(b, room, bounds, z):
    x1,x2,y1,y2=bounds
    fittings=Mesh()
    for i in range(2):
        x=lerp(x1+.64,x2-.65,i)
        y=y1+.69
        fittings.box(x-.215,x+.215,y-.32,y-.15,z,z+.79,"stone")
        fittings.rod((x,y+.018,z),(x,y+.018,z+.37),.161,"stone",16)
        fittings.rod((x,y+.079,z+.36),(x,y+.079,z+.426),.209,"trim",18)
        fittings.rod((x,y+.083,z+.414),(x,y+.083,z+.428),.143,"deck",18)
    x,y=x2-.41,y2-.62
    fittings.box(x-.33,x+.30,y-.26,y+.25,z+.79,z+.88,"stone")
    fittings.box(x-.27,x+.25,y-.20,y+.19,z+.74,z+.80,"reveal")
    fittings.rod((x+.18,y,z+.86),(x+.18,y,z+1.046),.023,"frame",8)
    fittings.rod((x+.18,y,z+1.046),(x+.025,y,z+1.046),.02,"frame",8)
    fixture(b,room,"WATER-FIXTURES",fittings,"equipment")

def auditorium(b, room, bounds, z):
    x1,x2,y1,y2=bounds
    sources=("ROOMS104","AUD206","AUD206-24")
    level=int(room["level"][1:])-1
    review_supports=[]
    aisle_y=7.46

    def aisle_height(x):
        return z + .238 * max(0.0, min((x-10.48)/(13.4-10.48), (27.69-x)/(27.69-13.4)))

    def support(tag, mesh):
        return b.piece(room["id"]+"-"+tag, mesh, "floor", room["level"], "inferred",
                       sources, walk="support", room=room, level=level)

    ramp=Mesh()
    rails = ((10.48,z),(13.4,z+.238),(27.69,z),(28.22,z))
    for (a,h),(c,h2) in zip(rails, rails[1:]):
        if max(h,h2)-z > .0005:
            ramp.extrude([(a,aisle_y-.59,h-.015),(c,aisle_y-.59,h2-.015),
                          (c,aisle_y+.59,h2-.015),(a,aisle_y+.59,h-.015)],(0,0,.015),"deck")
    support("AUDIENCE-CENTER-AISLE",ramp)

    for row in range(14):
        x=13.22+row*1.007
        high=aisle_height(x)
        platform=Mesh()
        for a,c in ((y1+.16,aisle_y-.59),(aisle_y+.59,y2-.11)):
            platform.box(x-.50,x+.507,a,c,z-.008,high,"deck")
        if platform.faces:
            support(f"SEATING-TREAD-{row+1:02}",platform)
        for seat in range(11):
            y=aisle_y-.59-.257-seat*.489 if seat<5 else aisle_y+.59+.258+(seat-5)*.489
            tag=f"SEAT-{(row*11+seat+1):03}"
            fixture(b,room,tag,placed(chair(True),x,y,high),state="photo_estimated",sources=sources,
                    seat_index=row*11+seat+1,seat_row=row+1,seat_column=seat+1)
            review_supports.append([x,y,high])
    b.samples["aud206_seat_feet_local"]=review_supports

    stage=Mesh().box(29.14,33.20,y1+.21,y2-.23,z-.021,z+.17,"wood")
    stage.box(28.863,29.14,aisle_y-.68,aisle_y+.68,z-.007,z+.085,"stone")
    support("STAGE-AND-LOW-STEP",stage)
    fixture(b,room,"GRAND-PIANO",placed(grand(),30.95,y2-1.225,z+.17,math.pi),
            "equipment","photo_estimated",sources)
    fixture(b,room,"PIANO-BENCH",placed(table(.56,.43,.485,"fabric"),32.02,y2-1.23,z+.17,math.pi))
    ld_x,ld_y=30.32,y1+1.54
    lectern=Mesh().prism([(ld_x-.43,ld_y-.32),(ld_x+.34,ld_y-.32),
                        (ld_x+.43,ld_y+.32),(ld_x-.43,ld_y+.32)],z+.17,z+1.22,"wood")
    lectern.box(ld_x-.50,ld_x+.46,ld_y-.41,ld_y+.41,z+1.19,z+1.30,"frame")
    lectern.rod((ld_x-.06,ld_y-.23,z+1.26),(ld_x-.16,ld_y-.20,z+1.49),.011,"frame",8)
    fixture(b,room,"LECTERN-AND-MIC",lectern,"equipment","photo_estimated",sources)
    desk=placed(table(1.55,.57,.77,"equip"),31.17,y1+.72,z+.17,math.pi/2)
    fixture(b,room,"AV-DESK",desk,"equipment","photo_estimated",sources)
    fixture(b,room,"AV-CONTROL-DISPLAY",placed(monitor_kit(),31.34,y1+.72,z+.94,math.pi),"equipment")
    screen=Mesh().box(32.98,33.16,y1+.56,y2-.56,z+1.03,z+2.89,"frame")
    screen.box(32.955,32.979,y1+.63,y2-.63,z+1.10,z+2.82,"paper")
    fixture(b,room,"SCREEN",screen,"equipment","photo_estimated",sources)
    acoustics=Mesh().box(33.38,33.49,y1+.09,y2-.08,z+.08,z+3.01,"wood")
    for i in range(math.floor((y2-y1-.20)/.063)):
        y=y1+.114+i*.063
        acoustics.box(33.34,33.401,y,y+.034,z+.09,z+3.02,"reveal")
    fixture(b,room,"FRONT-ACOUSTIC-SLATS",acoustics,"equipment","photo_estimated",sources)
    lights=Mesh()
    for i in range(5):
        x=lerp(14.2,30.0,i/4)
        lights.box(x-.025,x+.025,y1+.33,y2-.33,z+3.09,z+3.145,"frame")
        lights.box(x-.019,x+.019,y1+.34,y2-.34,z+3.075,z+3.104,"paper")
    fixture(b,room,"CEILING-LIGHT-STRIPS",lights,"equipment","photo_estimated",sources)
    projector=Mesh().box(22.30,22.69,7.26,7.61,z+2.90,z+3.056,"equip")
    projector.rod((22.70,7.435,z+2.974),(22.724,7.435,z+2.974),.061,"glass",18)
    projector.box(22.45,22.52,7.394,7.47,z+3.026,z+3.147,"frame")
    speakers=Mesh()
    for y in (y1+.49,y2-.49):
        speakers.box(32.77,33.12,y-.145,y+.145,z+2.46,z+2.78,"equip")
        speakers.rod((32.76,y,z+2.619),(32.743,y,z+2.619),.109,"frame",16)
    fixture(b,room,"PROJECTOR",projector,"equipment","photo_estimated",sources)
    fixture(b,room,"FRONT-SPEAKERS",speakers,"equipment","photo_estimated",sources)
    path=[(x,aisle_y,aisle_height(x)) for x in (10.45,10.85,12.05,13.4,15.3,19.3,24.5,27.69,28.56)]
    path += [(29.01,aisle_y,z+.085),(29.29,aisle_y,z+.17),(30.53,aisle_y,z+.17)]
    b.path("L2-206-AUDIENCE-TO-STAGE",level,path,.31)
    b.samples["aud206_stage_support_local"]=[29.82,aisle_y,z+.17]
    b.samples["aud206_source_visual_observations"]=["left grand piano", "right lectern and AV desk",
        "front screen and vertical acoustic finish", "raked seating with center aisle"]


def electric_room(b, room, bounds, z):
    x1,x2,y1,y2=bounds
    for r in range(4):
        for c in range(3):
            x,y=x1+3.20+r*2.19,y1+.77+c*1.43
            n=3*r+c+1
            fixture(b,room,f"STUDENT-KEYBOARD-{n:02}",placed(keyboard(),x,y,z),"equipment",
                    "documented",("ROOMS104",),keyboard_index=n,piano_kind="teaching")
            fixture(b,room,f"PIANO-BENCH-{n:02}",placed(table(.44,.56,.472,"fabric"),x-.671,y,z))
    fixture(b,room,"MASTER-KEYBOARD",placed(keyboard(True),x2-1.37,(y1+y2)/2,z,math.pi),
            "equipment","documented",("ROOMS104",),piano_kind="master")
    fixture(b,room,"MASTER-SEAT",placed(chair(),x2-.66,(y1+y2)/2,z,math.pi))
    x = x1+1.52
    for i in range(5):
        fixture(b,room,f"OBSERVER-CHAIR-{i+1}",placed(chair(),x,y1+.47+i*.68,z))
    board=Mesh().box(x2-.072,x2-.039,y1+.50,y2-.50,z+1.07,z+2.21,"frame")
    board.box(x2-.074,x2-.072,y1+.59,y2-.59,z+1.15,z+2.12,"paper")
    fixture(b,room,"TEACHING-BOARD",board,"equipment")


def movable_rehearsal_table():
    mesh=Mesh().box(-.71,.71,-.31,.31,.716,.754,"wood")
    mesh.box(-.67,.67,.246,.278,.495,.705,"deck")
    for side in (-1,1):
        x=.572*side
        mesh.box(x-.027,x+.027,-.026,.026,.084,.718,"trim")
        mesh.box(x-.046,x+.046,-.275,.275,.065,.107,"trim")
        for y in (-.239,.239):
            mesh.rod((x-.031,y,.034),(x+.031,y,.034),.034,"frame",8)
    return mesh


def rehearsal_ceiling_well(x,y,z,half_x,half_y):
    mesh=Mesh()
    for xa,xb,ya,yb in (
        (x-half_x-.08,x-half_x,y-half_y-.08,y+half_y+.08),
        (x+half_x,x+half_x+.08,y-half_y-.08,y+half_y+.08),
        (x-half_x,x+half_x,y-half_y-.08,y-half_y),
        (x-half_x,x+half_x,y+half_y,y+half_y+.08),
    ):
        mesh.box(xa,xb,ya,yb,z+2.865,z+3.063,"deck")
    inner=(half_x*.79,half_y*.77)
    outer=(inner[0]+.13,inner[1]+.124)
    def ring_point(radius, angle):
        return (x+radius[0]*math.cos(angle),y+radius[1]*math.sin(angle))
    ring=[(ring_point(outer,math.tau*k/48),ring_point(inner,math.tau*k/48)) for k in range(48)]
    for pair,nxt in zip(ring,ring[1:]+ring[:1]):
        a,p=pair
        c,q=nxt
        mesh.extrude([(*a,z+2.89),(*c,z+2.89),(*q,z+2.89),(*p,z+2.89)],(0,0,.056),"paper")
    mesh.rod((x-inner[0],y,z+2.948),(x+inner[0],y,z+2.948),.011,"frame",8)
    mesh.rod((x,y-inner[1],z+2.948),(x,y+inner[1],z+2.948),.011,"frame",8)
    return mesh


def rehearsal_curtain(a,c,edge,side,z):
    curtain=Mesh()
    count=round((c-a)/.083)
    pts=[(lerp(a,c,i/count),edge+side*(.04+.030*(i%2)),z+.525) for i in range(count+1)]
    for p,q in zip(pts,pts[1:]):
        curtain.extrude([p,q,(q[0],q[1],z+2.57),(p[0],p[1],z+2.57)],(0,.018*side,0),"fabric")
    curtain.rod((a-.06,edge+side*.04,z+2.604),(c+.06,edge+side*.04,z+2.604),.022,"frame",8)
    return curtain


def ensemble(b, room, bounds, z):
    x1,x2,y1,y2=bounds
    xc,yc=(x1+x2)/2,(y1+y2)/2
    src=("REH303","ROOMS104","SET104")
    floor=Mesh().box(x1+.03,x2-.03,y1+.03,y2-.03,z-.011,z+.012,"wood")
    b.piece(room["id"]+"-WOOD-FINISH",floor,"floor",room["level"],"photo_estimated",src,
            walk="support",room=room,level=2)

    for row,offset_x in enumerate((-2.62,2.62),1):
        for column,offset_y in enumerate((-1.36,1.36),1):
            cavity=rehearsal_ceiling_well(xc+offset_x,yc+offset_y,z,2.09,1.085)
            fixture(b,room,f"RECESSED-OVAL-LIGHT-{row}-{column}",cavity,"equipment","photo_estimated",src)
    centre=Mesh()
    for x in [x1+1.65+i*1.09 for i in range(11)]:
        centre.rod((x,yc,z+3.063),(x,yc,z+3.08),.043,"paper",12)
    centre.box(xc-2.18,xc-1.67,yc-.17,yc+.17,z+2.88,z+3.017,"deck")
    centre.rod((xc-1.68,yc,z+2.945),(xc-1.55,yc,z+2.945),.045,"frame",12)
    fixture(b,room,"CENTRE-LIGHTS-AND-PROJECTOR",centre,"equipment","photo_estimated",src)

    for side,y,sign,spans in (
        ("N",y2,-1,((12.34,14.90),(16.59,18.76))),
        ("S",y1,+1,((12.17,14.33),(16.68,18.94),(20.05,21.56))),
    ):
        rails=Mesh()
        rails.box(x1+.05,x2-.10,min(y,y+sign*.023),max(y,y+sign*.023),z+.015,z+.082,"wood")
        for j,(a,c) in enumerate(spans,1):
            drape=rehearsal_curtain(a,c,y,sign,z)
            fixture(b,room,f"{side}-CURTAIN-{j}",drape,"equipment","photo_estimated",src)
        fixture(b,room,f"{side}-SKIRT-AND-WALL-GUIDE",rails,"equipment","photo_estimated",src)
        speaker=Mesh().box(x2-.43,x2-.20,min(y+sign*.11,y+sign*.33),max(y+sign*.11,y+sign*.33),
                           z+2.04,z+2.50,"equip")
        fixture(b,room,f"{side}-WALL-SPEAKER",speaker,"equipment","photo_estimated",src)

    for side,sign in (("S",-1),("N",1)):
        y=yc+sign*1.505
        for i in range(5):
            x=x1+3.46+1.43*i
            fixture(b,room,f"{side}-U-TABLE-{i+1}",placed(movable_rehearsal_table(),x,y,z+.012),
                    "furniture","photo_estimated",src,movable=True)
            for j,side_x in enumerate((-.344,.344),1):
                fixture(b,room,f"{side}-U-CHAIR-{i+1}-{j}",placed(chair(),x+side_x,y+sign*.487,z+.012,-sign*math.pi/2),
                        "furniture","inferred",src,movable=True)
        for i in range(3):
            x=x1+5.18+1.45*i
            wide_y=yc+sign*2.515
            fixture(b,room,f"{side}-OUTER-TABLE-{i+1}",placed(movable_rehearsal_table(),x,wide_y,z+.012),
                    "furniture","photo_estimated",src,movable=True)
        for i,x in enumerate((19.36,20.11),1):
            seating=placed(chair(),x,yc+sign*2.62,z+.012,-sign*math.pi/2)
            fixture(b,room,f"{side}-WALL-CHAIR-{i}",seating,"furniture","photo_estimated",src,movable=True)
    for j,t in enumerate((-.742,.742),1):
        fixture(b,room,f"END-U-TABLE-{j}",placed(movable_rehearsal_table(),x2-1.47,yc+t,z+.012,math.pi/2),
                "furniture","photo_estimated",src,movable=True)
        for k,dy in enumerate((-.37,.37),1):
            fixture(b,room,f"END-CHAIR-{j}-{k}",placed(chair(),x2-.93,yc+t+dy,z+.012,math.pi),
                    "furniture","inferred",src,movable=True)
    fixture(b,room,"REHEARSAL-PIANO",placed(grand(),x1+1.29,y1+1.09,z+.012,math.pi),"equipment",
            "inferred",src)


def mic_on_tripod():
    m=Mesh()
    for i in range(3):
        ang=i*math.tau/3
        m.rod((0.,0.,.073),(.29*math.cos(ang),.29*math.sin(ang),.016),.021,"frame")
    m.rod((0,0,.042),(0,0,1.62),.024,"frame")
    m.rod((-.26,0,1.39),(.42,0,1.72),.015,"frame")
    m.rod((-.354,0,1.352),(-.251,0,1.40),.037,"equip",10)
    m.rod((-.39,0,1.335),(-.356,0,1.353),.044,"frame",12)
    return m


def acoustic_paneling(b,room,bounds,z,wall):
    x1,x2,y1,y2=bounds
    m=Mesh()
    count=max(2,int((x2-x1-1.3)/.92))
    for i in range(count):
        x=x1+.78+i*.91
        center_y=y2-.15 if wall=="north" else y1+.16
        m.box(x-.325,x+.325,center_y-.072,center_y+.072,z+.52,z+2.48,"wood")
        for j in range(9):
            xx=x-.288+j*.073
            m.box(xx-.009,xx+.009,center_y-.078,center_y+.078,z+.55,z+2.44,"fabric")
    fixture(b,room,"ACOUSTIC-PANELS",m,"equipment")


def recording(b,room,bounds,z):
    x1,x2,y1,y2=bounds
    acoustic_paneling(b,room,bounds,z,"north")
    fixture(b,room,"STUDIO-GRAND",placed(grand(),x1+2.28,y2-1.63,z,math.pi),"equipment")
    fixture(b,room,"STUDIO-BENCH",placed(table(.62,.48,.475,"fabric"),x1+3.31,y2-1.63,z))
    for i in range(2):
        fixture(b,room,f"MIC-AND-TRIPOD-{i+1}",placed(mic_on_tripod(),x1+3.67+i*1.73,y2-1.61,z),
                "equipment")
    fixture(b,room,"SCORE-STAND",placed(music_stand(),x2-1.21,y2-1.86,z,math.pi),"equipment")
    fixture(b,room,"TALKBACK-BOX",placed(monitor_kit(),x2-.65,y1+.48,z+.72),"equipment")
    fixture(b,room,"TALKBACK-STAND",placed(table(.84,.44,.72),x2-.65,y1+.48,z))


def control_room(b,room,bounds,z):
    x1,x2,y1,y2=bounds
    acoustic_paneling(b,room,bounds,z,"north")
    x,y=x1+1.75,(y1+y2)/2
    fixture(b,room,"MIXING-DESK",placed(table(2.27,.92,.755,"equip"),x,y,z,math.pi/2),"equipment")
    console=Mesh().box(x-.39,x+.37,y-.82,y+.82,z+.75,z+.86,"frame")
    for i in range(24):
        yi=y-.72+i*.0625
        console.box(x-.29,x+.245,yi-.021,yi+.022,z+.857,z+.872,"equip")
        console.box(x-.162+(i%4)*.068,x-.124+(i%4)*.068,yi-.017,yi+.018,z+.871,z+.897,"stone")
        for j in range(3):
            console.rod((x+.012+j*.099,yi,z+.869),(x+.012+j*.099,yi,z+.894),.013,"trim",8)
    fixture(b,room,"PHYSICAL-MIXING-CONSOLE",console,"equipment")
    for i in range(2):
        yy=y+math.copysign(.59,i-.5)
        fixture(b,room,f"DAW-DISPLAY-{i+1}",placed(monitor_kit(),x-.30,yy,z+.87,math.pi/2),"equipment")
        fixture(b,room,f"ENGINEER-CHAIR-{i+1}",placed(chair(),x+.86,yy,z,math.pi))
    rack=Mesh().box(x2-.93,x2-.21,y2-.93,y2-.27,z,z+1.37,"frame")
    for i in range(9):
        a=z+.15+i*.119
        rack.box(x2-.954,x2-.918,y2-.88,y2-.32,a,a+.092,"equip")
        for j in range(4):
            rack.rod((x2-.969,y2-.84+j*.143,a+.046),(x2-.946,y2-.84+j*.143,a+.046),
                     .019,"stone",8)
    fixture(b,room,"RACK-AND-PROCESSORS",rack,"equipment")
