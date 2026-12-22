"""Period furniture, cooking and domestic details. All placements are specific to the 324 plan."""
from position import *
from cad import Kit,IN,OUT
import math,random
from joints324 import inclined,bend,rod
pi=math.pi
def furnishing(room,key,role='furniture',group=IN):
    return Kit(room+'.'+key,role,group,room,walk='obstacle',refs=('SYS','DESIGN'))
def spindle(k,x,y,bot,top,r=.031,co='case'):
    t=top-bot
    profile=[(0.,r*1.10),(.08,r),(.13,r*1.3),(.20,r*.81),(.46,r*.64),(.65,r*1.04),(.77,r*.73),(.878,r),(.91,r*1.305),(1,r)]
    for j in range(len(profile)-1):
        a,A=profile[j];b,B=profile[j+1]
        k.tube((x,y,bot+t*a),(x,y,bot+t*b),A,co,10,B)
def squared(k,x,y,z,w,d,h,r,m):
    pts=[]
    for xx,yy,a in [(w*.5-r,d*.5-r,0),(-w*.5+r,d*.5-r,pi/2),(-w*.5+r,-d*.5+r,pi),(w*.5-r,-d*.5+r,3*pi/2)]:
        for j in range(5):pts.append((x+xx+math.cos(a+j*pi/8)*r,y+yy+math.sin(a+j*pi/8)*r))
    k.plan(pts,z,z+h,m)
def crock(k,x,y,z,r,h,co='ceramic'):
    for (s,v),(t,w) in zip([(0,.412),(.077,.51),(.41,.96),(.636,1),(.795,.828),(.88,.42),(.95,.414)],[(.077,.51),(.41,.96),(.636,1),(.795,.828),(.88,.42),(.95,.414),(1,.5)]):
        k.tube((x,y,z+h*s),(x,y,z+h*t),r*v,co,16,r*w)
    k.tube((x,y,z+h),(x,y,z+h+.003),r*.30,'ink',16)
def paper(k,x,y,z,w,d,cover='indigo'):
    k.cub(x,y,z+.003,w,d,.006,cover)
    k.cub(x,y,z+.024,w-.012,d-.01,.036,'canvas')
    k.cub(x,y,z+.044,w,d,.004,cover)
    k.cub(x-w/2+.005,y,z+.023,.012,d,.046,cover)
    k.cub(x+w*.24,y+.014,z+.047,.041,d*.642,.002,'canvas')
def chair(room,id,x,y,z,r=0,wide=.474,wicker=False):
    k=furnishing(room,id)
    for q in [-1.,1.]:
        for s in [-1.,1.]:spindle(k,q*(wide*.5-.049),s*.18,0.,.402,.019,'case')
        for t in [.164,.357]:k.bar((q*(wide*.5-.049),-.18,t),(q*(wide*.5-.049),.18,t),.028,.034,'case')
        k.bar((q*(wide*.5-.049),-.179,.392),(q*(wide*.5-.049),-.254,.907),.039,.044,'case')
        if wicker:
            k.bar((q*(wide*.5-.028),-.224,.685),(q*(wide*.5-.028),.205,.665),.049,.045,'beech')
            spindle(k,q*(wide*.5-.038),.158,.415,.672,.018,'oak')
    run=wide*.5-.049
    k.bar((-run,-.18,.165),(run,-.18,.165),.026,.029,'case')
    squared(k,0,0,.402,wide,.474,.045,.051,'oak')
    k.cub(0,-.249,.908,wide-.038,.046,.078,'case')
    k.cub(0,-.213,.575,wide-.058,.045,.036,'case')
    for j in range(7):
        t=(j-3)*(wide-.144)/7
        k.bar((t,-.21,.58),(t,-.25,.894),.026,.014,'oak')
    if wicker:
        for i in range(8):k.cub(0,-.221-.004*i,.59+.038*i,wide-.104,.014,.012,'beech')
        squared(k,0.,.011,.447,wide-.085,.399,.06,.061,'silk')
    k.finish((x,y,z),rotation=r)
