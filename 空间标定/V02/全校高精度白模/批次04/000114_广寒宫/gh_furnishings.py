"""Actual loft-bed assemblies, study equipment, public plumbing and basement fit-out."""

import math

import numpy as np
from shapely.geometry import Polygon, box

from gh_common import LEVELS, cuboid, eased_box, ellipse, loft, prism, sphere, tube, turned


def block(add,m,x0,y0,x1,y1,z0,z1,r=.019):
    add(m,eased_box(x0,y0,x1,y1,z0,z1,r))


def chair(put,w=.424,h=.453):
    a=w*.50
    for x in (-a+.041,a-.041):
        for y in (-.151,.148):
            put("metal",tube(((x,y,h+.028),(x*1.11,y*1.31,0.)),.0169,9))
        put("frame",tube(((x,.146,h-.065),(x,.159,h+.36)),.016,9))
    block(put,"timber",-a,-.19,a,.197,h-.044,h+.047,.035)
    block(put,"soft",-a+.018,-.177,a-.017,.173,h+.046,h+.077,.022)
    block(put,"timber",-a+.013,.143,a-.013,.198,h+.172,h+.392,.031)


def narrow_cabinet(put,x,y,w,d,h):
    # Single fixed carcass with truly separate doors, edges and handles.
    for a,b in ((x,x+.027),(x+w-.027,x+w)):
        block(put,"timber",a,y,b,y+d,.023,h,.008)
    for z in (.041,h-.027):
        block(put,"timber",x,y,x+w,y+d,z,z+.022,.009)
    block(put,"shelf",x+.02,y+d-.022,x+w-.017,y+d,.075,h-.059,.008)
    for a,b in ((x+.013,x+w*.485),(x+w*.512,x+w-.013)):
        block(put,"panel",a,y-.029,b,y-.006,.072,h-.045,.012)
        q=(a+b)*.5
        put("frame",tube(((q,y-.036,h*.47),(q,y-.057,h*.496),
                          (q,y-.057,h*.61),(q,y-.036,h*.628)),.008,8))


def box_desk(put,depth=.535,width=.870,h=.750):
    a=width*.5
    block(put,"timber",-a,-depth*.50,a,depth*.52,h-.033,h+.019,.013)
    for x in (-a+.039,a-.041):
        for y in (-depth*.387,depth*.409):
            put("frame",tube(((x,y,.000),(x,y,h-.022)),.0189,9))
    block(put,"shelf",-a+.009,depth*.32,a-.007,depth*.472,h-.208,h-.041,.009)
    block(put,"timber",-a+.023,depth*.39,a-.022,depth*.505,h+.153,h+.174,.010)


def sleep_deck(put,z,bottom,length=1.92):
    width=.878
    block(put,"timber",.025,.025,width-.024,length-.026,z-.097,z-.021,.021)
    block(put,"soft",.039,.043,width-.032,length-.049,z-.031,z+.122,.043)
    block(put,"panel",.006,length-.042,width+.012,length+.003,z-.122,z+.462,.026)
    for x in (.009,width-.012):
        put("frame",tube(((x,.038,z-.047),(x,length-.027,z-.047)),.027,10))
        for q in (.28,.63,1.06,1.70):
            if q<length-.1:
                put("frame",tube(((x,q,z+.018),(x,q,z+.283)),.0115,9))
        put("timber",tube(((x,.237,z+.303),(x,length-.031,z+.303)),.021,11),True)
    pillow=[]
    for h,a,b in ((z+.100,.321,.110),(z+.132,.356,.141),(z+.218,.329,.137),(z+.251,.242,.096)):
        pillow.append(ellipse(width*.516,length-.315,h,a,b,35))
    put("fabric",loft(pillow),True)
    pts=[]
    for t in np.linspace(0.,1.,18):
        for s in np.linspace(-1.,1.,21):
            h=z+.122+.018*math.cos(math.pi*max(0.,abs(s)-.68))+.012*math.sin(t*11.+s*7.)
            pts.append((width*.50+s*(width*.465+.022*math.sin(t*6)),.122+(length-.496)*t,h))
    put("fabric",{"vertices":pts,
                  "faces":[(i,i+1,i+22,i+21) for i in range(21*17) if i%21!=20]},True)


