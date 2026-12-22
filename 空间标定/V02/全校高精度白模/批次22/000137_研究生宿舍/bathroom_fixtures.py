"""Dimensioned single fixtures for the small 488 ensuite.

Ceramic shells, bowl cavities, plumbing, hinges and drain grates are geometric.
The placing function supplied by the room maps the fixture's s/d axes to U/V.
"""
from math import cos, sin, pi, copysign
from mathutils import Vector


def sweep(geo, vertices, faces, smooth=True):
    first=len(geo.faces)
    geo.append(vertices,faces)
    if smooth:
        geo.smooth_faces.update(range(first,first+len(faces)))


def vessel(geo,xy,s,d,z,profiles,segments=40,cap_bottom=False,cap_top=False,join_ends=False):
    """Connect profiles of elliptical or rounded rectangular ceramic sections."""
    data=[]
    for height,rx,ry,offset,exponent in profiles:
        for j in range(segments):
            a=2*pi*j/segments
            # Superellipse approximates rounded rectangular moulded ceramic corners.
            p=2/exponent
            u=s+copysign(abs(cos(a))**p,cos(a))*rx
            v=d+offset+copysign(abs(sin(a))**p,sin(a))*ry
            data.append((*xy(u,v),z+height))
    direction=(Vector(xy(s+1,d))-Vector(xy(s,d))).cross(Vector(xy(s,d+1))-Vector(xy(s,d)))
    # mathutils 2D cross returns a scalar. Reflected room orientation reverses winding.
    flip=direction<0
    ring_count=len(profiles)
    faces=[]
    for i in range(ring_count if join_ends else ring_count-1):
        a0=i*segments; b0=((i+1)%ring_count)*segments
        for q in range(segments):
            r=(q+1)%segments
            f=(a0+q,a0+r,b0+r,b0+q)
            faces.append(tuple(reversed(f)) if flip else f)
    sweep(geo,data,faces)
    if cap_bottom or cap_top:
        first=len(geo.verts)-len(data)
        if cap_bottom:
            f=tuple(first+i for i in range(segments))
            geo.faces.append(f if flip else tuple(reversed(f)))
        if cap_top:
            f=tuple(first+(ring_count-1)*segments+i for i in range(segments))
            geo.faces.append(tuple(reversed(f)) if flip else f)


def pipe(geo,xy,z,polyline,radius,segments=12):
    points=[Vector((*xy(s,d),z+h)) for s,d,h in polyline]
    rings=[]
    for i,here in enumerate(points):
        direction=(points[min(i+1,len(points)-1)]-points[max(0,i-1)]).normalized()
        arbitrary=Vector((1,0,0)) if abs(direction.x)<.88 else Vector((0,1,0))
        e=direction.cross(arbitrary).normalized()
        if rings and e.dot(rings[-1])<0:
            e=-e
        rings.append(e)
    vertices=[]
    for i,point in enumerate(points):
        direction=(points[min(i+1,len(points)-1)]-points[max(0,i-1)]).normalized()
        a=rings[i]; b=direction.cross(a)
        vertices.extend(tuple(point+radius*(a*cos(j*2*pi/segments)+b*sin(j*2*pi/segments))) for j in range(segments))
    sides=[]
    for k in range(len(points)-1):
        for j in range(segments):
            h=(j+1)%segments
            sides.append((k*segments+j,k*segments+h,(k+1)*segments+h,(k+1)*segments+j))
    sweep(geo,vertices,sides)
    first=len(geo.verts)-len(vertices)
    geo.faces.append(tuple(first+i for i in reversed(range(segments))))
    geo.faces.append(tuple(first+(len(points)-1)*segments+i for i in range(segments)))


def box(geo,xy,s0,d0,z0,s1,d1,z1):
    a,b=xy(s0,d0),xy(s1,d1)
    geo.box(a[0],a[1],z0,b[0],b[1],z1)


