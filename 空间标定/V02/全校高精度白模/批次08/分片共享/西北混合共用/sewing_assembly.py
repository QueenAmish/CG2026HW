"""Generic industrial flatbed sewing-machine assembly, in meters."""

import math

from white_mesh import Geometry


def origin(x, y, z):
    return x + .635, y + .305, z + .813


def slotted_board(mesh, bounds, lo, hi, openings):
    x0, y0, x1, y1 = bounds
    columns = sorted({x0, x1, *(u for a, _, b, _ in openings for u in (a, b))})
    for a, b in zip(columns, columns[1:]):
        middle = (a + b) / 2
        gaps = sorted((p, q) for u, p, v, q in openings if u < middle < v)
        start = y0
        for p, q in gaps:
            mesh.box(a, b, start, p, lo, hi)
            start = q
        mesh.box(a, b, start, y1, lo, hi)


def worktable():
    g=Geometry()
    bed=(-.271,-.108,.251,.108)
    drive=(.277,-.089,.342,.089)
    slotted_board(g,(-.635,-.305,.635,.345),-.044,-.023,[drive])
    slotted_board(g,(-.635,-.305,.635,.345),-.023,0,[bed,drive])
    for x in (-.536,.536):
        g.chamfer_box(x-.049,x+.049,-.255,.285,-.813,-.760,.011)
        g.chamfer_box(x-.043,x+.043,-.100,-.025,-.767,-.071,.008)
        g.chamfer_box(x-.048,x+.048,-.245,.274,-.088,-.044,.007)
        for xx in (x-.021,x+.021):
            g.tube((xx,-.192,-.090),(xx,-.192,-.076),.008,16)
    g.chamfer_box(-.548,.548,-.205,-.148,-.535,-.475,.007)
    g.chamfer_box(-.548,.548,.076,.131,-.756,-.709,.007)
    g.chamfer_box(-.163,.115,.087,.282,-.723,-.688,.011)
    for j in range(7):
        y=.115+j*.022
        g.tube((-.147,y,-.686),(.099,y,-.686),.004,10)
    g.tube((.105,.096,-.728),(.349,-.077,-.241),.010,16)
    return g


def cast_profile():
    # Coordinates describe the arm in the X/Z plane. Cubic transitions give the
    # head, underside and inside corner their own radii.
    curves=[
        ((.190,.008),(.215,.008),(.230,.023),(.230,.049)),
        ((.230,.049),(.232,.112),(.230,.238),(.228,.286)),
        ((.228,.286),(.228,.312),(.206,.327),(.175,.328)),
        ((.175,.328),(.088,.333),(-.121,.331),(-.166,.328)),
        ((-.166,.328),(-.204,.326),(-.231,.309),(-.231,.276)),
        ((-.231,.276),(-.232,.241),(-.219,.210),(-.196,.193)),
        ((-.196,.193),(-.181,.185),(-.155,.184),(-.132,.184)),
        ((-.132,.184),(-.109,.184),(-.094,.213),(-.066,.213)),
        ((-.066,.213),(-.027,.213),(.002,.213),(.047,.213)),
        ((.047,.213),(.079,.213),(.104,.196),(.104,.169)),
        ((.104,.169),(.104,.122),(.104,.078),(.103,.041)),
        ((.103,.041),(.101,.018),(.114,.009),(.134,.008)),
        ((.134,.008),(.153,.008),(.174,.008),(.190,.008)),
    ]
    result=[]
    for controls in curves:
        for index in range(8):
            t=index/8
            weights=((1-t)**3,3*(1-t)*(1-t)*t,3*(1-t)*t*t,t**3)
            result.append(tuple(sum(w*p[c] for w,p in zip(weights,controls,strict=True)) for c in (0,1)))
    return result


def cast_shell():
    profile=cast_profile()
    n=len(profile)
    section=[(-.073,.928),(-.071,.957),(-.066,.983),(-.057,.995),(-.044,1.),
             (.044,1.),(.057,.995),(.066,.983),(.071,.957),(.073,.928)]
    verts=[(u*scale,v,.171+(z-.171)*scale) for v,scale in section for u,z in profile]
    faces=[tuple(range(n)),tuple(reversed(range((len(section)-1)*n,len(section)*n)))]
    faces.extend((a*n+j,(a+1)*n+j,(a+1)*n+(j+1)%n,a*n+(j+1)%n)
                 for a in range(len(section)-1) for j in range(n))
    g=Geometry()
    g.push(verts,faces)
    return g


