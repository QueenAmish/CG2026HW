"""Zhong Rongguang's portrait and separate, switchable 2021 courtyard sculptures."""

import math

import numpy as np
from scipy.interpolate import PchipInterpolator
from shapely.geometry import Polygon

from rong_common import BUST_LOCAL, cuboid, eased_box, ellipse, loft, prism, sphere, tube, turned

ROWS=(
 (.343,.016,.042,.025),(.359,.058,.070,.009),(.389,.083,.091,.002),
 (.418,.097,.098,.006),(.452,.107,.101,.005),(.492,.129,.111,.005),
 (.536,.136,.109,.013),(.574,.125,.106,.014),(.604,.130,.105,.019),
 (.641,.136,.114,.018),(.674,.133,.118,.020),(.710,.122,.113,.020),
 (.738,.101,.093,.021),(.754,.069,.068,.021),(.762,.030,.034,.021),
)


def estimate_face(theta,height,rx,ry,center):
    x=rx*math.sin(theta)
    projection=math.cos(theta)
    y=center-ry*projection
    if projection<=0:
        return x,y,height
    def peak(a,b,wx,wz,m):
        return m*math.exp(-((x-a)/wx)**2-((height-b)/wz)**2)
    pair=lambda a,b,wx,wz,m: peak(a,b,wx,wz,m)+peak(-a,b,wx,wz,m)
    form=(pair(.076,.526,.040,.044,.018)+pair(.066,.583,.041,.023,-.008)
          +pair(.048,.608,.039,.014,.008)+peak(0,.546,.022,.047,.031)
          +peak(0,.522,.023,.019,.040)+pair(.025,.514,.013,.012,.013)
          +peak(0,.473,.037,.013,.014)+peak(0,.453,.031,.012,.011)
          +peak(0,.397,.050,.019,.011)+pair(.050,.448,.026,.024,-.006)
          +pair(.098,.452,.025,.026,-.009)+pair(.028,.482,.014,.025,.003))
    return x,y-form*max(0.,projection)**.65,height


def glass_round(add,c):
    def rim(rad,xx,zz):
        return [(c+rad*xx*math.cos(t),-.107-.009*math.sin(t),
                 .575+rad*zz*math.sin(t)) for t in np.linspace(0.,math.tau,45)]
    add("portrait_dark",tube(rim(1.,.041,.035),.0036,11),True)
    ext=c+math.copysign(.04,c)
    add("portrait_dark",tube(((ext,-.107,.575),(ext+math.copysign(.012,c),-.084,.579),
                              (math.copysign(.142,c),-.010,.582),(math.copysign(.139,c),.018,.564)),.0039,10))
    brow=[(c+.025*math.cos(t),-.086-.012*math.sin(t),
           .571+.0065*math.sin(t)) for t in np.linspace(.15,math.pi-.14,22)]
    add("portrait",tube(brow,.0025,8),True)
    add("portrait",sphere(c,-.087,.569,.023,.009,.0078,24,12),True)
    add("portrait_dark",sphere(c+.002,-.096,.569,.0047,.0013,.0043,15,8),True)


