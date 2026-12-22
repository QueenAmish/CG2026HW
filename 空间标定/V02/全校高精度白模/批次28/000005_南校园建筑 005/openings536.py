"""Measured facade datums and cut wall panels for the documented north/south sequence of Straight Hall."""
from align536 import *
from kit536 import Kit,IN,OUT
from stage536 import toe
import math,random
cuts=[]
EX=('WORK','FRONT','AERIAL','DESIGN')
INT=('HALL','DESIGN')
LIM=31.384
WALLS={'N':Y,'S':-Y,'E':X,'W':-X}
OGEE=.112
def piece(k,u,v,bot,top,t,m='plaster'):
    if v-u>.0001 and top-bot>.0001:k.box(u,v,-t,0.,bot,top,m)
def crownrow(x,w,h,arch,n=18):
    return [(x+w*.5*math.cos(math.pi*i/n),h+arch*math.sin(math.pi*i/n))for i in range(n+1)]
def wall(name,profile,left,right,zlo,zhi,intervals,t=T,inside=False):
    k=Kit(name,'wall',IN if inside else OUT,refs=INT if inside else EX,wall=profile)
    openings=sorted(intervals,key=lambda p:p[0])
    # Each jamb stack is cut once. Different window widths at successive floors are
    # accommodated by horizontal strata, not by overlapping strips over a full wall.
    heights=sorted({zlo,zhi}|{z for x,w,z,h,arch in openings}|{h+arch for x,w,z,h,arch in openings})
    if name=='skin.S':heights=sorted(set(heights+[LIM]))
    assert heights[0]>=zlo-.0001 and heights[-1]<=zhi+.0001,(name,heights,zlo,zhi)
    for base,upper in zip(heights,heights[1:]):
        if upper-base<1.e-5:continue
        restricted=name=='skin.S'and base>=LIM
        a=-3.476 if restricted else left
        for x,w,z,h,arch in openings:
            if z>base+.00001 or h+arch<upper-.00001:continue
            assert x-.5*w>=a-.001 and x+.5*w<right+.001,(name,x,w,a,right)
            piece(k,a,x-.5*w,base,upper,t);a=x+.5*w
        piece(k,a,3.476 if restricted else right,base,upper,t)
    for x,w,z,h,arch in openings:
        if arch:
            # Two curved spandrels. Centre of a semicircle meets the soffit at exactly one point.
            arc=crownrow(x,w,h,arch)
            for rim in (arc[:10],arc[9:]):
                k.front([*rim,(rim[-1][0]if rim[-1][0]<x-.00001 else rim[0][0],h+arch)],-t,0.,'plaster')
    k.finish(check=()if inside else(0,-1))

def subtract(a,b,spans):
    cursor=a
    for l,r in sorted(spans):
        if r<=cursor or l>=b:continue
        if l>cursor+.001:yield cursor,min(l,b)
        cursor=max(cursor,r)
    if cursor<b-.001:yield cursor,b
def brickwork(key,wall,lo,hi,openings,patches=()):
    source=('WORK','FRONT','DESIGN')
    rng=random.Random('536'+key)
    # Differing corner treatments are jointed in plan at the two short returns.
    for panel,base,high in [('lower',17.024,22.887),('upper',22.887,LIM)]:
        k=Kit('bond.'+key+'.'+panel,'masonry',wall=wall,refs=source)
        n=round((high-base)/.081)
        for j in range(n):
            z=base+(high-base)*j/n+.003;top=base+(high-base)*(j+1)/n-.003
            spans=[(x-w*.5-.003,x+w*.5+.003)for x,w,b,h,r in openings if b<top and h+r>z]
            spans.extend([(x-w/2,x+w/2)for x,w,b,h in patches if b<top and h>z])
            length=.238 if j%6 else .121
            offset=lo-.5*length*(j%2)
            for u,v in subtract(lo,hi,spans):
                i=math.floor((u-offset)/length)
                while offset+i*length<v:
                    a=max(u,offset+i*length)+.0032;b=min(v,offset+(i+1)*length)-.0032;i+=1
                    if b-a>.016:k.box(a,b,0.,rng.uniform(.008,.012),z,top,'brick.'+str(rng.choice((0,1,1,2,3,4,3,1))))
        k.finish()

