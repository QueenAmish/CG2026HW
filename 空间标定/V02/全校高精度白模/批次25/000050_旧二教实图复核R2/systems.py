"""Ventilation, drawn blinds, suspended classroom services and wall-mounted equipment."""
import math
from position import *
from lecture import fx
from cad import Kit,IN,OUT,labels
def attic():
    k=Kit('L1.suspended.grid','ceiling',IN,refs=('DESIGN','FIELD11'))
    k.box(-A,A,-B,B,4.372,4.435,'stone')
    for j in TRUSSES:
        for i in range(-8,9,2):
            k.box(i-.012,i+.012,j-.012,j+.012,4.431,4.551,'nickel')
    for i in range(20):
        for j in range(22):
            l=-A+2*A*i/20;d=-B+2*B*j/22
            k.box(l+.005,l+2*A/20-.005,d+.005,d+2*B/22-.005,4.31,4.372,'ceiling')
    for t in [-1.,1.]:
        k.box(-A,A,t*(B-.085),t*B,4.23,4.31,'trim')
        k.box(t*(A-.085),t*A,-B+.085,B-.085,4.23,4.31,'trim')
        k.box(-A,A,t*(B-.096),t*B,4.211,4.234,'sill')
        k.box(t*(A-.096),t*A,-B+.096,B-.096,4.211,4.234,'sill')
    k.finish()
def ceiling_lights():
    for i,x in enumerate([-7.518,-4.539,-1.391,1.391,4.539,7.518]):
        for j,y in enumerate([-7.469,-4.463,-1.497,1.449,4.508,7.484]):
            k=fx('ceiling.lamp.%d.%d'%(i,j))
            for s in [-.458,.458]:
                k.cub(x,y+s,4.27,.084,.068,.081,'nickel')
            k.cub(x,y,4.204,.251,1.23,.057,'panel')
            k.cub(x,y,4.169,.24,1.19,.013,'nickel')
            for u in [-.062,.062]:k.tube((x+u,y-.561,4.143),(x+u,y+.561,4.143),.024,'light',10)
            for t in [-.585,.585]:k.cub(x,y+t,4.151,.253,.05,.06,'panel')
            for t in [-.123,.123]:k.cub(x+t,y,4.143,.012,1.194,.058,'panel')
            k.finish()
    for i,x in enumerate([-6.589,-2.872,2.872,6.589]):
        for j,y in enumerate((-5.932,3.30)):
            f=fx('ceiling.fan.%d.%d'%(i,j))
            f.tube((x,y,4.188),(x,y,4.31),.062,'panel',16,.113)
            f.tube((x,y,3.634),(x,y,4.209),.029,'steel')
            f.tube((x,y,3.588),(x,y,3.715),.126,'panel',20,.064)
            f.tube((x,y,3.488),(x,y,3.60),.139,'panel',20)
            f.tube((x,y,3.482),(x,y,3.50),.111,'nickel',20)
            f.tube((x,y,3.415),(x,y,3.49),.062,'trim',20,.114)
            for a in range(3):
                r=math.radians(120*a+19*i+31*j)
                def p(u,v):return [x+u*math.cos(r)-v*math.sin(r),y+u*math.sin(r)+v*math.cos(r)]
                f.plan([p(.09,-.041),p(.175,-.051),p(.594,-.107),p(.660,-.08),p(.657,.042),p(.178,.04),p(.09,.04)],3.522,3.543,'panel')
                f.tube((*p(.147,0),3.515),(*p(.147,0),3.552),.012,'nickel',8)
            f.finish()
    for i,x in enumerate([-7.961,-3.54,3.68,7.961]):
        k=fx('ceiling.vent.%d'%i)
        k.cub(x,0,4.289,.601,.601,.043,'stone')
        for j in range(6):
            w=.292-j*.047
            for d in [-1.,1.]:
                k.cub(x+d*w,0,4.244,.018,2*w,.066,'panel')
                k.cub(x,d*w,4.244,2*w-.018,.018,.066,'panel')
        k.finish()
