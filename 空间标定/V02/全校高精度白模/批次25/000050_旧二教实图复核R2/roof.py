"""Independent cross ridge, two main slopes, short folded skirts and the timber/steel junctions."""
from position import *
from cad import Kit,OUT,IN
import math,random
EAVE=4.74
RISE=2.625
GABLE=9.782
FOLD=NS-GABLE
BED=.172
SRC=('G20','E19','D21','D24','DESIGN')
def height(d):return EAVE+RISE*(.735*d/EW+.265*(d/EW)**2)
def reach(d,end=False):return EW-d if end else NS-min(FOLD,d)
def place(side,d,c,z):
    return (EW-d,c,z)if side=='E'else (d-EW,c,z)if side=='W'else (c,NS-d,z)if side=='N'else(c,d-NS,z)
def roofsolid(side):
    end=side in 'NS'
    rng=random.Random(533+ord(side))
    count=103 if end else 108
    seg=[0,FOLD/3,2*FOLD/3,FOLD]
    if not end:seg.extend(FOLD+(EW-FOLD)*i/37 for i in range(1,38))
    bed=Kit('roof.bed.'+side,'roof',refs=SRC,state='photo_estimated')
    rings=[]
    for d in seg:
        h=height(d);w=reach(d,end)
        rings.append([place(side,d,c,z)for c,z in [(-w,h-BED),(w,h-BED),(w,h),(-w,h)]])
    bed.sweep(rings,'roof.bed')
    bed.finish(check=[0,-2],attrs={'ridge_axis':'north-south','roof_status':'profile interpolated from imagery'})
    # Section of a rolled pan, curved cover and return. Each tile is a separate solid in its numbered course group.
    tile=[(0,.065),(.085,.061),(.157,.047),(.206,.027),(.353,.019),(.50,.016),(.647,.019),(.794,.027),(.843,.047),(.915,.061),(1.,.065),(1.,.0),(0.,.0)]
    for k in range(0,len(seg)-1,5):
        shell=Kit('tiles.'+side+'.%02d'%k,'roof_tile',refs=SRC)
        for j in range(k,min(len(seg)-1,k+5)):
            d0=seg[j]+.0009;d1=seg[j+1]-.0009
            for i in range(count):
                shade='roof.'+str(rng.choice([0,0,0,1,2,3,3,4,4]))
                def profile(d,lift):
                    w=reach(d,end);h=height(d)
                    return [place(side,d,w*((i+.005+.990*t)*2/count-1),h+z+(lift if z else 0.)) for t,z in tile]
                shell.sweep([profile(d0,.012),profile(d1,0)],shade)
        shell.finish(attrs={'course_start':k+1,'course_end':min(k+5,len(seg)-1),'tiles_in_course':count})
    # The fascia meets both ends of the masonry plate. Kerfs under the tiles cast a narrow, continuous shadow.
    span=EW if end else NS
    off=(NS-YS if side=='S'else NS-Y if end else EW-X)
    lo,hi=(-EW,EW)if end else(-Y,Y)
    k=Kit('eave.soffit.'+side,'eave',wall=side,refs=SRC)
    fl,fr=(-EW-.022,EW+.022) if end else(-NS,NS)
    k.box(lo,hi,-.01,off,4.521,4.568,'case')
    k.box(lo,hi,.164,off-.053,4.471,4.522,'oak')
    k.box(fl,fr,off-.072,off+.006,4.412,4.739,'jade')
    k.box(fl,fr,off-.106,off+.018,4.413,4.453,'stud')
    k.box(fl,fr,off+.006,off+.022,4.662,4.695,'crackle')
    k.box(fl,fr,off+.022,off+.037,4.712,4.748,'jade')
    n=max(1,round((hi-lo)/.452))
    for i in range(n):
        c=lo+(hi-lo)*(i+.5)/n
        k.side([(.14,4.409),(off-.111,4.31),(off-.082,4.473),(.14,4.473)],c-.054,c+.054,'case')
        k.box(c-.046,c+.046,off-.117,off-.095,4.353,4.43,'crackle')
    k.finish()
