"""Seated portrait and architectural relief in the current eastern foyer."""

import math

import numpy as np
from shapely.geometry import Polygon

from model_mesh import cuboid, eased_box, loft, sphere, tube
from sculpt_sun import head_point


STATUE = ("YF-STATUE24", "YF-TOUR0")


def surface_sections(rows, wave=.02):
    measurements=np.asarray(rows,dtype=float)
    values=np.linspace(0,len(rows)-1,(len(rows)-1)*10+1)
    radii=[]
    for t in values:
        i=min(len(rows)-2,int(t));f=t-i
        a,b,c,d=measurements[max(0,i-1)],measurements[i],measurements[i+1],measurements[min(i+2,len(rows)-1)]
        radii.append(b+.5*((c-a)*f+(2*a-5*b+4*c-d)*f*f+(-a+3*b-3*c+d)*f**3))
    rings=[]
    for i,(z,x,y,rx,ry) in enumerate(radii):
        u=i/(len(radii)-1)
        out=[]
        for a in np.linspace(0,math.tau,112,endpoint=False):
            folds=(math.sin(a*7+12*u)+.41*math.cos(a*17-21*u))*.44*wave*math.sin(math.pi*u)**.5
            extra=math.sin(a*3+2.9*u)*wave*.35
            out.append((x+(rx+folds+extra)*math.sin(a),y-(ry+folds)*math.cos(a),z))
        rings.append(out)
    return loft(rings)


def flexed_limb(sections, folds=.023):
    coordinates=np.asarray(sections,dtype=float)
    centers=coordinates[:,:3];n=len(centers)
    samples=[]
    for i in range(n-1):
        a,b,c,d=coordinates[max(0,i-1)],coordinates[i],coordinates[i+1],coordinates[min(n-1,i+2)]
        for f in np.linspace(0,1,14,endpoint=False):
            samples.append(b+.5*((c-a)*f+(2*a-5*b+4*c-d)*f*f+(-a+3*b-3*c+d)*f**3))
    samples.append(coordinates[-1])
    sample=np.array(samples)
    tangents=np.gradient(sample[:,:3],axis=0)
    rings=[]
    for i,(x,y,z,a,b) in enumerate(sample):
        forward=tangents[i]/np.linalg.norm(tangents[i])
        normal=np.cross(forward,(0.,0.,1.))
        if np.linalg.norm(normal)<.08:
            normal=np.cross(forward,(0.,1.,0.))
        normal/=np.linalg.norm(normal)
        binormal=np.cross(forward,normal)
        origin=np.array([x,y,z])
        u=i/(len(samples)-1)
        ring=[]
        for t in np.linspace(0.,math.tau,64,endpoint=False):
            fold=folds*(math.sin(29*u+4*t)*.31+math.sin(78*u+9*t)*.13
                        +.44*math.sin(38*u+2*t))*math.sin(math.pi*u)**.47
            ring.append(tuple(origin+(a+fold)*math.cos(t)*normal+(b+fold)*math.sin(t)*binormal))
        rings.append(ring)
    return loft(rings)


def facial_landmarks(angle, x, z):
    side=abs(x)
    taper=max(0.,math.cos(angle))**.65
    # The narrow eyelid opening is sculpted into the head contour.
    d=(side-.063)/.032
    margin=(1.0-min(1.,abs(d))**2)**.63
    eye_center=1.625+.004*d
    upper=eye_center+.0062*margin
    lower=eye_center-.0039*margin
    gaussian=math.exp(-d**6)
    rim=gaussian*(.0041*math.exp(-((z-upper)/.00275)**2)+.0027*math.exp(-((z-lower)/.0027)**2))
    brow=.0078*math.exp(-((side-.063)/.033)**2-((z-1.653+.09*(side-.057))/.0082)**2)
    lens=.0026*math.exp(-d**4-((z-eye_center)/.0053)**2)
    pupil=-.00205*math.exp(-((side-.063)/.0052)**2-((z-eye_center)/.0034)**2)
    center=1.530+.0057*math.sin(math.pi*min(1.,side/.069))-.0129*(side/.069)**2
    moustache=.0067*math.exp(-((side-.029)/.025)**2-((z-center)/.0075)**2)
    moustache*=1+.19*math.cos(630*side+132*z)
    width=math.exp(-(side/.047)**4)
    crease_z=1.5115+.0030*math.cos(side/.047*math.pi)
    mouth=(.0024*math.exp(-((z-(crease_z-.006))/.0039)**2)
            -.0038*math.exp(-((z-crease_z)/.0018)**2))*width
    return -(rim+brow+lens+pupil+moustache+mouth)*taper


