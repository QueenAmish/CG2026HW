"""Teaching furniture and apparatus dimensioned for the individual rooms of 536."""
from align536 import *
from kit536 import Kit,IN
from sweep536 import bend,rod
import math,random
pi=math.pi
walls={}
def asset(room,code,role='equipment'):
    return Kit(room+'.'+code,role,IN,room,refs=('DESIGN','PHYS','LAB'),wall=walls.get(room))
def roundtop(k,x,y,z,w,d,h,r,mat):
    pts=[]
    for xx,yy,t in [(w*.5-r,d*.5-r,0),(-w*.5+r,d*.5-r,pi*.5),(-w*.5+r,-d*.5+r,pi),(w*.5-r,-d*.5+r,1.5*pi)]:
        for i in range(5):
            a=t+i*pi/8;pts.append((x+xx+r*math.cos(a),y+yy+r*math.sin(a)))
    k.plan(pts,z,z+h,mat)
def seat(room,key,x,y,z,dir=1.,lecture=False):
    k=asset(room,key,'furniture')
    if lecture:
        # Lecture chairs face west, deployed in pairs flanking the aisle.
        k.cub(x+.036,y,z+.036,.404,.404,.072,'steel')
        k.cub(x+.04,y,z+.236,.087,.112,.328,'tube')
        roundtop(k,x,y,z+.397,.459,.511,.083,.062,'fabric')
        k.bar((x+.187,y,z+.421),(x+.267,y,z+.907),.482,.073,'greenwall')
        for s in (-1,1):
            k.cub(x+.034,y+.265*s,z+.544,.039,.039,.236,'steel')
            k.cub(x+.018,y+.265*s,z+.663,.421,.07,.035,'oak')
        k.cub(x-.026,y+.214,z+.6965,.326,.172,.032,'beech')
    else:
        for s in (-1,1):
            for u in (-1,1):
                k.cub(x+.194*s,y+.174*u,z+.202,.034,.035,.404,'steel')
            k.bar((x+.191*s,y-.165*dir,z+.391),(x+.191*s,y-.229*dir,z+.904),.033,.031,'case')
        roundtop(k,x,y,z+.402,.477,.437,.064,.046,'fabric')
        k.cub(x,y-.217*dir,z+.803,.474,.049,.229,'greenwall')
    k.finish()
def stool(room,key,x,y,z):
    k=asset(room,key,'furniture')
    k.tube((x,y,z),(x,y,z+.044),.197,'steel',14,.146)
    k.tube((x,y,z+.044),(x,y,z+.46),.045,'nickel',14,.025)
    k.tube((x,y,z+.46),(x,y,z+.522),.188,'case',20,.194)
    k.tube((x,y,z+.522),(x,y,z+.536),.182,'fabric',20)
    k.finish()
def desk(room,key,x,y,z,w,d,h=.822,shade='basalt',drawers=True):
    k=asset(room,key,'furniture')
    roundtop(k,x,y,z+h-.057,w,d,.057,min(.055,d/4.),shade)
    roundtop(k,x,y,z+h-.076,w-.027,d-.024,.019,.03,'oak')
    for s in (-1,1):
        for t in (-1,1):
            u=x+s*(w/2-.107);v=y+t*(d/2-.082)
            k.cub(u,v,z+.023,.078,.076,.046,'ink')
            k.cub(u,v,z+(h-.03)/2,.056,.053,h-.122,'steel')
        k.cub(x,y+s*(d*.5-.079),z+h-.116,w-.183,.047,.08,'tube')
    if drawers and w>1.27:
        u=x+.5*w-.445
        k.cub(u,y,z+(h-.076)/2,.474,d-.205,h-.076,'dado')
        for j in range(3):
            center=z+(h-.151)*(j+.5)/3+.051
            k.cub(u,y-(d-.178)/2,center,.451,.027,(h-.151)/3-.012,'ivory')
            k.cub(u,y-(d-.135)/2,center+.049,.139,.019,.019,'nickel')
    k.finish()
def book(k,x,y,z,co='indigo'):
    k.cub(x,y,z+.003,.198,.246,.006,co)
    k.cub(x,y,z+.021,.187,.237,.03,'linen')
    k.cub(x,y,z+.038,.198,.246,.004,co)
    k.cub(x-.095,y,z+.019,.008,.244,.038,co)
    k.cub(x+.036,y+.018,z+.041,.051,.108,.002,'ivory')
