"""Sculpted clay study of the foyer bust, based on the museum's GH-P05 photograph."""

import math

import numpy as np
from shapely.geometry import Polygon

from model_mesh import ellipse, loft, prism, sphere, tube


# Height along the bust, half-width, front depth and back depth. The front is -Y.
HEAD=np.array([
    [1.399,.083,-.083,.069],[1.435,.077,-.108,.080],[1.451,.081,-.129,.089],
    [1.477,.102,-.140,.102],[1.515,.115,-.139,.115],[1.551,.122,-.128,.123],
    [1.579,.132,-.128,.129],[1.617,.133,-.132,.138],[1.654,.131,-.141,.138],
    [1.688,.130,-.143,.139],[1.725,.126,-.137,.128],[1.753,.114,-.117,.111],
    [1.774,.086,-.089,.090],[1.790,.057,-.051,.064],[1.800,.012,-.015,.020],
])
TORSO=np.array([
    [1.014,.227,-.125,.120],[1.033,.275,-.162,.139],[1.061,.309,-.180,.145],
    [1.127,.342,-.186,.155],[1.200,.374,-.183,.154],[1.248,.365,-.177,.148],
    [1.306,.341,-.162,.137],[1.347,.265,-.138,.117],[1.382,.161,-.110,.101],
    [1.424,.093,-.087,.087],[1.453,.078,-.080,.083],
])


HEAD_TANGENTS=np.gradient(HEAD[:,1:],HEAD[:,0],axis=0)
TORSO_TANGENTS=np.gradient(TORSO[:,1:],TORSO[:,0],axis=0)


def section(rows,z):
    tangents=HEAD_TANGENTS if rows is HEAD else TORSO_TANGENTS
    i=min(len(rows)-2,max(0,int(np.searchsorted(rows[:,0],z))-1))
    width=rows[i+1,0]-rows[i,0]
    t=max(0.,min(1.,(z-rows[i,0])/width))
    return ((t*t*(2*t-3)+1)*rows[i,1:]+(t*t*(t-2)+t)*width*tangents[i]
            +t*t*(3-2*t)*rows[i+1,1:]+t*t*(t-1)*width*tangents[i+1])


def normal_field(x,z):
    """Landmark relief is part of the head surface, including the nose, sockets and cheeks."""
    s=abs(x)

    def g(a,b,c,d):
        return math.exp(-((s-a)/c)**2-((z-b)/d)**2)

    nose=.024*g(0,1.623,.020,.058)+.039*g(0,1.567,.022,.026)+.018*g(.025,1.555,.015,.012)
    nose-=.009*g(.023,1.545,.012,.006)
    orbital=-.024*g(.062,1.628,.039,.027)+.013*g(.065,1.653-.14*(s-.062),.046,.012)
    cheek=.023*g(.092,1.586,.036,.024)-.011*g(.109,1.538,.032,.030)+.008*g(.072,1.489,.044,.025)
    profile=.013*g(.003,1.530,.052,.016)+.013*g(0,1.473,.055,.017)-.008*g(0,1.491,.047,.008)
    cheek-=.0064*g(.052+.50*(1.561-z),1.537,.009,.032)
    center=.005*g(.023,1.671,.016,.029)-.0031*g(.007,1.667,.006,.022)
    return nose+orbital+cheek+profile+center


def face_y(x,z):
    w,front,_=section(HEAD,z)
    u=max(.00001,1-(x/w)**2)
    return front*u**.30-normal_field(x,z)*u**.27


def head_point(t,z):
    w,_,back=section(HEAD,z)
    x=w*math.sin(t)
    return (x,face_y(x,z) if abs(t)<=math.pi/2 else -back*math.cos(t),z)


def garment_y(x,z):
    w,front,_=section(TORSO,z)
    u=max(.00001,1-(x/w)**2)
    gather=.006*math.exp(-((x-(.02+.62*(1.41-z)))/.054)**2)*math.exp(-((z-1.24)/.19)**2)
    loosen=.0038*math.sin(29*x+7*z)*math.exp(-((z-1.19)/.20)**2)
    return front*u**.25-gather-loosen


def mapped_relief(plan,field,depth=.005,subdivisions=0):
    raw=prism(plan,-depth*.27,depth*.70)
    vertices=raw["vertices"]
    faces=raw["faces"]
    if subdivisions:
        faces=[(f[0],f[j],f[j+1]) for f in faces for j in range(1,len(f)-1)]
        for _ in range(subdivisions):
            known={}

            def midpoint(a,b):
                key=tuple(sorted((a,b)))
                if key not in known:
                    known[key]=len(vertices)
                    vertices.append(tuple((x+y)*.5 for x,y in zip(vertices[a],vertices[b])))
                return known[key]

            next_faces=[]
            for a,b,c in faces:
                d,e,f=midpoint(a,b),midpoint(b,c),midpoint(c,a)
                next_faces.extend(((a,d,f),(d,b,e),(f,e,c),(d,e,f)))
            faces=next_faces
    return {"vertices":[(x,field(x,z)-h,z) for x,z,h in vertices],"faces":faces}


