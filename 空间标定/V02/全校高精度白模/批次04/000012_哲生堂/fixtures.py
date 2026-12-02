"""Physical props built against public views of the 571 rooms."""
import math

import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

from furniture_common import (along_x_ring, cabinet, chair, lens_bench, monitor, scope,
                              shelf_wall, table)
from kit import Plane, cube, eased, ellipse, loft, oval, prism, revolve, rod, shift


def circuit(add,x,y,z):
    for i,(w,h,d) in enumerate(((.47,.27,.47),(.44,.20,.43),(.42,.13,.36))):
        x1=x-w/2
        body=eased(x1,y-d/2,x1+w,y+d/2,z,z+h,.026)
        add("equipment" if i==0 else "metal",body)
        add("glass_matte",eased(x1+.044,y-d/2-.014,x1+w*.64,y-d/2+.013,z+.043,z+h-.025,.011))
        for j in range(4):
            bx=x1+w-.040-.038*j
            add("joinery",rod([(bx,y-d/2-.027,z+h*.59),(bx,y-d/2-.007,z+h*.59)],.011,12),True)
        for j in range(5):
            w0=x1+.043+j*.027
            add("trim",cube(w0,y-d/2-.016,w0+.012,y-d/2+.006,z+.023,z+.033))
        z+=h+.011


def lab_desk(add,x,y,z,len_=1.93,face=1,amount=1,drawers=True):
    table(add,x,y,z,len_,.676,.79,trim="stone_soft",lab=drawers)
    for i in range(amount):
        mx=x+(i-(amount-1)*.5)*.655
        monitor(add,mx,y,z+.79,face)
    chair(add,x,y-face*.72,z,angle=math.pi if face<0 else 0)


def sink_set(add,x,y,z,w=1.28):
    cabinet(add,x,y,z,w,.61,.89)
    rim=box(x-w*.28,y-.205,x+w*.29,y+.244).difference(box(x-w*.225,y-.155,x+w*.235,y+.164))
    add("metal",prism(rim,z+.893,z+.922))
    inner=box(x-w*.225,y-.155,x+w*.235,y+.164)
    add("stone",prism(inner,z+.868,z+.891))
    path=[(x+w*.29,y+.211,z+.901),(x+w*.29,y+.211,z+1.144),
          (x+w*.29,y+.181,z+1.178),(x+w*.29,y+.098,z+1.18),
          (x+w*.29,y+.033,z+1.14),(x+w*.29,y+.001,z+1.102)]
    add("metal",rod(path,.012,14),True)
    add("metal",revolve(x+w*.29,y+.21,[(z+.891,.031),(z+.937,.024)],18),True)
    add("trim",oval(x+w*.31,y+.195,z+.995,.035,.02,.028,14,9),True)


def rolling_cart(add,x,y,z,l=.74,w=.56,hi=.74):
    for i in (-1,1):
        for j in (-1,1):
            xx=x+i*(l*.43)
            yy=y+j*(w*.39)
            add("metal",rod([(xx,yy,z+.063),(xx,yy,z+hi-.015)],.018,13),True)
            add("equipment",rod([(xx-.024,yy,z+.045),(xx+.024,yy,z+.045)],.043,16),True)
    for hh in (.17,hi-.052):
        add("stone_light",eased(x-l/2,y-w/2,x+l/2,y+w/2,z+hh,z+hh+.043,.009))
    add("metal",rod([(x+l*.36,y-w*.49,z+hi-.051),(x+l*.53,y-w*.53,z+hi+.116),
                     (x+l*.53,y+w*.53,z+hi+.116),(x+l*.36,y+w*.49,z+hi-.051)],.016,12),True)