def frame_and_ladder(put,length=1.92,z=1.727):
    for x in (.038,.841):
        for y in (.059,length-.071):
            put("frame",tube(((x,y,0.),(x,y,z+.272)),.025,10))
            put("metal",turned(x,y,[(0.,.039),(.026,.039),(.058,.030)],13))
    ladder_start=.086
    ladder_stop=.365
    for y in (ladder_start,ladder_stop):
        put("frame",tube(((.891,y,.002),(.929,y,.528),(.927,y,z+.084)),.0165,10))
    for height in np.linspace(.257,z-.068,6):
        put("metal",tube(((.931,ladder_start,height),(.932,ladder_stop,height)),.0148,10))
    for x in (.039,.839):
        put("metal",tube(((x,.064,.138),(x,length-.075,.138)),.018,8))


def underneath(put,length):
    block(put,"timber",.021,.612,.853,length-.022,.700,.752,.017)
    for y in (.636,length-.056):
        put("frame",tube(((.036,y,.007),(.036,y,.724)),.016,8))
        put("frame",tube(((.823,y,.007),(.823,y,.724)),.016,8))
    block(put,"timber",.026,.621,.113,length-.048,.751,1.473,.015)
    for z in (.924,1.172,1.426):
        block(put,"shelf",.038,.620,.333,length-.048,z,z+.024,.009)
    for i,y in enumerate(np.linspace(.659,length-.139,11)):
        z=.954 if i%3==0 else 1.200
        block(put,"panel",.092,y,.234,y+.037,z,z+.14+.012*(i%4),.006)
    narrow_cabinet(put,.015,.057,.705,.461,1.572)
    at=(.644,(.612+length)*.50,0.)
    def seat(m,obj,smooth=False):
        put(m,transformed_local(obj,at,math.pi*.5),smooth)
    chair(seat,.360,.445)
    lamp(put,.306,length-.226,.754,.74)
    put("equipment",eased_box(.272,.872,.310,1.159,.752,1.011,.010))
    put("dark",eased_box(.310,.885,.323,1.145,.773,.986,.007))
    put("equipment",eased_box(.395,.849,.507,1.188,.756,.773,.004))


def transformed_local(obj,point,angle=0.):
    from gh_common import transformed
    return transformed(obj,point,angle)


def lamp(put,x,y,z,scale=1.):
    put("frame",turned(x,y,[(z,.076*scale),(z+.027*scale,.080*scale),(z+.039*scale,.055*scale)],17))
    put("metal",tube(((x,y,z+.027*scale),(x+.038*scale,y,z+.205*scale)),.010*scale,8))
    put("stone_light",turned(x+.041*scale,y,[(z+.168*scale,.079*scale),(z+.276*scale,.051*scale),
                                            (z+.29*scale,.050*scale)],22))


def ventilation(put,head,length):
    # Ceiling fan and an independent deep split-unit casing.
    put("metal",tube(((0.,0.,head-.412),(0.,0.,head)),.016,10))
    put("equipment",turned(0.,0.,[(head-.471,.069),(head-.443,.109),(head-.372,.107),
                           (head-.335,.069)],23),True)
    for angle in (0.,math.tau/3.,math.tau*2/3.):
        shape=Polygon(((.072,-.032),(.26,-.065),(.580,-.078),(.646,-.028),(.642,.034),
                       (.353,.059),(.086,.050)))
        put("fabric",transformed_local(prism(shape,head-.408,head-.378),(0.,0.,0.),angle))
    z=head-.285
    block(put,"equipment",-.477,length-.224,.477,length,z-.283,z,.048)
    block(put,"dark",-.403,length-.232,.406,length-.211,z-.251,z-.183,.014)
    for x in np.linspace(-.39,.393,18):
        block(put,"frame",x,length-.242,x+.009,length-.227,z-.250,z-.198,.002)


