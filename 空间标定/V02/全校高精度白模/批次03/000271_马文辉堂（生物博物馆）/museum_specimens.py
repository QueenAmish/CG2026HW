"""Editable exhibit silhouettes constrained by Ma Wenhui Hall's photos."""

import math

import bpy
from mathutils import Vector

from metric_geometry import MeshBuffer


def catmull(rows,t):
    i=max(0,min(len(rows)-2,int((len(rows)-1)*t)))
    h=(len(rows)-1)*t-i
    p,a,b,q=rows[max(0,i-1)],rows[i],rows[i+1],rows[min(len(rows)-1,i+2)]
    return tuple(.5*((2*z)+(v-u)*h+(2*u-5*z+4*v-w)*h*h+(3*z-3*v+w-u)*h**3)
                 for u,z,v,w in zip(p,a,b,q))


def rings(m,shape,mat,reverse=False):
    n=len(shape[0])
    k=len(shape)
    v=[a for row in shape for a in row]
    f=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(k-1) for j in range(n)]
    f.extend((tuple(range(n-1,-1,-1)),tuple(range((k-1)*n,k*n))))
    if reverse:
        f=[tuple(reversed(x)) for x in f]
    m.add(v,f,mat,True)


def z_shell(m, profile, material, count=50,segments=64,relief=None):
    contours=[]
    for j in range(count+1):
        z,cx,cy,w,d=catmull(profile,j/count)
        row=[]
        for i in range(segments):
            a=math.tau*i/segments
            x=cx+w*math.cos(a)
            y=cy+d*math.sin(a)
            if relief is not None:
                x,y,zj=relief(x,y,z,a)
            else:
                zj=z
            row.append((x,y,zj))
        contours.append(row)
    rings(m,contours,material)


def x_shell(m, profile, material, count=59,segments=67,relief=None):
    contours=[]
    for j in range(count+1):
        x,cy,cz,ry,rz=catmull(profile,j/count)
        row=[]
        for i in range(segments):
            a=math.tau*i/segments
            y=cy+ry*math.cos(a)
            z=cz+rz*math.sin(a)
            if relief is not None:
                x1,y,z=relief(x,y,z,a)
            else:
                x1=x
            row.append((x1,y,z))
        contours.append(row)
    rings(m,contours,material)


def limb(m, centre_axis,sizes,material,sections=44,sides=42,wrinkles=0.):
    profile=[(*p,*s) for p,s in zip(centre_axis,sizes)]
    shape=[]
    for j in range(sections+1):
        t=j/sections
        x,y,z,rx,ry=catmull(profile,t)
        p=Vector((x,y,z))
        prev=Vector(catmull(profile,max(0.,t-.025))[:3])
        after=Vector(catmull(profile,min(1.,t+.025))[:3])
        n=(after-prev).normalized()
        axis=Vector((0,1,0)) if abs(n.y)<.94 else Vector((1,0,0))
        u=n.cross(axis).normalized()
        v=n.cross(u).normalized()
        row=[]
        for k in range(sides):
            a=math.tau*k/sides
            if callable(wrinkles):
                read=wrinkles(t,a)
            else:
                read=wrinkles*(.41*math.cos(t*math.pi*24.5+.64*math.cos(a*2)+t*t*6)+.26*math.sin(a*5+t*12))
            row.append(p+u*((rx+read)*math.cos(a))+v*((ry+read)*math.sin(a)))
        shape.append(row)
    rings(m,shape,material)


def contiguous(m,size,material):
    """Fuse the closed volumes, retaining separate ornaments and supports."""
    body=bpy.data.meshes.new("exhibit-form")
    body.from_pydata(m.vertices,[],m.faces)
    body.update()
    o=bpy.data.objects.new("temporary geometry",body)
    bpy.context.scene.collection.objects.link(o)
    r=o.modifiers.new("physical union","REMESH")
    r.mode="VOXEL"
    r.voxel_size=size
    r.use_smooth_shade=True
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    result=q.to_mesh()
    out=MeshBuffer()
    out.add([tuple(v.co) for v in result.vertices],[tuple(f.vertices) for f in result.polygons],material,True)
    q.to_mesh_clear()
    bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.meshes.remove(body)
    return out


def upper_ear(m,side):
    x,y,z=1.505,side*.545,2.382
    contour=[(.10,-.04,.54),(-.09,.147,.562),(-.456,.341,.420),(-.612,.380,.122),
             (-.548,.353,-.183),(-.299,.231,-.344),(-.012,.041,-.429),(.117,-.021,-.263),(.188,-.084,.002)]
    closed=[*contour,contour[0]]
    loop=[catmull(closed,i/72) for i in range(72)]
    shapes=[]
    for p,d in ((.02,-.040),(.41,-.061),(.76,-.045),(.925,-.025),(1.,-.004),(.981,.016),(.85,.036),(.51,.042),(.02,.029)):
        shapes.append([(x+a*p,y+side*(b*p+d-.020*math.cos(j*math.tau/72)*p),z+c*p) for j,(a,b,c) in enumerate(loop)])
    rings(m,shapes,"stone",side<0)
    for j in range(5):
        a,b,c=loop[(8+j*9)%len(loop)]
        m.tube([(x+a*s,y+side*(b*s+.036),z+c*s) for s in (.19,.41,.66,.81)], .007,"stone",n=8)


