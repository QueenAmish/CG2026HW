"""Site-bearing stonework, openings and facade-specific fabric of the former auditorium."""
from position import *
from cad import Kit,IN,OUT,labels
import cad,math,random
from collections import Counter
GROUND_REFS=('R171','FIELD11','CAD21','FIT','DESIGN')
WALL_REFS=('DESIGN','FIELD11','N336','D21','CAD21')
HEAD=4.52
DOOR_H=3.15
def interrupted(a,b,holes):
    prev=a
    for l,r in sorted(holes):
        if r<=prev or l>=b:continue
        if l>prev+.00001:yield(prev,min(l,b))
        prev=max(prev,r)
    if b>prev+.00001:yield(prev,b)
def floor_finish():
    k=Kit('L1.slab','floor',OUT,walk='both',refs=('FIELD11','R171','DESIGN'))
    k.box(-A,A,-B,B,-.042,-.004,'grout')
    # The margin is a cut and polished border; the central terrazzo is laid out on each actual aisle.
    rim=.235
    k.box(-A,-A+rim,-B,B,-.004,0,'terra.border')
    k.box(A-rim,A,-B,B,-.004,0,'terra.border')
    k.box(-A+rim,A-rim,-B,-B+rim,-.004,0,'terra.border')
    k.box(-A+rim,A-rim,B-rim,B,-.004,0,'terra.border')
    dx=2*(A-rim)/24;dy=2*(B-rim)/16
    for i in range(24):
        for j in range(16):
            x=-A+rim+i*dx;y=-B+rim+j*dy
            k.box(x+.0013,x+dx-.0013,y+.0013,y+dy-.0013,-.004,0,'terra')
    k.box(-S_LENGTH+T,S_LENGTH-T,-YS+T,-B,-.042,-.004,'grout')
    # The south offset is a real recess, paved continuously into the gallery.
    for i in range(16):
        x0=-S_LENGTH+T+i*2*(S_LENGTH-T)/16
        k.box(x0+.001,x0+2*(S_LENGTH-T)/16-.001,-YS+T,-B,-.004,0,'terra.border')
    k.finish(check=[5,12])
    for wall,s,w in [('W',WEST_MID,MAIN),('E',EAST_MID,SECOND),('S',0.,SIDE)]:
        k=Kit('threshold.'+wall,'floor',wall=wall,walk='both',refs=GROUND_REFS)
        k.box(s-w,s+w,-T,0,-.042,0,'basalt')
        k.finish(check=[4])
def widths(w):
    if w=='S':return (-S_LENGTH,S_LENGTH)
    if w=='N':return (-X,X)
    return (-Y,B)
def doors(w):
    if w=='N':return []
    u,r={'W':(WEST_MID,MAIN),'E':(EAST_MID,SECOND),'S':(0.,SIDE)}[w]
    return [(u-r,u+r,-.042,DOOR_H)]
def apertures(w):
    table={'S':SOUTH,'N':NORTH,'E':EAST,'W':REAR}[w]
    bottom=1.95 if w=='N'else .98
    return [(y-b/2,y+b/2,bottom,3.71)for y,b in table]