def rack(add,x,y,z,high=1.88,width=.66):
    a,b=x-width*.5,x+width*.5
    f=y-.371
    add("equipment",eased(a,f+.082,b,y+.342,z+.05,z+high-.038,.019))
    for u in (a,b):
        add("metal",eased(u-.014,f-.031,u+.023,y+.352,z+.055,z+high,.008))
    for h in (.028,high-.044):
        add("metal",eased(a,f-.02,b,y+.36,z+h,z+h+.040,.009))
    add("metal",eased(a+.028,f-.013,b-.03,f+.027,z+.071,z+high-.062,.008))
    for i,z0 in enumerate(np.linspace(z+.165,z+high-.19,8)):
        d=.027 if i in (1,5) else .011
        add("joinery",eased(a+.047,f-.031-d,b-.044,f+.005,z0,z0+.13,.008))
        for k in range(5):
            f0=a+.064+k*.035
            add("fixture_light" if (i+k)%5==0 else "metal",cube(f0,f-.046-d,f0+.016,f-.030-d,z0+.041,z0+.049))
        if i in (1,5):
            add("screen",eased(a+.089,f-.04-d,a+.28,f-.029-d,z0+.055,z0+.120,.006))
            add("metal",rod([(b-.100,f-.054-d,z0+.043),(b-.100,f-.054-d,z0+.105)],.014,12),True)
    for u in (a+.061,b-.061):
        for v in (y-.239,y+.25):
            add("equipment",revolve(u,v,[(z,.034),(z+.05,.034)],16),True)


def nano(add,x,y,z):
    lab_desk(add,x-.80,y-.74,z,1.75,1,2)
    L,W,H=2.46,.82,.975
    table(add,x,y+.64,z,L,W,H,"joinery",False)
    yy=y+.64
    z0=z+H
    add("stone_light",eased(x-1.14,yy-.41,x+1.14,yy+.392,z0,z0+.418,.075))
    for u in (-.68,-.31,.40):
        add("trim",eased(x+u-.014,yy-.401,x+u+.014,yy+.357,z0+.052,z0+.413,.005))
    add("glass_matte",eased(x+.02,yy-.417,x+.526,yy-.394,z0+.207,z0+.345,.015))
    for i in range(6):
        q=x+.589+i*.065
        add("metal",cube(q,yy-.418,q+.018,yy-.399,z0+.087,z0+.17))
    add("joinery",rod([(x+1.11,yy+.28,z0+.17),(x+1.24,yy+.47,z0+.03),(x+1.28,yy+.50,z+.25),
                       (x+1.25,yy+.41,z+.028),(x+.87,yy+.26,z+.026)],.018,12),True)


def e_beam(add,x,y,z):
    table(add,x,y,z,1.29,.85,.93,"equipment",False)
    add("stone_light",eased(x-.42,y-.397,x+.42,y+.35,z+.045,z+1.04,.061))
    add("metal",eased(x-.394,y-.36,x+.40,y+.37,z+1.013,z+1.12,.031))
    shell=[(z+1.07,.195),(z+1.11,.243),(z+1.24,.263),(z+1.299,.192),
           (z+1.528,.184),(z+1.588,.268),(z+1.994,.28),(z+2.054,.249)]
    add("stone_light",revolve(x,y,shell,32),True)
    add("metal",revolve(x,y,[(z+1.114,.249),(z+1.176,.249)],34),True)
    for s in (-1,1):
        add("metal",rod([(x+s*.16,y-.284,z+1.51),(x+s*.324,y-.32,z+1.38),
                         (x+s*.357,y-.321,z+1.156),(x+s*.249,y-.218,z+1.123)],.034,16),True)
        add("equipment",oval(x+s*.314,y-.173,z+1.33,.09,.108,.099,19,13),True)
    rack(add,x+1.10,y+.092,z,1.64,.655)
    lab_desk(add,x-1.22,y+.458,z,1.37,1,2)


def optical(add,x,y,z,extended=False):
    width=1.03
    length=2.39 if extended else 2.09
    table(add,x,y,z,length,width,.89,"joinery",False)
    plane=box(x-length/2+.035,y-width*.5+.038,x+length/2-.03,y+width*.5-.036)
    sites=[]
    for dx in np.arange(-length/2+.086,length/2-.055,.082):
        for dy in np.arange(-width/2+.087,width/2-.047,.082):
            sites.append(Point(x+float(dx),y+float(dy)).buffer(.0062,quad_segs=3))
    plate=plane.difference(unary_union(sites))
    add("metal",prism(plate,z+.890,z+.924))
    v=y+.16
    add("equipment",eased(x-.889,v-.227,x+.034,v+.219,z+.924,z+1.24,.044))
    add("stone_light",cube(x-.785,v-.232,x-.389,v-.212,z+1.13,z+1.143))
    add("screen",cube(x-.759,v-.234,x-.483,v-.217,z+1.179,z+1.191))
    lens_bench(add,x+.413,y-.222,z+.924,.81)
    for i in range(3):
        dx=x+.26+i*.202
        add("metal",revolve(dx,y+.27,[(z+.924,.058),(z+.954,.049),(z+1.23,.014)],20),True)
        add("metal",oval(dx,y+.269,z+1.185,.059,.036,.058,18,11),True)
    chair(add,x-.25,y-.90,z,stool=True)


