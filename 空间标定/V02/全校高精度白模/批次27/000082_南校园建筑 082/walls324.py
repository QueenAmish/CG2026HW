"""Site-fitted plinths and actual small-brick enclosure, laid out from the 324 photograph."""
from position import *
import cad,random,math
from cad import Kit,IN,OUT
SEL=('SYS','PHOTO','DESIGN')
BASE=('R171','DESIGN')
CORE=6.518
def footwork():
    k=Kit('main.plinth','site',walk='both',refs=BASE)
    k.box(-X,X,-Y,Y,-.671,-.187,'brick.ground')
    k.finish(check=[0,6])
    for key,rect in zip(['west.plinth','service.plinth','link.plinth'],LIMITS[1:]):
        a,b,c,d=rect
        k=Kit(key,'site',walk='both',refs=BASE)
        if key=='west.plinth':
            k.box(a,-8.73,c,d,-.535,UP-.15,'brick.ground')
            k.box(-8.73,b,-.81,d,-.535,-.155,'brick.ground')
            k.box(-8.73,b,c,-.81,-.535,UP-.150,'brick.ground')
        elif key=='link.plinth':k.box(a,b,c,d,-.535,-.155,'brick.ground')
        else:k.box(a,b,c,d,-.535,UP-.150,'brick.ground')
        k.finish(check=[0])
    k=Kit('bearing.toe','site',walk='both',refs=BASE)
    for path in cad.ground['rim']:
        for a,b in zip(path,path[1:]):
            x,y,z,A,B,D=a;u,v,w,U,V,H=b
            k.prism([(x,y,z+.012),(A,B,D+.012),(U,V,H+.012),(u,v,w+.012)],(0,0,-.078),'stone')
    k.finish()
    for name,offset in [('south.flight',0.),('north.flight',UP)]:
        k=Kit(name,'stair',walk='both',refs=BASE)
        for f,grid in enumerate(cad.ground['step_grids'][name]):
            z=offset+([-.147,0.]if name.startswith('south')else[0.,-.151])[f]
            n,m=len(grid),len(grid[0])
            ids=k.vert([p for line in grid for p in line])
            top=k.vert([(p[0],p[1],z)for line in grid for p in line])
            for i in range(n-1):
                for j in range(m-1):
                    p=i*m+j
                    k.face((ids+p,ids+p+1,ids+p+1+m,ids+p+m),'stone')
                    k.face((top+p,top+p+m,top+p+m+1,top+p+1),'step')
            order=[i*m for i in range(n)]+[(n-1)*m+j for j in range(1,m)]+[i*m+m-1 for i in reversed(range(n-1))]+[j for j in reversed(range(1,m-1))]
            for p,q in zip(order,order[1:]+order[:1]):k.face((ids+p,ids+q,top+q,top+p),'stone')
            xx,xx1=grid[0][0][0],grid[-1][-1][0]
            y,y1=grid[0][0][1],grid[-1][-1][1]
            edge=y if name.startswith('south')else y1
            for off in [.053,.081]:
                u=edge+(off if name.startswith('south')else-off)
                k.box(xx+.049,xx1-.049,u-.005,u+.005,z,z+.001,'basalt')
            for j in range(1,4):
                x=xx+(xx1-xx)*j/4
                k.box(x-.0015,x+.0015,y,y1,z,z+.0008,'stone')
        k.finish(check=[0,top])
def floor_level(id,rect,z,th,role='floor',shade='oak',lined=True):
    k=Kit(id,role,walk='both',refs=('DESIGN','PHOTO'))
    for a,b,c,d in rect:
        k.box(a,b,c,d,z-th,z-.022,'case'if z>2. else'basalt')
        k.box(a,b,c,d,z-.022,z,shade)
        if lined:
            count=round((d-c)/.168)
            for j in range(1,count):
                y=c+(d-c)*j/count
                k.box(a+.015,b-.015,y-.0011,y+.0011,z,z+.00063,'case')
    k.finish(check=[0,6,13])
