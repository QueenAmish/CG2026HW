"""Individual framed openings, door leaves, weatherings and canopy junctions."""
from structures import *
def glazing(s,w,number):
    a,b,z,h=s; ident='sash.'+w+'.%02d'%number
    k=Kit(ident,'window',wall=w,refs=('DESIGN','N336'))
    # A narrow rolled steel lining inside the masonry, nested outer and inner stops and pitched cut sill.
    k.side([(-.346,z),(-.108,z),(.162,z-.033),(.162,z-.094),(.12,z-.094),(.12,z-.081),(.097,z-.081),(.097,z-.109),(-.346,z-.109)],a-.076,b+.076,'sill')
    k.box(a-.069,b+.069,.012,.108,h,h+.093,'sill')
    k.side([(.012,h+.093),(.135,h+.093),(.135,h+.124),(.012,h+.15)],a-.099,b+.099,'trim')
    # Soldier course, head and reveal return.
    nbrick=math.ceil((b-a)/.096)
    for i in range(nbrick):
        x=a+(b-a)*i/nbrick
        k.box(x+.002,x+(b-a)/nbrick-.002,.012,.034,h+.15,h+.296,'brick.dark' if not i%3 else'brick.2')
    for j,x in enumerate([a,b-.066]):
        k.box(x,x+.066,-.205,-.111,z,h,'joinery')
        k.box(x,x+.066,-.214,-.205,z+.053,h-.053,'nickel')
        k.box(x-.009 if j==0 else x+.066,x if j==0 else x+.075,-.214,-.114,z,h,'stone')
        v=a if j==0 else b+.054
        k.box(v-.054,v,.008,.048,z,h,'brick.dark')
    k.box(a+.066,b-.066,-.205,-.11,z,z+.067,'joinery')
    k.box(a+.066,b-.066,-.205,-.11,h-.067,h,'joinery')
    top=h-(.62 if w!='N'else .48)
    k.box(a+.066,b-.066,-.205,-.094,top-.041,top+.041,'joinery')
    n=3 if b-a>1.82 else 2
    ww=(b-a-.132)/n
    for i in range(n-1):
        x=a+.066+(i+1)*ww
        k.box(x-.028,x+.028,-.197,-.096,z+.067,top-.041,'joinery')
        k.box(x-.028,x+.028,-.197,-.096,top+.041,h-.067,'joinery')
    pane=Kit(ident+'.lights','window',wall=w,refs=('DESIGN','N336'))
    for j in range(n):
        l=a+.066+j*ww+(.028 if j else 0);r=a+.066+(j+1)*ww-(.028 if j!=n-1 else 0)
        for t,(lo,hi) in enumerate([(z+.067,top-.041),(top+.041,h-.067)]):
            k.box(l,l+.032,-.164,-.099,lo,hi,'steel')
            k.box(r-.032,r,-.164,-.099,lo,hi,'steel')
            k.box(l+.032,r-.032,-.164,-.099,lo,lo+.033,'steel')
            k.box(l+.032,r-.032,-.164,-.099,hi-.033,hi,'steel')
            xmid=(l+r)*.5
            m=1 if t or w=='N'else 3
            ht=(hi-lo-.066)/m
            for u in range(m):
                bot=lo+.033+ht*u;tp=bot+ht
                if u:k.box(l+.032,r-.032,-.154,-.114,bot-.014,bot+.014,'joinery')
                pane.box(l+.032,r-.032,-.14,-.133,bot+(.014 if u else 0),tp-(.014 if u<m-1 else 0),'glass')
            if t==0:
                for off in [.235,hi-lo-.215]:
                    k.tube((l+.003,-.167,lo+off-.048),(l+.003,-.167,lo+off+.048),.013,'brass',9)
                k.cub(r-.018,-.174,lo+.39,.025,.02,.092,'nickel')
                k.tube((r-.018,-.174,lo+.39),(r-.018,-.226,lo+.39),.009,'brass',8)
                k.tube((r-.018,-.226,lo+.39),(r-.087,-.226,lo+.405),.011,'brass',8)
            else:
                k.cub(xmid,-.168,lo+.021,.054,.026,.023,'nickel')
    k.finish(attrs={'rough_opening_m':[b-a,h-z]});pane.finish()