def machine_bed():
    g=Geometry()
    g.chamfer_box(-.261,.241,-.097,.097,-.018,0,.014)
    for x in (-.235,.215):
        for y in (-.074,.074):
            g.chamfer_box(x-.014,x+.014,y-.013,y+.013,-.023,-.017,.004)
    slotted_board(g,(-.261,-.093,.241,.093),-.003,.006,[(-.225,-.035,-.102,.054)])
    g.chamfer_box(.105,.223,-.059,.059,.003,.014,.006)
    return g


def casting_details():
    g=Geometry()
    # Replaceable faceplate, thread tension disks and the stitch-length dial.
    face=Geometry()
    face.chamfer_box(-.212,-.160,.215,.283,-.081,-.068,.012)
    g.add_mirrored(face,lambda p:(p[0],-p[2],p[1]))
    for z in (.222,.274):
        g.tube((-.188,.078,z),(-.188,.084,z),.0058,18)
        g.box(-.190,-.186,.084,.085,z-.003,z+.003)
    for z,r in ((.239,.014),(.260,.016)):
        g.tube((-.113,.067,z),(-.113,.083,z),r,26)
        g.tube((-.113,.083,z),(-.113,.101,z),r*.66,24)
    g.tube((.085,.065,.267),(.085,.079,.267),.024,28)
    g.tube((.085,.077,.267),(.085,.092,.267),.018,28)
    for i in range(18):
        a=math.tau*i/18
        x,z=.085+.0176*math.cos(a),.267+.0176*math.sin(a)
        g.tube((x,.080,z),(x,.091,z),.0015,8)
    g.tube((.117,.072,.205),(.128,.087,.181),.0042,16)
    g.tube((.128,.087,.181),(.146,.087,.171),.0042,16)
    return g


def needle_group():
    g=Geometry()
    g.tube((-.179,.011,.130),(-.179,.011,.204),.007,28)
    g.tube((-.179,.011,.111),(-.179,.011,.139),.0105,24)
    g.tube((-.171,.012,.122),(-.162,.012,.122),.0049,18)
    g.tube((-.179,.011,.025),(-.179,.011,.114),.00165,18)
    g.tube((-.179,.011,.021),(-.179,.011,.029),.00045,14,.00165)
    g.tube((-.199,-.016,.071),(-.199,-.016,.197),.0054,24)
    g.tube((-.199,-.016,.035),(-.199,-.016,.080),.007,24)
    g.chamfer_box(-.207,-.183,-.024,-.005,.018,.046,.002)
    for y in (-.008,.016):
        g.chamfer_box(-.206,-.153,y,y+.006,.013,.022,.002)
        g.chamfer_box(-.161,-.147,y,y+.006,.017,.026,.002)
    slotted_board(g,(-.224,-.034,-.104,.053),.002,.008,
                  [(-.191,.003,-.159,.009),(-.191,.013,-.159,.019)])
    for x in (-.187,-.180,-.173,-.166):
        for y in (.004,.014):
            g.chamfer_box(x,x+.0036,y,y+.004,.002,.011,.001)
    for x,y in ((-.212,-.023),(-.117,.041)):
        g.tube((x,y,.008),(x,y,.010),.0044,18)
        g.box(x-.0025,x+.0025,y-.0006,y+.0006,.010,.011)
    return g


def ring(g, stations, cz):
    n=64
    vertices=[(x,r*math.cos(math.tau*i/n),cz+r*math.sin(math.tau*i/n))
              for x,r in stations for i in range(n)]
    faces=[]
    for j in range(len(stations)):
        k=(j+1)%len(stations)
        for i in range(n):
            q=(i+1)%n
            faces.append((j*n+i,j*n+q,k*n+q,k*n+i))
    g.push(vertices,faces)


def belt_sides():
    # The top and bottom pulley centers align. Offset tangencies accommodate the
    # distinct pitch radii while leaving the belt's center slot genuinely open.
    top,bottom=.245,-.209
    radii=(.062,.045)
    ang=math.asin((radii[0]-radii[1])/(top-bottom))
    result=[]
    for delta in (0.,.006):
        points=[]
        for z,r,a,b in ((top,radii[0],-ang,math.pi+ang),
                         (bottom,radii[1],math.pi+ang,math.tau-ang)):
            points.extend(((r+delta)*math.cos(t),z+(r+delta)*math.sin(t))
                          for t in (a+(b-a)*i/28 for i in range(29)))
        result.append(points)
    return result


