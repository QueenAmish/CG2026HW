"""A single connected three-part roof with a higher centre, clipped eaves, hip slopes
and three framed north dormers. Based on the 2026 green-tiled northern elevation."""
from fabric537 import *
OX=X+1.245;CX=M+1.029;NY=Y+1.408;WY=S+1.364;HIP=OX-WY;C0=10.821
DOR=(-4.794,0,4.794);DY0=2.706;DY1=5.753;DW=1.104
def curve(t):return .79*t+.21*t*t
def high(x,y):
    u=abs(x);v=abs(y)
    wing=min((WY-v)/WY,(OX-u)/WY)
    core=(NY-v)/NY
    a=max(0,min(1,(CX-u)/(CX-C0)))
    return 29.356+2.458*curve(max(0,wing))*(1-a)+3.165*curve(core)*a+.144*max(0,(u-HIP)/WY)**3*(v/WY)**3
def roof_panel(p,q,f,th=.118,m='slate'):
    if sum(x*v-y*u for (x,y),(u,v) in zip(q,q[1:]+q[:1]))<0:q=q[::-1]
    n=len(q)
    ff=[tuple(range(n-1,-1,-1)),tuple(range(n,n*2))]
    ff.extend((j,(j+1)%n,(j+1)%n+n,j+n)for j in range(n))
    p.mesh([(x,y,f(x,y)+dz)for dz in [-th,0]for x,y in q],ff,m)
def profiled_line(p,q,rad,m='jade',n=10):
    for a,b in zip(q,q[1:]):
        if math.dist(a,b)>.001:p.rod(a,b,rad,m,n)
import math
def ceramic(p,q):
    for j,(a,b)in enumerate(zip(q,q[1:])):
        if math.dist(a,b)<.002:continue
        p.rod(a,b,.054,'tile',8)
        a0=tuple(v+.041*(u-v)for u,v in zip(a,b))
        p.rod(a0,b,.057,'glaze',8)
def eave_end(p,q,dir):
    def walk(r):return (q[0]+dir[0]*r,q[1]+dir[1]*r,q[2]-.008)
    p.rod(walk(-.042),walk(.032),.073,'glaze',12)
    p.rod(walk(.032),walk(.044),.052,'jade',12)
    p.rod(walk(.044),walk(.052),.026,'glaze',9)
def roof(d):
    # The two ends are cut along the actual rising hip lines. An explicit common grid
    # at the shoulders makes both north and south skin planes meet on matching edges.
    refs='NORTH DETAIL DESIGN'
    interior=sorted(set(seq(-CX,CX,50)+[-C0,C0]+[u+s*DW for u in DOR for s in [-1,1]]))
    bands=sorted(set(seq(0,WY,14)+seq(WY,NY,3)+[DY0,DY1]))
    for s in [-1,1]:
        p=d.piece(f'pan.centre.{s}','roof','out',refs)
        for a,b in zip(interior,interior[1:]):
            for j,(l,r) in enumerate(zip(bands,bands[1:])):
                if s>0 and any(abs((a+b)/2-k)<DW for k in DOR) and l>=DY0 and r<=DY1:continue
                roof_panel(p,[(a,l*s),(b,l*s),(b,r*s),(a,r*s)],high)
        p.finish(4)
        p=d.piece(f'courses.centre.{s}','roof_tile','out',refs)
        for x in seq(-CX+.084,CX-.084,169):
            runs=[[0,NY]]
            if s==1 and any(abs(x-k)<DW for k in DOR):runs=[[0,DY0],[DY1,NY]]
            for l,r in runs:
                pts=[(x,y*s,high(x,y)+.009)for y in seq(l,r,max(4,round((r-l)/.386)))]
                ceramic(p,pts)
                if r==NY:eave_end(p,pts[-1],(0,s))
        p.finish()
        for sign in (-1,1):
            p=d.piece(f'pan.arm.{sign}.{s}','roof','out',refs)
            ys=[b for b in bands if b<=WY]
            for a,b in zip(ys,ys[1:]):
                t=[(CX,a),(HIP+a,a),(HIP+b,b),(CX,b)]
                ua=seq(CX,HIP+a,16);ub=seq(CX,HIP+b,16)
                for j in range(16):
                    roof_panel(p,[(sign*x,s*y)for x,y in [(ua[j],a),(ua[j+1],a),(ub[j+1],b),(ub[j],b)]],high)
                if a==0:t=[(HIP,0),(OX,0),(OX,b),(HIP+b,b)]
                else:t=[(HIP+a,a),(OX,a),(OX,b),(HIP+b,b)]
                if b==WY:t=t[:-1]
                # Project the end triangle down to its true eave.
                for j in range(13):
                    u=seq(HIP+a,OX,13);v=seq(HIP+b,OX,13)
                    ring=[(u[j],a),(u[j+1],a),(v[j+1],b)]
                    if b<WY:ring.append((v[j],b))
                    roof_panel(p,[(sign*x,s*y)for x,y in ring],high)
            p.finish()
            p=d.piece(f'courses.hip.{sign}.{s}','roof_tile','out',refs)
            for x in seq(CX+.09,OX-.09,51):
                l=max(0.,x-HIP)
                pts=[(sign*x,s*y,high(x,y)+.008)for y in seq(l,WY,max(1,round((WY-l)/.386)))]
                ceramic(p,pts);eave_end(p,pts[-1],(0,s))
            for v in seq(.087,WY-.092,43):
                pts=[(sign*x,s*v,high(x,v)+.008)for x in seq(HIP+v,OX,max(1,round((OX-v-HIP)/.386)))]
                ceramic(p,pts);eave_end(p,pts[-1],(sign,0))
            p.finish()
            p=d.piece(f'ridge.hip.{sign}.{s}','ridge','out',refs)
            pts=[(sign*(HIP+b),s*b,high(HIP+b,b)+.057)for b in ys]
            profiled_line(p,pts,.132);p.finish()
    p=d.piece('ridge.central','ridge','out',refs)
    xs=sorted(set(seq(-HIP,HIP,61)+[-CX,-C0,C0,CX]))
    for a,b in zip(xs,xs[1:]):
        for dz,th,w,m in [(.0,.149,.281,'cream'),(.149,.103,.238,'jade'),(.252,.068,.263,'glaze')]:
            p.slab(a,b,-w/2,w/2,lambda x,y:high(x,y)-.075+dz,lambda x,y:high(x,y)-.075+dz+th,m)
        p.rod((a,0,high(a,0)+.228),(b,0,high(b,0)+.228),.052,'jade',10)
    p.finish(3)
    for q in DOR:dormer(d,q)
    for s in (-1,1):chimney(d,s)
    closures(d)
    belts(d)