def leaf(w,x,sign,width):
    k=Kit('leaf.'+w+('.L'if sign>0 else'.R'),'door',wall=w,refs=('FIELD11','DESIGN'))
    # Historical leaf type reused on the room side so neither side flight is obstructed. Swing direction inferred.
    head=2.49
    ang=math.radians(96 if w=='W'else 92)
    n0=-T-.038
    def t(u,v,y):return (x+sign*(u*math.cos(ang)-v*math.sin(ang)),n0-u*math.sin(ang)-v*math.cos(ang),y)
    def bx(a,b,c,d,z,h,m):
        k.sweep([[t(a,c,z),t(b,c,z),t(b,d,z),t(a,d,z)],[t(a,c,h),t(b,c,h),t(b,d,h),t(a,d,h)]],m)
    def bar(a,b,r,m,n=10):k.tube(t(*a),t(*b),r,m,n)
    for u in (0,width-.104):bx(u,u+.104,-.032,.032,.023,head,'door')
    for lo,hi in [(.023,.215),(.936,1.074),(head-.144,head)]:bx(.104,width-.104,-.032,.032,lo,hi,'door')
    bx(.104,width-.104,-.015,.015,.215,.936,'door.edge')
    for s in (-1,1):
        for l,r in ((.104,.141),(width-.141,width-.104)):bx(l,r,s*.015,s*.039,.215,.936,'door')
        for z in [.215,.896]:bx(.141,width-.141,s*.015,s*.039,z,z+.04,'door')
        bx(.034,width-.034,s*.032,s*.035,.047,.179,'brass')
        for a0 in [.068,width-.069]:
            bar((a0,s*.035,.113),(a0,s*.041,.113),.008,'steel')
    for i in range(2):
        l=.104+i*((width-.208)*.5)+(.02 if i else 0)
        r=.104+(i+1)*((width-.208)*.5)-(.02 if not i else 0)
        for lo,hi in [(1.074,1.719),(1.759,head-.144)]:bx(l,r,-.004,.004,lo,hi,'glass')
        bx(l,r,-.021,.021,1.719,1.759,'door.edge')
    bx(width*.5-.020,width*.5+.020,-.021,.021,1.074,head-.144,'door.edge')
    for s in (-1,1):
        for hh in (1.026,1.295):bar((width-.057,s*.032,hh),(width-.057,s*.1,hh),.014,'brass',10)
        bar((width-.057,s*.1,1.026),(width-.057,s*.1,1.295),.018,'brass',12)
        bx(width-.093,width-.026,s*.032,s*.039,.79,.89,'nickel')
        bar((width-.059,s*.039,.848),(width-.059,s*.045,.848),.009,'ink',8)
    for z in (.25,1.10,2.12):
        k.tube((x,n0,z),(x,n0,z+.146),.023,'brass',12)
        k.box(x-.032,x+.032,-T+.059,n0,z+.018,z+.128,'steel')
    k.finish(attrs={'opens_into':'hall','angle_deg':math.degrees(ang),'width_m':width,'hinge_xyz':xyz(*k.p((x,n0,.023)))})