def table(room,id,x,y,z,w,d,h=.764,objects='book',angle=0):
    k=furnishing(room,id)
    squared(k,0,0,h-.043,w,d,.043,.032,'oak')
    for s in [-1.,1.]:
        for t in [-1.,1.]:spindle(k,s*(w*.5-.096),t*(d*.5-.081),0,h-.036,.038,'case')
        k.cub(0,s*(d*.5-.084),h-.089,w-.125,.035,.098,'case')
        k.cub(s*(w*.5-.092),0,h-.089,.039,d-.115,.094,'case')
    if objects=='book':
        paper(k,-w*.221,-.025,h,.215,.274)
        paper(k,-w*.213,-.023,h+.046,.195,.268,'awning')
        k.cub(.021,-.048,h+.004,.219,.245,.008,'linen')
        for i in range(6):k.cub(.10-i*.027,-.051,h+.009,.0028,.177,.002,'pipe')
        k.tube((w*.29,d*.167,h),(w*.29,d*.167,h+.113),.048,'ceramic',14)
        for i in range(4):
            k.tube((w*.29+.009*i,d*.167,h+.105),(w*.285+.02*i,d*.189,h+.225-.015*i),.005,'case',6)
        k.tube((w*.222,-d*.174,h+.004),(w*.12,-d*.112,h+.004),.004,'ink',7)
        if w>1.2:
            # Leather desk pad, stoppered ink bottle and brass blotter.
            k.cub(-w*.39,d*.19,h+.006,.205,.128,.012,'case')
            k.tube((-w*.39,d*.19,h+.012),(-w*.39,d*.19,h+.075),.053,'ink',8,.05)
            k.tube((-w*.39,d*.19,h+.075),(-w*.39,d*.19,h+.116),.026,'ink',8,.021)
            k.tube((-w*.39,d*.19,h+.116),(-w*.39,d*.19,h+.131),.029,'brass',14)
            k.cub(.083,d*.253,h+.014,.162,.065,.028,'case')
            k.tube((.083,d*.253,h+.028),(.083,d*.253,h+.079),.017,'brass',10,.029)
    elif objects=='prep':
        squared(k,-.356,-.038,h,.625,.381,.032,.037,'beech')
        for l,r,rad,shade in [(-.635,-.53,.015,'case'),(-.53,-.196,.042,'oak'),(-.196,-.091,.015,'case')]:
            k.tube((l,-.066,h+.074),(r,-.066,h+.074),rad,shade,16)
        for i,x0 in enumerate([.128,.381,.667]):
            h0=h+.17+.025*i
            k.tube((x0,.058,h),(x0,.058,h0),.082,'ceramic',20,.105)
            k.tube((x0,.058,h0),(x0,.058,h0+.021),.105,'ceramic',20,.083)
            k.tube((x0,.058,h0+.021),(x0,.058,h0+.038),.091,'oil',20)
            k.tube((x0,.058,h0+.038),(x0,.058,h0+.066),.026,'case',16,.032)
    elif objects=='meals':
        for r in [-1.,1.]:
            for s in [-1.,1.]:
                xx=w*.236*r;u=d*.272*s
                k.tube((xx,u,h),(xx,u,h+.025),.086,'trim',20,.113)
                k.ring((xx,u,h+.025),(xx,u,h+.041),.113,.093,'trim',20)
                k.tube((xx-.146,u,h),(xx-.146,u,h+.055),.037,'ceramic',17,.056)
                k.tube((xx-.146,u,h+.055),(xx-.146,u,h+.058),.047,'ink',17)
                for v in [.14,.152]:k.tube((xx+v,u-.089,h+.004),(xx+v,u+.109,h+.004),.004,'case',6)
        crock(k,0,0,h,.091,.199)
    elif objects=='tea':
        k.cub(0,0,h+.012,.68,.317,.024,'case')
        crock(k,0,0,h+.024,.089,.144)
        bend(k,[(-.045,.01,h+.093),(-.108,.01,h+.121),(-.159,.01,h+.17)],.016,'ceramic',(0,1,0),.035,'tea spout',.009,False,False)
        for x0 in [-.252,.213]:
            k.tube((x0,0,h+.024),(x0,0,h+.071),.027,'trim',14,.043)
            k.ring((x0,0,h+.071),(x0,0,h+.094),.042,.038,'trim')
    k.finish((x,y,z),rotation=angle)