def elephant(variant=0):
    form=MeshBuffer()

    def skin(x,y,z,a):
        x=x+.008*math.sin(a*3+x*2)
        z=z+.0034*math.cos(a*8.2+x*3.1)+.0046*math.sin(x*8.9+a*4.2)
        return (x,y+.0031*math.cos(a*17+x*19),z)

    def temple(x,y,z,a):
        if z>2.63:
            mask=max(0.,min(1.,(z-2.63)/.263))
            z+=mask*(.053*math.exp(-((abs(y)-.151)/.142)**2-((x-1.781)/.391)**2)
                     -.026*math.exp(-(y/.107)**2-((x-1.862)/.47)**2))
        return (x,y+.003*math.cos(a*5+x),z)

    x_shell(form,[(-1.83,.01,1.56,.11,.12),(-1.70,0,1.81,.57,.77),(-1.32,0,1.93,.77,1.04),
                  (-.66,0,1.995,.854,1.06),(.08,0,1.99,.832,1.092),(.73,0,2.074,.729,1.011),
                  (1.24,0,2.175,.573,.880),(1.55,0,2.280,.395,.544),(1.68,0,2.405,.18,.27)],"stone",relief=skin)
    x_shell(form,[(1.11,-.014,2.341,.123,.229),(1.394,-.012,2.493,.36,.518),(1.68,-.017,2.534,.493,.506),
                  (1.931,-.019,2.482,.449,.436),(2.147,-.021,2.422,.333,.350),(2.281,-.023,2.337,.263,.269),
                  (2.431,-.024,2.294,.162,.152)],"stone",count=63,segments=81,relief=temple)
    legs=[
        [(.996,-.250,2.198),(1.071,-.461,1.790),(1.110,-.491,1.309),(1.097,-.512,.788),(1.147,-.541,.337),(1.194,-.545,.012)],
        [(1.000,.242,2.182),(1.112,.443,1.798),(1.146,.469,1.353),(1.202,.480,.850),(1.238,.486,.370),(1.288,.493,.011)],
        [(-1.277,-.235,2.139),(-1.335,-.434,1.748),(-1.336,-.487,1.131),(-1.286,-.522,.696),(-1.452,-.566,.293),(-1.516,-.587,.013)],
        [(-1.302,.229,2.164),(-1.374,.418,1.702),(-1.262,.465,1.132),(-1.164,.497,.713),(-1.238,.511,.321),(-1.277,.521,.011)]
    ]
    feet=[]
    for i,line in enumerate(legs):
        thickness=(.374,.337) if i<2 else (.376,.365)
        ar=[(.244,.241),thickness,(.302,.277),(.231,.225),(.176,.171),(.192,.183)]
        def leg_skin(t,a):
            across=(.40+.59*abs(math.cos(a+1.1)))
            folds=.0031*math.cos(t*70.1+.61*math.cos(a*3)+i)
            localized=math.exp(-((t-.531)/.114)**2)+.57*math.exp(-((t-.861)/.113)**2)
            return across*folds*localized
        limb(form,line,ar,"stone",sections=58,sides=56,wrinkles=leg_skin)
        x,y,_=line[-1]
        feet.append((x,y,0.))
    if variant==0:
        trunk=[(2.256,-.025,2.345),(2.449,-.002,2.151),(2.554,-.008,1.760),(2.613,.028,1.293),
               (2.633,.068,.748),(2.666,.107,.307),(2.842,.129,.093),(3.011,.132,.164)]
    else:
        trunk=[(2.25,-.025,2.350),(2.452,.011,2.137),(2.56,.047,1.732),(2.642,.026,1.288),
               (2.582,-.012,.842),(2.445,-.049,.483),(2.357,-.079,.274),(2.543,-.095,.302)]
    def trunk_relief(t,a):
        plane=.34+.66*max(0.,math.cos(a*2+.47+1.2*t))**.51
        irregular=.57+.23*math.sin(11.9*t+.33)+.168*math.cos(22.7*t)
        return .0072*irregular*plane*math.cos(t*96+4.19*t*t+.52*math.cos(a*5+.38))
    limb(form,trunk,[(.227,.209),(.209,.192),(.181,.163),(.148,.127),(.120,.101),(.096,.083),(.070,.060),(.053,.052)],
         "stone",sections=110,sides=68,wrinkles=trunk_relief)
    body=contiguous(form,.0125,"stone")
    ornaments=MeshBuffer()
    for side in (-1,1):
        upper_ear(ornaments,side)
        x=1.946
        y=side*.431-.018
        z=2.541
        pts=[(x-.099,y,z-.011),(x-.053,y+side*.028,z+.030),(x+.021,y+side*.045,z+.038),
             (x+.083,y+side*.024,z+.022),(x+.110,y+side*.000,z-.014)]
        ornaments.tube(pts,.010,"stone",n=11)
        ornaments.tube([(x-.063,y+side*.018,z-.027),(x+.029,y+side*.043,z-.024),
                        (x+.089,y+side*.021,z-.012)],.007,"stone",n=10)
        ornaments.tube([(x+.019,y+side*.036,z+.001),(x+.020,y+side*.043,z+.001)],.027,"stone_dark",n=26)
        if variant==0 or side==1:
            length=.95 if variant==0 else .61
            path=[(2.165,side*.252,2.27),(2.381,side*.319,1.969),(2.63,side*.40,1.775),
                  (2.61+length*.42,side*.476,1.781),(2.66+length*.69,side*.496,1.916 if variant==0 else 1.851)]
            limb(ornaments,path,[(.084,.076),(.073,.066),(.055,.049),(.035,.020),(.002,.003)],
                 "ivory",sections=51,sides=38)
    tail=[(-1.690,.004,2.08),(-1.865,.04,1.781),(-1.904,.056,1.214),(-1.924,.031,.805),(-1.985,.02,.612)]
    ornaments.tube(tail,[.080,.068,.054,.040,.019],"stone",n=20)
    for j in range(11):
        y=j*.008-.023
        ornaments.tube([(-1.979,y,.630),(-2.052,y-.011,.526),(-2.06,y-.031,.483-j*.002)],.0045,"stone_dark",n=7)
    for x,y,_ in feet:
        for j in range(4):
            yy=y-.126+j*.080
            dx=.135+.024*math.sin(j*math.pi/3)
            ornaments.cushion(x+dx-.013,yy,.003,.058,.079,.066,.025,"stone")
    end=trunk[-1]
    for j in (-1,1):
        ornaments.tube([(end[0]+.019,end[1]+j*.021,end[2]),(end[0]+.042,end[1]+j*.020,end[2]+.005)],
                       .014,"stone_dark",n=16)
    return body,ornaments,feet