def flanged_pipe(add,x0,x1,y,z,r):
    add("metal",along_x_ring(x0,x1,y,z,r,.82*r,32),True)
    for mid in (x0+.032,x1-.034):
        disk=r*1.38
        add("stone_light",along_x_ring(mid-.033,mid+.032,y,z,disk,.87*r,34),True)
        for a in np.linspace(0,math.tau,14,endpoint=False):
            cy,cz=y+r*1.18*math.cos(a),z+r*1.18*math.sin(a)
            add("metal",rod([(mid-.043,cy,cz),(mid+.048,cy,cz)],.012 if r>.1 else .008,8),True)


def vacuum(add,x,y,z):
    for u in (x-1.42,x-.55,x+.55,x+1.49):
        for v in (y-.363,y+.363):
            add("metal",rod([(u,v,z+.058),(u,v,z+1.21)],.037,14),True)
            add("equipment",revolve(u,v,[(z+.005,.059),(z+.046,.062),(z+.075,.045)],16),True)
    for v in (y-.364,y+.364):
        for l in (.26,1.11):
            add("metal",rod([(x-1.56,v,z+l),(x+1.57,v,z+l)],.029,14),True)
    flanged_pipe(add,x-1.54,x-.62,y,z+1.205,.226)
    flanged_pipe(add,x-.64,x+.62,y,z+1.205,.165)
    flanged_pipe(add,x+.58,x+1.53,y,z+1.205,.213)
    for u,h in ((x-1.02,1.88),(x+.544,1.67),(x+1.17,1.962)):
        add("metal",revolve(u,y,[(z+1.28,.113),(z+1.321,.153),(z+1.425,.152),(z+h-.083,.087),
                                (z+h-.063,.136),(z+h,.139)],26),True)
        add("equipment",oval(u,y,z+h+.029,.070,.08,.06,15,10),True)
    for i,pos in enumerate((x-1.17,x-.59,x+.228,x+.951)):
        for sign in (-1,1):
            p=[(pos,y+sign*.14,z+1.241),(pos+sign*.125,y+sign*.38,z+1.35),
               (pos+sign*.238,y+sign*.563,z+1.47)]
            add("metal",rod(p,.054,15),True)
            end=p[-1]
            add("stone_light",oval(*end,.081,.083,.053,17,10),True)
        cord=[(pos,y-.27,z+.556),(pos+.147,y-.356,z+.26),(pos+.128,y-.514,z+.052),
              (pos+.302,y-.635,z+.027),(pos+.459,y-.645,z+.042)]
        add("joinery",rod(cord,.014,10),True)
    for x1 in (x-1.71,x+2.04):
        rack(add,x1,y+.62,z,1.77,.57)
    lab_desk(add,x+.55,y+.99,z,1.38,-1,1)


def furnace(add,x,y,z):
    p=.56
    add("stone_light",eased(x-p,y-.445,x+p,y+.445,z+.055,z+2.49,.043))
    # Front mullions and views into the chamber cabinet.
    for u in (x-.49,x+.496):
        add("metal",eased(u-.033,y-.508,u+.032,y-.386,z+.065,z+2.51,.014))
    add("glass_matte",eased(x-.459,y-.487,x+.355,y-.433,z+1.122,z+2.267,.017))
    for h,r in ((1.30,.205),(1.39,.155),(1.74,.175),(1.93,.171),(2.10,.214)):
        add("metal",revolve(x,y-.489,[(z+h-.021,r),(z+h+.044,r*.99)],28),True)
    add("stone_light",rod([(x,y-.511,z+1.33),(x,y-.512,z+2.156)],.055,17),True)
    for j in range(5):
        add("metal",rod([(x+.261+j*.049,y-.48,z+.747),(x+.26+j*.049,y-.511,z+.747)],.013,10),True)
    rack(add,x+1.06,y+.085,z,1.69,.62)
    lab_desk(add,x-1.62,y+.134,z,1.38,1)