def library(room,id,x,y,z,w,turn=0.,layers=4,fronts=False):
    k=furnishing(room,id);high=.31*layers+.108
    k.cub(0,0,.06,w,.327,.12,'case')
    k.cub(0,.132,high*.5,w,.034,high,'oak')
    k.cub(0,0,high+.025,w+.054,.404,.05,'case')
    for s in (-1,1):k.cub((w/2-.023)*s,0,high*.5,.046,.35,high,'case')
    if fronts:
        for s in [-1,1]:
            k.cub(w*s/4,-.182,high/2,w*.5-.015,.033,high-.082,'oak')
            k.cub(w*s/4,-.207,high*.534,w*.5-.126,.018,high-.235,'case')
            k.cub(w*s/4,-.223,high*.534,w*.5-.178,.014,high-.292,'oak')
            k.tube((s*.035,-.198,high*.51),(s*.035,-.259,high*.51),.021,'brass')
    else:
        rng=random.Random(room+id)
        for i in range(layers):
            bot=.126+i*.31
            k.cub(0,0,bot-.016,w-.09,.321,.032,'oak')
            x0=-w*.5+.05
            while x0<w*.5-.117:
                h=rng.uniform(.178,.26);u=rng.uniform(.039,.077)
                cover=rng.choice(['indigo','case','silk','awning','jade','case','canvas'])
                k.box(x0,x0+u,-.126,.108,bot,bot+h,cover)
                k.box(x0+.01,x0+u-.01,-.13,-.126,bot+.061,bot+.079,'canvas')
                x0+=u+.006
    k.finish((x,y,z),rotation=turn)
def hearth(room,id,side,z):
    k=furnishing(room,id,'equipment')
    # Local chimney throat at the back is aligned with the two visible end shafts.
    k.box(0,.708,-.766,.766,0,.075,'basalt')
    # Through throat to the end stack. The firebox has a bed, sides and hood.
    k.box(0,.415,-.448,.448,.075,.098,'ink')
    for y0,y1 in [(-.662,-.448),(.448,.662)]:k.box(0,.302,y0,y1,.075,.987,'brick.ground')
    k.box(0,.27,-.448,.448,.832,1.133,'brick.ground')
    for s in [-1,1]:
        k.cub(.417,s*.573,.591,.235,.207,1.024,'stone')
        k.cub(.436,s*.573,.133,.281,.253,.134,'sill')
        k.cub(.437,s*.573,.926,.294,.265,.127,'sill')
    k.box(.269,.533,-.697,.697,.849,1.133,'trim')
    k.box(.139,.59,-.746,.746,1.112,1.203,'case')
    k.box(.551,.591,-.444,.444,.255,.287,'iron')
    for j in range(9):
        y=-.409+j*.102
        k.tube((.539,y,.075),(.539,y,.09),.021,'iron',16,.018)
        inclined(k,(.539,y,.09),(.571,y,.255),.011,'iron','hearth bars')
    for t in [-.311,.311]:crock(k,.458,t,1.203,.064,.156)
    k.finish((side*CH,-.508,z),rotation=0 if side<0 else pi)
    if room=='L1-W':
        # Wall clock above the hearth. The face, two hands, index marks and pendulum are all geometry.
        k=furnishing(room,'clock','equipment')
        k.box(0,.075,-.157,.157,-.49,.117,'oak')
        k.box(.075,.093,-.128,.128,-.457,-.118,'case')
        k.box(.074,.122,-.164,.164,-.515,-.462,'oak')
        k.tube((.104,0,-.146),(.104,0,-.391),.008,'brass')
        k.tube((.088,0,-.391),(.123,0,-.391),.052,'brass',20)
        k.tube((0,0,0),(.133,0,0),.227,'case',28)
        k.tube((.133,0,0),(.146,0,0),.203,'linen',28)
        k.ring((.133,0,0),(.156,0,0),.217,.189,'brass',30)
        for j in range(12):
            a=j*pi/6
            k.bar((.149,.143*math.sin(a),.143*math.cos(a)),(.149,.176*math.sin(a),.176*math.cos(a)),.010,.007,'ink',(1,0,0))
        for a,r in [(-pi/3,.092),(.79,.157)]:
            k.bar((.15,0,0),(.15,r*math.sin(a),r*math.cos(a)),.014,.01,'ink',(1,0,0))
        k.tube((.145,0,0),(.167,0,0),.015,'brass',12)
        k.finish((-CH,-.508,2.074))