def office(room,x,y,z):
    desk(room,'teacher',x,y,z,2.113,.793,.762,'beech')
    seat(room,'teacher.seat',x-.136,y-.86,z)
    seat(room,'consult',x+.146,y+.874,z,-1.)
    k=asset(room,'computer')
    u=x-.225;h=z+.762
    k.cub(u,y+.127,h+.017,.326,.252,.034,'ink')
    k.cub(u,y+.177,h+.133,.075,.062,.202,'nickel')
    k.cub(u,y+.123,h+.352,.576,.064,.349,'tube')
    k.cub(u,y+.085,h+.352,.55,.014,.316,'display')
    k.cub(u,y-.167,h+.014,.422,.147,.028,'steel')
    for j in range(5):k.cub(u,y-.224+j*.029,h+.031,.402,.018,.006,'ink')
    for j in range(3):book(k,x+.568+.012*j,y+.097,h+j*.042,['case','jade','maroon'][j])
    k.cub(x+.408,y-.146,h+.005,.247,.142,.01,'ivory')
    k.finish()
def locker(room,key,x,y,z,w,high=1.64,openbay=False):
    k=asset(room,key,'furniture')
    k.cub(x,y,z+.071,w-.06,.431,.142,'steel')
    k.cub(x,y+.204,z+high*.5,w,.042,high,'case')
    for i in [-1,1]:k.cub(x+i*(w*.5-.018),y,z+high*.5,.036,.442,high,'oak')
    k.cub(x,y,z+high+.021,w+.041,.468,.042,'oak')
    if openbay:
        rng=random.Random(key+room)
        top=.142;count=max(2,int((high-.141)/.322));gap=(high-.142)/count
        for n in range(count):
            z0=z+top+n*gap
            k.cub(x,y,z0+.021,w-.072,.431,.042,'beech')
            u=x-w/2+.061
            while u<x+w/2-.158:
                thick=rng.uniform(.041,.098);h=rng.uniform(.161,min(.294,gap-.056))
                k.cub(u+thick/2,y-.033,z0+.042+h/2,thick,.265,h,rng.choice(['indigo','ceramic','jade','case','linen']))
                k.cub(u+thick/2,y-.168,z0+.115,thick*.63,.006,.026,'ivory')
                u+=thick+.011
    else:
        for s in (-1,1):
            k.cub(x+w*s*.25,y-.237,z+high*.534,w*.5-.021,.032,high*.902,'dado')
            k.cub(x+.062*s,y-.274,z+high*.525,.022,.042,.161,'steel')
    k.finish()
def low_store(key,x,y,z):locker(key,'implements',x,y,z,1.29,1.392,True)
def gooseneck(k,x,y,z,sgn):
    roundtop(k,x,y,z,.156,.113,.038,.023,'ink')
    k.tube((x,y,z+.038),(x,y,z+.059),.021,'brass',14,.014)
    bend(k,[(x,y,z+.059),(x,y,z+.19),(x,y+sgn*.094,z+.29),(x,y+sgn*.174,z+.29)],.008,'tube',(1,0,0),.046,'microphone bend')
    k.tube((x,y+sgn*.174,z+.29),(x,y+sgn*.206,z+.29),.013,'steel',14,.021)
    k.tube((x,y+sgn*.206,z+.29),(x,y+sgn*.259,z+.29),.021,'ink',14,.025)
    k.tube((x,y+sgn*.259,z+.29),(x,y+sgn*.272,z+.29),.025,'ink',14,.012)
def display(room,x,y,z,w,h=1.71):
    k=asset(room,'screen')
    for s in [-1,1]:
        k.cub(x,y+w*.319*s,z+.035,.52,.208,.07,'steel')
        k.cub(x,y+w*.319*s,z+.597,.059,.06,1.065,'tube')
    k.cub(x,y,z+1.105+h/2,.098,w,h,'ink')
    for s in (-1,1):
        k.cub(x+.053*s,y,z+1.105+h/2,.012,w-.116,h-.113,'ivory')
        k.cub(x,y+s*(w*.5+.063),z+1.436,.123,.132,.404,'display')
    k.finish()