def polar_bear():
    form=MeshBuffer()
    x_shell(form,[(-1.262,-.02,.55,.09,.13),(-1.185,0,.734,.311,.292),(-.955,.01,.753,.411,.518),
                  (-.492,0,.738,.452,.538),(-.03,0,.770,.468,.501),(.511,0,.896,.441,.552),(.828,-.04,.990,.319,.420),
                  (1.02,-.082,1.053,.247,.335)],"ivory",count=59,segments=75)
    x_shell(form,[(.458,-.036,.938,.222,.221),(.770,-.068,1.061,.299,.333),
                  (1.029,-.164,1.133,.255,.305),(1.195,-.254,1.132,.235,.247),
                  (1.387,-.367,1.108,.168,.119),(1.52,-.450,1.091,.112,.080),(1.618,-.502,1.083,.065,.060)],
            "ivory",count=65,segments=79)
    legs=[[(.489,.237,.936),(.525,.248,.588),(.517,.301,.295),(.555,.323,.086),(.600,.333,.005)],
          [(.539,-.249,.923),(.622,-.252,.608),(.757,-.367,.432),(.908,-.501,.532),(1.018,-.558,.523)],
          [(-.921,.245,.812),(-.942,.239,.548),(-.969,.288,.252),(-.983,.314,.116),(-.944,.321,.009)],
          [(-.909,-.245,.843),(-.923,-.284,.550),(-.903,-.321,.251),(-.860,-.337,.093),(-.810,-.353,.007)]]
    for i,p in enumerate(legs):
        if i==1:
            p=[*p,(1.074,-.573,.500),(1.111,-.582,.494)]
            limb(form,p,[(.211,.171),(.167,.149),(.112,.114),(.101,.110),(.111,.111),
                        (.095,.081),(.017,.027)],"ivory",wrinkles=.0014)
        else:
            limb(form,p,[(.211,.171),(.167,.149),(.112,.114),(.101,.110),(.111,.111)],"ivory",wrinkles=.0012)
        x,y,z=p[-1]
        if i!=1:
            form.cushion(x+.048,y,z-.011,z+.082,.232,.197,.080,"ivory")
    body=contiguous(form,.010,"ivory")
    m=MeshBuffer()
    for side in (-1,1):
        x=1.089
        y=-.164+.173*side
        z=1.387+.024*side
        z_shell(m,[(z-.058,x,y,.057,.052),(z,x-.017,y,.065,.069),(z+.057,x+.007,y,.052,.047),
                    (z+.076,x+.013,y,.019,.021)],"ivory",count=25,segments=44)
        m.tube([(1.276,-.296+side*.184,1.203),(1.278,-.304+side*.197,1.206)],.020,"stone_dark",n=26)
        m.tube([(1.248,-.296+side*.183,1.204),(1.279,-.304+side*.198,1.227),
                (1.309,-.321+side*.181,1.210)],.0073,"ivory",n=14)
    jaw=[(1.246,-.331,.946,.141,.099),(1.348,-.386,.951,.125,.052),(1.471,-.435,.941,.092,.034),
         (1.543,-.484,.949,.074,.033),(1.588,-.506,.997,.045,.009)]
    x_shell(m,jaw,"ivory",count=38,segments=38)
    x_shell(m,[(1.574,-.481,1.083,.055,.047),(1.616,-.506,1.087,.065,.046),(1.647,-.522,1.079,.049,.030),
               (1.659,-.524,1.069,.018,.016)],"stone_dark",count=28,segments=44)
    m.tube([(1.283,-.326,.978),(1.362,-.381,.997),(1.476,-.456,.990),(1.572,-.491,1.008)],.023,"stone_dark",n=14)
    for j in range(8):
        x=1.338+j*.024
        y=-.37-j*.0175
        m.lathe(x,y,[(.966,.005),(.983,.013),(.999,.012)],"ivory",13)
    for p in legs:
        x,y,z=p[-1]
        for j in range(5):
            dx=.115+(j%2)*.012
            yy=y-.067+j*.029
            m.tube([(x+dx,yy,z+.042),(x+dx+.043,yy,z+.027)],.010,"stone",n=10)
    feet=[(*p[-1][:2],0.) for i,p in enumerate(legs) if i!=1]
    return body,m,feet


