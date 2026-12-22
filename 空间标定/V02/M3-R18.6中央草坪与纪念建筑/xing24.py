from craft24 import *
from math import tan
HP=18.585
def landing():
 b=Work('platform',P,HP)
 b.cyl('stone',0,0,[(-1.21,5.36),(-.47,5.36),(-.44,5.43),(-.36,5.43),(-.34,5.37),(-.15,5.37),(-.13,5.445),(-.068,5.445)],176)
 b.cyl('path1',0,0,[(-.077,1.46),(0,1.46)],96)
 for j in range(5):
    r0=1.46+j*.795;r1=r0+.795
    n=16+j*8
    for k in range(n):
        t=np.linspace(k*tau/n+.00067,(k+1)*tau/n-.00067,6)
        ring=[(r*cos(a),r*sin(a)) for r,seq in [(r1-.0018,t),(r0+.0018,t[::-1])]for a in seq]
        b.put(['path1','path3','path2','edge'][(k*3+j)%4],kit.prism(Polygon(ring),-.073,0))
 # six sections of carved railing left open at the north and south landings
 for s in [0,pi]:
    lo=-pi/2+.207+s;hi=pi/2-.207+s
    per=[(5.23*cos(a),5.23*sin(a))for a in np.linspace(lo,hi,10)]
    for i in range(9):rails(b,per[i],per[i+1],0,1,True,i==8)
 for s in [1,-1]:
    y=5.23*cos(.207)
    stair(b,(0,-s*y),0 if s>0 else pi,2*5.23*sin(.207),1.38, .675 if s>0 else .556,5 if s>0 else 4,-1.12,True)
    for sign in [-1,1]:
        x=sign*5.23*sin(.207)
        b.cyl('pearl',x,-s*(y+1.4),[(-.65,.142),(-.48,.181),(-.41,.158)])
 # Continuous bedding through joints, independent dressed seats at column feet
 b.cyl('joint',0,0,[(-.07,5.422),(-.004,5.422)],176)
 for i in range(8):
    a=i*pi/4+pi/8
    b.cyl('stone',2.96*cos(a),2.96*sin(a),[(-.079,.184),(.006,.184)],48)
 b.emit()
def timber():
 b=Work('columns',P,HP);rc=2.96
 for i in range(8):
    a=i*pi/4;u=a+pi/8;x=rc*cos(u);y=rc*sin(u)
    b.cyl('red',x,y,[(.006,.183),(.043,.182),(.17,.176),(1.17,.169),(3.84,.165),(4.08,.168)],48)
    b.cyl('wine',x,y,[(3.827,.167),(3.86,.199),(3.897,.196),(3.931,.178)])
    b.ref(a-pi/2,rc*cos(pi/8)*cos(a),rc*cos(pi/8)*sin(a))
    w=2*rc*sin(pi/8);b.box('red',0,0,3.27,w,.263,.312,.009)
    b.box('wine',0,0,3.567,w,.302,.075,.009)
    b.box('wine',0,0,3.927,w+.087,.32,.154,.014)
    for sign in [-1,1]:
        b.board('red',[(sign*(w/2-du),z)for du,z in [(0,3.28),(.547,3.28),(.53,3.217),(.458,3.21),(.452,3.179),(.415,3.17),(.315,3.066),(.297,3.061),(.29,3.013),(.235,3.01),(.227,2.985),(0,2.98)]],0,.179)
    for q in range(-3,4):
        v=.314*q
        b.box('darkred',v,.017,3.611,.089,.211,.348)
        b.box('umber',v,-.052,3.632,.141,.233,.084,.012)
        for d in [-1,1]:
            b.board('timber',[(v,3.716),(v+d*.132,3.925),(v+d*.073,3.935),(v,3.809)],-.105,.061)
    if i==6:
        b.box('umber',0,.213,3.548,1.098,.087,.463,.019)
        b.box('darkred',0,.102,3.59,.868,.22,.34,.008)
        b.box('ivory',0,.26,3.571,1.044,.028,.413,.009)
    b.ref()
    b.rod('wine',[(0,0,4.558),(x,y,4.033)],.121,14)
 b.emit()