def bed(room,id,x,y,z,head):
    k=furnishing(room,id)
    for a in [-1.,1.]:
        hx=1.022 if a==head else .725
        for b in [-1.,1.]:
            spindle(k,a*.994,b*.446,0.,hx,.036)
            k.tube((a*.994,b*.446,hx),(a*.994,b*.446,hx+.056),.045,'case',10,.015)
        k.cub(a*.99,0,hx-.067,.046,.901,.086,'case')
        k.cub(0,a*.444,.337,1.985,.062,.144,'case')
        for i in range(8):k.cub(a*.99,-.37+i*.106,(.341+hx)/2,.032,.041,hx-.342,'oak')
    k.box(-.974,.974,-.431,.431,.334,.39,'oak')
    squared(k,0,0,.39,1.921,.853,.151,.065,'linen')
    squared(k,head*.713,0,.539,.405,.641,.104,.105,'linen')
    squared(k,-head*.272,0,.541,1.351,.823,.049,.059,'indigo')
    k.cub(head*.302,0,.596,.121,.842,.022,'silk')
    k.cub(-head*.73,0,.596,.069,.838,.018,'silk')
    k.finish((x,y,z))
def wash(room,z):
    k=furnishing(room,'basin','equipment')
    for q in [-.146,.146]:
        for p in [-.224,.224]:spindle(k,q,p,0,.662,.027)
    k.cub(0,0,.686,.44,.591,.056,'oak')
    k.tube((0,0,.71),(0,0,.804),.113,'ceramic',22,.18)
    k.ring((0,0,.804),(0,0,.822),.183,.154,'trim',22)
    k.cub(.163,0,1.161,.061,.524,.911,'case')
    k.cub(.125,0,1.282,.02,.411,.55,'glass')
    k.tube((.093,.199,.714),(.093,.199,.863),.035,'ceramic')
    k.finish((.276,3.21,z))
    k=furnishing(room,'bath','equipment')
    k.box(-1.671,-1.074,3.071,4.109,.014,.078,'case')
    k.box(-1.648,-1.092,3.095,4.087,0,.014,'basalt')
    for a in [-1.652,-1.083]:k.cub(a,3.58,.28,.043,1.001,.408,'oak')
    for b in [3.086,4.089]:k.cub(-1.367,b,.28,.567,.055,.408,'oak')
    for h in [.122,.392]:
        for a in [-1.675,-1.06]:k.cub(a,3.584,h,.014,1.041,.044,'iron')
    k.finish((0,0,z))
    k=furnishing(room,'wc','equipment')
    # Period high cistern, bent flushing pipe and pedestal. Inferred facility only.
    k.tube((.238,2.374,0),(.238,2.374,.105),.162,'trim',22,.128)
    k.tube((.238,2.374,.105),(.238,2.374,.267),.128,'trim',22,.109)
    k.tube((.238,2.374,.267),(.238,2.374,.401),.109,'trim',22,.213)
    k.ring((.238,2.374,.401),(.238,2.374,.438),.214,.157,'oak',24)
    k.tube((.238,2.374,.401),(.238,2.374,.402),.151,'ceramic',24)
    k.tube((.375,2.374,.345),(.413,2.374,.345),.041,'trim',20,.036)
    bend(k,[(.413,2.374,.345),(.48,2.374,.345),(.48,2.374,1.58)],.021,'nickel',(0,1,0),.036,'flush bend')
    k.tube((.48,2.374,1.58),(.48,2.374,1.605),.033,'brass',18,.041)
    for q in [.713,1.325]:
        k.ring((.48,2.374,q),(.48,2.374,q+.034),.034,.021,'brass',18)
        k.box(.511,.54,2.363,2.385,q+.008,q+.026,'brass')
    k.box(.359,.54,2.141,2.607,1.605,1.86,'trim')
    k.box(.344,.54,2.125,2.623,1.86,1.887,'ceramic')
    k.tube((.369,2.559,1.778),(.292,2.623,1.778),.013,'brass',14)
    k.tube((.292,2.623,1.749),(.292,2.623,1.79),.023,'brass',16,.019)
    rod(k,(.292,2.623,1.749),(.292,2.623,1.039),.004,'brass','cistern pull')
    k.tube((.292,2.623,1.039),(.292,2.623,.964),.017,'ceramic',12,.024)
    k.finish((0,0,z))