def magnet(add,x,y,z):
    add("stone_soft",revolve(x,y,[(z+.008,.545),(z+.027,.583),(z+.414,.582),(z+.46,.55),(z+.52,.492)],33),True)
    add("metal",revolve(x,y,[(z+.44,.37),(z+.46,.325),(z+.516,.302),(z+.625,.27)],30),True)
    for u in (x-.326,x+.326):
        add("equipment",eased(u-.178,y-.338,u+.174,y+.327,z+.41,z+2.076,.045))
        add("metal",eased(u-.177,y-.354,u+.167,y+.336,z+1.861,z+2.10,.016))
    add("plaster",eased(x-.173,y-.283,x+.173,y+.312,z+.65,z+1.827,.033))
    add("metal",revolve(x,y,[(z+.59,.188),(z+.645,.209),(z+.785,.143),(z+.903,.061)],24),True)
    add("metal",rod([(x-.424,y+.08,z+1.98),(x-.647,y+.08,z+1.98),(x-.707,y+.16,z+1.79),
                      (x-.706,y+.29,z+1.10),(x-.527,y+.35,z+.95)],.023,12),True)
    lab_desk(add,x+1.53,y+.12,z,1.23,1)


def xray(add,x,y,z):
    lab_desk(add,x-1.56,y+.15,z,1.27,1)
    for key,dd in (("laue",1.14),("bench",.86)):
        u=x+(0 if key=="laue" else 1.60)
        y0=y-.014
        table(add,u,y0,z,1.31,.759,.844,"joinery",False)
        add("plaster",eased(u-dd*.5,y-.31,u+dd*.5,y+.33,z+.844,z+1.661,.044))
        add("metal",eased(u-dd*.401,y-.331,u+dd*.401,y-.278,z+.99,z+1.535,.016))
        if key=="laue":
            add("glazing",eased(u-.399,y-.353,u+.399,y-.323,z+1.019,z+1.515,.012))
            add("metal",rod([(u+.426,y-.368,z+1.194),(u+.426,y-.368,z+1.414)],.019,16),True)
            add("wood_light",revolve(u+.36,y+.065,[(z+1.651,.036),(z+1.689,.039),(z+1.795,.031)],18),True)
        else:
            add("glass_matte",eased(u-.296,y-.354,u+.145,y-.327,z+1.169,z+1.529,.013))
            for j in range(4):
                q=u-.155+.109*j
                add("screen",rod([(q,y-.366,z+1.06),(q,y-.334,z+1.06)],.017,12),True)
    rolling_cart(add,x+2.63,y-.76,z)


def electronics(add,x,y,z):
    for i in range(2):
        rack(add,x-2.14+.753*i,y+.28,z,1.83,.66)
    for i in range(3):
        u=x-.41+i*1.39
        table(add,u,y+.22,z,1.27,.71,.84,"joinery",True)
        scope(add,u+.05,y+.16,z+.84,.94)
        if i%2==0:
            circuit(add,u-.32,y+.25,z+.84)
        chair(add,u,y-.58,z,stool=True)
        for n in range(2):
            k=u-.242+.33*n
            add("metal",revolve(k,y+.12,[(z+.845,.060),(z+.882,.052),(z+1.140,.016)],16),True)
    rolling_cart(add,x-1.10,y-.71,z)


def rounded_armchair(add,x,y,z,angle=0.0):
    mod=[]
    mod.append(("wood_light",eased(-.243,-.218,.243,.211,.427,.471,.026),False))
    mod.append(("fabric",eased(-.211,-.184,.211,.188,.472,.515,.029),False))
    ps=[(.257*math.cos(q),.252*math.sin(q),.678+.082*math.sin(q))
        for q in np.linspace(-.38,math.pi+.38,39)]
    mod.append(("wood_light",rod(ps,.027,14),True))
    for s in (-1,1):
        for j in (-1,1):
            a=s*.18
            b=j*.182
            mod.append(("wood_light",rod([(a*1.09,b*1.10,.009),(a,b,.467),(a*.95,b*.94,.652 if j>0 else .607)],.022,13),True))
        mod.append(("wood_light",rod([(s*.183,.187,.479),(s*.186,.219,.742)],.017,12),True))
    mod.append(("wood_light",rod([(0,.208,.469),(0,.25,.756)],.019,13),True))
    for key,item,smooth in mod:
        add(key,shift(item,x,y,z,angle),smooth)