def chime():
 b=Work('bell',P,HP)
 b.box('darkred',0,0,3.763,5.58,.246,.253,.018)
 b.box('darkred',0,0,4.008,.24,5.58,.234,.014)
 b.cyl('iron',0,0,[(3.561,.061),(3.795,.061)])
 for u in (-1,1):
    b.rod('bronzed',[(u*.225*cos(a),.019*u,3.426+.241*sin(a))for a in np.linspace(0,pi/2,18)],.046)
 # Revolve open waist and continuous inside return so the mouth is hollow.
 prof=[(.049,3.472),(.25,3.467),(.389,3.402),(.445,3.32),(.477,3.22),(.492,2.91),(.549,2.481),(.572,2.35),(.61,2.32),(.644,2.25),(.65,2.218),(.646,2.188),(.55,2.185),(.51,2.246),(.489,2.395),(.417,2.977),(.394,3.201),(.348,3.301),(.229,3.361),(.049,3.383)]
 r=kit.revolve(0,0,[(h,w) for w,h in prof[::-1]],80);b.put('bronzed',r)
 for z,r,th in [(2.242,.643,.017),(2.37,.57,.017),(2.428,.558,.012),(2.762,.514,.014),(2.801,.51,.012),(3.116,.484,.014),(3.218,.477,.022)]:
    loops=[kit.ellipse(0,0,z+th*sin(a),r+th*cos(a),r+th*cos(a),72)for a in np.arange(10)*tau/10]
    v,f=kit.loft(loops,False);f.extend([(648+i,648+(i+1)%72,(i+1)%72,i)for i in range(72)]);b.put('gold',(v,f))
 for i in range(12):
    a=i*tau/12;b.ref(a);b.rod('gold',[(.548,0,2.439),(.502,0,2.782),(.485,0,3.113)],.008)
    for j in range(3):b.ball('gold',.483+.009*j,0,3.049-.092*j,.022,.028,.028,10)
 b.emit()
def roof():
 b=Work('roof',P,HP);R=4.08;W=R*tan(pi/8)
 def roofpt(x,t,off=0):
    return (x*t,-R*t,6.096-2.81*t+1.031*t*t+.241*(abs(x)/W)**3*t**4+off)
 for i in range(8):
    b.ref(i*pi/4)
    for j in range(16):
        x=W*(j/8-1);y=W*((j+1)/8-1)
        ts=np.linspace(.031,1,19)
        rings=[[roofpt(x,t,-.121),roofpt(y,t,-.121),roofpt(y,t),roofpt(x,t)]for t in ts]
        b.put('tilebase',kit.loft(rings))
        b.rod('timber',[roofpt(x,t,-.163) for t in np.linspace(.566,.995,14)],.051,10)
        b.rod('glazed'if j%3 else 'deep',[roofpt(x,t,.017)for t in np.linspace(max(.05,abs(j-8)*.066),1.009,26)],.063,14)
        end=np.array(roofpt(x,1.009,.017))
        b.rod('deep',[end+[0,.015,.0],end+[0,-.03,0]],.073,20)
        b.rod('glazed',[end+[0,-.03,0],end+[0,-.037,0]],.048,16)
        b.ball('tileedge',*roofpt((x+y)/2,1.001,-.06),.064,.036,.064,12)
    for j in range(1,32):
        t=.039+j*.0298
        b.rod('tileedge' if j%4 else 'tilewarm',[roofpt(u,t,.001)for u in np.linspace(-W,W,19)],.0125,7)
    b.rod('darkred',[roofpt(u,.964,-.159)for u in np.linspace(-W,W,23)],.094,12)
    b.rod('deep',[roofpt(W,t,.074)for t in np.linspace(.031,1.012,36)],.119,16)
    b.rod('glazed',[roofpt(W,t,.18+.061*t**11)for t in np.linspace(.041,1.012,36)],.068,14)
    for j in range(12):
        c=.093+j*.073;b.rod('glazed',[roofpt(W,c,.074),roofpt(W,c+.0035,.074)],.123,16)
    # swept ridge terminal, modelled in the ridge frame
    b.ref(i*pi/4-3*pi/8)
    b.board('deep',[(4.061,4.55),(4.351,4.646),(4.525,4.726),(4.643,4.843),(4.643,4.759),(4.59,4.619),(4.39,4.54),(4.133,4.468)],0,.168)
    for k in range(3):b.rod('glazed',[(4.14+.077*k,0,4.566),(4.23+.082*k,0,4.625),(4.29+.087*k,0,4.702+.027*k)],.042)
 b.ref();b.cyl('deep',0,0,[(5.763,.18),(6.037,.249),(6.089,.244),(6.113,.211),(6.136,.227),(6.174,.217),(6.194,.139)],48)
 b.ball('glazed',0,0,6.325,.18,.18,.193,40)
 b.emit()
if __name__=='__main__':landing();timber();chime();roof()
