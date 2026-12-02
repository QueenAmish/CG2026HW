"""Detailed planned furnishings, fittings and sanitary ware for the lodging floor and reception."""

import math

import numpy as np
from shapely.geometry import Point, Polygon, box

from rong_common import cuboid, eased_box, ellipse, loft, prism, sphere, tube, turned


def axis_box(piece,mat,x0,y0,x1,y1,z0,z1,r=.022):
    piece(mat,eased_box(x0,y0,x1,y1,z0,z1,r))


def chair(add,direction=1.,seat=.455,width=.461):
    a=width*.5
    for x in (-a+.042,a-.042):
        for y in (-.164,.157):
            to=(x*1.08,y*1.22,0)
            add("frame",tube(((x,y,seat+.039),to),.019,9))
    axis_box(add,"soft",-a,-.21,a,.207,seat-.031,seat+.057,.04)
    for x in (-a+.044,a-.044):
        add("frame",tube(((x,direction*.172,seat-.022),(x,direction*.203,seat+.365)),.018,9))
    ay,by=sorted((direction*.169,direction*.23))
    axis_box(add,"chair",-a+.015,ay,a-.015,by,seat+.171,seat+.404,.033)


def bed(add,w,length=2.06):
    half=w*.5
    axis_box(add,"timber",-half,-.01,half,length,.063,.327,.036)
    for n in (-1,1):
        axis_box(add,"frame",n*(half-.11)-.043,.09,n*(half-.11)+.043,.20,.008,.11,.01)
        axis_box(add,"frame",n*(half-.11)-.043,length-.21,n*(half-.11)+.043,length-.10,.008,.11,.01)
    axis_box(add,"soft",-half-.012,.03,half+.012,length-.08,.316,.554,.078)
    duvet_points=[]
    for i,s in enumerate(np.linspace(0.,1.,33)):
        y=.075+(length-.393)*s
        wave=.011*math.sin(s*math.tau*3.1)
        for t in np.linspace(-1.,1.,39):
            a=math.cos(max(0.,abs(t)-.75)*math.pi*1.85)
            tuft=(.0042*math.sin(s*24.4+t*15.1)+.0041*math.cos(s*13.+t*21.))*max(.08,1.-abs(t)*.97)
            height=.49+.099*a+.023*math.sin(s*math.pi)+tuft
            duvet_points.append((t*(half+.042+wave),y+.012*math.sin(t*4.)*s,height))
    duvet_faces=[(j,j+1,j+40,j+39) for j in range(39*32) if j%39!=38]
    add("textile",{"vertices":duvet_points,"faces":duvet_faces},True)
    runner=[]
    for v in np.linspace(.35,.659,8):
        for t in np.linspace(-1.,1.,39):
            a=math.cos(max(0.,abs(t)-.75)*math.pi*1.85)
            h=.506+.101*a+.024*math.sin(v*math.pi)+.0045*math.sin(v*20.+t*9)
            runner.append((t*(half+.045),v,h))
    add("trim",{"vertices":runner,"faces":[(j,j+1,j+40,j+39) for j in range(39*7) if j%39!=38]},True)
    axis_box(add,"timber",-half-.032,length-.088,half+.032,length+.05,.196,1.203,.040)
    axis_box(add,"rest_panel",-half+.022,length-.109,half-.023,length-.085,.577,1.14,.016)
    for x in (-half*.49,half*.49) if w>1.3 else (0.,):
        pillow_w=(w*.43 if w>1.3 else w*.72)
        add("textile",loft([ellipse(x,length-.329,h,pillow_w*a,.222*b,43)
               for h,a,b in ((.545,.29,.65),(.581,.50,.98),(.614,.52,1.01),(.642,.485,.93),
                             (.671,.384,.65),(.681,.238,.33))]),True)
    for dx in (-half+.08,half-.08):
        add("soft",tube(((dx,.10,.565),(dx,length-.34,.565)),.007,7))


def drawer_stack(add,w,d,h):
    axis_box(add,"timber",-w*.5,0.,w*.5,d,.035,h,.018)
    axis_box(add,"trim",-w*.53,-.018,w*.53,d+.019,h-.012,h+.018,.019)
    for z in (.22*h,.48*h,.745*h):
        axis_box(add,"rest_panel",-w*.46,-.020,w*.46,.013,z-.096*h,z+.097*h,.012)
        add("frame",tube(((-w*.122,-.03,z),(-w*.095,-.069,z),
                          (w*.097,-.069,z),(w*.116,-.027,z)),.008,8))


def lamp(add,x,y,z,scale=1.):
    add("frame",turned(x,y,[(z,.096*scale),(z+.022*scale,.101*scale),(z+.042*scale,.077*scale)],20))
    add("metal",tube(((x,y,z+.029*scale),(x,y,z+.294*scale)),.010*scale,8))
    add("stone_light",turned(x,y,[(z+.19*scale,.123*scale),(z+.34*scale,.081*scale),
                                 (z+.349*scale,.076*scale)],24))