def dormer(d,q):
    # Gable window facing north. Both side cheeks run down to the curb.
    p=d.piece(f'dormer.{q}','dormer','out','NORTH DESIGN',at=(q,0),why='photo_estimated')
    bottom=high(q,DY1)-.119;start=high(q,DY0)-.119
    h=31.706
    for s in [-1,1]:
        p.slab(*sorted([s*DW,s*(DW-.124)]),DY0,DY1,
           lambda x,y:high(q+x,y)-.139,lambda x,y:h+.036*(DY1-y),'wood')
    p.block(-DW,DW,DY0,DY0+.125,start-.019,h+.12,'wood')
    p.extrude([(-DW,h+.093),(DW,h+.093),(0,h+.69)],DY0,DY0+.123,'wood','xz')
    p.block(-DW,DW,DY1-.15,DY1,bottom,bottom+.204,'red')
    for x in (-DW,DW-.252):p.block(x,x+.252,DY1-.15,DY1,bottom+.204,h,'red')
    p.block(-DW,DW,DY1-.15,DY1,h-.081,h,'wood')
    p.extrude([(-DW,h),(DW,h),(0,h+.621)],DY1-.144,DY1,'red','xz')
    p.center(0,DY1-.071,bottom+.206,(DW-.248)*2,.019,h-bottom-.27,'glazing')
    for u in seq(-DW+.248,DW-.248,4):p.center(u,DY1-.041,bottom+.189,.043,.077,h-bottom-.214,'blackwood')
    p.center(0,DY1-.057,(bottom+h)*.5,2*DW-.47,.09,.039,'blackwood')
    for i in range(3):
        p.center(0,DY1+.018,h+.073+i*.105,1.062-.24*i,.054,.052,'blackwood')
    p.finish()
    p=d.piece(f'dormer.cap.{q}','roof','out','NORTH DESIGN',at=(q,0))
    def surface(x,y):return h+.749-.554*abs(x)+.025*(DY1-y)
    for s in (-1,1):
        r=1.357
        roof_panel(p,[(0,DY0-.136),(r*s,DY0-.136),(r*s,DY1+.248),(0,DY1+.248)],surface,.129,'red')
        for v in seq(DY0-.097,DY1+.211,17):
            ceramic(p,[(x*s,v,surface(x,v)+.012)for x in seq(0,r,5)])
        p.beam((0,DY1+.237,surface(0,DY1+.237)-.053),
               (s*r,DY1+.237,surface(r,DY1+.237)-.053),.108,.183,'cream')
    p.rod((0,DY0-.17,surface(0,DY0)),(0,DY1+.311,surface(0,DY1+.3)),.084,'jade',10)
    p.finish()