def wall_mesh(w):
    limits=widths(w)
    holes=apertures(w)+doors(w)
    xx=sorted(set([*limits,*[t for p in holes for t in p[:2]]]))
    zz=sorted(set([-.042,HEAD,*[t for p in holes for t in p[2:]]]))
    solid=set()
    for i,(a,b)in enumerate(zip(xx,xx[1:])):
        for j,(z,h)in enumerate(zip(zz,zz[1:])):
            if not any(l<(a+b)*.5<r and m<(z+h)*.5<n for l,r,m,n in holes):solid.add((i,j))
    k=Kit('fabric.'+w,'wall',refs=WALL_REFS,wall=w)
    index={}
    def ix(i,j,u):
        key=(i,j,u)
        if key not in index:index[key]=k.vert([(xx[i],-u*T,zz[j])])
        return index[key]
    for i,j in sorted(solid):
        # Outward face + local depth, inside plaster - local depth.
        front=[ix(i,j,0),ix(i,j+1,0),ix(i+1,j+1,0),ix(i+1,j,0)]
        back=[ix(i,j,1),ix(i,j+1,1),ix(i+1,j+1,1),ix(i+1,j,1)]
        k.face(tuple(front),'clay.mortar')
        k.face(tuple(back[::-1]),'plaster')
        for a,(di,dj) in enumerate([(-1,0),(0,1),(1,0),(0,-1)]):
            if(i+di,j+dj)in solid:continue
            b=(a+1)%4
            k.face((front[b],front[a],back[a],back[b]),'trim'if 0<=i+di<len(xx)-1 and 0<=j+dj<len(zz)-1 else 'stone')
    k.finish(check=[0,-1])
    dado=Kit('L1.lining.'+w,'finish',IN,wall=w,refs=WALL_REFS)
    span=(limits[0]+(T if w in 'NS'else .0),limits[1]-(T if w in 'NS'else .0))
    for l,r in interrupted(*span,[p[:2]for p in doors(w)]):
        dado.box(l,r,-T-.016,-T,.012,.145,'terra.border')
        dado.box(l,r,-T-.009,-T,.145,.88,'dado')
        dado.box(l,r,-T-.022,-T,.88,.914,'trim')
    dado.finish()
def brick_face(w):
    h=apertures(w)+doors(w)
    lo,hi=widths(w)
    if w in 'WE':lo,hi=-Y,Y
    brick=Kit('bond.'+w,'masonry',wall=w,refs=WALL_REFS)
    rng=random.Random(371+ord(w))
    for i in range(47):
        z=.485+i*.080
        z1=z+.072
        omit=[(l-.01,r+.01)for l,r,b,t in h if z1>b-.006 and z<t+.006]
        for x,u in interrupted(lo,hi,omit):
            pitch=.246
            start=lo-pitch*(i%2)*.5
            j=math.floor((x-start)/pitch)
            while start+j*pitch<u-.001:
                a=max(start+j*pitch,x)+.0036;b=min(start+(j+1)*pitch,u)-.0036
                j+=1
                if b-a<.028:continue
                dep=.011+rng.uniform(-.0015,.002)
                shade=rng.choices([0,1,2,3,4],[5,4,4,2,1])[0]
                brick.box(a,b,0.,dep,z,z1,'brick.'+str(shade))
    brick.finish()
    stone=Kit('dressed.base.'+w,'plinth',wall=w,refs=WALL_REFS)
    stop=[]
    if w in 'WE':lo,hi=-Y,Y
    if w=='N':lo,hi=-X-.052,X+.052
    if w=='S':lo,hi=-S_LENGTH-.052,S_LENGTH+.052
    stop=[p[:2]for p in doors(w)]
    for x,u in interrupted(lo,hi,stop):
        stone.box(x,u,0,.045,-1.358,.352,'basalt')
        pieces=math.ceil((u-x)/1.08)
        for i in range(pieces):
            a=x+i*(u-x)/pieces;b=a+(u-x)/pieces
            stone.box(a+.003,b-.003,.045,.052,-1.345,.332,'stone')
            for z in [-.923,-.614,-.305,.004]:stone.box(a+.004,b-.004,.052,.056,z,z+.009,'basalt')
        stone.side([(0,.352),(.075,.352),(.075,.426),(.056,.451),(.036,.477),(0,.477)],x,u,'sill')
        stone.box(x,u,.036,.048,.449,.465,'trim')
    stone.finish()
def pilaster(w,x,width=.37):
    k=Kit('pier.'+w+'.%+.2f'%x,'pier',wall=w,refs=WALL_REFS)
    a=x-width*.5;b=x+width*.5
    # Projections change independently at the foot, shaft, band and head.
    k.box(a-.052,b+.052,.052,.165,-1.403,.285,'basalt')
    k.box(a-.069,b+.069,.075,.19,.285,.408,'stone')
    k.side([(.066,.408),(.18,.408),(.145,.54),(.046,.54)],a-.043,b+.043,'sill')
    k.box(a,b,.009,.119,.54,4.00,'brick.dark')
    for j in range(43):
        z=.547+j*.08
        if j%2:
            k.box(a,b,.119,.128,z,z+.071,'brick.1' if j%3 else'brick.0')
        else:
            k.box(a,x-.004,.119,.128,z,z+.071,'brick.3')
            k.box(x+.004,b,.119,.128,z,z+.071,'brick.2')
    k.box(a-.012,b+.012,.010,.151,4.00,4.077,'stone')
    k.side([(.011,4.077),(.13,4.077),(.212,4.23),(.011,4.23)],a-.018,b+.018,'trim')
    k.box(a-.067,b+.067,.009,.25,4.23,4.309,'sill')
    k.finish()