def fossil_panel():
    """Cranial ring, segmental spine, ribs and paddles in an irregular relief slab."""
    m=MeshBuffer()
    outline=[]
    for i in range(58):
        t=math.tau*i/58
        x=1.128*math.cos(t)+.029*math.cos(7*t)
        z=.369*math.sin(t)+.019*math.sin(t*17)+.012*math.sin(t*29)
        outline.append((x,z+.108*x-.048*math.cos(x*2.63)+.106))
    def face(x,z,d):return (x,d,z)
    m.prism(outline,-.052,.078,"stone_dark",matrix=face,flip=True)
    for j in range(28):
        x=-.977+1.94*j/27
        z=.101+.043*math.sin(j*1.31)
        edge=.102+.08*math.cos(j*.94)
        m.tube([(x,-.068,z),(x+.035,-.061,z+edge*.25),(x+.062,-.065,z+edge)],.005,"stone",n=6)
    skull=[(-.986,.131),(-.804,.153),(-.704,.219),(-.558,.280),(-.453,.225),(-.489,.089),(-.574,.087),
           (-.685,.132),(-.841,.107),(-.978,.112)]
    m.prism(skull,-.121,-.055,"ivory",matrix=face,flip=True)
    for j in range(22):
        x=-.964+j*.0142
        z=.106+.003*(j%4)
        m.tube([(x,-.128,z),(x+.002,-.121,z-.020-j*.00009)],[.0033,.0009],"ivory",n=9)
    orbit=(-.581,.194)
    m.tube([(orbit[0]+.063*math.cos(a),-.132,orbit[1]+.052*math.sin(a)) for a in (math.tau*j/41 for j in range(42))],
           .009,"lining",n=10)
    for j in range(14):
        a=j*math.tau/14
        x=orbit[0]+.057*math.cos(a)
        z=orbit[1]+.047*math.sin(a)
        m.tube([(x,-.141,z),(orbit[0]+.04*math.cos(a),-.136,orbit[1]+.031*math.sin(a))],.0034,"ivory",n=8)
    for i in range(45):
        x=-.464+i*.031
        z=.196-.028*math.sin(i*.116)-.120*(i/44)**4
        width=.028*(1.-.44*i/44)
        m.cushion(x,-.092,z-width*.38,z+width*.36,width,.049,.008,"ivory" if i%5 else "stone_light")
        m.tube([(x,-.119,z),(x-.004,-.123,z+.039*(1-i/48))],.0048,"lining",n=9)
        if i<29:
            depth=.193*math.sin((i+1)*math.pi/33)**.7
            x0=x+.013
            m.tube([(x,-.10,z),(x+.023,-.112,z-.282*depth),(x+.036,-.113,z-.762*depth),
                    (x0+.057,-.096,z-depth),(x0+.081,-.081,z-depth*.965)],[.0065,.0073,.0069,.0042,.0018],"ivory",n=9)
    for p,c,l in ((-.397,.058,.236),(.278,.091,.181)):
        m.tube([(p,-.122,c),(p+.031,-.126,c-.066),(p+.061,-.103,c-.102)],.012,"ivory",n=14)
        for finger in range(4):
            v=.028+finger*.018
            for j in range(6):
                x=p+.039+v*j/5
                z=c-.093-l*.52*j/5-(finger-1.6)*.012
                m.cushion(x,-.101,z-.009,z+.006,.020,.027,.005,"ivory")
    return m


def scallop(radius=.124):
    m=MeshBuffer()
    points=[]
    for i in range(11):
        u=i/10
        for j in range(39):
            theta=-1.34+j*2.68/38
            r=radius*u
            points.append((r*math.sin(theta),r*math.cos(theta),.011+.032*math.sin(u*math.pi*.83)+.004*math.sin(j*1.61)*u))
    m.add(points,[(39*i+j,39*i+j+1,39*(i+1)+j+1,39*(i+1)+j) for i in range(10) for j in range(38)],"stone_light",True)
    return m


def disc_fish(variant=0):
    m=MeshBuffer()
    def texture(x,y,z,a):
        flank=min(1.,abs(math.cos(a))**3)
        y+=.0019*flank*math.cos(x*31+a*22)*math.sin(x*17+math.sin(a*31))
        z+=.0018*math.sin(a*23+x*36)*math.cos(a*5+x*9)
        return (x,y,z)
    x_shell(m,[(-.924,0,.753,.042,.192),(-.843,0,.76,.149,.339),(-.681,0,.764,.230,.493),
               (-.289,0,.772,.288,.603),(.17,0,.776,.297,.610),(.522,0,.797,.262,.446),(.745,0,.797,.191,.258),
               (.868,0,.788,.142,.172),(.946,0,.768,.098,.095),(.993,0,.752,.053,.049)],"stone",
            count=85,segments=101,relief=texture)
    for sign in (-1,1):
        zscale=(.95 if variant else 1.0) * (.90 if sign<0 else 1.)
        dorsal=[(-.555,0,.778+sign*.418),(-.663,-.007*sign,.779+sign*.540),
                (-.804,-.008*sign,.778+sign*.699*zscale),(-.951,.003*sign,.778+sign*.917*zscale),
                (-1.066,.027*sign,.778+sign*.953*zscale)]
        limb(m,dorsal,[(.104,.033),(.127,.031),(.103,.023),(.061,.014),(.007,.013)],
             "stone_dark",sections=55,sides=38)
        for j in range(12):
            f=j/11
            m.tube([(-.510-f*.291,.023,.778+sign*(.410+.110*f)),
                    (-.645-f*.248,.031,.778+sign*(.527+.110*f)),
                    (-.754-f*.253,.026,.778+sign*(.596+.278*f)*zscale)],.0031,"lining",n=7)
        y=sign*.180
        x=.736
        zz=.922
        # Raised scleral rim and a thin embedded pupil sit on the reconstructed side.
        m.tube([(x,y-sign*.013,zz),(x,y+sign*.006,zz)],.054,"stone",n=30)
        m.tube([(x+.002,y+sign*.007,zz),(x+.003,y+sign*.014,zz+.002)],.037,"stone_dark",n=29)
        m.tube([(x+.010,y+sign*.016,zz+.019),(x+.012,y+sign*.020,zz+.021)],.009,"lining",n=17)
        m.tube([(.568,sign*.215,1.042),(.536,sign*.259,.935),(.527,sign*.262,.851),(.556,sign*.238,.744)],.0079,"frame",n=14)
        fin=[(.393,sign*.242,.770),(.276,sign*.332,.745),(.113,sign*.387,.724),(.030,sign*.383,.725)]
        limb(m,fin,[(.071,.022),(.071,.018),(.059,.010),(.006,.006)],"stone_dark",sections=31,sides=29)
    limb(m,[(-.842,.00,.746),(-.951,.005,.763),(-1.023,.013,.761),(-1.113,.017,.758)],
         [(.128,.204),(.099,.202),(.054,.163),(.013,.115)],"stone_dark",sections=31,sides=48)
    m.tube([(.977,-.067,.760),(.995,-.047,.749),(1.006,.0,.743),(1.000,.042,.75),(.987,.060,.762)],
           .0073,"frame",n=13)
    return m