def chimney(d,s):
    x=s*8.018
    p=d.piece('chimney.'+str(s),'stack','out','NORTH DESIGN',at=(x,-1.245))
    base=high(x,-1.245)-.392
    p.center(0,0,base,.678,.745,33.218-base,'mortar')
    for j,z in enumerate(seq(base,33.107,14)):
        p.center(0,0,z,.702,.768,.079,'fired' if j%4 else 'clay')
    p.center(0,0,33.194,.793,.846,.118,'soldier');p.center(0,0,33.311,.826,.87,.071,'ashlar')
    for q in [-.228,.228]:p.center(q,0,33.367,.142,.601,.118,'old')
    p.extrude([(-.492,33.462),(.492,33.462),(0,33.695)],-.432,.432,'slate','xz')
    p.rod((s*.403,.299,32.733),(s*.403,.299,34.54),.017,'iron',10)
    p.center(.344*s,.299,32.951,.16,.045,.053,'zinc')
    p.finish(5)
def closures(d):
    # Brick walls are carried from the attic slab to the actual roof underside.
    for sign in (-1,1):
        p=d.piece('attic.bearing.'+str(sign),'wall','out','HIST DESIGN')
        for a,b,y in [(-X,-M,S),(-M,M,Y),(M,X,S)]:
            q=seq(a,b,int((b-a)/.4)+1)
            for l,r in zip(q,q[1:]):p.slab(l,r,*sorted([sign*y,sign*(y-T)]),A,lambda x,y:high(x,y)-.111,'clay')
        for at,y0,y1 in [(X,-S+T,S-T),(M,-Y+T,-S+T),(M,S-T,Y-T)]:
            ys=seq(y0,y1,18)
            for l,r in zip(ys,ys[1:]):
                p.slab(*sorted([sign*(at-T),sign*at]),l,r,A,lambda x,y:high(x,y)-.111,'clay')
        p.finish()
        # Exposed tail brackets with an articulated underside, a true wood fascia and verge.
        for side,x,y,width,ang,reach in [('front',0,sign*Y,2*M,0 if sign<0 else pi,NY-Y),
          ('wing.w',-(X+M)/2,sign*S,X-M,0 if sign<0 else pi,WY-S),
          ('wing.e',(X+M)/2,sign*S,X-M,0 if sign<0 else pi,WY-S),
          ('end',sign*X,0,2*S,sign*pi/2,OX-X)]:
            p=d.piece(f'bracket.{sign}.{side}','eave','out','DETAIL NORTH DESIGN',at=(x,y),ang=ang)
            p.block(-width/2,width/2,-reach+.027,.01,29.152,29.276,'blackwood')
            p.block(-width/2,width/2,-reach-.023,-reach+.052,29.105,29.301,'red')
            for val in seq(-width*.5+.174,width*.5-.174,max(2,round(width/2.62))):
                p.extrude([(-reach-.07,29.224),(.16,29.224),(.16,28.726),(-.221,28.726),
                    (-.431,28.751),(-.567,28.879),(-.805,28.946),(-reach,29.034)],val-.102,val+.102,'pale','yz')
            p.finish()
def belts(d):
    # Long shallow north lean-to covers the lower windows and the arched entrance.
    for key,x0,x1,y in [('w',-X-.419,-M-.015,S),('core',-M-.016,M+.016,Y),('e',M+.015,X+.419,S)]:
        p=d.piece(f'canopy.{key}','canopy','out','NORTH DETAIL DESIGN')
        def top(x,v):return 22.961-.34*(v-y)+.136*max(0,1-min(abs(x-x0),abs(x-x1))/.894)**2
        reach=1.62 if y==Y else 2.966
        xs=seq(x0,x1,round((x1-x0)/.209))
        for a,b in zip(xs,xs[1:]):roof_panel(p,[(a,y-.012),(b,y-.012),(b,y+reach),(a,y+reach)],top,.117,'slate')
        for x in xs:
            pts=[(x,v,top(x,v)+.007)for v in seq(y-.008,y+reach,6)]
            ceramic(p,pts);eave_end(p,pts[-1],(0,1))
        for x in seq(x0+.546,x1-.557,max(3,round((x1-x0)/2.56))):
            p.beam((x,y-.028,top(x,y)-.137),(x,y+reach-.052,top(x,y+reach)-.138),.105,.122,'wood')
            p.beam((x,y-.021,22.13),(x,y+reach*.614,top(x,y+reach*.614)-.121),.092,.089,'wood')
        p.finish()