def cabinet(add,w,d,h):
    for a,b in ((-w*.5,-w*.5+.034),(w*.5-.034,w*.5)):
        axis_box(add,"timber",a,0.,b,d,.03,h,.015)
    axis_box(add,"timber",-w*.5,0.,w*.5,d,.037,.079,.01)
    axis_box(add,"timber",-w*.5,0.,w*.5,d,h-.04,h,.012)
    axis_box(add,"timber",-w*.5,d-.036,w*.5,d,.054,h-.031,.01)
    for a,b in ((-w*.47,-.011),(.011,w*.472)):
        axis_box(add,"rest_panel",a,-.037,b,-.004,.072,h-.055,.013)
        handle=(b-.056) if b<0 else a+.059
        add("frame",tube(((handle,-.050,h*.45),(handle,-.072,h*.466),
                          (handle,-.072,h*.56),(handle,-.05,h*.573)),.0078,8))


def console(add,w,d,height):
    axis_box(add,"timber",-w*.5,-d*.53,w*.5,d*.51,height-.05,height+.011,.018)
    for x in (-w*.5+.047,w*.5-.047):
        for y in (-d*.36,d*.39):
            add("frame",tube(((x,y,.019),(x,y,height-.025)),.022,8))
    axis_box(add,"shelf",-w*.48,d*.29,w*.48,d*.44,height-.14,height-.048,.011)


def basin(add,x,y,z,w=.43,d=.31):
    rings=[ellipse(x,y,z-.123,.34*w,.30*d,38),
           ellipse(x,y,z-.088,.418*w,.398*d,38),
           ellipse(x,y,z-.016,.50*w,.50*d,38),
           ellipse(x,y,z+.011,.497*w,.489*d,38),
           ellipse(x,y,z+.006,.412*w,.408*d,38),
           ellipse(x,y,z-.05,.328*w,.301*d,38),
           ellipse(x,y,z-.098,.13*w,.141*d,38)]
    add("porcelain",loft(rings),True)
    add("metal",turned(x,y,[(z-.098,.024),(z-.094,.023)],16))
    add("metal",tube(((x,y+d*.38,z-.011),(x,y+d*.38,z+.13),
                     (x,y+d*.1,z+.108),(x,y+d*.04,z+.054)),.0125,10))


def toilet(add):
    add("porcelain",loft([ellipse(0.,0.,h,a,b,24) for h,a,b in
        ((.002,.109,.154),(.046,.134,.173),(.213,.104,.128),(.295,.139,.188),
         (.389,.188,.26),(.431,.181,.250),(.456,.174,.243),(.457,.126,.181),
         (.419,.119,.155),(.336,.08,.097),(.317,.037,.061))]),True)
    add("porcelain",eased_box(-.172,.172,.172,.321,.238,.754,.028))
    add("trim",eased_box(-.186,.163,.185,.331,.712,.758,.018))
    add("metal",turned(.073,.247,[(.755,.022),(.765,.018)],16))