def conference(room,l,r,z,large):
    cx=(l+r)/2;cy=3.37
    if large:
        display(room,l+.565,cy,z,3.959)
        k=asset(room,'lectern','furniture')
        x=l+1.923;y=4.702
        k.cub(x,y,z+.045,.69,.759,.09,'case')
        k.cub(x,y,z+.529,.51,.653,.886,'oak')
        k.cub(x,y,z+1.007,.66,.878,.081,'case')
        k.cub(x+.264,y,z+.623,.018,.52,.409,'beech')
        gooseneck(k,x,y,z+1.047,1)
        k.finish()
        # Two seating banks leave the principal axis and a lateral exit aisle free.
        for row in range(7):
            for col,dy in enumerate((1.51,2.16,2.81,4.11,4.76,5.41)):
                seat(room,'row.%02d.%d'%(row,col),l+3.844+row*1.227,dy,z,lecture=True)
        desk(room,'av.console',r-.844,2.41,z,.767,.88,.901,'oil',False)
        k=asset(room,'av.unit')
        k.cub(r-.844,2.41,z+1.015,.486,.39,.228,'tube')
        k.cub(r-1.098,2.41,z+1.014,.023,.319,.122,'display')
        k.finish()
    else:
        display(room,r-.533,cy,z,3.163)
        cx-=.372;length=8.024
        desk(room,'walnut.table',cx,cy,z,length,1.724,.776,'oil',False)
        k=asset(room,'discussion')
        for j in [-1,1]:
            for n in range(8):
                x=cx+(n-3.5)*.977
                seat(room,'exchange.%d.%d'%(j,n),x,cy+j*1.386,z,-j)
                gooseneck(k,x,cy+j*.324,z+.776,j)
                k.cub(x,cy+j*.625,z+.78,.293,.192,.008,'ivory')
        for s in [-1,1]:k.cub(cx+1.274*s,cy,z+.35,.19,1.21,.7,'case')
        k.finish()
def scope(k,x,y,z):
    # Screen, trace, rotary verniers and guarded BNCs are visible under raking light.
    for a in (-1,1):
        for b in (-1,1):k.cub(x+a*.201,y+b*.128,z+.018,.067,.063,.036,'ink')
    roundtop(k,x,y,z+.036,.547,.362,.333,.029,'ceramic')
    k.cub(x-.067,y-.183,z+.204,.323,.023,.248,'ink')
    k.cub(x-.067,y-.197,z+.204,.287,.013,.216,'greenwall')
    for j in range(7):k.cub(x-.19+j*.041,y-.2043,z+.204,.0017,.002,.211,'jade')
    for j in range(5):k.cub(x-.067,y-.2043,z+.119+j*.043,.284,.002,.0015,'jade')
    last=None
    for n in range(31):
        pt=(x-.205+.0093*n,y-.2058,z+.203+.049*math.sin(n*.63))
        if last is not None:k.tube(last,pt,.0026,'light',6)
        last=pt
    for xx in (.155,.222):
        for j in range(3):
            h=z+.089+j*.092
            k.tube((x+xx,y-.182,h),(x+xx,y-.223,h),.024,'steel',13)
            k.tube((x+xx,y-.223,h),(x+xx,y-.232,h),.016,'indigo'if j==2 else'brass',13)
def optics(k,x,y,z,scale=1.):
    # Collimator, circular vernier and sighting tube. Bearings, cast feet and lenses have independent volumes.
    for s in [-1,1]:
        k.cub(x+s*.578*scale,y,z+.018,.143,.361,.036,'tube')
        k.cub(x+s*.578*scale,y,z+.036,.103,.134,.016,'brass')
    k.cub(x,y,z+.079,1.528*scale,.184,.086,'case')
    for s in [-1,1]:
        k.cub(x,y+.051*s,z+.131,1.494*scale,.035,.018,'brass')
    for n in range(32):
        k.cub(x+scale*(n-15.5)*.046,y-.0926,z+.093,.003,.003,.023 if n%4==0 else .013,'ivory')
    for i,dx in enumerate([-.524*scale,0.,.494*scale]):
        u=x+dx
        k.cub(u,y,z+.16,.162,.198,.049,'steel')
        k.tube((u,y,z+.1845),(u,y,z+.219),.044,'brass',20,.027)
        rod(k,(u,y,z+.219),(u,y,z+.447),.016,'brass','instrument upright')
        k.tube((u,y,z+.447),(u,y,z+.475),.022,'brass',16,.038)
        if i==1:
            k.tube((u,y,z+.475),(u,y,z+.498),.153,'brass',32)
            k.ring((u,y,z+.498),(u,y,z+.513),.145,.121,'oil',32)
            for j in range(24):
                a=j*math.tau/24
                k.bar((u+.124*math.cos(a),y+.124*math.sin(a),z+.514),(u+.14*math.cos(a),y+.14*math.sin(a),z+.514),.003,.003,'ivory')
            k.tube((u,y,z+.498),(u,y,z+.532),.065,'steel',20)
            k.plan([(u-.047,y-.043),(u+.048,y-.043),(u+.001,y+.048)],z+.532,z+.595,'lens')
        else:
            k.cub(u,y,z+.496,.096,.079,.042,'tube')
            h=z+.562
            k.tube((u-.18,y,h),(u+.186,y,h),.05,'brass',24,.058)
            for s in [-1,1]:
                k.ring((u+s*.147,y,h),(u+s*.196,y,h),.067,.045,'case',22)
                k.tube((u+s*.187,y,h),(u+s*.191,y,h),.045,'lens',22)
            k.tube((u,y-.041,h),(u,y-.061,h),.025,'case',16,.032)
            k.tube((u,y-.061,h),(u,y-.111,h),.032,'brass',16)
            k.tube((u,y-.111,h),(u,y-.126,h),.045,'oil',20)