def gable(sign):
    # The upper ventilation window truly pierces each stepped-back gable. Louver edges lie inside the wall lining.
    w='N'if sign>0 else'S'
    d=GABLE-(Y if w=='N'else YS)
    k=Kit('gable.'+w,'wall',wall=w,refs=SRC)
    half=EW-FOLD
    hh=1.15
    def top(x):return height(EW-abs(x))-BED+.002
    def around(xa,xb):
        v=[(xa,4.520),(xb,4.520)]
        for n in range(17):
            x=xb-(xb-xa)*n/16;v.append((x,top(x)))
        k.front(v,d-.232,d,'brick.0')
    around(-half,-hh);around(hh,half)
    k.box(-hh,hh,d-.232,d,4.52,5.40,'brick.0')
    k.front([(-hh,6.33),(hh,6.33),(hh,top(hh)),(0,top(0)),(-hh,top(-hh))],d-.232,d,'brick.0')
    k.box(-hh-.092,hh+.092,d-.034,d+.12,5.307,5.40,'sill')
    k.box(-hh-.06,hh+.06,d,d+.07,6.33,6.447,'trim')
    for c in (-hh,hh-.084,0.):
        k.box(c,c+.084,d-.226,d+.009,5.40,6.33,'case')
    for i in range(7):
        z=5.41+.124*i
        for a,b in [(-hh+.084,0),(.084,hh-.084)]:
            k.side([(d-.185,z+.104),(d-.038,z+.004),(d-.027,z+.027),(d-.173,z+.126)],a,b,'jade')
    # Pitched bargeboards close both verge ends over the end wall.
    for s in (-1,1):
        for j in range(16):
            u=half*j/16;v=half*(j+1)/16
            k.front([(s*u,top(u)-.12),(s*v,top(v)-.12),(s*v,top(v)+BED+.065),(s*u,top(u)+BED+.065)],d,d+.094,'jade')
            k.bar((s*u,d+.093,top(u)+.005),(s*v,d+.093,top(v)+.005),.040,.046,'stud')
    for q in [-1,1]:
        for j in range(7):
            x=q*(1.53+1.04*j)
            if top(x)>5.069:k.box(x-.032,x+.032,d,d+.042,4.925,top(x)-.071,'case')
    k.finish()
def ridge():
    e=height(EW)
    k=Kit('ridge.long','roof_ridge',refs=SRC,state='photo_estimated')
    k.front([(-.235,e-.064),(-.193,e+.09),(-.151,e+.114),(.151,e+.114),(.193,e+.09),(.235,e-.064)],-GABLE-.092,GABLE+.092,'crackle')
    k.box(-.153,.153,-GABLE-.106,GABLE+.106,e+.108,e+.195,'jade')
    k.box(-.175,.175,-GABLE-.131,GABLE+.131,e+.195,e+.236,'stud')
    n=48
    for j in range(n):
        y=-GABLE-.12+(2*GABLE+.24)*j/n
        y1=y+(2*GABLE+.24)/n
        k.tube((0,y+.001,e+.233),(0,y1-.001,e+.233),.115,'jade' if j%6 else'crackle',18)
        k.ring((0,y,e+.233),(0,y+.031,e+.233),.127,.115,'stud',18)
    for s in (-1,1):
        q=s*(GABLE+.122)
        k.box(-.164,.164,q-s*.034,q+s*.069,e-.041,e+.215,'jade')
        k.tube((0,q-s*.004,e+.235),(0,q+s*.091,e+.235),.121,'jade',20)
        k.tube((0,q+s*.091,e+.235),(0,q+s*.104,e+.235),.075,'stud',20)
    k.finish(check=[4])
    for sx in (-1,1):
        for sy in (-1,1):
            k=Kit('ridge.turn.%+d.%+d'%(sx,sy),'roof_ridge',refs=SRC)
            u=(sx*EW,sy*NS,EAVE+.065);v=(sx*(EW-FOLD),sy*GABLE,height(FOLD)+.065)
            k.tube(u,v,.113,'jade',16)
            for i in range(5):
                p=tuple(a+(b-a)*i/5 for a,b in zip(u,v));q=tuple(a+(b-a)*(i+.14)/5 for a,b in zip(u,v))
                k.ring(p,q,.129,.111,'stud',16)
            k.tube((u[0]+sx*.04,u[1]+sy*.04,u[2]-.012),u,.119,'crackle',18)
            k.box(v[0]-.086,v[0]+.086,v[1]-.074,v[1]+.074,v[2]-.164,v[2]+.083,'jade')
            k.finish()