def guest(model,room,bounds,door,side,kind):
    x0,y0,x1,y1=bounds
    sign=1 if side=="north" else -1
    edge=y0 if sign>0 else y1
    depth=y1-y0
    z=model.rooms[room]["floor_z_m"]
    rotation=0 if sign>0 else math.pi

    def piece(key,category,x,t,**other):
        return model.fixture(room,key,category,point=(x,edge+sign*t,z),
                             angle=rotation,reflection=sign<0,**other)

    wide=(kind=="large_double")
    twin=(kind=="twin")
    balcony_room=(room=="L2-G11")
    widths=(.949,.949) if twin else (1.68,) if wide else (1.10,)
    starts=(x0+1.16,x0+2.47) if twin else (x0+1.16,)
    bed_depth=3.695 if balcony_room else 3.43
    for i,(w,left) in enumerate(zip(widths,starts,strict=True),1):
        bed(piece(f"bed_{i}","guest_bed",left+w*.5,bed_depth,bed_index=i),w,1.927 if balcony_room else 2.006)
    if twin:
        x_b=starts[0]+widths[0]+.180
        drawer_stack(piece("between_beds","nightstand",x_b,5.09),.299,.346,.565)
        light=piece("bed_lighting","table_lamp",x_b,5.30)
        lamp(light,0.,0.,.574,.76)
    else:
        x_b=starts[0]+widths[0]+.267
        drawer_stack(piece("bedside","nightstand",x_b,4.970),.383,.455,.569)
        light=piece("bed_lighting","table_lamp",x_b,5.22)
        lamp(light,0.,0.,.582,.83)
        if wide:
            reader=piece("room_reading_light","wall_reading_light",starts[0]+widths[0]/2.,5.45,
                         kind="equipment")
            reader("metal",tube(((0.,.045,1.385),(0.,-.03,1.385),(.067,-.077,1.337)),.011,9))
            reader("glass",sphere(.067,-.081,1.318,.045,.045,.032,16,9),True)

    work_x=x1-2.322 if balcony_room else x1-.52
    desk_y=2.468 if balcony_room else 2.636
    console(piece("desk","work_desk",work_x,desk_y),.91,.404,.742)
    seat=piece("desk_chair","chair",work_x,2.95 if balcony_room else 3.153)
    chair(seat,1.,.443,.375)
    light=piece("room_phone_and_desk_lamp","guest_phone_and_lamp",work_x,desk_y-.006,kind="equipment")
    lamp(light,.252,.04,.753,.73)
    axis_box(light,"equip",-.344,-.083,-.103,.062,.739,.799,.026)
    light("frame",tube(((-.337,-.046,.798),(-.294,-.065,.820),
                        (-.156,-.065,.820),(-.114,-.044,.794)),.017,10))
    cupboard=piece("wardrobe","wardrobe",x0+1.776,.304)
    cabinet(cupboard,.706,.410,1.999)
    screen=piece("wall_tv","tv",x1-.60,2.321,kind="equipment")
    axis_box(screen,"frame",-.36,-.023,.36,.032,1.189,1.632,.021)
    axis_box(screen,"glass",-.327,.027,.327,.044,1.225,1.601,.013)
    cold=piece("refrigerator","refrigerator",work_x+.032,desk_y-.118,kind="equipment")
    axis_box(cold,"equip",-.226,-.012,.23,.338,.048,.540,.018)
    axis_box(cold,"frame",-.225,-.035,.226,.008,.076,.525,.014)
    cold("metal",tube(((.156,-.047,.377),(.151,-.075,.399),(.151,-.074,.491)),.009,8))

    bath_x=x1-1.45
    vanity=piece("bath_vanity","vanity",bath_x+.578,.374,kind="equipment")
    drawer_stack(vanity,.76,.39,.833)
    basin(vanity,0.,.178,.853,.60,.323)
    mirror=piece("bath_mirror","mirror",bath_x+.60,.211,kind="equipment")
    axis_box(mirror,"frame",-.347,0.,.347,.035,1.109,1.835,.019)
    axis_box(mirror,"glass",-.317,.031,.316,.044,1.139,1.80,.015)
    toilet(piece("wc","toilet",x1-.385,1.36,kind="equipment"))
    shower=piece("shower","shower",bath_x+.71,1.995,kind="equipment")
    axis_box(shower,"porcelain",-.57,-.305,.57,.315,.003,.092,.031)
    shower("metal",turned(.018,.059,[(.090,.054),(.096,.047)],20))
    axis_box(shower,"frame",-.577,-.300,-.557,-.282,.090,2.02,.009)
    axis_box(shower,"frost",-.559,-.300,.52,-.287,.099,1.994,.009)
    shower("metal",tube(((.498,.248,.909),(.498,.267,1.84),
                         (.498,.192,1.996),(.426,.069,1.999)),.013,10))
    shower("metal",sphere(.418,.069,1.984,.058,.057,.020,16,8),True)

    ceiling=piece("room_lighting","ceiling_light",x0+.61,3.27,kind="equipment",walk=None)
    h=2.61 if z<23 else 2.56
    ceiling("stone_light",turned(0.,0.,[(h-.053,.186),(h-.019,.197),(h,.173)],24))
    rail_depth=depth-.088
    north_windows=(-15.14,-11.93,-8.67,-5.47,5.52,8.74,11.97,15.18)
    south_windows=(-15.08,-12.05,-8.22,-4.94,4.72,8.25,12.09,15.19)
    places=[cx for cx in (north_windows if side=="north" else south_windows) if x0+.38<cx<x1-.38]
    for i,cx in enumerate(places):
        treatments=piece(f"window_drapes_{i+1}","curtain_and_rail",cx,rail_depth,walk=None)
        left=max(cx-.91,x0+.138)-cx
        right=min(cx+.91,x1-.145)-cx
        treatments("frame",tube(((left,-.116,2.527),(right,-.116,2.527)),.018,10))
        for lo,hi in ((left,left+.254),(right-.254,right)):
            points=[]
            for v in np.linspace(0.,1.,14):
                height=.419+2.087*v
                for u in np.linspace(0.,1.,34):
                    frac=(lo+(hi-lo)*u)*(1.-.034*math.sin(v*math.pi))
                    ply=-.128-.041*math.sin(8*math.pi*u+.27*v)-.016*v*(1.-v)
                    points.append((frac,ply,height+.031*math.sin(math.pi*u)*(.3+.7*v)))
            treatments("soft",{"vertices":points,
                "faces":[(j,j+1,j+35,j+34) for j in range(34*13) if j%34!=33]},True)
            for a in np.linspace(lo+.026,hi-.026,5):
                treatments("metal",tube(((a,-.118,2.508),(a,-.117,2.535)),.007,7))
    model.rooms[room].update({"room_type":kind,"bed_count":len(widths),"bath_source":"inferred",
        "door_station_local":[door,edge,z],"bedside_station_local":[door,edge+sign*(depth-.738),z],
        "bed_local_bounds":[[a,edge+sign*bed_depth,a+w,edge+sign*(bed_depth+(1.927 if balcony_room else 2.006))]
                            for a,w in zip(starts,widths,strict=True)]})


