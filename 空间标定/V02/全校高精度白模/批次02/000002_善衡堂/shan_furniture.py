"""Editable geometric furniture, teaching equipment and auditorium fittings."""

import math

import numpy as np

from shan_common import cuboid, eased_box, ellipse, loft, move, tube, turned


def at(room_asset,x,y,z,angle=0.):
    def add(material,mesh,smooth=False):
        room_asset(material,move(mesh,(x,y,z),angle),smooth)
    return add


def chair(a,kind="meeting"):
    if kind=="auditorium":
        a("metal",eased_box(-.235,-.184,.235,.212,0,.061,.015))
        for x in (-.196,.196):
            a("metal",eased_box(x-.033,-.157,x+.036,.168,.039,.555,.011))
            a("edge",eased_box(x-.044,-.207,x+.047,.121,.55,.598,.016))
        a("seat",eased_box(-.181,-.222,.180,.151,.393,.489,.026))
        a("seat",loft([ellipse(0,.145,.475,.181,.038,24),ellipse(0,.193,.714,.180,.041,24),
                       ellipse(0,.223,.835,.142,.034,24),ellipse(0,.223,.848,.109,.028,24)]),True)
        a("edge",eased_box(-.152,.220,.152,.256,.631,.807,.014))
        return
    for x in (-.188,.188):
        for y in (-.157,.158):
            a("metal",tube([(x*1.105,y*1.075,.007),(x,y,.394)],.013,8),True)
        a("metal",tube([(x,.161,.39),(x,.182,.570),(x*.96,.19,.77)],.013,9),True)
    a("seat",eased_box(-.212,-.209,.212,.197,.397,.475,.021))
    a("seat",eased_box(-.179,.165,.179,.208,.616,.828,.021))
    a("edge",eased_box(-.136,.215,.140,.224,.682,.785,.008))
    if kind in {"operative","visitor"}:
        for x in (-.221,.221):
            a("metal",tube([(x,.105,.44),(x,.096,.626),(x,-.147,.625)],.012,8))


def desk(a,width=1.19,depth=.62,style="meeting",height=.744):
    xx,yy=width*.5,depth*.5
    a("desk",eased_box(-xx,-yy,xx,yy,height-.041,height,.011))
    color="metal" if style=="meeting" else "panel"
    for x in (-xx+.066,xx-.066):
        if style=="meeting":
            for dy in (-yy+.054,yy-.054):
                a("metal",eased_box(x-.021,dy-.021,x+.021,dy+.021,0.,height-.044,.008))
            a("metal",cuboid(x-.021,-yy+.054,x+.021,yy-.052,height-.112,height-.073))
        else:
            a(color,eased_box(x-.034,-yy+.063,x+.035,yy-.05,.008,height-.042,.012))
    a("edge",eased_box(-xx+.053,yy-.060,xx-.053,yy-.042,.514,height-.059,.008))
    if style=="office":
        a("panel",eased_box(xx-.432,-yy+.033,xx-.066,yy-.079,.023,height-.059,.011))
        for high in (.253,.408,.573):
            a("desk",eased_box(xx-.424,-yy+.014,xx-.070,-yy+.045,high-.138,high,.010))
            a("metal",tube([(xx-.336,-yy+.007,high-.047),(xx-.164,-yy+.007,high-.047)],.010,8))


def oval_table(a,width=5.20,depth=2.21):
    a("desk",loft([ellipse(0,0,.706,width/2-.026,depth/2-.020,100),
                   ellipse(0,0,.721,width/2,depth/2,100),
                   ellipse(0,0,.765,width/2,depth/2,100),
                   ellipse(0,0,.777,width/2-.020,depth/2-.018,100)]),True)
    for x in (-width*.272,0,width*.272):
        a("panel",eased_box(x-.270,-depth*.299,x+.270,depth*.299,0.,.694,.066))
        a("edge",eased_box(x-.233,-depth*.319,x+.236,depth*.321,.029,.104,.027))
    for x in (-1.1,0.,1.1):
        a("device",eased_box(x-.077,-.064,x+.076,.06,.777,.793,.010))