def sofa(add,x,y,z,width=1.68):
    add("wood",eased(x-width/2,y-.399,x+width/2,y+.396,z+.044,z+.49,.052))
    add("fabric",eased(x-width*.43,y-.389,x+width*.43,y+.368,z+.39,z+.54,.072))
    for k in (-1,1):
        a=x+k*width*.28
        add("fabric",eased(a-width*.226,y+.257,a+width*.226,y+.431,z+.507,z+.94,.073))
        a=x+k*width*.47
        add("fabric",eased(a-.081,y-.390,a+.081,y+.405,z+.307,z+.668,.046))
        for s in (-1,1):
            add("metal",revolve(x+k*width*.387,y+s*.284,[(z,.034),(z+.103,.034)],12))


def closet(add,x,y,z,width,height=1.85,doors=True):
    cabinet(add,x,y,z,width,.512,height,"doors")
    if doors:
        for i in range(2):
            u=x+(i-.50)*width*.5
            for j in range(5):
                w=height-.11-.034*j
                add("reveal",cube(u-width*.16,y-.280,u+width*.16,y-.261,z+w-.023,z+w-.008))
    else:
        shelf_wall(add,x-width/2,x+width/2,y,z,-1,"storage"+str(x))


def bench_row_chair(add,x,y,z,angle):
    for mat,item,smooth in SEAT_PARTS:
        add(mat,shift(item,x,y,z,angle),smooth)


def seat_pattern():
    parts=[
        ("fabric",eased(-.235,-.239,.235,.227,.421,.515,.037),False),
        ("fabric",loft([ellipse(0,.153,z,r,t,30) for z,r,t in
                        ((.503,.199,.032),(.563,.218,.059),(.847,.231,.076),
                         (.990,.228,.068),(1.064,.211,.060),(1.089,.167,.037))]),True),
        ("wood_light",eased(-.217,.201,.217,.249,.463,.902,.031),False),
    ]
    profile=box(-.218,.153,.218,.423).difference(unary_union([
        Point(q,h).buffer(.010,quad_segs=4) for q in np.linspace(-.17,.17,10)
        for h in (.199,.241,.283,.325,.366)]))
    frame=Plane((0,.166),(1,0),(0,-1))
    parts.append(("wood_light",frame.extrude(profile,-.062,-.029),False))
    for side in (-1,1):
        u=side*.266
        parts.extend((
            ("metal",eased(u-.072,-.105,u+.077,.133,.005,.045,.012),False),
            ("equipment",rod([(u,.023,.032),(u,.056,.389),(u,.147,.61)],.030,13),True),
            ("metal",rod([(u,-.123,.612),(u,.165,.612)],.026,12),True),
            ("wood_light",eased(u-.037,-.233,u+.036,.177,.610,.661,.013),False),
        ))
    return parts


SEAT_PARTS=seat_pattern()