def bench(add,w=1.74):
    axis_box(add,"timber",-w*.5,-.28,w*.5,.286,.308,.44,.029)
    axis_box(add,"soft",-w*.483,-.256,w*.483,.232,.421,.523,.037)
    axis_box(add,"chair",-w*.476,.227,w*.475,.285,.499,1.004,.034)
    for x in (-w*.45,w*.45):
        for y in (-.199,.202):
            add("frame",tube(((x,y,.012),(x,y,.371)),.029,9))
        axis_box(add,"trim",x-.041,-.265,x+.041,.257,.629,.699,.022)


def round_table(add,r=.60,z=.751):
    add("timber",turned(0.,0.,[(z-.054,r-.005),(z-.027,r+.006),(z,r)],39),True)
    add("frame",turned(0.,0.,[(.013,r*.39),(.047,r*.40),(.074,r*.32),(.159,.10),
                              (z-.03,.081)],26),True)


def coffee_machine(add):
    axis_box(add,"equip",-.44,-.254,.44,.272,.028,.474,.038)
    axis_box(add,"inset",-.361,-.271,.36,-.251,.131,.359,.013)
    axis_box(add,"frame",-.427,-.317,.432,-.209,.012,.041,.007)
    for x in (-.23,.001,.229):
        add("metal",turned(x,-.236,[(.259,.045),(.297,.054),(.363,.045)],22))
        add("metal",tube(((x,-.257,.289),(x,-.399,.289)),.015,8))
        add("metal",tube(((x-.024,-.236,.273),(x-.025,-.237,.219)),.008,8))
        axis_box(add,"trim",x-.03,-.266,x+.031,-.244,.395,.421,.006)
    for x in np.linspace(-.385,.382,19):
        add("frame",tube(((float(x),-.305,.042),(float(x),-.207,.042)),.0043,6))


def chafing_dish(add):
    for x in (-.17,.17):
        add("metal",tube(((x,-.122,.021),(x,-.122,.107),(x,.123,.107),(x,.123,.021)),.009,9))
    axis_box(add,"porcelain",-.25,-.166,.25,.164,.084,.160,.022)
    shell=loft([ellipse(0,0,z,w,d,36) for z,w,d in ((.157,.248,.169),(.179,.245,.165),
         (.221,.220,.151),(.264,.173,.106),(.278,.092,.052),(.286,.043,.031))])
    add("metal",shell,True)
    add("metal",tube(((-.043,0,.283),(-.035,0,.313),(.033,0,.313),(.043,0,.282)),.008,8))


def buffet(model,room,base):
    x,y,z=base
    panel=model.fixture(room,"buffet_table","buffet",point=base)
    console(panel,3.48,.684,.852)
    for i,dx in enumerate((-1.167,0.,1.166),1):
        dish=model.fixture(room,f"chafing_{i}","chafing_dish",kind="equipment",point=(x+dx,y,z+.866))
        chafing_dish(dish)
    plates=model.fixture(room,"plates","tableware",kind="equipment",point=(x-1.524,y+.11,z+.856))
    for zc in np.linspace(0.,.082,8):
        plates("porcelain",turned(0.,0.,[(zc,.100),(zc+.011,.109),(zc+.011,.088)],17))


def storage_rack(add,width=1.43,height=1.87,load=True):
    for x in (-width*.5,width*.5):
        for y in (-.227,.227):
            add("frame",tube(((x,y,.011),(x,y,height)),.020,8))
        for z in (.143,1.07,height-.133):
            add("frame",tube(((x,-.228,z),(x,.228,z)),.014,8))
    for i,z in enumerate((.138,.565,1.013,1.47,height-.058)):
        axis_box(add,"shelf",-width*.501,-.244,width*.501,.244,z-.023,z+.015,.012)
        if not load or i==4:
            continue
        for x in (-width*.278,width*.245):
            for j in range(3-i%2):
                axis_box(add,"textile",x-.204,-.17+j*.009,x+.219,.165-j*.008,z+.022+j*.047,z+.073+j*.047,.017)