def turtle():
    m=MeshBuffer()
    def scutes(x,y,z,a):
        divisions=max(0.,math.cos(a*7.0+(z-.4)*9.2))**14
        band=math.exp(-((z-.502-.028*math.cos(a*3.25))/.0063)**2)
        depth=.0061*(divisions*.72+band*.85)*math.exp(-((z-.476)/.168)**2)
        return(x-depth*math.cos(a),y-depth*math.sin(a),z-depth*.18)
    z_shell(m,[(.178,0,0,.77,.554),(.231,0,0,.825,.573),(.311,-.043,0,.793,.543),(.427,-.094,0,.677,.458),
               (.559,-.120,0,.524,.345),(.614,-.162,0,.342,.212),(.649,-.162,0,.074,.067)],"stone",
            count=68,segments=109,relief=scutes)
    x_shell(m,[(.512,0,.238,.084,.055),(.682,0,.245,.093,.075),(.837,0,.260,.113,.091),(.960,0,.271,.101,.081),
               (1.054,0,.254,.084,.062),(1.146,0,.229,.049,.027),(1.171,0,.224,.010,.011)],
            "stone",count=42,segments=62)
    m.tube([(1.105,-.045,.224),(1.153,-.026,.216),(1.169,0,.218),(1.153,.026,.216),(1.109,.046,.225)],
           .0078,"stone_dark",n=12)
    for side in (-1,1):
        for root,y,z in ((.458,.412,.243),(-.405,.372,.185)):
            free=[(root-.041,side*(y-.130),z), (root-.005,side*(y+.044),z-.020),
                  (root-.085,side*(y+.273),z-.067),(root-.421,side*(y+.558),z-.055),
                  (root-.658,side*(y+.710),z-.138)]
            limb(m,free,[(.096,.034),(.148,.041),(.163,.039),(.105,.025),(.007,.008)],
                 "stone",sections=42,sides=43)
        m.tube([(.974,side*.082,.309),(.976,side*.089,.309)],.018,"stone_dark",n=23)
    return m


def butterfly(size=.11,spread=1.):
    m=MeshBuffer()
    m.tube([(-size*.30,0,.005),(0,0,.014),(size*.25,0,.025)],size*.059,"post",n=13)
    for side in (-1,1):
        outlines=[[(.034,.0),(.125,.07),(.132,.123),(.086,.132),(.040,.092),(-.016,.051)],
                  [(0,.038),(.036,.084),(-.008,.104),(-.083,.078),(-.099,.029),(-.040,.016)]]
        for i,pts in enumerate(outlines):
            points=[(a*size/.125,side*b*size/.125*spread) for a,b in pts]
            def mount(x,y,z):return (x,y,z+.13*abs(y)+.01*math.sin(y*30))
            m.prism(points,.008,.011,"stone_dark" if i==0 else "lining",matrix=mount)
            for a,b in points[1:-1]:
                m.tube([(0,side*.004,.015),(a*.51,b*.62,.018+.13*abs(b*.62)),(a*.93,b*.91,.016+.13*abs(b))],
                       .0016,"panelling",n=5)
        m.tube([(.016,0,.020),(.029,side*.012,.034),(.041,side*.016,.044)],.0019,"post",n=6)
    return m


def peacock():
    m=MeshBuffer()
    x_shell(m,[(-.46,0,.42,.014,.052),(-.351,0,.421,.173,.164),(-.13,0,.44,.201,.224),(.095,0,.456,.183,.191),
               (.216,0,.478,.101,.125),(.265,0,.492,.033,.046)],"stone_dark",count=54,segments=49)
    limb(m,[(.140,0,.434),(.245,0,.590),(.300,0,.803),(.348,0,.923),(.411,0,.947)],
         [(.120,.130),(.102,.091),(.064,.062),(.054,.043),(.056,.048)],"stone_dark",sections=42,sides=37)
    x_shell(m,[(.344,0,.946,.047,.049),(.415,0,.967,.052,.054),(.478,0,.957,.038,.037),(.545,0,.942,.021,.016)],
            "stone",count=28,segments=37)
    m.prism([(.461,-.027),(.478,.022),(.593,.001)],.913,.936,"ivory")
    for k in range(8):
        y=(k-3.5)*.013
        m.tube([(.396,y*.18,.992),(.367,y*.69,1.064),(.360,y,1.093)],.0028,"iron",n=6)
        m.cushion(.358,y,1.078,1.118,.018,.017,.007,"stone_dark")
    for s in (-1,1):
        m.tube([(.421,s*.044,.979),(.421,s*.055,.978)],.011,"lining",n=12)
        m.tube([(-.059,s*.073,.39),(-.062,s*.076,.208),(-.048,s*.084,.032)],.013,"lining",n=10)
        for j in range(3):
            m.tube([(-.064,s*.082,.028),(.015,s*.08+(j-1)*.021,.028),(.046,s*.079+(j-1)*.026,.012)],.0079,"lining",n=9)
    for row,count in ((0,17),(1,25),(2,37)):
        for k in range(count):
            alpha=-1.37+2.74*k/(count-1)+.017*math.sin(k*4+row)
            reach=(1.02+.26*row)*(1-.055*abs(math.sin(alpha)))
            rneck=.277+.031*row
            sy,cz=math.sin(alpha),math.cos(alpha)
            center=lambda t:(-.328-.315*t+.12*t*t,sy*reach*t,rneck+cz*reach*t)
            strips=[]
            for j in range(15):
                t=j/14
                x,y,z=center(t)
                w=(.039+.017*row)*math.sin(math.pi*t)**.44+.004
                w*=1.+.61*math.exp(-((t-.861)/.147)**2)
                strips.extend([(x+.011*math.sin(t*2.8),y+w*cz,z-w*sy),(x,y,z),(x+.010,y-w*cz,z+w*sy)])
            panel=[(i*3+j,i*3+j+1,(i+1)*3+j+1,(i+1)*3+j) for i in range(14) for j in (0,1)]
            rear=[(x-.0027,y,z) for x,y,z in strips]
            m.add([*strips,*rear],[*panel,*(tuple(45+i for i in reversed(f)) for f in panel)],
                  "stone" if row%2 else "lining",True)
            m.tube([center(i/21) for i in range(22)],.0038,"post",n=6)
            ex,ey,ez=center(.826)
            ring=[]
            for i in range(25):
                a=i*math.tau/24
                d=.032*math.cos(a)
                b=.021*math.sin(a)
                ring.append((ex+.005,ey+sy*d+cz*b,ez+cz*d-sy*b))
            m.tube(ring,.0034,"stone_dark",n=6)
    return m