def slabs():
    floor_level('L1.main',[(-X,X,-Y,V),(-X,X,V,Y)],0,.187,shade='terra',lined=False)
    floor_level('L1.kitchen',[(WL,-8.73,-WA,WA),(WL,WE,WA,WB),(-8.73,LINK,-WA,-.81)],UP,.15,shade='terra.step',lined=False)
    floor_level('L1.heel',[(-7.639,-X,-.81,WA)],0.,.155,shade='sill',lined=False)
    k=Kit('west.four.rises','stair',walk='both',refs=BASE)
    for i in range(3):
        a=-7.639-(i+1)*.363666666666667
        b=a+.363666666666667
        top=UP*(i+1)/4
        k.box(a,b,-.81,WA,-.155,top-.051,'brick.ground')
        k.box(a,b,-.81,WA,top-.051,top,'step')
        k.box(b-.046,b-.029,-.76,WA-.07,top,top+.001,'basalt')
    k.finish()
    # Each actual slab has the east-end stairwell cut out before wall construction.
    # End walls remain continuous. Keep the entire high window open at the intermediate landing.
    # Four rectangles also leave real holes around the two through-going flue cores.
    floor_level('L2.hardwood',[(-7.055,7.055,-Y,CH_S),(-CH,CH,CH_S,CH_N),(-7.055,7.055,CH_N,1.64),
                              (-7.055,2.75,1.64,4.235)],F2,.196)
    for j,z in enumerate([0,F2]):
        k=Kit('porch.inlay.%d'%j,'finish',IN,refs=SEL)
        for x in [-6.01,-4.38,-2.74,-1.08,.52,2.12,3.71,5.314]:
            k.box(x,x+.004,-Y+.085,V-.016,z,z+.001,'basalt')
        k.finish()
    # Only a ceiling, not a third occupied floor.
    k=Kit('attic.boards','ceiling',IN,refs=SEL)
    for a,b,w in [(V+TH,CH_S,7.055),(CH_S,CH_N,CH),(CH_N,4.235,7.055)]:
        k.box(-w,w,a,b,6.395,6.518,'plaster')
    for x in [-6.756,-4.86,-2.37,0.,2.37,4.86,6.756]:
        k.cub(x,(V+.305+4.235)/2,6.324,.112,4.235-V-.305,.142,'case')
    k.finish()
def outline(id,wall,a,b,z,h,blocked,t=.305,group=OUT,src=SEL,inside=False):
    k=Kit(id,'wall',group,refs=src,wall=wall)
    # Coordinates are referenced to the exterior face. Partition plates use the corridor-facing surface.
    xs=sorted(set([a,b]+[q for p in blocked for q in p[:2]]))
    zs=sorted(set([z,h]+[q for p in blocked for q in p[2:4]]))
    assert xs[0]>=a-.001 and xs[-1]<=b+.001 and zs[0]>=z-.001 and zs[-1]<=h+.001,(id,xs,zs,z,h)
    cells=set()
    for i,(s,u)in enumerate(zip(xs,xs[1:])):
        for j,(r,v) in enumerate(zip(zs,zs[1:])):
            if not any(p[0]<(s+u)/2<p[1]and p[2]<(r+v)/2<p[3]for p in blocked):cells.add((i,j))
    pos={}
    def at(i,j,face):
        key=(i,j,face)
        if key not in pos:pos[key]=k.vert([(xs[i],face,zs[j])])
        return pos[key]
    for i,j in sorted(cells):
        p,r=[[at(i,j,v),at(i,j+1,v),at(i+1,j+1,v),at(i+1,j,v)]for v in (0,-t)]
        k.face(tuple(p),'plaster'if inside else'mortar.old')
        k.face(tuple(r[::-1]),'plaster')
        for s,(di,dj)in enumerate([(-1,0),(0,1),(1,0),(0,-1)]):
            if (i+di,j+dj)not in cells:k.face((p[(s+1)%4],p[s],r[s],r[(s+1)%4]),'trim'if inside else'brick.silk')
    k.finish(check=[0,-1]if not inside else[])
def subtract(a,b,intervals):
    start=a
    for x,v in sorted(intervals):
        if v<=start or x>b:continue
        if x>start+.001:yield start,min(b,x)
        start=max(v,start)
    if start<b-.001:yield start,b
def bond(name,side,a,b,z,h,holes):
    k=Kit('brick.'+name,'masonry',wall=side,refs=SEL)
    rng=random.Random('1927'+name);num=max(1,round((h-z)/.078))
    for j in range(num):
        base=z+(h-z)*j/num+0.0035;end=z+(h-z)*(j+1)/num-.0035
        gaps=[(p[0]-.009,p[1]+.009)for p in holes if p[2]<end+.001 and p[3]>base-.001]
        length=.242 if j%6 else .122
        for l,r in subtract(a,b,gaps):
            offset=a-.5*length*(j%2)
            i=math.floor((l-offset)/length)
            while offset+i*length<r:
                x=max(l,offset+i*length)+.0034;u=min(r,offset+(i+1)*length)-.0034;i+=1
                if u-x<=.021:continue
                mat='brick.'+str(rng.choice([1,0,0,2,1,2,4,3,0]))if j>1 else'brick.silk'
                k.box(x,u,.0,rng.uniform(.009,.012),base,end,mat)
    k.finish()