def basin(ceramic,trim,xy,s,d,z):
    vessel(ceramic,xy,s,d,z,[
        (.008,.123,.132,-.008,2.5),(.020,.131,.141,-.008,2.5),
        (.067,.116,.121,-.019,2.65),(.195,.094,.104,-.036,2.8),
        (.522,.084,.094,-.047,2.8),(.675,.104,.109,-.046,2.8),
        (.712,.157,.126,-.027,2.8),
    ],32,True,True)
    # The profile runs up the outer skirt, over the rolled edge and down into the basin.
    vessel(ceramic,xy,s,d,z,[
        (.676,.138,.111,.013,2.6),(.692,.166,.132,.009,2.65),(.718,.197,.151,.003,2.8),
        (.756,.212,.166,-.004,3.0),(.804,.226,.173,-.006,3.05),(.824,.231,.177,-.006,3.05),
        (.838,.226,.170,-.005,3.05),(.842,.216,.162,-.003,3.0),(.837,.183,.130,.012,2.55),
        (.822,.171,.119,.015,2.35),(.797,.153,.105,.018,2.22),(.767,.118,.082,.017,2.1),
        (.739,.064,.052,.011,2.0),(.731,.024,.024,.007,2.0),(.723,.018,.018,.007,2.0),
    ],48,True,False)
    vessel(trim,xy,s,d+.007,z,[(.729,.027,.027,0,2),(.736,.027,.027,0,2),(.737,.017,.017,0,2),(.729,.017,.017,0,2)],28,join_ends=True)
    for a in (-.011,0,.011):
        box(trim,xy,s+a-.0015,d-.006,z+.735,s+a+.0015,d+.020,z+.737)
    # Low lever deck and two valve blocks sit behind the bowl cavity.
    box(ceramic,xy,s-.138,d-.155,z+.825,s+.138,d-.116,z+.849)
    for offset in (-.102,.102):
        v=d-.132
        vessel(trim,xy,s+offset,v,z,[(.848,.031,.028,0,2),(.884,.028,.027,0,2),(.900,.017,.018,0,2)],26,True,True)
        send=.036 if offset>0 else -.036
        pipe(trim,xy,z,[(s+offset,v,.882),(s+offset,v,.904),(s+offset+send,v+.013,.907)],.009,12)
    pipe(trim,xy,z,[(s,d-.136,.840),(s,d-.136,.895),(s,d-.132,.928),
                     (s,d-.115,.951),(s,d-.083,.963),(s,d-.040,.964),
                     (s,d-.001,.948),(s,d+.013,.925),(s,d+.016,.900)],.015,16)
    pipe(trim,xy,z,[(s,d+.016,.915),(s,d+.016,.897)],.017,16)


def toilet(ceramic,trim,xy,s,d,z):
    # Floor-standing trapway profile, open porcelain bowl and separate seat ring.
    vessel(ceramic,xy,s,d,z,[
        (.008,.122,.151,-.015,2.3),(.021,.134,.162,-.011,2.3),(.046,.137,.168,-.006,2.35),
        (.114,.128,.163,.000,2.42),(.168,.109,.144,.009,2.42),(.223,.121,.168,.021,2.28),
        (.292,.158,.208,.040,2.15),(.344,.185,.232,.048,2.11),(.392,.195,.245,.047,2.09),
        (.421,.192,.239,.048,2.12),(.429,.183,.229,.048,2.17),(.428,.151,.197,.051,2.2),
        (.416,.143,.186,.051,2.2),(.382,.124,.166,.047,2.1),(.336,.091,.135,.039,2.1),
        (.291,.061,.080,.026,2.0),(.270,.039,.046,.021,2.0),(.265,.024,.024,.021,2.0),
    ],48,True,False)
    vessel(ceramic,xy,s,d,z,[
        (.433,.188,.227,.048,2.15),(.441,.195,.236,.048,2.15),(.454,.192,.233,.048,2.15),
        (.459,.185,.229,.048,2.15),(.460,.157,.197,.050,2.2),(.455,.147,.185,.05,2.19),(.434,.148,.187,.050,2.19),
    ],48,join_ends=True)
    for dx in (-.112,.112):
        pipe(trim,xy,z,[(s+dx-.025,d-.132,.443),(s+dx+.025,d-.132,.443)],.017,14)
    # Compact cistern and upper seam remain visible behind the bowl.
    vessel(ceramic,xy,s,d-.237,z,[
        (.345,.142,.056,0,3.85),(.366,.161,.067,0,4.15),(.403,.174,.075,0,4.10),
        (.628,.177,.077,0,4.10),(.738,.173,.073,0,4.10),(.755,.165,.066,0,4.02),
    ],44,True,True)
    vessel(ceramic,xy,s,d-.237,z,[
        (.752,.172,.075,0,4.05),(.765,.179,.078,0,4.1),(.780,.174,.074,0,4.08),(.784,.157,.065,0,3.9),
    ],44,True,True)
    for dx,width in ((-.019,.019),(.026,.014)):
        vessel(trim,xy,s+dx,d-.236,z,[(.783,width,.015,0,2.),(.792,width,.015,0,2.)],24,True,True)