def deer_shape(size=1.):
    m=MeshBuffer()
    x_shell(m,[(-.867,0,.72,.075,.097),(-.683,0,.826,.205,.264),(-.288,0,.858,.242,.307),
               (.181,0,.849,.232,.277),(.489,0,.842,.193,.227),(.648,0,.828,.127,.138)],"stone",count=42,segments=49)
    limb(m,[(.452,0,.824),(.615,0,1.020),(.795,0,1.194),(.875,0,1.26)],
         [(.170,.175),(.119,.112),(.093,.099),(.057,.049)],"stone",sections=41,sides=32)
    x_shell(m,[(.735,0,1.219,.046,.074),(.848,0,1.30,.139,.139),(.972,0,1.276,.105,.115),
               (1.123,0,1.239,.092,.066),(1.187,0,1.225,.052,.045)],"stone",count=33,segments=40)
    for side in (-1,1):
        for x,y in ((-.636,.163),(.473,.145)):
            limb(m,[(x,side*y,.804),(x+.022,side*(y+.018),.516),(x-.048,side*(y+.024),.287),(x+.011,side*(y+.031),.005)],
                 [(.086,.077),(.053,.059),(.032,.031),(.037,.037)],"stone",sections=31,sides=30)
            m.cushion(x+.035,side*(y+.030),.001,.062,.109,.081,.028,"stone_dark")
        limb(m,[(.851,side*.097,1.332),(.844,side*.183,1.414),(.786,side*.261,1.465)],[(.051,.031),(.047,.039),(.008,.008)],
             "stone",sections=20,sides=23)
        horns=[(.856,side*.06,1.383),(.786,side*.127,1.503),(.783,side*.194,1.651),(.720,side*.264,1.814),
               (.681,side*.265,1.921)]
        m.tube(horns,[.019,.020,.018,.012,.004],"lining",n=14)
        for t in (1,2,3):
            a,b,c=horns[t]
            m.tube([(a,b,c),(a+.062,b+side*.029,c+.072),(a+.081,b+side*.041,c+.146)],[.014,.010,.003],"lining",n=12)
        m.tube([(.943,side*.093,1.297),(.949,side*.113,1.297)],.018,"stone_dark",n=15)
    if size!=1.:
        m.vertices=[tuple(v*size for v in p) for p in m.vertices]
    return m