def eyes(add):
    for sign in (-1,1):
        cx=sign*.063
        u=np.linspace(-1,1,43)
        center=lambda t: 1.625 + sign*t*.004
        upper=[(cx+t*.030,center(t)+.0076*(1-t*t)**.68) for t in u]
        lower=[(cx+t*.030,center(t)-.0044*(1-t*t)**.55) for t in u]
        lens=Polygon(upper+lower[-2:0:-1])
        add("sculpture_eye",mapped_relief(lens,lambda x,z:face_y(x,z)-.0027,.003,1),True)
        for trace,r,deep in ((upper,.0021,.0025),(lower,.0014,.0024)):
            add("sculpture",tube([(x,face_y(x,z)-deep,z) for x,z in trace],r,12),True)
        x,h=cx+.0015,center(0)
        y=face_y(x,h)-.0049
        add("sculpture_detail",sphere(x,y,h,.0044,.0019,.0038,24,14),True)
        # Eye sockets and furrow have graduated edges around the upper lid.
        crease=[(cx+t*.032,center(t)+.0155*(1-.86*t*t)) for t in u[2:-2]]
        add("sculpture_shade",tube([(x,face_y(x,z)-.0017,z) for x,z in crease],.0016,10),True)
        crown=[]
        bottom=[]
        for v in np.linspace(0,1,27):
            x=sign*(.029+.079*v)
            z=1.6487+.0106*math.sin(v*2.45)-.0135*v*v
            thickness=.0044+.0081*math.sin(v*math.pi)**.7-.0031*v
            crown.append((x,z+thickness*.56))
            bottom.append((x,z-thickness*.52))
        add("sculpture_detail",mapped_relief(Polygon(crown+bottom[::-1]),face_y,.0037,1),True)


def expression(add):
    for sign in (-1,1):
        x=sign*.0206
        z=1.5453
        add("sculpture_shade",sphere(x,face_y(x,z)+.001,z,.010,.0029,.0041,24,14),True)
        cheek=[]
        for t in np.linspace(0,1,39):
            u=sign*(.037+.036*t)
            z=1.550-.041*t
            cheek.append((u,face_y(u,z)-.0006,z))
        add("sculpture",tube(cheek,.00185,12),True)
        top=[]
        bottom=[]
        for t in np.linspace(0,1,39):
            x=sign*(.0009+.066*t)
            h=1.530+.0065*math.sin(math.pi*t)-.0145*t**2
            thick=(.008+.0101*math.sin(math.pi*t)**.66)*(1-.7*t**2)
            top.append((x,h+thick*.57))
            bottom.append((x,h-thick*.58))
        add("sculpture_detail",mapped_relief(Polygon(top+bottom[::-1]),face_y,.0065,1),True)
        for i in range(12):
            t=(i+.46)/14
            x=sign*(.003+.059*t)
            z=1.531+.0060*math.sin(math.pi*t)-.0150*t*t+.0013*math.sin(i*3.6)
            points=[(a,face_y(a,b)-d,b) for a,b,d in ((x,z,.003),(x+sign*.004,z-.0017,.0045),
                       (x+sign*.007,z-.003-.001*math.cos(i*2),.0033))]
            add("sculpture_shade",tube(points,.00096,9),True)
    lip=[]
    for x in np.linspace(-.051,.051,54):
        z=1.513+.0031*math.cos(x/.051*math.tau)-.001
        lip.append((x,face_y(x,z)-.0032,z))
    add("sculpture_shade",tube(lip,.00155,13),True)
    lower=[(x,face_y(x,1.504)-.0025,1.504+.003*(1-(x/.044)**2)) for x in np.linspace(-.044,.044,28)]
    add("sculpture",tube(lower,.0036,14),True)


def ears(add):
    for sign in (-1,1):
        outline=[(.126,1.636),(.137,1.650),(.153,1.646),(.163,1.633),(.163,1.608),(.153,1.582),
                 (.141,1.563),(.124,1.557),(.121,1.584),(.129,1.607),(.126,1.636)]
        points=np.asarray(outline[:-1])
        guide=[]
        for i,p in enumerate(points):
            a,b,c,d=points[(i-1)%len(points)],p,points[(i+1)%len(points)],points[(i+2)%len(points)]
            guide.extend(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3)
                         for t in np.linspace(0,1,7,endpoint=False))
        rings=[]
        for t,y,offset in ((.38,.006,-.012),(.78,-.027,-.005),(1.,-.050,-.001),(.84,-.068,-.001),
                           (.67,-.071,-.001),(.41,-.065,-.002),(.19,-.055,-.002)):
            rings.append([(sign*(.143+(x-.143)*t+offset),y,1.601+(z-1.601)*t) for x,z in guide])
        add("sculpture",loft(rings if sign==1 else [r[::-1] for r in rings]),True)
        add("sculpture_shade",tube([(sign*(.143+(x-.143)*.70),-.067,1.601+(z-1.601)*.70) for x,z in guide[5:-14]],.0026,14),True)
        add("sculpture",tube([(sign*.133,-.070,1.572),(sign*.140,-.077,1.591),(sign*.151,-.069,1.611),
                              (sign*.147,-.065,1.629)],.0038,14),True)