def shower(trim,xy,s,d,z,side):
    roomward=side
    k=s+roomward*.04
    # Horizontal cast mixer with distinct temperature and flow handles.
    pipe(trim,xy,z,[(k,d-.10,1.016),(k,d+.11,1.016)],.026,16)
    for v in (d-.105,d+.105):
        pipe(trim,xy,z,[(s-roomward*.13,v,1.016),(k-roomward*.012,v,1.016)],.018,16)
        pipe(trim,xy,z,[(k,v,1.016),(k+roomward*.055,v,1.025)],.009,12)
    # Curved hanging hose to a supported adjustable shower rail.
    coords=[(k,d+.040,.989),(k,d+.050,.828),(k+roomward*.024,d+.065,.528),
            (k+roomward*.048,d+.113,.348),(k+roomward*.054,d+.173,.278),
            (k+roomward*.059,d+.221,.292),(k+roomward*.065,d+.261,.352),
            (k+roomward*.071,d+.302,.510),(k+roomward*.081,d+.332,.820),
            (k+roomward*.093,d+.351,1.181),(k+roomward*.105,d+.345,1.391),
            (k+roomward*.141,d+.323,1.547),(k+roomward*.192,d+.313,1.619)]
    pipe(trim,xy,z,coords,.011,12)
    for h in (.93,1.88):
        pipe(trim,xy,z,[(s-roomward*.12,d+.34,h),(k,d+.34,h)],.017,14)
    pipe(trim,xy,z,[(k,d+.34,.90),(k,d+.34,1.94)],.013,14)
    pipe(trim,xy,z,[(k,d+.34,1.57),(k+roomward*.128,d+.323,1.58)],.019,12)
    pipe(trim,xy,z,[(k+roomward*.19,d+.313,1.616),(k+roomward*.234,d+.310,1.676),
                     (k+roomward*.266,d+.303,1.708)],.021,15)
    vessel(trim,xy,k+roomward*.271,d+.304,z,
           [(1.686,.043,.052,0,2),(1.697,.046,.054,0,2),(1.722,.044,.050,0,2)],32,True,True)
    for px,py in ((0,0),(.018,.020),(-.018,.020),(.018,-.020),(-.018,-.020)):
        vessel(trim,xy,k+roomward*.271+px,d+.304+py,z,[(1.681,.005,.005,0,2),(1.689,.005,.005,0,2)],12,True,True)
    # Square inset drain with exposed metal perimeter and physical drainage slots.
    dx=s+roomward*.23; dv=d+.235
    for s0,s1 in ((-.083,-.066),(.066,.083)):
        box(trim,xy,dx+s0,dv-.083,z+.008,dx+s1,dv+.083,z+.016)
    for v0,v1 in ((-.083,-.066),(.066,.083)):
        box(trim,xy,dx-.066,dv+v0,z+.008,dx+.066,dv+v1,z+.016)
    for v in (-.056,-.035,-.014,.007,.028,.049):
        box(trim,xy,dx-.067,dv+v,z+.009,dx+.067,dv+v+.006,z+.014)