def wall_bands(w):
    lo,hi=(-Y,Y)if w in 'WE'else(-X-.18,X+.18)if w=='N'else(-S_LENGTH-.18,S_LENGTH+.18)
    k=Kit('wallplate.'+w,'cornice',wall=w,refs=WALL_REFS)
    k.box(lo,hi,.0,.115,4.315,4.375,'stone')
    k.box(lo,hi,.0,.18,4.375,4.45,'trim')
    k.box(lo,hi,.0,.164,4.45,4.52,'case')
    k.finish()
def south_returns():
    # The two outer shoulders of the CAD outline stop 0.651 m before the middle bays.
    for sign in [-1,1]:
        name='west'if sign<0 else'east'
        wall=Kit('fabric.shoulder.'+name,'wall',refs=('CAD21','R171','DESIGN'))
        wall.box(sign*(S_LENGTH-T),sign*S_LENGTH,-YS+T,-Y+T,-.042,HEAD,'plaster')
        wall.box(sign*S_LENGTH,sign*A,-Y,-Y+T,-.042,HEAD,'plaster')
        wall.finish(check=[0])
        k=Kit('bond.shoulder.'+name,'masonry',refs=WALL_REFS)
        k.box(sign*S_LENGTH,sign*X,-Y-.052,-Y,-1.38,.351,'stone')
        k.box(sign*S_LENGTH,sign*(S_LENGTH+.052),-YS,-Y-.052,-1.34,.351,'stone')
        k.box(sign*(S_LENGTH+.053),sign*(X+.079),-Y-.074,-Y,.351,.475,'sill')
        k.box(sign*S_LENGTH,sign*(S_LENGTH+.075),-YS,-Y-.074,.351,.475,'sill')
        for j in range(47):
            z=.485+.080*j
            for base in range(10):
                a=max(S_LENGTH,S_LENGTH+.246*base-.123*(j%2));b=min(X,S_LENGTH+.246*(base+1)-.123*(j%2))
                if b-a>.032:k.box(sign*(a+.003),sign*(b-.003),-Y-.012,-Y,z,z+.072,'brick.'+str((7*j+base)%4))
            for q in range(3):
                y=-YS+q*.213;k.box(sign*S_LENGTH,sign*(S_LENGTH+.012),y+.004,y+.209,z,z+.072,'brick.'+str((q+j)%4))
        for d,z,h,m in [(.115,4.315,4.375,'stone'),(.18,4.375,4.45,'trim'),(.164,4.45,4.52,'case')]:
            k.box(sign*S_LENGTH,sign*(S_LENGTH+d),-YS,-Y-d,z,h,m)
            k.box(sign*S_LENGTH,sign*(X+.18),-Y-d,-Y,z,h,m)
        k.finish()
def bearing():
    from site_mesh import stepwork,grips,gallery
    stepwork();grips();gallery();floor_finish()
    for w in ['N','S','W','E']:
        wall_mesh(w);brick_face(w);wall_bands(w)
    south_returns()
    for w,cx in [('S',[-6.984,-4.363,-1.445,1.445,4.363,6.984]),('N',[-8.892,-5.034,-2.015,2.015,5.034,8.892]),
                 ('E',[-9.54,-6.51,-3.79,-.897,2.03,4.626,7.399,9.523]),('W',[-9.54,-6.427,-3.575,-.818,2.532,5.312,9.54])]:
        for x in cx:pilaster(w,x,.291 if (w=='E'and x==7.399)else .33)