def collar_and_head(add, face_fit):
    rings=[]
    for z in np.linspace(1.399,1.80,196):
        profile=[]
        for a in np.linspace(-math.pi,math.pi,264,endpoint=False):
            x,y,_=head_point(a,z)
            profile.append((x,y+facial_landmarks(a,x,z),z))
        rings.append(profile)
    face_fit("sculpture",loft(rings),True)
    hair=[]
    for j in range(61):
        s=j/60
        profile=[]
        for a in np.linspace(-math.pi,math.pi,210,endpoint=False):
            bulk=(.5-.5*math.cos(a))**.59
            line=1.762-.136*bulk+.010*math.sin(2*a+.14)-.008*math.exp(-((abs(a)-1.39)/.24)**2)
            z=line+(1.800-line)*s
            x,y,_=head_point(a,z)
            helical=a+.5*s+.15*math.sin(3*a)
            height=(.0028+.0021*math.sin(17*helical)+.0007*math.sin(37*helical))*(.54+.46*math.sin(math.pi*s))
            profile.append((x+height*math.sin(a),y-height*math.cos(a),z+.0028*s*s))
        hair.append(profile)
    face_fit("sculpture_hair",loft(hair),True)
    for s in (-1,1):
        rings=[]
        outline=[(.121,1.637),(.145,1.646),(.154,1.634),(.155,1.612),(.147,1.583),
                 (.137,1.567),(.124,1.562),(.117,1.589),(.125,1.608)]
        for t,y in ((.31,-.009),(.79,-.030),(1.,-.050),(.82,-.061),(.62,-.052),(.29,-.040)):
            rings.append([(s*(.137+(x-.137)*t), y,1.608+(z-1.608)*t) for x,z in outline])
        face_fit("sculpture",loft(rings if s==1 else [list(reversed(r)) for r in rings]), True)
    for s in (-1,1):
        points=[(s*(.022+.064*t), .145-.016*math.sin(math.pi*t),1.561+.025*t)
                for t in np.linspace(0,1,22)]
        add("portrait",tube(points,.0135,14),True)