def room_props(add,space,z):
    a,b,c,d=space.bounds
    x=(a+c)*.5
    y=(b+d)*.5
    use=space.use
    far=d-.65 if space.door_side=="S" else b+.65
    if use=="nano":
        nano(add,x,y+.51,z)
        rolling_cart(add,c-.63,d-.77,z)
    elif use=="beam":
        e_beam(add,x+.20,y+.53,z)
    elif use=="optical":
        optical(add,x,y+.58,z,space.key=="L1-104")
        if c-a>6.1:
            lab_desk(add,x-2.66,d-.70,z,1.34,1)
        closet(add,c-.65,d-.45,z,1.02,1.71)
    elif use=="vacuum":
        vacuum(add,x,y-.26,z)
    elif use=="compute":
        for i in range(4):
            rack(add,x-1.21+.79*i,d-.61,z,1.88 if i%3 else 2.06,.65)
        lab_desk(add,x,y+.09,z,1.9,1,2)
    elif use=="furnace":
        furnace(add,x+.10,y+.65,z)
    elif use=="magnet":
        magnet(add,x-.44,y-.48,z)
    elif use=="xray":
        xray(add,x-.29,y+.54,z)
        closet(add,a+.67,d-.47,z,1.05,1.73)
    elif use=="electronics":
        electronics(add,x-.13,y+.73,z)
    elif use=="wet":
        for n in range(max(1,int((c-a)/2))):
            u=a+.81+n*1.81
            if n%2==0:
                sink_set(add,u,d-.46,z,1.23)
            else:
                cabinet(add,u,d-.46,z,1.24,.62,.89,"drawers")
                scope(add,u,d-.46,z+.89,.87)
        if d-b>4.2:
            table(add,x,y+.35,z,2.21,.85,.89,"stone_light",True)
            rolling_cart(add,x+1.73,y-.3,z,.77,.55)
    elif use in {"work","analysis"}:
        count=max(1,int((c-a-.9)/1.72))
        for i in range(count):
            u=a+.93+1.65*i
            table(add,u,far,z,1.42,.66,.88,"stone_light",True)
            if i%2:
                microscope_y=far-.077
                base=z+.88
                add("equipment",eased(u-.127,microscope_y-.13,u+.143,microscope_y+.159,base,base+.046,.015))
                add("stone_light",rod([(u,microscope_y+.061,base+.048),(u,microscope_y+.117,base+.239),
                                      (u,microscope_y+.03,base+.399)],.039,15),True)
                add("metal",rod([(u,microscope_y+.020,base+.43),(u,microscope_y-.081,base+.359)],.037,16),True)
                add("metal",eased(u-.106,microscope_y-.103,u+.105,microscope_y+.087,base+.146,base+.175,.012))
            else:
                scope(add,u,far,z+.88,.86)
            if d-b>3.0:
                chair(add,u,far+(.76 if space.door_side=="N" else -.73),z,stool=True)
    elif use in {"office","service","read"}:
        length=min(2.1,c-a-.36)
        table(add,x,far,z,length,.69,.784,trim="wood_light")
        monitor(add,x+.16,far,z+.784,1 if space.door_side=="S" else -1)
        chair(add,x,far+(.66 if space.door_side=="N" else -.66),z,math.pi if space.door_side=="N" else 0)
        if d-b>3.2 and c-a>5.0:
            width=min(1.65,c-a-.38)
            shelf_wall(add,a+.12,a+.12+width,far,z,1 if far<y else -1,space.key)
        if c-a>5.0:
            cabinet(add,c-.64,y+.44,z,1.07,.46,1.19,"drawers")
    elif use=="meet":
        length=min(4.78,c-a-.73)
        table(add,x,y,z,length,1.19,.778,trim="wood_light")
        for u in np.linspace(x-length/2+.41,x+length/2-.41,max(2,int(length/.74))):
            rounded_armchair(add,u,y+.777,z,math.pi)
            rounded_armchair(add,u,y-.777,z)
        for i,u in enumerate(np.linspace(x-length*.42,x+length*.42,5)):
            add("paper",eased(u-.122,y-.094,u+.121,y+.081,z+.779,z+.79,.006))
        shelf_wall(add,c-min(2.20,length),c-.14,far,z,1 if far<y else -1,space.key)
    elif use=="store":
        end=d-.32 if space.door_side=="S" else b+.32
        width=min(c-a-.16,3.8)
        shelf_wall(add,x-width/2,x+width/2,end,z,-1 if end>y else 1,space.key)
        if d-b>3.5:
            closet(add,c-.59,y-.38,z,1.0,1.52)
    elif use=="restroom":
        for j,u in enumerate(np.linspace(a+.73,c-.74,max(2,int((c-a)/1.41)))):
            side=d-1.29 if space.door_side=="S" else b+1.29
            recess=.42 if space.door_side=="S" else -.41
            add("stone_light",loft([ellipse(u,side,z+h,r,v,24) for h,r,v in
                                     ((.009,.124,.171),(.096,.147,.198),(.352,.203,.269),(.42,.187,.234))]),True)
            add("stone_light",eased(u-.174,side+recess-.09,u+.174,side+recess+.12,z+.41,z+.746,.027))
            if j:
                v0=min(side-.52,side+recess)
                v1=max(side+.52,side+recess)
                add("painted",eased(u-.65,v0,u-.604,v1,z+.085,z+1.94,.008))
        sink_set(add,c-.81,(b+d)*.5,z,1.21)
    elif use in {"tea","lounge"}:
        if use=="tea":
            sink_set(add,x-1.04,b+.65,z,1.65)
            cabinet(add,x+.38,b+.65,z,1.25,.62,.91,"drawers")
            add("paper",revolve(x+.26,b+.66,[(z+.91,.071),(z+.99,.074),(z+1.09,.054)],21),True)
            rounded_armchair(add,x+1.19,y,z,math.pi)
        else:
            sofa(add,x-2.22,b+.57,z,1.69)
            sofa(add,x+.18,b+.57,z,1.86)
            table(add,x-.87,y-.31,z,1.28,.53,.49)
            rounded_armchair(add,x+1.95,y+.44,z,math.pi)
    elif use=="attic_meeting":
        attic_meeting(add,space,z)
    else:
        raise ValueError(use)