def scientist_head():
    """Pu Zhelong's head and neck on the memorial-room inscribed plinth."""
    m=MeshBuffer()
    # Planes are measured relative to one another in the film still, then given a display scale.
    profile=[
        (.002,0.,-.019,.064,.049),(.038,0.,-.020,.063,.049),(.063,.001,-.012,.065,.049),
        (.083,.001,-.006,.067,.049),(.104,0.,-.003,.068,.057),(.126,.002,.003,.075,.062),
        (.153,.001,.005,.082,.067),(.178,0.,.004,.087,.075),(.207,-.002,.002,.084,.077),
        (.229,-.002,.004,.083,.075),(.253,-.004,.001,.086,.075),(.276,-.006,-.003,.082,.073),
        (.299,-.006,-.011,.070,.062),(.315,-.009,-.020,.052,.047),(.322,-.012,-.022,.027,.036),
        (.325,-.012,-.022,.004,.007),
    ]

    def section(z):
        lo,hi=0.,1.
        for _ in range(16):
            md=(lo+hi)*.5
            if catmull(profile,md)[0]<z:
                lo=md
            else:
                hi=md
        return catmull(profile,(lo+hi)*.5)[1:]

    def gauss(x,z,u,v,a,b):
        return math.exp(-((x-u)/a)**2-((z-v)/b)**2)

    def eyelid(x,side):
        c=side*.0389+.0013
        p=(x-c)/.0224
        taper=math.sqrt(max(0.,1.-p*p))
        middle=.190+side*.0021+side*p*.0012
        return taper,middle-.00545*taper,middle+.0080*taper,c

    form=[]
    n,steps=178,168
    for j in range(steps+1):
        z=.002+.323*j/steps
        cx,cy,w,d=section(z)
        layer=[]
        for k in range(n):
            a=k*math.tau/n
            c,s=math.cos(a),math.sin(a)
            p=.63+.37*max(0.,min(1.,(z-.020)/.073))
            x=cx+w*math.copysign(abs(c)**p,c)
            y=cy+d*math.copysign(abs(s)**p,s)
            surface_z=z
            outer=math.exp(-((z-.178)/.030)**2-((s+.064)/.208)**2)
            x+=.0102*outer*math.copysign(1,c)
            y+=.0042*outer
            if s>0:
                front=min(1.,s*2.72)
                y+=front*(.017*gauss(x,z,.002,.171,.011,.047)+.023*gauss(x,z,.003,.157,.017,.016))
                y+=front*(.0057*gauss(x,z,0.,.100,.050,.018)-.0042*gauss(x,z,0.,.112,.036,.009))
                y+=front*(.0069*gauss(x,z,-.001,.132,.041,.017)-.0033*gauss(x,z,0.,.139,.007,.014))
                lip=.127+.0025*(x/.047)**2-.0016*math.exp(-(x/.012)**2)
                y-=front*.0028*gauss(x,z,.0006,lip,.034,.00235)
                y+=front*.0030*gauss(x,z,.0007,lip-.0049,.032,.0056)
                y+=front*.0028*gauss(x,z,0.,lip+.00455,.038,.0048)
                for sg in (-1,1):
                    eye=sg*.0389+.0013
                    y+=front*.0087*gauss(x,z,sg*.0188,.150,.0141,.0121)
                    y-=front*.0045*gauss(x,z,sg*.0158,.144,.0052,.0043)
                    y+=front*.0084*gauss(x,z,eye+sg*.004,.216-.17*abs(x-eye),.032,.011)
                    y-=front*.009*gauss(x,z,eye,.194,.026,.016)
                    y+=front*.010*gauss(x,z,sg*.056,.1665,.0229,.0141)
                    y+=front*.0015*gauss(x,z,sg*.054,.141,.024,.016)
                    y-=front*.0031*gauss(x,z,sg*(.019+(.159-z)*.82),.139,.0060,.0205)
                    y-=front*.0021*gauss(x,z,sg*.012,.220,.004,.015)
                    fade,low,high,_=eyelid(x,sg)
                    if fade:
                        y+=front*fade*(.0030*math.exp(-((z-high)/.0033)**2)+.00138*math.exp(-((z-low)/.0036)**2))
                        y-=front*fade*.0015*math.exp(-((z-high-.0062)/.0041)**2)
                        lower_age_fold=low-.0055-.0025*abs(x-eye)/.0224
                        y-=front*fade*.00175*math.exp(-((z-lower_age_fold)/.0023)**2)
                        if low<z<high:
                            y+=front*fade*.0029*math.sin((z-low)/(high-low)*math.pi)
                    y-=front*.0022*gauss(x,z,sg*.045,lip+.0008,.0069,.0065)
                for q in range(3):
                    baseline=.228+q*.009+.006*math.cos(x*27+q*.272)
                    y-=front*.00085*gauss(x,z,(-1)**q*.011,baseline,.052-.006*q,.0022)

            frontal=max(0.,s)
            hairline=.207+.056*frontal+.010*math.cos(a*2+.287)+.008*math.sin(2.1*a)
            haired=max(0.,min(1.,(z-hairline)/.015))
            sweep=(x+.28*(y-.012)+.016*math.tanh((y-.034)*24.))
            part=math.exp(-((sweep+.024)/.011)**2)*max(0.,s+.20)
            crown_fade=min(1.,max(0.,(.325-z)/.024))
            ripple=crown_fade*(.0008*math.sin(sweep*698.+.75*math.sin(z*102.))
                              +.00036*math.sin(sweep*1185.-y*23.))
            swells=haired*(.0039+.0011*math.cos(a-.52)+ripple-.0014*part)
            # The continuous surface carries a shallow off-center comb rather than separate locks.
            x+=c*swells
            y+=s*swells
            surface_z+=swells*.34
            layer.append((x,y,surface_z))
        form.append(layer)
    rings(m,form,"stone")
    for i,p in enumerate(m.faces[:-2]):
        x,y,z=(sum(m.vertices[j][d] for j in p)/4 for d in range(3))
        if y<.046 or not .176<z<.208:
            continue
        sg=1 if x>0 else -1
        taper,lo,hi,center=eyelid(x,sg)
        if taper and lo+.0013<z<hi-.0021:
            pupil=math.hypot(x-center+.0011,z-(lo+hi)/2)
            m.colors[i]="stone_dark" if pupil<.00395 else "stone"
    return m