def grille(k,x,z,width):
    # Two rows of perforated blue glazed openwork against the recessed dark backing.
    a=x-width/2;b=x+width/2
    k.box(a,b,0.,.008,z,z+.648,'tube')
    for y in (z-.037,z+.648):k.box(a-.038,b+.038,0.,.052,y,y+.037,'brick.silk')
    cell=width/4.
    for i in range(4):
        u=a+cell*(i+.5)
        for j in range(2):
            c=z+.162+.324*j
            for side in (-1,1):
                k.cub(u+side*(cell*.5-.011),.033,c,.022,.05,.324,'vent')
                k.cub(u,.033,c+side*.152,cell-.044,.05,.020,'vent')
            k.ring((u,.008,c),(u,.066,c),.072,.046,'vent',12)
            for d in [-1,1]:
                for s in [-1,1]:
                    k.bar((u+d*.043,.037,c+s*.043),(u+d*(cell*.5-.016),.037,c+s*.143),.023,.026,'vent',(0,1,0))
def win(kid,profile,x,w,z,h,mode='',arch=0.,t=T,group=OUT):
    a=x-w/2;b=x+w/2
    k=Kit('frame.'+kid,'window',group,refs=EX,wall=profile)
    glass=Kit('glass.'+kid,'window',group,refs=EX,wall=profile)
    # A stone bed runs all the way to the plaster. Only its two ears pass in front of the brick.
    k.side([(-t-.033,z-.006),(-t-.027,z),(-.041,z),(.135,z-.038),(.135,z-.123),(.112,z-.123),(.112,z-OGEE),(-t-.033,z-OGEE)],a,b,'sill')
    for l,r in ((a-.063,a),(b,b+.063)):k.box(l,r,.013,.131,z-.111,z-.039,'sill')
    wide=.055
    for u in [a,b-wide]:k.box(u,u+wide,-.229,-.123,z,h,'oil')
    for lo in (z,h-.058):k.box(a+wide,b-wide,-.228,-.125,lo,lo+.058,'oil')
    if arch:
        out=crownrow(x,w,h,arch,24);inner=crownrow(x,w-.112,h,arch-.056,24)
        for i in range(24):
            k.front([out[i],out[i+1],inner[i+1],inner[i]],-.228,-.123,'case')
        glass.front(inner,-.171,-.162,'glass')
        for s in [6,12,18]:
            p=inner[s];k.bar((x,-.173,h-.012),(p[0],-.173,p[1]),.026,.044,'case',(0,1,0))
        for i in range(26):
            o=crownrow(x,w+.296,h,arch+.147,26);ii=crownrow(x,w,h,arch,26)
            k.front([o[i],o[i+1],ii[i+1],ii[i]],.002,.041,'brick.silk'if i%3 else'brick.dark')
    else:
        n=max(5,round((w+.12)/.086))
        for i in range(n):
            u=a-.06+i*(w+.12)/n;k.box(u+.002,u+(w+.12)/n-.002,0.,.036,h,h+.162,'brick.silk'if i%3 else'brick.2')
    rows=2 if mode=='sunk' else 4 if mode=='attic' else 6 if h-z>2.05 else 5
    cols=2 if w<1.02 else 3 if w<1.49 else 4
    bot=z+.058;top=h-.058
    for i in range(cols):
        s=a+wide+i*(w-2*wide)/cols;u=s+(w-2*wide)/cols
        if i:
            r=.018 if i*2==cols else .012
            k.box(s-r,s+r,-.191,-.128,bot,top,'case')
        else:r=0.
        for j in range(rows):
            level=bot+(top-bot)*j/rows;upper=bot+(top-bot)*(j+1)/rows
            b0=.018 if j in [1,rows-1]else .011
            if j:k.box(s+r,u-(.018 if (i+1)*2==cols else .012 if i<cols-1 else 0.),-.187,-.129,level-b0,level+b0,'case')
            b1=.018 if j+1 in [1,rows-1]else .011
            glass.box(s+r,u-(.018 if (i+1)*2==cols else .012 if i<cols-1 else 0.),-.163,-.155,
                level+(b0 if j else 0.),upper-(b1 if j<rows-1 else 0.),'glass')
    if mode not in ('sunk','edge'):
        for u in [a+.057,b-.057]:
            k.tube((u,-.211,(bot+top)/2),(u,-.182,(bot+top)/2),.026,'brass',10)
        # The brass fastening bears on the interior face of the actual lower
        # wooden rail. Keep the entire fitting out of the glazing aperture.
        k.box(x-.057,x+.057,-.236,-.228,z+.009,z+.048,'brass')
        for u in (x-.039,x+.039):
            k.tube((u,-.236,z+.028),(u,-.241,z+.028),.0058,'steel',10)
        k.cub(x,-.244,z+.029,.036,.016,.029,'brass')
    k.finish();glass.finish()