def conditioning():
    for side in (-1,1):
        y=side*5.655
        k=fx('ac.floor.%+d'%side)
        k.box(9.355,9.835,y-.326,y+.326,0,.085,'basalt')
        k.box(9.33,9.853,y-.347,y+.347,.085,1.834,'panel')
        k.box(9.304,9.33,y-.297,y+.297,.167,.891,'steel')
        for j in range(20):
            z=.17+.036*j
            k.box(9.28,9.305,y-.291,y+.291,z,z+.021,'panel')
        k.box(9.317,9.33,y-.314,y+.314,1.348,1.746,'ink')
        for j in range(8):
            z=1.364+.049*j;k.box(9.266,9.317,y-.297,y+.297,z,z+.017,'panel')
        for j in (-.251,0,.251):k.box(9.28,9.318,y+j-.005,y+j+.005,1.355,1.738,'panel')
        k.box(9.306,9.336,y-.151,y+.151,1.148,1.222,'display')
        for q in range(3):k.tube((9.299,y-.053+q*.053,1.106),(9.331,y-.053+q*.053,1.106),.012,'steel',8)
        k.rod([(9.81,y,.218),(9.93,y,.218),(9.934,y,.272),(9.956,y,.272)],.025,'pipe')
        k.finish()
        unit=3.333*side
        k=fx('ac.outdoor.%+d'%side,'equipment','N',group=OUT)
        for q in [-.43,.43]:
            c=unit+q
            k.box(c-.03,c+.03,.012,.058,.195,.858,'steel')
            k.box(c-.03,c+.03,.058,.585,.526,.569,'steel')
            k.bar((c,.053,.232),(c,.484,.526),.039,.039,'steel')
            for r in (.19,.458):k.cub(c,r,.594,.066,.075,.05,'basalt')
            for z in (.252,.785):k.tube((c,.058,z),(c,.079,z),.019,'nickel',6)
        k.box(unit-.629,unit+.629,.107,.571,.617,1.490,'panel')
        yq=unit-.102
        k.tube((yq,.572,1.052),(yq,.588,1.052),.366,'steel',32)
        k.tube((yq,.588,1.052),(yq,.615,1.052),.075,'panel',20)
        for j in range(7):
            a=.118+.042*j
            k.ring((yq,.604,1.052),(yq,.619,1.052),a,a-.008,'panel',32)
        for j in range(10):
            theta=j*math.pi/5.
            k.tube((yq,.612,1.052),(yq+.367*math.cos(theta),.612,1.052+.367*math.sin(theta)),.005,'panel',7)
        k.box(unit+.352,unit+.361,.571,.577,.642,1.47,'basalt')
        k.box(unit+.43,unit+.56,.57,.576,1.308,1.399,'enamel')
        for i in range(11):k.box(unit+.618,unit+.639,.153+i*.032,.167+i*.032,.714,1.368,'basalt')
        for i in (0,1):
            x=unit+.633
            k.rod([(x,.295,.842+i*.078),(x+.105,.295,.842+i*.078),(x+.105,.087,.842+i*.078),(x+.105,0,.842+i*.078)],.018,'pipe',10)
        k.finish()
def drapery():
    for w,ww in [('S',SOUTH),('E',EAST),('W',REAR)]:
        for j,(mid,width)in enumerate(ww):
            k=fx('curtain.'+w+'.%02d'%j,'furniture',w)
            r=width/2
            for s in [-1,1]:
                x=mid+s*(r+.115)
                k.box(x-.026,x+.026,-T-.133,-T,3.806,3.875,'case')
                k.tube((x,-T-.13,3.808),(x,-T-.13,3.883),.03,'brass')
            k.tube((mid-r-.17,-T-.13,3.883),(mid+r+.17,-T-.13,3.883),.018,'case')
            for s in (-1,1):
                x=mid+s*(r+.063)
                rings=[]
                g=.34+.035*((s+j)%3)
                for level,wid in [(.842,g*.92),(1.57,.122),(2.16,g*.67),(3.28,g*.93),(3.832,g)]:
                    q=[(x-s*wid*i/12,-T-.136-.057*math.sin(math.pi*i*.75),level)for i in range(13)]
                    rings.append(q+[(a,b+.011,c)for a,b,c in q[::-1]])
                k.sweep(rings,'fabric')
                for t in range(4):
                    a=x-s*(.04+t*(g-.08)/3)
                    k.ring((a-.007,-T-.13,3.856),(a+.007,-T-.13,3.856),.05,.041,'brass',12)
                k.box(min(x,x-s*.14)-.017,max(x,x-s*.14)+.017,-T-.203,-T-.189,1.53,1.598,'case')
                k.box(x-.008,x+.008,-T-.19,-T,1.552,1.576,'brass')
            k.finish()
def signs():
    k=fx('rear.clock','equipment','S')
    for y,r,m,z in [(-T-.094,.312,'case',3.713),(-T-.114,.279,'canvas',3.713)]:
        k.tube((0,y,z),(0,-T,z),r,m,48)
    for t in range(12):
        a=math.pi*t/6
        k.bar((.224*math.sin(a),-T-.116,3.713+.224*math.cos(a)),(.263*math.sin(a),-T-.116,3.713+.263*math.cos(a)),.008,.015,'steel',up=(0,-1,0))
    k.tube((0,-T-.126,3.713),(.141,-T-.126,3.77),.012,'steel')
    k.tube((0,-T-.137,3.713),(-.191,-T-.137,3.822),.009,'steel')
    k.tube((0,-T-.156,3.713),(0,-T-.112,3.713),.019,'brass')
    k.finish()
    for w,mid in [('W',WEST_MID),('E',EAST_MID),('S',0.)]:
        k=fx('indicator.'+w,'equipment',w)
        k.cub(mid,-T-.045,3.272,.573,.092,.195,'panel')
        k.cub(mid,-T-.096,3.272,.541,.012,.166,'safety')
        k.finish()
        labels('sign.'+w,[('出口',mid,-T-.102,3.272,.366,.121,.006,'chalk',-1)],w,IN,True)
    k=fx('stage.chalk')
    def stroke(y0,z0,y1,z1,color='chalk'):
        k.tube((9.747,y0,z0),(9.747,y1,z1),.004,color,6)
    stroke(3.997,2.06,2.591,2.06);stroke(3.325,1.63,3.325,2.603)
    for i in range(32):
        a=-math.pi+math.tau*i/32;b=a+math.tau/32
        stroke(3.325-.19*a,2.06+.31*math.sin(a),3.325-.19*b,2.06+.31*math.sin(b))
    k.finish()
    labels('stage.formula',[('y = sin x',-3.31,-.201-T,2.893,.98,.124,.004,'chalk',-1)],'N',IN,True)
def services():
    attic();ceiling_lights();conditioning();drapery();signs()