def sculpt_pose(add):
    # Centerline and front/thickness rules use the museum seated photo, checked in the foyer tour.
    # Use the established feature fields for the identity, with pose-specific transformation and garment.
    def face_fit(mat, mesh, smooth=False):
        result={"vertices":[],"faces":mesh["faces"]}
        results=result["vertices"]
        for x,y,z in mesh["vertices"]:
            h=(z-1.40)/.4
            zz=1.566+(z-1.399)*.98
            xx=x*(.92+.080*max(0.,.60-h))+.015*max(0,h)
            yy=.238+y*.88-.024*max(0.,.65-h)
            results.append((xx,yy,zz))
        add("portrait_detail" if mat in ("sculpture_detail","sculpture_hair") else
            "portrait_shadow" if mat=="sculpture_shade" else "portrait",result,smooth)
    add("portrait",surface_sections([
        (.82,0.,.125,.355,.209),(.893,-.006,.129,.387,.224),(.955,-.010,.136,.379,.218),
        (1.04,-.012,.162,.332,.191),(1.156,-.009,.178,.311,.172),(1.285,-.005,.198,.318,.173),
        (1.404,-.007,.206,.333,.165),(1.474,-.006,.209,.305,.152),
        (1.526,0,.226,.202,.130),(1.57,0,.234,.103,.095),
    ],.012),True)
    add("portrait",surface_sections([(1.515,0,.231,.093,.070),(1.58,.003,.234,.087,.082),
                                    (1.633,.003,.243,.092,.091)],.009),True)
    collar_and_head(add,face_fit)
    for sign in (-1,1):
        zz=1.252
        path=[(sign*(.07+.047*i),.004+.008*i,zz+.005*math.sin(i*1.8)) for i in range(5)]
        add("portrait",tube(path,.012,16),True)
        add("portrait_detail",tube([(x,y-.009,z+.012) for x,y,z in path],.0035,12),True)
    seam=[(-.017+.024*math.sin(z*8.1),.010+max(0.,z-1.09)*.079,z) for z in np.linspace(.948,1.55,45)]
    add("portrait_detail",tube(seam,.008,16),True)
    for z in np.linspace(.976,1.492,7):
        x=-.017+.024*math.sin(z*8.1)+.016
        y=.010+max(0.,z-1.09)*.079
        add("portrait_detail",sphere(x,y-.014,z,.016,.009,.016,21,13),True)
    nodes={
        -1:[(-.242,.209,1.425,.133,.136),(-.368,.168,1.38,.145,.140),
            (-.471,.092,1.226,.139,.121),(-.562,.053,1.111,.117,.098),
            (-.571,-.068,1.055,.094,.079),(-.55,-.220,1.053,.075,.068)],
         1:[(.235,.203,1.432,.132,.127),(.355,.162,1.36,.145,.137),
            (.465,.096,1.208,.135,.117),(.536,.010,1.075,.113,.098),
            (.481,-.103,1.013,.090,.079),(.306,-.231,.944,.066,.051)],
    }
    for s in (-1,1):
        add("portrait",flexed_limb(nodes[s],.016),True)
        if s<0:
            forearmx,forearmy,forearmz=-.549,-.214,1.045
            add("portrait_detail",sphere(forearmx,-.303,1.023,.084,.094,.053,34,21),True)
            for j in range(4):
                x=forearmx-.050+j*.030
                z=1.013+.012*math.sin((j+.3)/4*math.pi)
                add("portrait_detail",flexed_limb([(x,-.321,z,.019,.020),
                    (x-.006,-.369,z-.009,.021,.022),(x+.002,-.383,z-.044,.013,.016),
                    (x+.009,-.367,z-.060,.008,.010)],.003),True)
            add("portrait_detail",flexed_limb([(-.484,-.276,1.046,.028,.027),(-.468,-.310,1.012,.020,.021),
                                             (-.484,-.349,.994,.013,.016)],.003),True)
        else:
            add("portrait_detail",sphere(.26,-.283,.920,.084,.096,.045,35,21),True)
            for j in range(4):
                x=.208+j*.031
                add("portrait_detail",flexed_limb([(x,-.306,.927,.020,.018),(x-.016,-.359,.909,.016,.014),
                                                 (x-.031,-.397+.006*j,.893,.011,.012)],.003),True)
            add("portrait_detail",flexed_limb([(.329,-.278,.921,.021,.018),(.346,-.335,.889,.016,.016),
                                             (.331,-.361,.878,.013,.012)],.004),True)
        splay=.235 if s>0 else .255
        add("portrait",flexed_limb([(s*.191,.067,.838,.211,.169),(s*.249,-.172,.809,.208,.162),
            (s*splay,-.410,.735,.192,.164),(s*.225,-.474,.585,.142,.119),
            (s*.165,-.466,.37,.113,.093),(s*.097,-.487,.178,.087,.077),
            (s*.089,-.544,.093,.075,.058)],.014),True)
        add("portrait_detail",surface_sections([(.022,s*.119,-.582,.110,.185),(.043,s*.119,-.585,.111,.188),
             (.071,s*.110,-.591,.107,.178),(.096,s*.098,-.556,.095,.152),
             (.128,s*.091,-.485,.081,.090),(.158,s*.089,-.459,.067,.059)],.011),True)
        x=s*.108
        add("portrait_shadow",tube([(x-.059,-.678,.085),(x,-.695,.093),(x+.055,-.668,.086)],.0043,12),True)