def pendulum(k,x,y,z):
    k.cub(x,y,z+.041,.762,.328,.082,'oak')
    for s in (-1,1):
        u=x+.308*s;k.tube((u,y,z+.082),(u,y,z+.121),.052,'steel',16,.034)
        rod(k,(u,y,z+.121),(u,y,z+.796),.019,'brass','pendulum stand')
    k.cub(x,y,z+.826,.765,.092,.06,'case')
    for n in range(5):
        u=x+(n-2)*.095
        for j in (-1,1):k.tube((u,y+.037*j,z+.796),(u,y+.006*j,z+.303),.003,'tube',7)
        k.tube((u,y,z+.219),(u,y,z+.239),.015,'brass',16,.035)
        k.tube((u,y,z+.239),(u,y,z+.264),.035,'brass',16,.046)
        k.tube((u,y,z+.264),(u,y,z+.291),.046,'brass',16,.034)
        k.tube((u,y,z+.291),(u,y,z+.309),.034,'brass',16,.012)
def teach(room,l,r,z,mode):
    mid=(l+r)/2
    if mode=='heritage':
        x=10.483;y=4.239;h=.878
        desk(room,'lightbench',x,y,z,6.052,1.182,h,'beech',True)
        k=asset(room,'window.optics')
        optics(k,x-.789,y+.049,z+h,1.294)
        scope(k,x-2.291,y-.046,z+h)
        book(k,x-1.345,y-.404,z+h,'indigo')
        book(k,x-1.326,y-.404,z+h+.042,'maroon')
        k.finish()
        from slit536 import demonstrate,lens
        demonstrate(room,z+h)
        desk(room,'balance.table',15.304,5.217,z,2.268,.924,h,'beech',False)
        k=asset(room,'pendulum.set')
        pendulum(k,14.855,5.217,z+h)
        # A rail-mounted demonstration lens and a calibrated prism holder.
        u=15.965;y=5.217
        k.cub(u,y,z+h+.039,.432,.261,.078,'oil')
        rod(k,(u,y,z+h+.078),(u,y,z+h+.323),.018,'brass','lens pedestal')
        k.cub(u,y,z+h+.349,.068,.092,.052,'steel')
        k.ring((u,y-.024,z+h+.505),(u,y+.024,z+h+.505),.136,.115,'brass',32)
        lens(k,u,y,z+h+.505,.115,.027,'y')
        k.finish()
        for n in range(3):stool(room,'window.stool.%d'%n,x-.94+n*1.203,5.334,z)
        display(room,r-.46,3.164,z,3.238)
        locker(room,'originals',6.051,5.718,z,2.611,1.527,True)
        office(room,15.475,3.,z)
        return
    count=1 if r-l<6.3 else 2 if r-l<10 else 3
    span=(r-l)/count
    for j in range(count):
        x=l+span*(j+.5);y=3.724+.091*(j%2)
        w=min(span-.798,3.006)
        desk(room,'bench.'+str(j),x,y,z,w,1.021)
        k=asset(room,'instruments.'+str(j))
        if mode in ('optics','bench')and j%2==0:optics(k,x,y,z+.822)
        elif mode=='pendulum':pendulum(k,x-.445,y,z+.822);scope(k,x+.554,y,z+.822)
        else:
            scope(k,x-.385,y+.046,z+.822)
            k.cub(x+.37,y-.044,z+.895,.566,.436,.146,'indigo')
            for i in range(5):k.tube((x+.217+i*.078,y-.259,z+.894),(x+.217+i*.078,y-.295,z+.894),.018,'brass',9)
        book(k,x+w*.359,y-.117,z+.822)
        k.finish()
        for n in [-1,1]:stool(room,'seat.%d.%d'%(j,n),x+.571*n,y-.907,z)
    locker(room,'drawers',mid,5.61,z,min(r-l-1.46,3.36),.758,False)