def drives():
    wheel, belt, motor=Geometry(),Geometry(),Geometry()
    pattern=[(.275,.043),(.274,.071),(.280,.077),(.289,.077),(.295,.062),
             (.310,.062),(.316,.076),(.326,.077),(.332,.071),(.333,.043)]
    ring(wheel,pattern,.245)
    wheel.tube((.199,0,.245),(.339,0,.245),.026,42)
    wheel.tube((.331,0,.245),(.344,0,.245),.022,28)
    for i in range(5):
        a=math.tau*i/5
        ca,sa=math.cos(a),math.sin(a)
        wheel.tube((.318,.021*ca,.245+.021*sa),(.319,.046*ca,.245+.046*sa),.0059,16)
    low,high=belt_sides()
    n=len(low)
    belt.push([(x,y,z) for x in (.296,.308) for edge in (low,high) for y,z in edge],
              [face for i in range(n) for j in ((i+1)%n,) for face in
               ((i,j,n+j,n+i),(2*n+i,3*n+i,3*n+j,2*n+j),
                (i,2*n+i,2*n+j,j),(n+i,n+j,3*n+j,3*n+i))])
    motor.chamfer_box(.095,.255,-.078,.078,-.086,-.042,.013)
    for x in (.12,.23):
        motor.chamfer_box(x-.017,x+.017,-.051,.051,-.167,-.083,.006)
    motor.tube((.072,0,-.209),(.256,0,-.209),.068,40)
    for x in (.088,.107,.128,.149,.169,.190,.210,.232):
        motor.tube((x,0,-.209),(x+.006,0,-.209),.073,38)
    motor.tube((.249,0,-.209),(.331,0,-.209),.019,30)
    ring(motor,[(.276,.022),(.276,.058),(.285,.060),(.294,.045),
                 (.311,.045),(.32,.060),(.33,.058),(.33,.022)],-.209)
    return wheel,belt,motor


def thread_stand():
    g=Geometry()
    x,y=.401,-.226
    spool=.470
    g.tube((x,y,0),(x,y,.012),.043,32)
    g.tube((x,y,.012),(x,y,.457),.0064,20)
    g.tube((x,y,.448),(.184,y,.448),.0044,18)
    g.tube((x,y,.109),(spool+.002,y,.109),.006,18)
    g.tube((spool,y,.109),(spool,y,.119),.040,36)
    g.tube((spool,y,.112),(spool,y,.251),.0075,20)
    g.tube((spool,y,.119),(spool,y,.135),.031,40)
    g.tube((spool,y,.135),(spool,y,.219),.0285,48,.017)
    g.tube((spool,y,.216),(spool,y,.228),.020,38)
    for i in range(15):
        z=.139+i*.005
        r=.0285+(z-.135)*(.017-.0285)/(.219-.135)
        g.tube((spool,y,z),(spool,y,z+.001),r+.0005,40)
    points=[(spool,y,.224),(.184,y,.447),(-.108,-.025,.331),
            (-.113,.098,.259),(-.138,.078,.210),(-.179,.012,.107)]
    for a,b in zip(points,points[1:]):
        g.tube(a,b,.0009,12)
    return g


def sewing_parts(x,y,z):
    center=origin(x,y,z)
    wheel,belt,motor=drives()
    parts=[
        ("sewing-table",worktable(),"furniture","floor",True,False),
        ("sewing-machine",machine_bed(),"structure","sewing-table",True,False),
        ("cast-arm-and-throat",cast_shell(),"plaster",None,False,True),
        ("casting-controls",casting_details(),"metal",None,False,False),
        ("needle-and-feed",needle_group(),"metal",None,False,False),
        ("sewing-flywheel",wheel,"metal",None,False,True),
        ("sewing-drive-belt",belt,"darker",None,False,True),
        ("sewing-drive-motor",motor,"metal",None,False,True),
        ("sewing-thread-stand",thread_stand(),"structure","sewing-table",True,False),
    ]
    for name,mesh,mat,mounted,fixture,smooth in parts:
        placed=Geometry()
        # The working side faces positive Y, with the needle at the operator's left.
        placed.add_mirrored(mesh,lambda p:(center[0]-p[0],center[1]+p[1],center[2]+p[2]),mirror=True)
        yield name,placed,mat,mounted,fixture,smooth