def shelves(a,w=1.19,d=.39,h=1.74,books=True):
    a("panel",eased_box(-w/2,-d/2,w/2,d/2,.019,.108,.014))
    for y in (-w/2+.032,w/2-.032):
        a("panel",eased_box(y-.017,-d/2,y+.018,d/2,.080,h,.012))
    a("edge",cuboid(-w/2,d/2-.033,w/2,d/2,.10,h))
    for i in range(4):
        z=.139+(h-.26)*i/3
        a("desk",eased_box(-w/2+.023,-d/2+.014,w/2-.022,d/2-.014,z-.013,z+.026,.009))
        if i<3 and books:
            for j in range(9):
                xx=-w/2+.057+j*(w-.103)/9
                wide=.046+.008*((i+j*3)%4)
                tall=.187+.031*((i*2+j)%5)
                a("screen" if j%5==1 else "panel",eased_box(xx,-d/2+.019,xx+wide,d/2-.05,z+.025,z+.023+tall,.006))
    if not books:
        for side in (-1,1):
            face=side*w*.248
            a("panel",eased_box(face-w*.234,-d/2-.014,face+w*.234,-d/2+.021,.12,h-.082,.018))
            grip=side*.071
            a("metal",tube([(grip,-d/2-.025,h*.49),(grip,-d/2-.035,h*.62)],.012,8),True)


def computer(a):
    a("metal",eased_box(-.132,-.089,.132,.089,.001,.030,.013))
    a("device",eased_box(-.031,.026,.032,.079,.025,.272,.009))
    a("frame",eased_box(-.256,-.002,.256,.053,.167,.459,.012))
    a("frost",cuboid(-.238,-.010,.238,-.006,.182,.438))
    a("device",eased_box(-.178,-.276,.178,-.141,.004,.019,.008))
    for i in range(3):
        for j in range(13):
            x=-.161+.024*j
            y=-.261+.032*i
            a("edge",cuboid(x,y,x+.017,y+.022,.019,.028))
    a("device",eased_box(.209,-.242,.277,-.145,.003,.028,.015))


def screen(a,width=2.55,height=1.46,bottom=1.17):
    xx=width*.5
    a("frame",eased_box(-xx,-.033,xx,.031,bottom,bottom+height,.011))
    a("screen",cuboid(-xx+.027,-.047,xx-.027,-.033,bottom+.027,bottom+height-.025))
    for x in (-xx+.105,xx-.098):
        a("metal",cuboid(x-.024,.028,x+.024,.063,bottom+.19,bottom+height-.166))


def lectern(a,h=1.13):
    a("metal",eased_box(-.327,-.241,.327,.252,.009,.094,.019))
    a("panel",eased_box(-.269,-.161,.269,.169,.078,h-.058,.025))
    a("edge",eased_box(-.368,-.254,.365,.256,h-.074,h,.026))
    a("screen",eased_box(-.228,-.181,.228,.096,h-.003,h+.029,.013))
    a("device",tube([(-.222,.154,h+.005),(-.223,.171,h+.132),(-.224,.103,h+.196)],.012,10))


def av_cart(a):
    for x in (-.25,.25):
        for y in (-.19,.19):
            a("metal",turned(x,y,[(.01,.032),(.034,.037),(.061,.038),(.07,.03)],14),True)
            a("metal",tube([(x,y,.071),(x,y,.86)],.014,8))
    for z in (.20,.52,.86):
        a("device",eased_box(-.303,-.230,.303,.230,z-.032,z,.012))
    a("screen",eased_box(-.236,-.068,.236,.08,.874,.942,.014))
    for y in (-.044,.017):
        a("frame",cuboid(.157,y,.214,y+.019,.940,.949))


def utility(a):
    a("panel",eased_box(-.462,-.207,.462,.214,.021,.787,.022))
    a("stone",eased_box(-.484,-.234,.484,.225,.779,.842,.016))
    a("screen",eased_box(-.148,-.170,.155,.154,.799,.846,.012))
    a("metal",tube([(.004,.135,.844),(.004,.142,1.026),(.004,.062,1.032),(.004,.003,.974)],.014,12))
    for x in (-.23,.23):
        a("metal",tube([(x-.079,-.219,.592),(x+.080,-.219,.592)],.010,10))


def bench(a,w=1.45,back=True):
    xx=w*.5
    a("seat",eased_box(-xx,-.241,xx,.242,.409,.483,.023))
    for x in (-xx+.145,xx-.145):
        a("metal",eased_box(x-.039,-.166,x+.039,.167,0.,.419,.012))
        if back:
            a("metal",tube([(x,.158,.459),(x,.166,.726)],.018,10))
    if back:
        a("panel",eased_box(-xx+.025,.152,xx-.024,.220,.637,.805,.021))


def pendant(a,w=1.38):
    a("metal",eased_box(-w/2,-.056,w/2,.055,-.084,-.025,.012))
    a("screen",eased_box(-w/2+.045,-.042,w/2-.045,.042,-.090,-.081,.004))
    for x in (-w*.39,w*.39):
        a("metal",tube([(x,0,-.039),(x,0,.011)],.008,8))