def door(key,profile,x,w,z,h,t,external=False,arch=0.,leaf_height=2.275):
    a=x-w*.5;b=x+w*.5
    refs=EX if external else INT;group=OUT if external else IN
    k=Kit('jamb.'+key,'door',group,refs=refs,wall=profile)
    for l in (a,b-.061):
        k.box(l,l+.061,-t-.009,.015,z,h,'case')
        k.box(l-.019,l+.079,.015,.053,z,z+leaf_height+.034,'oil')
        k.box(l-.021,l+.082,-t-.043,-t-.009,z,z+leaf_height+.043,'oil')
    head=z+leaf_height
    k.box(a+.061,b-.061,-t,.015,head,head+.068,'oil')
    if h-head>.11:
        k.box(a+.061,b-.061,-t,.015,h-.042,h,'case')
        count=3 if w>1.2 else 2
        span=(w-.122)/count
        for i in range(count):
            l=a+.061+span*i
            if i:k.box(l-.013,l+.013,-.098,-.043,head+.068,h-.042,'case')
            k.box(l+(.013 if i else 0.),l+span-(.013 if i<count-1 else 0.),-.083,-.072,head+.068,h-.042,'glass')
    if arch:
        out=crownrow(x,w,h,arch);ins=crownrow(x,w-.098,h,arch-.047)
        for i in range(18):k.front([out[i],out[i+1],ins[i+1],ins[i]],-.141,-.038,'case')
        k.front(ins,-.082,-.071,'glass')
        for j in (4,9,14):k.bar((x,-.076,h-.011),(ins[j][0],-.076,ins[j][1]),.026,.036,'case',(0,1,0))
    k.finish(check=(7,) if external else())
    for sign in [-1,1]if w>1.20 else [-1]:
        k=Kit('door.'+key+'.'+str(sign),'door',group,refs=refs,wall=profile)
        hinge=x+sign*(.5*w-.079)
        v=.024;tip=v+(w-.145)*(.5 if w>1.2 else 1.)
        for u in (v,tip-.075):k.box(hinge-.023,hinge+.023,u,u+.075,z+.016,head-.019,'oil')
        for m,n in [(.016,.226),(.974,1.068),(leaf_height-.126,leaf_height-.019)]:
            k.box(hinge-.023,hinge+.023,v+.075,tip-.075,z+m,z+n,'case')
        k.box(hinge-.014,hinge+.014,v+.075,tip-.075,z+.226,z+.974,'oak'if not external else'oil')
        y=(tip+v)*.5
        for j in range(3):
            a0=z+1.068+(leaf_height-.126-1.068)*j/3;a1=z+1.068+(leaf_height-.126-1.068)*(j+1)/3
            if j:k.box(hinge-.022,hinge+.022,v+.075,tip-.075,a0-.014,a0+.014,'case')
            k.box(hinge-.004,hinge+.004,v+.075,tip-.075,a0+(.014 if j else 0),a1-(.014 if j<2 else 0.),'glass')
        k.box(hinge-.018,hinge+.018,y-.013,y+.013,z+1.069,head-.126,'case')
        for d in [.18,1.,1.971]:k.tube((hinge,v,z+d),(hinge,v,z+d+.122),.018,'iron',10)
        for s in [-1.,1.]:
            k.tube((hinge+s*.021,tip-.091,z+1.018),(hinge+s*.061,tip-.091,z+1.018),.017,'brass',12)
            k.tube((hinge+s*.061,tip-.091,z+1.018),(hinge+s*.088,tip-.091,z+1.018),.032,'brass',12,.028)
        k.finish()
def opening_record(key,wall,profile,w,x,z,h,t,kind,arch):
    cuts.append(dict(key=key,wall=wall,face=profile[0],plane=profile[1],center=x,width=w,thickness=t,sill=z,top=h,curve=arch,kind=kind))