def wash(room,l,r,z):
    # Basin counter and doors to stalls, facing the centre of the room.
    k=asset(room,'basins')
    x=l+1.79
    k.cub(x,5.718,z+.402,2.193,.491,.804,'stone')
    k.cub(x,5.711,z+.838,2.257,.636,.068,'ceramic')
    for s in [-.681,0.,.681]:
        k.ring((x+s,5.659,z+.872),(x+s,5.659,z+.973),.211,.187,'ivory',20)
        k.tube((x+s,5.923,z+.872),(x+s,5.923,z+.894),.042,'nickel',16)
        bend(k,[(x+s,5.923,z+.894),(x+s,5.923,z+1.158),(x+s,5.744,z+1.158),(x+s,5.744,z+1.094)],.014,'nickel',(1,0,0),.044,'wash tap',.009)
        k.ring((x+s,5.744,z+1.074),(x+s,5.744,z+1.094),.018,.009,'nickel',18)
    k.finish()
    k=asset(room,'cubicles')
    for j in range(3):
        x=r-1.16-j*1.296
        k.cub(x+.648,4.669,z+1.035,.061,2.246,2.07,'dado')
        k.cub(x+.345,3.578,z+1.035,.549,.045,2.07,'oil')
        k.cub(x,5.543,z+.425,.478,.224,.85,'ivory')
        k.tube((x,5.199,z),(x,5.199,z+.399),.139,'ceramic',20,.236)
        k.ring((x,5.199,z+.399),(x,5.199,z+.444),.241,.17,'ivory',20)
    k.cub(x-.648,4.669,z+1.035,.061,2.246,2.07,'dado')
    k.finish()
def place(room,use,l,r,face,back,entrance,z):
    walls[room]=('N'if face>0 else'S',face)
    length=r-l;mid=(l+r)/2
    if use in ('meeting','auditorium'):conference(room,l,r,z,use=='auditorium')
    elif use=='wash':wash(room,l,r,z)
    elif use=='office':
        office(room,mid,3.411,z)
        locker(room,'case',l+1.324,5.669,z,1.841,1.77,True)
    elif use=='seminar':
        desk(room,'forum',mid,3.488,z,3.42,1.13,.768,'oak',False)
        for j in (-1,1):
            for n in range(4):seat(room,'sit.%d.%d'%(j,n),mid+(n-1.5)*.822,3.488+j*1.16,z,-j)
        display(room,r-.584,3.461,z,2.186)
    elif use in ('archive','store','smallstore'):
        n=max(1,int(length/2.2));w=(length-.713)/n
        for j in range(n):locker(room,'shelf.'+str(j),l+.353+(j+.5)*w,5.677,z,w-.148,1.982,use=='archive'or j%2==0)
        if length>5:
            desk(room,'counter',mid,3.195,z,2.738,.831,.812,'beech')
            stool(room,'filing',mid,2.382,z)
    elif use=='equipment':
        for j in range(3):
            k=asset(room,'rack.'+str(j));x=l+1.314+(length-2.6)*j*.5
            k.cub(x,4.265,z+.998,.833,1.011,1.996,'steel')
            for i in range(9):
                k.cub(x,3.736,z+.214+i*.186,.754,.049,.167,'tube')
                k.cub(x-.143,3.705,z+.214+i*.186,.327,.017,.083,'display')
                for q in [-1,0,1]:k.cub(x+.217+q*.047,3.704,z+.225+i*.186,.023,.019,.018,'jade'if q else'brass')
            k.finish()
    elif use=='attic':
        for j in range(2):
            x=l+1.401+j*(length-2.812)
            locker(room,'specimens.'+str(j),x,4.449,z,2.015,1.011,True)
        x=math.copysign(11.094 if abs(mid)<12 else 13.212,mid)
        desk(room,'flatfile',x,2.13,z,1.032,.659,.763,'case')
        k=asset(room,'calipers');book(k,x,2.121,z+.763);k.finish()
    else:teach(room,l,r,z,use)
def corridor(label,z,cap):
    room=label+'-H'
    k=asset(room,'lights')
    if label!='ATT':
        for x in [-24.64,-21.889,-19.137,-16.237,-13.37,-10.45,-7.622,-4.864,0.,4.864,7.622,10.45,13.37,16.237,19.137,21.889,24.64]:
            k.cub(x,-.096,cap-.064,1.41,.212,.128,'alloy')
            k.cub(x,-.096,cap-.144,1.349,.161,.032,'light')
    else:
        for x in [-9.,-4.,4.,9.]:
            face=-1.507 if abs(x)>6.0 else -1.477
            k.cub(x,face+.0355,z+1.981,.52,.071,.218,'oil')
            k.cub(x,face+.0865,z+1.981,.435,.031,.127,'light')
    k.finish()