def auditorium_monument(h):
    z=h.z["L1"]
    loc_x,loc_y,base=28.70,-1.24,z+.308
    raw=h.group("statue.sun_yat_sen","furniture",STATUE,state="photo_estimated",level="L1",walk="obstacle",room="L1-LOBBY")

    def portrait(mat,mesh,smooth=False):
        dims={"vertices":[(loc_x-y,loc_y+x,base+zz) for x,y,zz in mesh["vertices"]],"faces":mesh["faces"]}
        return raw(mat,dims,smooth)

    sculpt_pose(portrait)
    chair=h.group("statue.armchair","furniture",STATUE,state="photo_estimated",level="L1",walk="obstacle",room="L1-LOBBY")
    chair("portrait",eased_box(loc_x-.505,loc_y-.675,loc_x+.276,loc_y+.675,base+.025,base+.163,.017))
    chair("portrait",eased_box(loc_x-.449,loc_y-.545,loc_x+.408,loc_y+.545,base+.142,base+.725,.067))
    chair("portrait",eased_box(loc_x-.415,loc_y-.447,loc_x+.365,loc_y+.447,base+.694,base+.832,.055))
    chair("portrait",eased_box(loc_x-.573,loc_y-.49,loc_x-.281,loc_y+.49,base+.716,base+1.17,.087))
    for s in (-1,1):
        yy=loc_y+s*.624
        chair("portrait",eased_box(loc_x-.480,yy-.107,loc_x+.292,yy+.107,base+.131,base+.903,.042))
        chair("portrait_detail",eased_box(loc_x-.505,yy-.159,loc_x+.337,yy+.159,base+.861,base+1.017,.061))
        chair("portrait_shadow",eased_box(loc_x+.284,yy-.092,loc_x+.303,yy+.092,base+.247,base+.832,.010))
    stage=h.group("statue.stone_dais","equipment",STATUE,state="photo_estimated",level="L1",walk="obstacle",room="L1-LOBBY")
    for a,b,c,d,e,f in [(27.3,-3.33,29.92,.86,z,z+.095),(27.38,-3.21,29.82,.74,z+.095,z+.204),
                        (27.46,-3.08,29.69,.62,z+.204,base)]:
        stage("limestone",eased_box(a,b,c,d,e,f,.031))
    back=h.group("lobby.sculpture_relief","equipment",STATUE, state="photo_estimated",level="L1",room="L1-LOBBY")
    back("stone_relief",eased_box(27.73,-4.57,27.85,2.05,z-.016,z+4.21,.025))
    back("limestone",eased_box(27.664,-4.62,27.862,2.11,z,z+.27,.017))
    # Low hills, clustered masonry and cloud bands are carved into a shared wall plane.
    for j in range(21):
        lower=-4.40+(j%6)*.96 + .08*math.sin(j)
        upper=min(1.83,lower+1.75+.19*(j%3))
        n=33
        ys=np.linspace(lower,upper,n)
        t=np.linspace(0,1,n)
        summit=np.power(np.sin(math.pi*t),.67)*(.44+.09*(j%4))
        contour=.14*np.sin(13*t+j*.71)*np.sin(math.pi*t)
        bottom=z+.54+(j//6)*.44
        verts=[(27.855,float(y),bottom+float(f)-.08) for y,f in zip(ys,contour)]
        verts.extend((27.873+.014*math.sin(i*.31),float(y),bottom+float(a+b))
                     for i,(y,a,b) in enumerate(zip(ys,summit,contour)))
        faces=[(i,i+1,i+1+n,i+n) for i in range(n-1)]
        back("stone_relief",{"vertices":verts,"faces":faces},True)
    for j in range(4):
        y=(-4.0,-2.75,-.02,1.15)[j]
        zz=z+3.22+(.20 if j%2==0 else 0.)
        vec=[(27.881,y+.90*t,zz+.13*math.sin(math.pi*t)+.032*math.sin(5*math.pi*t))
             for t in np.linspace(0,1,33)]
        back("stone_relief",tube(vec,.029,12),True)
    for j in range(16):
        y=-3.17+(j%4)*.30
        zz=z+.84+(j//4)*.22
        w=.10+.016*(j%4)
        back("stone_relief",cuboid(27.856,y,27.888,y+w,zz,zz+.085))
        ridge=[(27.876,y-.022,zz+.084),(27.906,y+w*.5,zz+.135),(27.876,y+w+.022,zz+.085)]
        back("stone_relief",tube(ridge,.012,10),True)
    lobby=next(r for r in h.rooms if r["id"]=="L1-LOBBY")
    lobby["fixture_ids"]=[key for key,row in h.rows.items() if row["room"]=="L1-LOBBY"]