def facade(key,vs,doors,vents):
    profile=(key,WALLS[key]);a,b=(-X,X) if key in ('N','S')else(-Y+T,Y-T)
    holes=[(x,w,z-OGEE,h,r)for id,x,w,z,h,mode,r in vs]+[(x,w,z-.076,h,0.)for id,x,w,z,h in doors]
    wall('skin.'+key,profile,a,b,B1,31.86 if key=='S'else LIM,holes)
    grill=[(x,1.382,26.205,26.853)for x in vents]
    brickwork(key,profile,-(X if key in ('N','S')else Y),X if key in ('N','S')else Y,holes,grill)
    k=Kit('relief.'+key,'trim',refs=EX,wall=profile)
    end=X if key in ('N','S')else Y
    for l,r in subtract(-end,end,[(x-w/2-.048,x+w/2+.048)for id,x,w,z,h in doors]):
        k.box(l,r,0.,.026,16.958,17.116,'basalt')
        k.side([(.006,19.416),(.041,19.435),(.041,19.548),(.006,19.57)],l,r,'stone')
    for x in vents:grille(k,x,26.205,1.382)
    if key=='N':
        for xx in [-3.07,-1.039,1.039,3.07]:
            k.box(xx-.126,xx+.126,.0,.118,NORTH,22.47,'stone')
            for z in [NORTH,20.292,22.291]:k.box(xx-.149,xx+.149,.116,.165,z,z+.109,'sill')
        k.box(-3.21,3.21,.011,.134,20.296,20.871,'stone')
    k.finish()
    for id,x,w,z,h,mode,r in vs:
        win(id,profile,x,w,z,h,mode,r);opening_record(id,'skin.'+key,profile,w,x,z,h,T,'window',r)
    for id,x,w,z,h in doors:
        threshold=Kit('threshold.'+id,'floor',OUT,walk='both',refs=EX,wall=profile)
        threshold.box(x-w/2,x+w/2,-T,0.,z-.076,z,'sill');threshold.finish(check=(4,))
        door(id,profile,x,w,z,h,T,True);opening_record(id,'skin.'+key,profile,w,x,z,h,T,'door',0.)
def long_sides():
    # Sequence picked from the north elevation, hipped end slits and south stair centre.
    for key,stations in [
        ('N',[4.79,7.656,10.539,13.415,16.287,19.169,22.034,24.626]),
        ('S',[4.753,7.623,10.505,13.389,16.28,19.15,22.031,24.625])]:
        v=[];d=[];g=[]
        for s in (-1,1):
            for i,u in enumerate(stations):
                w=[1.43,1.524,1.524,1.524,1.524,1.524,1.524,.717][i]
                x=s*u;tag='%s.%s%d'%(key,'W'if s<0 else'E',i+1)
                z0=max(toe(x+q,WALLS[key])for q in [-.8,0.,.8])+.134
                v.append((tag+'.B1',x,w*.914,z0,18.57,'sunk',0.))
                for label,z in [('L1',FLOOR),('L2',F2),('L3',F3)]:
                    v.append((tag+'.'+label,x,w,z+.685,z+(3.138 if label!='L1'else 3.028),'edge'if i==7 else'tall',0.))
                if i<7:g.append(x)
        if key=='N':
            for j,x in enumerate([-2.072,0.,2.072]):
                d.append(('N.entry.%d'%j,x,1.566,NORTH,20.141))
                v.append(('N.entry.upper.%d'%j,x,1.572,20.94,22.312,'transom',0.))
                for tag,z in [('L2',F2),('L3',F3)]:
                    v.append(('N.centre.%s.%d'%(tag,j),x,1.429,z+.71,z+3.138,'tall',0.))
        else:
            for j,x in enumerate([-2.166,0.,2.166]):
                v.append(('S.low.%d'%j,x,1.34,17.59,18.565,'sunk',0.))
                for i,z in enumerate([20.985,25.085]):
                    v.append(('S.stair.%d.%d'%(i,j),x,1.381,z+.644,z+3.124,'stair',0.))
            v.append(('S.arch',0.,1.092,29.924,31.14,'stair',.546))
        facade(key,v,d,g)
def ends():
    for key in ['E','W']:
        v=[];d=[];g=[]
        for i,y in enumerate([-5.719,-2.917,2.884,5.704]):
            w=1.446 if i in [0,3]else 1.53
            tag=key+'.return.'+str(i)
            v.append((tag+'.B1',y,1.297,max(toe(WALLS[key],y+q)for q in[-.7,0.,.7])+.129,18.574,'sunk',0.))
            for level,z in [('L1',FLOOR),('L2',F2),('L3',F3)]:
                v.append((tag+'.'+level,y,w,z+.691,z+(3.13 if level!='L1'else 3.02),'tall',0.))
            g.append(y)
        for tag,z in [('L2',F2),('L3',F3)]:v.append((key+'.axial.'+tag,0.,1.72,z+.605,z+3.16,'tall',0.))
        d.append((key+'.entry',0.,1.842,FLOOR,FLOOR+3.051))
        facade(key,v,d,g)
def make():long_sides();ends()