def portal(w):
    a,b,z,h=doors(w)[0];mid=(a+b)/2
    k=Kit('surround.'+w,'door',wall=w,refs=GROUND_REFS)
    for x in [a,b-.094]:
        k.box(x,x+.094,-.265,.032,0,h,'door')
        k.box(x,x+.094,-.293,-.265,0,h,'door.edge')
    k.box(a+.094,b-.094,-.26,.032,2.51,2.63,'door')
    k.box(a+.094,b-.094,-.26,.032,h-.095,h,'door')
    n=5 if w=='W'else 4
    width=(b-a-.188)/n
    for j in range(n):
        l=a+.094+j*width;r=l+width
        if j:k.box(l-.022,l+.022,-.164,-.074,2.63,h-.095,'door.edge')
        k.box(l+(.022 if j else 0),r-(.022 if j!=n-1 else 0),-.114,-.104,2.63,h-.095,'glass')
    for x in (a,b):
        sg=-1 if x==a else 1
        if w=='W':
            k.box(x,x+sg*.312,0,.205,0,.245,'basalt')
            k.box(x,x+sg*.346,0,.255,.245,.336,'sill')
            k.box(x,x+sg*.302,0,.186,.336,2.873,'stone')
            k.box(x+sg*.042,x+sg*.076,.185,.197,.403,2.788,'trim')
            k.box(x+sg*.223,x+sg*.254,.185,.197,.403,2.788,'trim')
            k.box(x,x+sg*.315,0,.207,2.873,2.951,'sill')
            k.box(x,x+sg*.354,0,.232,2.951,3.15,'trim')
            k.box(x+sg*.32,x+sg*.45,0,.118,.048,2.95,'brick.dark')
        else:
            k.box(x,x+sg*.165,0,.117,0.,h,'trim')
            k.box(x,x+sg*.203,0,.142,0.,.358,'stone')
    k.box(a-.176,b+.176,0,.185,3.15,3.485 if w=='S'else 3.589,'trim')
    k.box(a-.222,b+.222,0,.196,3.15,3.188,'stone')
    if w!='W':
        k.box(mid-.32,mid+.32,.185,.217,3.228,3.47,'safety')
        labels('side.letters.'+w,[('出口',mid,.217,3.339,.45,.154,.008,'trim',1)],w)
    else:
        labels('entry.letters',[('第二教学楼',mid,.185,3.38,1.795,.274,.025,'door',1)],w)
    k.finish(check=[4],attrs={'opening_m':[b-a,h]})
    for x,s in [(a+.099,1),(b-.099,-1)]:leaf(w,x,s,(b-a)*.5-.113)
def porch(w):
    a,b,z,h=doors(w)[0];mid=(a+b)*.5
    projection=1.893 if w=='W'else 2.148
    width=1.462 if w=='W'else 1.325
    k=Kit('porch.'+w,'canopy',wall=w,refs=('FIELD11','N336','DESIGN'))
    for side in (-1,1):
        x=mid+((b-a)*.5+(.208 if w=='W'else .084))*side
        r=.115 if w=='W'else .078
        # Cast console, recessed lower edge, stone pad, and a kerfed weathering at the wall.
        k.side([(.137,2.88),(.284,2.88),(.364,3.04),(.536,3.227),(.79,3.373),(projection*.766,3.508),(projection*.784,3.597),(.137,3.597)],x-r,x+r,'sill')
        for s in [-1,1]:
            t=x+r*s
            k.side([(.252,3.079),(.429,3.268),(.723,3.434),(.386,3.434),(.252,3.293)],t,t+s*.012,'stone')
        k.box(x-r-.022,x+r+.022,.104,.448,3.53,3.602,'trim')
    k.box(mid-width,mid+width,.0,projection,3.585,3.713,'sill')
    k.side([(.0,3.713),(projection,3.713),(projection,3.762),(.0,3.865)],mid-width-.022,mid+width+.022,'stone')
    k.box(mid-width-.034,mid+width+.034,projection-.046,projection+.034,3.673,3.775,'jade')
    k.box(mid-width+.018,mid+width-.018,projection-.135,projection-.105,3.573,3.585,'basalt')
    k.box(mid-width-.051,mid+width+.051,0,.06,3.853,3.954,'pipe')
    # The low ribbed metal cap follows the fall toward the front.
    count=20 if w=='W' else 12
    for m in range(count+1):
        x=mid-width+.033+(2*width-.066)*m/count
        k.bar((x,.036,3.872),(x,projection-.044,3.77),.022,.019,'stud')
    k.finish()
    f=Kit('porch.lamp.'+w,'equipment',OUT,walk='obstacle',refs=('DESIGN',),wall=w)
    f.cub(mid,.71,3.549,.68,.184,.074,'steel')
    f.cub(mid,.71,3.487,.615,.126,.05,'light')
    f.finish()
def all_openings():
    for wall in 'WNES':
        for i,s in enumerate(apertures(wall),1):glazing(s,wall,i)
    for w in 'WE':portal(w);porch(w)
    portal('S')