def sculpt_bust(model):
    x,y,z=BUST_LOCAL
    person="L1-HISTORY"
    pedestal=model.fixture(person,"zhong_portrait_pedestal","pedestal",point=(x,y,z),
                          kind="exhibit",state="photo_estimated")
    pedestal("granite",eased_box(-.344,-.273,.344,.267,0.,.054,.012))
    pedestal("stone",eased_box(-.327,-.249,.327,.252,.045,.898,.021))
    pedestal("stone_light",eased_box(-.343,-.269,.343,.268,.891,.940,.014))
    pedestal("stone_light",eased_box(-.275,-.264,.275,-.245,.155,.819,.010))
    model.sign("sign.zhong_name","钟荣光博士",(x,y-.268,z+.751),0.,.065,("RG-INTERVIEW",),"L1",person)
    model.sign("sign.zhong_dates","1866–1942",(x,y-.267,z+.664),0.,.043,("RG-INTERVIEW","RG-ZHONG"),"L1",person)
    for i,words in enumerate(("中山大学校史陈列","纪念教育先贤")):
        model.sign("sign.zhong_curatorial_caption_"+str(i+1),words,(x,y-.267,z+.542-i*.087),
                   0.,.032,("RG-INTERVIEW",),"L1",person)

    portrait_z=z+.938
    add=model.fixture(person,"zhong_rongguang","sculpted_bust",point=(x,y,portrait_z),
                      kind="exhibit",state="photo_estimated")
    torso_profile=(
        (.001,.218,.128),(.034,.226,.129),(.110,.245,.125),(.175,.268,.116),
        (.228,.290,.111),(.261,.300,.100),(.279,.279,.091),(.314,.225,.081),
        (.345,.155,.072),(.359,.116,.077),(.374,.083,.078))
    tailoring=PchipInterpolator([r[0] for r in torso_profile],[r[1:] for r in torso_profile],axis=0)
    torso=[]
    for h in np.linspace(.001,.374,50):
        rx,ry=tailoring(h)
        ring=[]
        for t in np.linspace(0.,math.tau,104,endpoint=False):
            px=rx*math.cos(t)
            py=.009+ry*math.sin(t)
            if py<0:
                indentation=.007*math.exp(-((abs(px)-.166)/.042)**2-((h-.199)/.058)**2)
                folds=.0048*math.sin(41*abs(px)+7.2*h)*math.exp(-((abs(px)-.218)/.033)**2)
                py+=indentation+folds
            ring.append((px,py,h))
        torso.append(ring)
    add("portrait",loft(torso),True)
    neck=[ellipse(.001,.013,h,a,b,54) for h,a,b in (
        (.245,.102,.085),(.318,.091,.080),(.374,.084,.072),(.411,.073,.076))]
    add("portrait",loft(neck),True)
    head=[]
    skin=PchipInterpolator([r[0] for r in ROWS],[r[1:] for r in ROWS],axis=0)
    for h in np.linspace(ROWS[0][0],ROWS[-1][0],106):
        rx,ry,c=skin(h)
        head.append([estimate_face(t,h,rx,ry,c) for t in np.linspace(-math.pi,math.pi,153,endpoint=False)])
    add("portrait",loft(head),True)
    for s in (-1,1):
        add("portrait",sphere(s*.132,.002,.527,.022,.022,.053,29,19),True)
        add("portrait",sphere(s*.137,-.010,.491,.012,.010,.016,20,12),True)
        glass_round(add,s*.057)
        rim=[(s*(.134+.013*math.sin(t)),-.006-.012*math.sin(t),.529+.039*math.cos(t))
             for t in np.linspace(.29,math.pi*.893,23)]
        add("portrait",tube(rim,.0042,9),True)
        add("portrait_dark",sphere(s*.018,-.131,.510,.008,.0028,.0021,17,8),True)
    add("portrait_dark",tube(((-.016,-.116,.581),(-.009,-.122,.587),(0.,-.130,.589),
                              (.010,-.122,.587),(.016,-.117,.580)),.0047,9),True)
    lip=[(xx,-.095-(.0165+.004*math.exp(-(xx/.018)**2))*math.cos(xx*23),.463+.0022*math.sin(abs(xx)*84.))
         for xx in np.linspace(-.038,.037,31)]
    add("portrait_dark",tube(lip,.00125,8),True)
    hair=[]
    for j in range(23):
        level=j/22.
        heights=[]
        for a in np.linspace(-math.pi,math.pi,102,endpoint=False):
            front=max(math.cos(a),0.)
            initial=.606+.067*front+.010*front*math.sin(a+.45)
            scalp_z=initial+(.767-initial)*level
            rx,ry,center=skin(min(scalp_z,.762))
            wiggle=.0035+.0009*math.sin(a*39.+level*12.)*math.sin(math.pi*level)**.55
            taper=1.-.92*max(0.,scalp_z-.762)/.005
            heights.append(((rx+wiggle)*math.sin(a)*taper+.003*level**4,
                            center-(ry+wiggle)*math.cos(a)*taper,scalp_z))
        hair.append(heights)
    add("portrait_dark",loft(hair),True)
    def chest(x,h):
        a,b=tailoring(h)
        return .009-b*math.sqrt(max(0.,1.-(x/a)**2))
    panel=((-0.084,.332),(.088,.331),(.117,.269),(.085,.208),(.025,.021),(-.023,.021),(-.087,.212),(-.114,.266))
    def fitted_panel(polygon,offset,weighting):
        from shapely import constrained_delaunay_triangles
        # Split horizontal bands to follow the actual curvature of the carving.
        from shapely.geometry import box
        shape=Polygon(polygon)
        rows=np.linspace(shape.bounds[1],shape.bounds[3],37)
        vertices=[]
        faces=[]
        indices={}
        for low,high in zip(rows[:-1],rows[1:],strict=True):
            patch=shape.intersection(box(-1.,low,1.,high))
            for tri in constrained_delaunay_triangles(patch).geoms:
                corners=list(tri.exterior.coords)[:-1]
                a,b,c=corners
                if (b[0]-a[0])*(c[1]-a[1])<(b[1]-a[1])*(c[0]-a[0]):
                    corners.reverse()
                face=[]
                for u,v in corners:
                    key=round(u,8),round(v,8)
                    if key not in indices:
                        indices[key]=len(vertices)
                        vertices.append((u,chest(u,v)-offset-weighting(u,v),v))
                    face.append(indices[key])
                if len(set(face))==3:
                    faces.append(tuple(face))
        return {"vertices":vertices,"faces":faces}
    add("portrait",fitted_panel(panel,.004,lambda a,b:0.),True)
    for s in (-1,1):
        lapel=[(s*a,b) for a,b in ((.075,.346),(.121,.321),(.170,.246),(.136,.233),(.157,.209),
                                   (.080,.106),(.030,.009),(.039,.098),(.060,.234))]
        add("portrait",fitted_panel(lapel,.003,lambda a,b:.006*(1.-abs(a)/.21)),True)
        hem=[(s*a,chest(s*a,h)-.004,h) for a,h in ((.120,.320),(.145,.283),(.167,.246),(.140,.237))]
        add("portrait_dark",tube(hem,.0014,8),True)
        folds=[(s*a,chest(s*a,h)-.005,h) for a,h in ((.069,.319),(.050,.282),(.025,.254))]
        add("portrait",tube(folds,.0028,9),True)
    tie=((-0.017,.300),(.016,.300),(.025,.274),(.014,.247),(.032,.134),(.026,.106),
         (.002,.069),(-.024,.092),(-.036,.133),(-.015,.248),(-.024,.273))
    add("portrait_dark",fitted_panel(tie,.009,lambda a,b:.008*math.exp(-(a/.022)**2)),True)
    add("portrait_dark",sphere(0.,chest(0.,.281)-.010,.281,.022,.012,.026,24,17),True)
    model.landmarks.append({"id":"zhong_rongguang","type":"portrait_support","point_local":[x,y,z],
                            "display_statue_z_m":[round(portrait_z,3),round(portrait_z+.77,3)],
                            "identity_source":"RG-INTERVIEW","portrait_scope":"形貌参照称谓、圆眼镜、颧面、短发、西服领带；台铭原刻录文未采用"})