def dorm(hall,key,bounds,edge,side,n,head):
    x0,y0,x1,y1=bounds
    depth=y1-y0
    z=LEVELS[hall.rooms[key]["level"]]
    sg=1 if side=="north" else -1
    width=x1-x0
    length=min(1.94,(depth-.435)/2.)
    first=.188
    second=depth-length-.225
    slots=[("left",first,False),("right",second,False),("left",second,False)]
    if n>=4:
        slots.append(("right",first,n==5))
    aisle_x=(x0+x1)*.5
    visits=[]
    bed=0
    for station,(flank,t,doubled) in enumerate(slots,1):
        left=flank=="left"
        x=x0+.115 if left else x1-.115
        at=(x,edge+sg*t,z)
        angle=0. if left else math.pi
        reflect=(sg<0) if left else (sg>0)
        frame=hall.fixture(key,f"unit_{station}_framework","loft_framework",at=at,angle=angle,reflect_y=reflect)
        frame_and_ladder(frame,length)
        bed_levels=(.363,1.728) if doubled else (1.728,)
        for f,h in enumerate(bed_levels):
            bed+=1
            sleeper=hall.fixture(key,f"bed_{bed:02d}","dorm_bed",at=at,angle=angle,reflect_y=reflect,
                                 bed_number=bed,variant="stacked" if doubled else "loft")
            sleep_deck(sleeper,h,.003,length)
            target_x=x0+1.287 if left else x1-1.287
            target_t=t+.285 if f==0 else t+.401
            visits.append((bed,(target_x,edge+sg*target_t,z)))
        if not doubled:
            work=hall.fixture(key,f"study_{station}","integrated_workstation",at=at,angle=angle,reflect_y=reflect)
            underneath(work,length)

    if n==5:
        # The double bunk in these wider rooms shares two independent rear desks.
        for i,x in enumerate((aisle_x-.519,aisle_x+.519),1):
            t=min(depth-.353,depth-.299)
            desk=hall.fixture(key,f"free_desk_{i}","independent_workstation",
                              at=(x,edge+sg*t,z),reflect_y=(sg<0))
            box_desk(desk,.432,.861,.742)
            seat=hall.fixture(key,f"free_seat_{i}","study_chair",
                              at=(x,edge+sg*(t-.588),z),reflect_y=(sg<0))
            chair(seat,.351,.438)
    if n==3:
        rack=hall.fixture(key,"quiet_corner_shelf","shelf",at=(x1-.80,edge+sg*.411,z),
                          reflect_y=(sg<0))
        narrow_cabinet(rack,-.191,-.062,.542,.362,1.32)

    cool=hall.fixture(key,"fan_and_conditioning","ventilation",role="equipment",walk=None,
                      at=(aisle_x,edge+sg*depth*.49,z),reflect_y=(sg<0))
    ventilation(cool,head,depth*.493)
    curtain=hall.fixture(key,"curtain_and_inner_window","window_equipment",role="equipment",walk=None,
                         at=(aisle_x,edge+sg*(depth-.068),z),reflect_y=(sg<0))
    curtain("frame",tube(((-.918,-.064,min(head-.18,2.64)),(.922,-.064,min(head-.18,2.64))),.017,9))
    for a,b in ((-.879,-.632),(.659,.891)):
        z1=min(head-.215,2.60)
        coords=[]
        for h in np.linspace(.509,z1,10):
            for t in np.linspace(0.,1.,27):
                w=a+(b-a)*t
                coords.append((w,-.062-.032*math.sin(8*math.pi*t+(h-.51)*.23),h))
        curtain("fabric",{"vertices":coords,"faces":[(i,i+1,i+28,i+27) for i in range(27*9) if i%27!=26]},True)
    if bed!=n:
        raise ValueError(f"Bed count mismatches the documented room type {key}")
    hall.rooms[key].update({"bed_count":bed,"proposed_occupancy_not_room_schedule":True,
                            "bed_access_local":[{"bed":i,"xyz":a} for i,a in visits]})
    return visits


def wash_bowl(put,x,y,z,diameter=.491):
    rings=[ellipse(x,y,h,r*diameter,r*diameter*.755,38) for h,r in (
        (z-.103,.208),(z-.079,.352),(z-.027,.475),(z,.50),(z+.010,.473),
        (z+.004,.409),(z-.041,.278),(z-.093,.113))]
    put("porcelain",loft(rings),True)
    put("metal",turned(x,y,[(z-.094,.022),(z-.090,.021)],19))
    put("metal",tube(((x,y+.180,z-.019),(x,y+.187,z+.115),(x+.009,y+.144,z+.141),
                       (x+.009,y+.073,z+.099)),.013,11))


def toilet(put):
    rings=[ellipse(0.,0.,z,w,d,46) for z,w,d in (
        (.010,.109,.134),(.102,.121,.148),(.226,.110,.129),(.329,.155,.213),
        (.376,.180,.236),(.439,.174,.224),(.449,.146,.199),(.422,.118,.163),(.341,.065,.104),(.305,.038,.063))]
    put("porcelain",loft(rings),True)
    block(put,"porcelain",-.174,.176,.178,.324,.256,.725,.031)
    block(put,"stone_light",-.186,.158,.188,.337,.698,.736,.020)
    put("metal",turned(.074,.257,[(.727,.020),(.737,.018)],16))