def donor_bust(beard=True):
    """Distinct head and pedestal poses from two named rooms in the film."""
    if not beard:
        return scientist_head()
    m=MeshBuffer()
    if beard:
        shoulder=[(.002,0,-.023,.201,.111),(.055,0,-.023,.204,.117),(.124,0,-.022,.218,.132),
                  (.224,0,-.021,.228,.127),(.275,0,-.024,.212,.112),(.306,0,-.012,.131,.080),(.335,0,.011,.060,.052)]
        outer=[]
        for j in range(67):
            t=j/66
            z,x,y,rx,ry=catmull(shoulder,t)
            power=.54 if t<.82 else .54+.46*(t-.82)/.18
            line=[]
            for k in range(80):
                f=k*math.tau/80
                a,b=math.cos(f),math.sin(f)
                x1=x+rx*math.copysign(abs(a)**power,a)
                y1=y+ry*math.copysign(abs(b)**power,b)
                y1+=.004*math.sin(5*z+x1*16)*max(0,b)
                line.append((x1,y1,z))
            outer.append(line)
        rings(m,outer,"stone")
        m.tube([(-.176,.087,.21),(-.131,.115,.216),(-.091,.119,.234),(-.044,.117,.262),(.013,.121,.282)],.0045,"stone",n=12)
        m.tube([(-.133,.114,.211),(-.131,.119,.160),(-.126,.129,.117)],.0040,"stone_dark",n=12)
        m.tube([(-.139,.118,.189),(-.126,.123,.181),(-.120,.125,.171)],.0031,"lining",n=9)
        h=.328

    def face(x,y,z,a):
        t=z-h
        if math.sin(a)>0:
            def near(mx,mz,dx,dz):return math.exp(-((x-mx)/dx)**2-((t-mz)/dz)**2)
            b=(.027 if beard else .023)*near(.0,.132,.018,.061)+.017*near(.0,.110,.028,.023)
            b+=.004*near(0,.045,.041,.023)+.0067*near(0,.069,.043,.015)
            b-=.0036*near(0,.077-.015*(x/.061)**2,.044,.005)
            for s in (-1,1):
                b-=.008*near(s*.043,.159,.027,.023)
                b+=.012*near(s*.044,.182-.21*(x-s*.037)*s,.034,.014)
                b+=.0061*near(s*.063,.131,.031,.045)
                b-=.004*near(s*.032,.099,.011,.013)
                b-=.0045*near(s*.045,.098,.011,.030)
                e=(x-s*.045)/.021
                if abs(e)<1.:
                    slope=math.sqrt(1-e*e)
                    mid=.159+e*.004*s
                    upper=mid+slope*.010
                    lower=mid-slope*.005
                    b+=slope*(.0039*math.exp(-((t-upper)/.0048)**2)+.0017*math.exp(-((t-lower)/.0036)**2))
            for j in range(3):
                hh=.197+j*.023+.011*math.cos(x*23+j*.72)
                b-=.0015*near(0.,hh,.051-.003*j,.0032)
            y+=b*min(1,math.sin(a)*2.63)
        return x,y,z

    x_scale=1.16 if beard else 1.0
    shape=[(-.024,0,.006,.051,.051),(.030,.001,.015,.071,.063),(.071,.002,.019,.079,.072),
           (.122,.001,.023,.086,.080),(.179,.0,.023,.087,.081),(.213,.0,.020,.084,.076),
           (.246,-.004,.015,.066,.063),(.271,-.006,.009,.043,.049),(.284,-.007,.003,.010,.021),(.288,-.007,.002,.003,.006)]
    prof=[(h+zz,cx,y,rx*x_scale,ry) for zz,cx,y,rx,ry in shape]
    z_shell(m,prof,"stone",count=143,segments=151,relief=face)
    hair=[]
    for j in range(25):
        t=j/24
        row=[]
        for i in range(112):
            a=i*math.tau/112
            frontal=max(0.,math.sin(a))
            sublevel=(.190 if not beard else .217)+.051*frontal+.010*math.cos(2*a)+.008*math.sin(3*a)
            z=h+sublevel+(.288-sublevel)*t
            first,last=0.,1.
            for _ in range(12):
                middle=(first+last)/2
                if catmull(prof,middle)[0]<z:
                    first=middle
                else:
                    last=middle
            _,cx,cy,p,q=catmull(prof,(first+last)/2)
            relief=(.0014 if beard else .0046)
            relief+=.0021*(1-t)*math.cos(a*19-9*t+math.sin(a*3)*.68)
            row.append((cx+(p+relief)*math.cos(a),cy+(q+relief)*math.sin(a),z+relief*.30))
        hair.append(row)
    rings(m,hair,"stone_dark" if not beard else "stone")
    for s in (-1,1):
        edge=.084 if beard else .073
        limb(m,[(s*edge,-.018,h+.101),(s*(edge+.012),-.012,h+.142),(s*(edge+.004),-.009,h+.180)],[(.010,.013),(.016,.017),(.010,.011)],
             "stone",sections=27,sides=37)
        m.tube([(s*.044,.093,h+.158),(s*.044,.098,h+.158)],.0073,"stone_dark",n=20)
    if beard:
        for s in (-1,1):
            cx=s*.051
            angles=(i*math.tau/45 for i in range(46))
            frame=[(cx+.041*math.cos(f),.104+.003*math.cos(2*f),h+.159+.043*math.sin(f)) for f in angles]
            m.tube(frame,.0031,"frame",n=11)
            m.tube([(s*.091,.105,h+.181),(s*.104,.047,h+.182),(s*.109,-.010,h+.167)],.0027,"frame",n=10)
        m.tube([(-.010,.106,h+.173),(0.,.120,h+.182),(.010,.106,h+.173)],.0031,"frame",n=11)

        z_shell(m,[(h-.202,-.020,.113,.009,.009),(h-.169,-.012,.114,.023,.022),(h-.123,-.008,.119,.036,.024),
                   (h-.061,-.008,.105,.048,.036),(h-.016,-.009,.088,.053,.029),(h+.035,-.001,.098,.055,.024),
                   (h+.043,.001,.095,.044,.019)],"stone",count=58,segments=67,
                relief=lambda x,y,z,a:(x,y+.0034*math.cos(a*23+z*15),z))
        for j in range(56):
            x=(j/55*2-1)*.057
            length=.204-.061*abs(x/.057)+.014*math.sin(j*3.19)
            m.tube([(x,.101-.022*(abs(x)/.057),h+.052),(x*.91+.006,.120,h+.002),
                    (x*.78-.008,.145-.014*abs(x/.057),h-length*.62),(x*.42-.015,.125,h-length)],
                   [.0027,.0035,.0025,.0007],"stone_dark" if j%5==0 else "stone",n=7)
        for s in (-1,1):
            for k in range(12):
                m.tube([(s*.010,.112,h+.085+k*.001),(s*.031,.119,h+.080-k*.001),
                        (s*.053,.109,h+.063-k*.001)],.0016,"stone",n=7)
    return m