RAIN={'W':(-6.921,7.941),'E':(-6.927,7.006)}
def drains():
    for side in ['E','W','N','S']:
        end=side in 'NS';d=(NS-YS if side=='S'else NS-Y if end else EW-X)+.112
        lo,hi=(-EW-.203,EW+.203)if end else(-NS-.072,NS+.072)
        k=Kit('gutter.'+side,'gutter',wall=side,refs=('DESIGN','D21'))
        profile=[(d+.089*math.cos(math.pi*t/12),4.558-.089*math.sin(math.pi*t/12))for t in range(13)]
        profile+=[(d+.079*math.cos(math.pi*t/12),4.558-.079*math.sin(math.pi*t/12))for t in reversed(range(13))]
        if end:k.side(profile,lo,hi,'pipe')
        else:
            # The channel skin stops at the outlet. Two narrow cheeks flank a real slot through the gutter bed.
            inner=profile[13:][::-1]
            a0,a1=RAIN[side]
            for start,stop in [(lo,a0-.068),(a0+.068,a1-.068),(a1+.068,hi)]:k.side(profile,start,stop,'pipe')
            for u in RAIN[side]:
                k.side(profile[:5]+inner[:5][::-1],u-.068,u+.068,'pipe')
                k.side(profile[8:13]+inner[8:][::-1],u-.068,u+.068,'pipe')
        k.tube((lo,d+.089,4.559),(hi,d+.089,4.559),.012,'pipe')
        for i in range(1,int(hi-lo)):
            c=lo+i
            k.box(c-.018,c+.018,d-.172,d+.068,4.446,4.469,'steel')
            k.box(c-.018,c+.018,d-.172,d-.145,4.446,4.561,'steel')
        for b in (lo,hi):
            k.side(profile[:13],b-.007,b+.007,'pipe')
        k.finish()
    for w in ['E','W']:
        for sign in [-1,1]:
            u=RAIN[w][int(sign>0)]
            k=Kit('fallpipe.'+w+'.%+d'%sign,'rainpipe',wall=w,refs=('DESIGN','N336'))
            d=EW-X+.112
            # Box-to-round collector. The inner return and the funnel share their rim. Water can pass the rectangular opening.
            def collar(outer):
                rings=[]
                for z,rad,a,b in [(4.487,0.,.074,.050),(4.435,0.,.088,.064),(4.333,.06,0.,0.),(4.285,.057,0.,0.)]:
                    red=0 if outer else .008
                    seq=[]
                    for j in range(24):
                        t=math.tau*j/24;x=math.cos(t);y=math.sin(t)
                        xx=(rad-red)*x if rad else (a-red)*x/max(abs(x),abs(y))
                        yy=(rad-red)*y if rad else (b-red)*y/max(abs(x),abs(y))
                        seq.append((u+xx,d+yy,z))
                    rings.append(seq)
                return rings
            rings=collar(True)+collar(False)[::-1]
            p=k.vert([q for ring in rings for q in ring])
            for j in range(len(rings)):
                for a in range(24):
                    b=(a+1)%24
                    c=p+24*j;e=p+24*((j+1)%len(rings))
                    k.face((c+a,e+a,e+b,c+b),'pipe',j in (1,2,4,5))
            k.ring((u,d,4.262),(u,d,4.308),.065,.051,'pipe',24)
            # The new hall is raised above the existing public surface. The collector still discharges just above the toe.
            datum=-.9092
            path=[(u,d,4.288),(u,d,4.235),(u,d-.015,4.193),(u,d-.05,4.159),(u,.29,3.93),(u,.203,3.878),(u,.171,3.832),(u,.163,3.779),(u,.163,datum+.334),(u,.171,datum+.301),(u,.194,datum+.257),(u,.299,datum+.202),(u,.364,datum+.202)]
            k.elbow(path,.051,'pipe',(1,0,0),24,.045)
            for z in [datum+.465,.464,1.991,3.53]:
                k.ring((u,.163,z),(u,.163,z+.045),.061,.05,'steel',16)
                k.box(u-.018,u+.018,0,.11,z+.008,z+.036,'steel')
                k.box(u-.060,u+.060,0,.019,z-.034,z+.078,'steel')
            for z in [.19,2.26,3.735]:
                k.ring((u,.163,z),(u,.163,z+.042),.057,.051,'pipe',16)
            k.box(u-.142,u+.142,.087,.57,datum-.081,datum+.064,'basalt')
            k.box(u-.11,u+.11,.115,.557,datum+.064,datum+.071,'stone')
            for z in (datum-.008,datum+.036):
                k.box(u-.154,u+.154,.107,.58,z,z+.012,'basalt')
            for s in (-1.,1.):k.box(u+.118*s-.014,u+.118*s+.014,.087,.547,datum+.064,datum+.105,'stone')
            k.finish()