def lion(model,x,y,surface,west):
    ground=surface(x,y)[2]
    code="west" if west else "east"
    group=model.group("historic.lion."+code,"historic_sculpture",("RG-NORTH21",),level="historic_2021",
                     state="photo_estimated",extras={"current_status":"unresolved","scene_variant":"2021 courtyard only"})
    def form(mat,shape,smooth=False):
        from rong_common import transformed
        group(mat,transformed(shape,(x,y,ground+.745),math.pi),smooth)
    base=model.group("historic.plinth."+code,"foundation",("RG-NORTH21",),level="historic_2021",state="photo_estimated")
    edges=((-.466,-.349,.466,.361,-.091,.119,.023),
           (-.425,-.307,.425,.314,.102,.673,.014),(-.445,-.331,.443,.341,.656,.753,.025))
    for a,b,c,d,z0,z1,r in edges:
        base("stone",eased_box(x+a,y+b,x+c,y+d,ground+z0,ground+z1,r))
    form("stone",eased_box(-.331,-.245,.329,.228,-.013,.047,.022))
    form("stone",sphere(0.,.085,.271,.214,.214,.266,29,19),True)
    form("stone",sphere(0.,-.096,.364,.222,.166,.238,31,22),True)
    form("stone",sphere(0.,-.146,.587,.211,.151,.176,33,22),True)
    form("stone",sphere(0.,-.275,.552,.125,.084,.084,32,20),True)
    form("portrait_dark",sphere(0.,-.344,.508,.083,.024,.029,24,16),True)
    form("stone",sphere(0.,-.346,.584,.061,.041,.041,27,16),True)
    for s in (-1,1):
        form("stone",sphere(s*.169,-.102,.660,.069,.060,.071,20,14),True)
        form("stone",sphere(s*.152,-.301,.582,.081,.070,.058,27,17),True)
        form("portrait_dark",sphere(s*.071,-.271,.642,.030,.026,.021,25,14),True)
        form("stone",sphere(s*.074,-.283,.647,.034,.030,.014,23,16),True)
        hold=(west and s<0)
        paw=.197 if hold else .065
        form("stone",tube(((s*.154,-.061,.418),(s*.187,-.168,.274),
                          (s*.194,-.215,paw+.048)),.067,21),True)
        form("stone",sphere(s*.198,-.235,paw,.085,.073,.049,26,16),True)
        for toe in (-.044,.0,.045):
            form("stone",sphere(s*.198+toe,-.287,paw-.012,.029,.034,.029,17,13),True)
        form("stone",sphere(s*.139,.104,.118,.106,.128,.098,25,17),True)
        for a in np.linspace(-1.32,1.11,9):
            cx=s*(.161+.034*math.cos(a))
            hh=.491+.193*math.sin(a)
            curve=[(cx+s*.033*math.sin(t),-.203+.027*math.cos(t),hh+.031*math.sin(t+.42)) for t in np.linspace(0,6.03,19)]
            form("stone",tube(curve,.012,9),True)
    form("stone",tube(((.130,.162,.084),(.212,.203,.122),(.239,.195,.226),
                      (.225,.146,.355),(.192,.102,.390)),.029,13),True)
    if west:
        form("granite",sphere(-.200,-.232,.117,.091,.100,.090,29,18),True)
    else:
        form("stone",sphere(.237,-.203,.078,.074,.069,.048,19,13),True)
    model.landmarks.append({"id":"lion_"+code,"type":"historic_support","point_local":[x,y,ground],"historical_variant":"2021",
             "photo_status":"presence documented in 2021; stylized forms and placements; current unknown"})


def sculpture(model,surface):
    sculpt_bust(model)
    for x,flag in ((-2.96,True),(2.96,False)):
        lion(model,x,7.36,surface,flag)