def lamp(room,x,y,z,len0=.532):
    k=furnishing(room,'pendant','equipment')
    k.tube((x,y,z-.06),(x,y,z),.084,'brass',14,.103)
    k.tube((x,y,z-.089),(x,y,z-.06),.022,'brass',18,.04)
    rod(k,(x,y,z-len0+.013),(x,y,z-.089),.009,'oil','pendant stem')
    k.tube((x,y,z-len0),(x,y,z-len0+.013),.029,'brass',18,.019)
    k.tube((x,y,z-len0-.064),(x,y,z-len0),.059,'brass',18,.029)
    k.tube((x,y,z-len0-.168),(x,y,z-len0-.064),.202,'trim',20,.051)
    k.ring((x,y,z-len0-.183),(x,y,z-len0-.168),.205,.172,'brass',20)
    k.tube((x,y,z-len0-.245),(x,y,z-len0-.118),.046,'light',16,.084)
    k.finish()
def service():
    k=furnishing('W1-K','range','equipment')
    # Table-height cooking range attached to the low utility flue, behind the smaller sash.
    k.box(-10.323,-9.124,-.785,.198,0,.802,'brick.ground')
    k.box(-10.364,-9.077,-.839,.252,.802,.884,'basalt')
    for x in [-10.04,-9.408]:
        k.ring((x,-.526,.884),(x,-.526,.925),.199,.16,'iron',18)
        k.tube((x,-.526,.925),(x,-.526,1.115),.166,'iron',18,.216)
        k.tube((x,-.526,1.115),(x,-.526,1.181),.223,'iron',18,.049)
        k.tube((x,-.526,1.181),(x,-.526,1.205),.03,'case',10)
        k.cub(x,-.791,.456,.328,.02,.237,'iron')
        k.cub(x,-.807,.456,.298,.012,.202,'ink')
        k.cub(x,-.821,.481,.184,.031,.022,'brass')
    k.box(-9.758,-9.316,-.224,.251,.884,3.414-UP,'brick.silk')
    k.finish((0,0,UP))
    table('W1-K','prep',-11.681,-1.25,UP,1.915,.653,.743,'prep')
    library('W1-K','dresser',-12.737,-.052,UP,1.185,pi/2,2,True)
    library('W1-K','crockery',-10.253,1.448,UP,.939,.0,2,True)
    k=furnishing('W1-U','sink','equipment')
    k.box(-10.914,-10.326,2.289,3.961,0,.694,'stone')
    k.box(-10.958,-10.267,2.254,4.026,.692,.774,'trim')
    for v in [2.731,3.501]:
        k.ring((-10.641,v,.774),(-10.641,v,.934),.287,.249,'ceramic',24)
        k.tube((-10.322,v,.774),(-10.322,v,.799),.03,'brass',20,.024)
        bend(k,[(-10.322,v,.799),(-10.322,v,1.13),(-10.505,v,1.13),(-10.505,v,1.052)],.013,'brass',(0,1,0),.043,'washhouse faucet',.008)
        k.ring((-10.505,v,1.03),(-10.505,v,1.052),.017,.008,'brass',18)
        k.ring((-10.322,v,.943),(-10.322,v,.988),.025,.013,'brass',18)
        k.tube((-10.342,v,.966),(-10.403,v,.966),.009,'brass',14)
        k.tube((-10.403,v,.946),(-10.403,v,.986),.016,'nickel',14)
        for side in (-1,1):
            k.tube((-10.403,v+side*.011,.966),(-10.403,v+side*.046,.966),.007,'nickel',14)
            k.tube((-10.403,v+side*.046,.966),(-10.403,v+side*.057,.966),.011,'brass',14,.008)
    k.finish((0.,0.,UP))
    library('W1-U','linen',-12.746,3.062,UP,1.377,pi/2,2,True)