def trusses():
    # Ceiling suspension bears on the bottom chords, with eight independent web trusses over the room.
    for j,y in enumerate(TRUSSES,1):
        k=Kit('truss.%02d'%j,'truss',IN,refs=('DESIGN','D21'))
        k.box(-X+.08,X-.08,y-.084,y+.084,4.536,4.664,'steel')
        for s in [-1,1]:k.box(s*(X-.168)-.122,s*(X-.168)+.122,y-.14,y+.14,4.52,4.536,'basalt')
        for t in range(12):
            x=-(X-.168)+t*(X-.168)/6;u=x+(X-.168)/6
            top=lambda v:height(EW-abs(v))-BED-.065
            a=(x,y,top(x));b=(u,y,top(u))
            k.bar(a,b,.15,.112,'case')
            if t:
                k.bar((x,y,4.596),a,.069,.084,'steel')
                k.box(x-.09,x+.09,y-.090,y-.08,4.54,4.738,'steel')
            lo,hi=(x,u)if t<6 else(u,x)
            k.bar((lo,y,4.607),(hi,y,top(hi)),.069,.084,'steel')
        k.finish()
    k=Kit('roof.purlins','truss',IN,refs=('DESIGN','D21'))
    for i in range(-9,10):
        x=i*.924
        # Lateral purlins terminate on seat angles, never running straight through the eight trusses.
        tx=[x-.052,x,x+.052]
        def underside(v):
            d=EW-abs(v)
            h=(EW-FOLD)/37
            d0=FOLD+min(36,math.floor((d-FOLD)/h))*h
            return height(d0)+(height(d0+h)-height(d0))*(d-d0)/h-BED
        water=[(t,underside(t))for t in tx]
        bottom=min(t for x0,t in water)-.114
        grid=TRUSSES
        cuts=[-GABLE+.232]+[v for y in grid for v in (y-.075,y+.075)]+[GABLE-.232]
        for left,right in zip(cuts[::2],cuts[1::2]):
            k.front([(x-.052,bottom),(x+.052,bottom)]+water[::-1],left,right,'case')
        for y in grid:
            for s in (-1,1):
                k.box(x-.071,x+.071,y+s*.075,y+s*.134,bottom-.019,bottom,'steel')
                k.box(x-.071,x+.071,y+s*.070,y+s*.075,bottom-.019,bottom+.072,'steel')
    k.finish()
def shoulders():
    # Cover the setbacks at both ends of the real southern cheek.
    k=Kit('eave.south_shoulder','eave',refs=('CAD21','FIT','DESIGN'))
    # Bearing for the stepped-back southern gable across the offset in the CAD wall line.
    k.box(-X+.051,X-.051,-GABLE-.067,-GABLE+.244,4.435,4.520,'case')
    for x in [-S_LENGTH+.169,-4.383,0.,4.383,S_LENGTH-.169]:
        k.box(x-.131,x+.131,-YS+.312,-GABLE-.067,4.353,4.52,'steel')
    k.box(-S_LENGTH+T,S_LENGTH-T,-YS+T,-B,4.31,4.353,'ceiling')
    k.box(-S_LENGTH+T,S_LENGTH-T,-YS+T,-YS+T+.084,4.219,4.31,'trim')
    for sg in [-1,1]:
        k.box(sg*S_LENGTH,sg*EW,-YS+.01,-Y+.01,4.521,4.568,'case')
        k.box(sg*(S_LENGTH+.17),sg*(EW-.055),-YS+.01,-Y-.153,4.471,4.521,'oak')
        for j in range(4):
            x=sg*(S_LENGTH+.337+j*.454)
            k.box(x-.046,x+.046,-YS-.003,-Y-.142,4.357,4.471,'case')
    k.finish()
def all_roof():
    for w in 'WENS':roofsolid(w)
    for s in [-1,1]:gable(s)
    ridge();drains();trusses();shoulders()