def attic_meeting(add,space,z):
    a,b,c,d=space.bounds
    y=b+1.79
    table(add,-8.29,y,z,6.52,1.12,.79,"wood_light")
    for i,u in enumerate(np.linspace(-11.03,-5.57,9)):
        for side in (-1,1):
            rounded_armchair(add,u,y+side*.739,z,math.pi if side==1 else 0)
        if i%2==0:
            add("paper",eased(u-.112,y-.127,u+.116,y+.088,z+.79,z+.801,.003))
    shelf_wall(add,-14.18,-8.33,d-.242,z,-1,space.key)
    shelf_wall(add,-6.35,-5.03,d-.242,z,-1,space.key+"end")
    cabinet(add,-7.36,d-.259,z,1.97,.406,.94,"drawers")
    add("wood_light",eased(-8.31,d-.397,-6.36,d-.058,z+1.885,z+1.963,.009))
    add("stone_soft",eased(-8.30,d-.144,-6.37,d-.095,z+.940,z+1.877,.009))
    for u in (-8.29,-6.39):
        add("wood_light",eased(u-.038,d-.386,u+.038,d-.048,z+.932,z+1.942,.011))
    # The office photograph shows a low branching object on two very small rests.
    twigs=[(-8.12,d-.325,z+1.12),(-7.76,d-.297,z+1.159),(-7.55,d-.294,z+1.135),
           (-7.26,d-.278,z+1.156),(-6.99,d-.300,z+1.208),(-6.68,d-.316,z+1.231)]
    add("wood",rod(twigs,.024,16),True)
    for n,(u,v,h) in enumerate(twigs[1:-1]):
        a=.108+.038*(n%3)
        add("wood",rod([(u,v,h),(u-.056,v-.052,h+a*.58),(u-.117,v-.028,h+a)],.012,11),True)
    for u in (-7.74,-6.97):
        add("metal",rod([(u,d-.305,z+.948),(u,d-.305,z+1.145)],.010,10),True)
    sink_set(add,-2.12,d-.47,z,1.91)
    cabinet(add,-.39,d-.47,z,1.2,.60,.897,"drawers")
    sofa(add,1.39,d-.65,z,1.79)
    table(add,1.52,y-.07,z,1.03,.57,.46)
    rolling_cart(add,-3.72,y+.115,z,.66,.49)
    q=-3.45
    add("wood_light",eased(q-.122,b+.52,q+.121,b+.76,z,z+2.29,.015))
    add("wood_light",eased(q-.122,d-.57,q+.12,d-.33,z,z+2.29,.015))
    for v in np.linspace(b+.77,d-.57,15):
        add("wood",cube(q-.08,v-.013,q+.08,v+.013,z+.58,z+2.22))
    for h in (.485,2.215):
        add("wood_light",cube(q-.12,b+.608,q+.12,d-.424,z+h,z+h+.07))
    # Circular relief in the divider and cut letter-size books are edited as geometry.
    wheel=[(q-.105,y+.324*math.cos(t),z+1.378+.324*math.sin(t)) for t in np.linspace(0,math.tau,53)]
    add("pale_bronze",rod(wheel,.022,13),True)