def combed_hair(add):
    def hairline(t):
        # Receding over the temples with an irregular, high central hairline.
        return (1.773-.134*(.5-.5*math.cos(t))**.61-.017*math.exp(-((abs(t)-1.46)/.22)**2)
                +.0044*math.sin(3*t)+.0032*math.sin(17*t)*max(0,math.cos(t)))

    rings=[]
    for j in range(82):
        s=j/81
        ring=[]
        for t in np.linspace(-math.pi,math.pi,248,endpoint=False):
            z=hairline(t)+(1.800-hairline(t))*s
            x,y,h=head_point(t,z)
            wave=(.0044+.0050*math.sin(17*(t+.48*s*s)+.71*math.sin(5*t))+.0016*math.sin(41*t+8*s))
            relief=.00085+max(0.,wave)*math.sin(math.pi*(s*.91+.04))**.72
            ring.append((x+relief*math.sin(t),y-relief*math.cos(t),h+.0034*s*s))
        rings.append(ring)
    add("sculpture_hair",loft(rings),True)
    for t0 in (-1.23,-1.07,-.91,-.73,-.54,-.35,-.17,.04,.25,.47,.68,.88,1.07,1.23):
        path=[]
        for s in np.linspace(.12,.76,34):
            t=t0+.22*s*s+(t0*.22*s)
            z=hairline(t)+(1.80-hairline(t))*s
            x,y,z2=head_point(t,z)
            relief=.0049+.0027*math.sin(s*math.pi)
            path.append((x+relief*math.sin(t),y-relief*math.cos(t),z2+.0034*s*s))
        add("sculpture_hair",tube(path,.00155,12),True)


def torso(add):
    rings=[]
    for j in range(121):
        z=1.014+(1.454-1.014)*j/120
        w,_,back=section(TORSO,z)
        ring=[]
        for t in np.linspace(-math.pi,math.pi,176,endpoint=False):
            x=w*math.sin(t)
            y=garment_y(x,z) if abs(t)<=math.pi/2 else -back*math.cos(t)
            edge=(1.-min(1.,(z-1.014)/.112))+.58*abs(math.sin(t))**8
            cz=z+edge*(.0051*math.sin(11*t+63*z)+.0048*math.sin(23*t-101*z))
            cy=y+edge*.0063*math.cos(74*z+13*t)
            ring.append((x,cy,cz))
        rings.append(ring)
    add("sculpture",loft(rings),True)
    for sign in (-1,1):
        outline=[(.002,1.380),(.023,1.422),(.090,1.450),(.122,1.425),(.137,1.372),
                 (.119,1.344),(.077,1.315),(.044,1.313),(.025,1.326),(.011,1.348)]
        edge=Polygon([(sign*x,z) for x,z in outline]).buffer(.009,quad_segs=6)

        def collar(x,z):
            return garment_y(x,z)-.008-.014*math.exp(-((abs(x)-.073)/.057)**2)

        add("sculpture_hair",mapped_relief(edge,collar,.009,2),True)
        path=[(x,collar(x,z)-.008,z) for x,z in edge.exterior.coords]
        add("sculpture_detail",tube(path,.00165,12),True)
    seam=[(.008+.008*math.sin(z*7),garment_y(.008,z)-.006,z) for z in np.linspace(1.042,1.386,48)]
    add("sculpture_detail",tube(seam,.0044,14),True)
    for x,z in ((.029,1.313),(.034,1.215)):
        y=garment_y(x,z)-.006
        add("sculpture_hair",tube([(x,y+.002,z),(x,y-.008,z)],.018,28),True)
        path=[(x+.013*math.sin(t),y-.010,z+.013*math.cos(t)) for t in np.linspace(0,math.tau,48)]
        add("sculpture_detail",tube(path,.00175,11),True)


def sculpt_bust(add):
    torso(add)
    rings=[[head_point(t,z) for t in np.linspace(-math.pi,math.pi,224,endpoint=False)]
           for z in np.linspace(1.399,1.800,159)]
    add("sculpture",loft(rings),True)
    eyes(add)
    expression(add)
    ears(add)
    combed_hair(add)