def shower(put):
    block(put,"porcelain",-.433,-.484,.435,.477,.003,.066,.020)
    put("metal",turned(.019,.038,[(.067,.052),(.073,.046)],19))
    put("metal",tube(((.308,.397,.664),(.308,.397,1.927),(.309,.308,2.101),(.281,.144,2.139)),.015,13))
    put("equipment",sphere(.269,.122,2.104,.072,.057,.021,21,12),True)
    for y in (-.273,.293):
        put("metal",turned(.339,y,[(.976,.029),(1.007,.033),(1.018,.029)],15))
    put("frame",tube(((-.414,-.459,.100),(-.414,-.459,1.995)),.013,10))
    block(put,"metal",-.41,-.481,.408,-.466,1.982,2.003,.003)


def table(put,length=2.04,width=.782,height=.751,benches=False):
    block(put,"timber",-width*.5,-length*.5,width*.5,length*.5,height-.043,height,.031)
    for x in (-width*.431,width*.429):
        for y in (-length*.414,length*.415):
            block(put,"frame",x-.031,y-.031,x+.031,y+.031,.000,height-.037,.008)
    for y in (-length*.403,length*.404):
        put("metal",tube(((-width*.431,y,.193),(width*.429,y,.193)),.020,8))
    if benches:
        for x in (-width*.5-.329,width*.5+.329):
            block(put,"timber",x-.151,-length*.466,x+.151,length*.466,.426,.496,.017)
            for y in (-length*.375,length*.38):
                block(put,"frame",x-.077,y-.045,x+.075,y+.045,.008,.447,.009)


def open_storage(put,width=1.41,h=1.89):
    for y in (-.224,.226):
        for x in (-width*.484,width*.481):
            put("metal",tube(((x,y,.009),(x,y,h)),.020,8))
    for z in (.139,.578,1.012,1.441,h-.083):
        block(put,"shelf",-width*.50,-.245,width*.50,.243,z-.027,z+.024,.013)
        if z<h-.11:
            block(put,"panel",-.535,-.184,-.184,.16,z+.031,z+.213,.022)
            block(put,"timber",.114,-.193,.492,.137,z+.047,z+.194,.028)


def kitchen_hood(put):
    block(put,"equipment",-.855,-.495,.854,.497,.037,.838,.043)
    for x in (-.469,.469):
        for y in (-.204,.192):
            put("metal",turned(x,y,[(.841,.197),(.863,.207),(.881,.184),(.883,.146)],26))
            put("dark",turned(x,y,[(.853,.149),(.868,.153)],26))
    for x in (-.620,-.209,.214,.624):
        put("frame",turned(x,-.527,[(.659,.028),(.683,.036),(.692,.029)],13))
    shape=loft([[(x,y,z) for x,y in ((-w,-d),(w,-d),(w,d),(-w,d))]
            for z,w,d in ((1.633,.901,.537),(1.702,.875,.514),(1.937,.448,.308),(2.026,.201,.279))])
    put("equipment",shape)
    block(put,"metal",-.164,-.195,.161,.228,2.009,2.806,.013)
    for x in (-.564,.563):
        put("metal",tube(((x,.31,1.73),(x,.31,2.794)),.0132,9))
        put("frame",turned(x,.31,[(2.778,.030),(2.806,.047)],16))
    put("metal",tube(((-.700,-.494,1.672),(.700,-.494,1.672)),.020,10))


def pinpong(put):
    table(put,2.746,1.538,.764)
    put("trim",tube(((-.728,-1.328,.767),(.729,-1.328,.767),(.729,1.331,.767),
                    (-.728,1.331,.767),(-.728,-1.328,.767)),.005,7))
    put("trim",tube(((0.,-1.328,.768),(0.,1.331,.768)),.0045,7))
    for x in (-.775,.775):
        put("frame",tube(((x,0.,.738),(x,0.,.927)),.014,9))
    for h in np.linspace(.782,.921,9):
        put("metal",tube(((-.77,.002,h),(.77,.002,h)),.0023,7))
    for x in np.linspace(-.761,.766,101):
        put("metal",tube(((x,0.,.782),(x,0.,.921)),.0017,7))
    for x,y in ((.29,-.834),(-.324,1.042)):
        put("timber",turned(x,y,[(.767,.073),(.782,.076)],19))
        put("timber",tube(((x,y+.021,.784),(x,y+.169,.781)),.017,9))