NAMES={
'L1-P':('南门廊','circulation'),'L1-F':('进厅','lobby'),'L1-W':('起居客堂','living'),
'L1-E':('备课室','study'),'L1-R':('膳间','dining'),'L1-B':('盥洗间','washroom'),
'W1-K':('坡上厨房','kitchen'),'W1-U':('洗衣与储物','laundry'),
'L2-F':('卧层过厅','lobby'),'L2-P':('二层前廊','terrace'),'L2-W':('西室','bedroom'),
'L2-E':('东室','bedroom'),'L2-R':('北室','bedroom'),'L2-B':('梳洗室','washroom')}
def build():
    service()
    for room,side,z in [('L1-W',-1,0.),('L1-E',1,0.),('L2-W',-1,F2),('L2-E',1,F2)]:hearth(room,'hearth',side,z)
    for room,z in [('L1-B',0.),('L2-B',F2)]:wash(room,z)
    for i,(x,y,t)in enumerate([(-5.273,-2.225,0),(-3.805,-2.225,0),(-4.388,-.155,pi)]):chair('L1-W','cane%d'%i,x,y,0,t,.615,True)
    table('L1-W','tea',-4.482,-1.209,0.,1.423,.645,.472,'tea')
    library('L1-W','lowcase',-2.786,-2.481,0.,1.28,pi,2,True)
    library('L1-W','books',-5.294,.094,0.,1.179,0.,5)
    table('L1-E','reading',4.662,-1.233,0.,2.18,.862,.762)
    chair('L1-E','teaching',4.335,-2.041,0.)
    chair('L1-E','visitor',5.16,-.48,0.,pi)
    library('L1-E','bookcase',3.044,.113,.0,1.76,.0,6)
    library('L1-E','cabinet',5.611,-2.51,.0,1.87,pi,2,True)
    table('L1-R','dining',-5.32,3.075,0.,2.027,.789,.744,'meals')
    for i in range(4):
        chair('L1-R','seat%d'%i,-5.34+(-.47 if i%2 else .47),3.075+(.72 if i>1 else-.72),0.,pi if i>1 else 0)
    library('L1-R','buffet',-2.19,3.43,0.,1.277,-pi/2,3,True)
    table('L1-F','console',1.307,-2.16,0.,.978,.51,.813,'book',pi/2)
    k=furnishing('L1-F','hallstand')
    for y in (-2.504,-1.861):
        for x in (-1.658,-1.367):spindle(k,x,y,0.,.407,.031)
        k.cub(-1.657,y,1.122,.051,.064,1.438,'case')
    k.box(-1.692,-1.322,-2.565,-1.811,.407,.462,'oak')
    k.box(-1.696,-1.44,-2.591,-1.781,1.841,1.885,'oak')
    k.box(-1.645,-1.606,-2.513,-1.845,1.533,1.674,'case')
    for y in (-2.436,-2.279,-2.076,-1.924):
        k.tube((-1.606,y,1.591),(-1.589,y,1.591),.024,'brass',18)
        bend(k,[(-1.589,y,1.591),(-1.522,y,1.591),(-1.486,y,1.637),(-1.486,y,1.652)],.009,'brass',(0,1,0),.021,'coat hook')
        k.tube((-1.486,y,1.652),(-1.486,y,1.677),.018,'brass',16,.015)
    k.finish()
    library('L2-F','reference',-1.366,-2.135,F2,1.04,pi/2,3)
    for side in (-1,1):
        k=furnishing('L1-P','lamp.%+d'%side,'equipment',OUT)
        x=1.199*side
        k.cub(x,-3.183,2.074,.144,.119,.325,'iron')
        k.cub(x,-3.334,2.204,.047,.266,.054,'iron')
        k.tube((x,-3.428,2.147),(x,-3.428,2.157),.03,'brass',16,.024)
        rod(k,(x,-3.428,2.157),(x,-3.428,2.177),.017,'brass','lantern hanger')
        k.tube((x,-3.428,2.047),(x,-3.428,2.147),.152,'iron',8,.037)
        k.tube((x,-3.428,1.836),(x,-3.428,2.026),.091,'light',8,.117)
        k.tube((x,-3.428,1.769),(x,-3.428,1.818),.036,'iron',8,.108)
        k.tube((x,-3.428,1.818),(x,-3.428,1.836),.108,'brass',24,.113)
        k.tube((x,-3.428,2.026),(x,-3.428,2.047),.137,'brass',24,.142)
        for i in range(8):
            a=math.pi*i/4
            inclined(k,(x+.101*math.cos(a),-3.428+.101*math.sin(a),1.836),(x+.126*math.cos(a),-3.428+.126*math.sin(a),2.026),.006,'brass','lantern cage')
        k.finish()
        chair('L2-P','gallery.%+d'%side,5.944*side,-3.646,F2,pi*.5*side,.520,True)
    for room,sgn in [('L2-E',1),('L2-W',-1)]:
        bed(room,'bed',4.49*sgn,-2.103,F2,sgn)
        library(room,'dressing',2.568*sgn,-2.472,F2,.972,pi,5,True)
        table(room,'desk',4.844*sgn,-.075,F2,1.66,.627,.75,'book')
        chair(room,'writing',4.751*sgn,-.775,F2)
    bed('L2-R','bed',-5.671,3.537,F2,-1.)
    table('L2-R','writing',-3.735,3.864,F2,1.310,.54,.763)
    chair('L2-R','chair',-3.767,3.213,F2)
    library('L2-R','wardrobe',-2.20,3.372,F2,1.257,-pi/2,5,True)
    for key,x,y,z,h in [
      ('L1-W',-4.43,-1.14,3.164,.615),('L1-E',4.741,-1.275,3.164,.499),('L1-F',.0,.321,3.164,.503),('L1-B',-.571,3.184,3.164,.320),('L1-R',-5.31,3.066,3.164,.507),
      ('L2-W',-4.12,-1.08,6.395,.472),('L2-E',4.187,-1.064,6.395,.472),('L2-R',-4.165,3.123,6.395,.471),('L2-B',-.479,3.357,6.395,.335),('L2-F',1.194,1.165,6.395,.462)]:
        lamp(key,x,y,z,h)
    # The upper stair and both service rooms have separate pendant anchors.
    lamp('W1-U',-11.442,3.106,3.13+(4.77-3.106)*.371/2.85-.186,.224)
    lamp('W1-K',-11.308,.62,4.977-.62*(4.977-3.658)/2.329-.186,.881)