def section(name,side,wall,a,b,z,h,wins=(),doors=(),th=TH,extend=None):
    from joinery import casement,door
    profile=(side,wall)
    # Cut the actual stone bed as well as the clear aperture. Each sill bears
    # on the reveal 116 mm below the bottom rail, including the stair light.
    openings=[(x-w/2,x+w/2,lo-.116,hi)for x,w,lo,hi,style in wins]
    for x,w,lo,hi,style in doors:openings.append((x-w/2,x+w/2,lo,hi))
    if name in ('west','east'):openings.append((CH_S,CH_N,z,h))
    outline('skin.'+name,profile,a,b,z,h,openings,t=th)
    la,lb=extend or(a,b)
    bond(name,profile,la,lb,z,h,openings)
    if z<1:
        k=Kit('plinth.'+name,'plinth',refs=SEL,wall=profile)
        f=z if z>.4 else 0.
        for l,r in subtract(la,lb,[(p,q)for p,q,lo,hi in openings if lo<=f+.001]):
            k.box(l,r,.0,.023,f-.486,f+.064,'brick.ground')
            k.side([(0,f+.063),(.054,f+.063),(.054,f+.101),(.042,f+.12),(0,f+.12)],l,r,'stone')
        k.finish()
    for n,(x,w,lo,hi,kind) in enumerate(wins):casement(name+'.%d'%n,profile,x,w,lo,hi,kind,th)
    for n,(x,w,lo,hi,kind) in enumerate(doors):door(kind,profile,x,w,lo,hi,False)
def skin():
    usual=lambda x,z:(x,1.174,z+.866,z+2.479,'tall')
    # West chimney passes in the strip between stacked casements and the door to the low wing.
    section('west','W',-X,-Y,Y,0,CORE,[usual(-2.063,0.),usual(-2.063,F2),(2.835,.96,F2+1.029,F2+2.293,'small')],
            [(1.138,1.115,0.,2.515,'kitchen')])
    section('east','E',X,-Y,Y,0,CORE,[usual(-2.053,0.),usual(-2.053,F2),(2.952,.975,2.503,4.371,'tall')])
    for j,z in enumerate([0.,F2]):
        zz=F2-.196 if not j else CORE
        section('front.%d'%j,'S',V,-X+TH,X-TH,z,zz,[usual(x,z)for x in [-5.801,-3.36,3.36,5.801]],
            [(0.,1.78 if not j else 1.42,z,z+2.735,'porch'if not j else 'gallery')])
        section('rear.%d'%j,'N',Y,-X+TH,X-TH,z,zz,[usual(-5.985,z),usual(-3.275,z),(-.618,.898,z+1.552,z+2.499,'vent'),(1.85,.876,z+1.061,z+2.341,'small')])
    section('rear.band','N',Y,-X+TH,X-TH,F2-.196,F2)
    section('west.annex','W',WL,-WA,WA,UP,3.647,[(-.17,1.014,UP+.843,UP+2.222,'wing')],th=.245)
    section('annex.sun','S',-WA,WL+.245,LINK,UP,3.647,[(-11.81,.947,UP+.862,UP+2.243,'wing'),(-9.539,.93,UP+.862,UP+2.243,'wing')],th=.245)
    section('annex.notch','E',LINK,-WA+.245,-.81,.0,3.647,th=.245)
    section('annex.link','S',-.81,LINK,-7.448,0.,3.409,th=.245)
    section('annex.rear','N',WA,WE,-X,0.,3.647,[(-8.892,.796,1.839,2.954,'small')],th=.23)
    section('wash.west','W',WL,WA,WB,UP,3.087,[(3.183,.798,UP+.819,UP+1.984,'small')],th=.222)
    section('wash.north','N',WB,WL+.222,WE-.222,UP,3.087,[],[(SERVICE,1.133,UP,UP+2.339,'service')],th=.23)
    section('wash.east','E',WE,WA,WB,UP,3.087,[(3.34,.759,UP+1.069,UP+2.017,'vent')],th=.222)
def build():footwork();slabs();skin()

