"""North split-level entrance and the central return flights at the projecting south stair gable."""
from align536 import *
from kit536 import Kit,IN,OUT
from sweep536 import grip,note,straight
from stage536 import survey
import math
SOURCES=('HALL','HALL2','WORK','DESIGN')
TOP=-1.683;HALF=-5.427;R=.312;H=4.10/26
INNER=1.444;OUTER=1.718
def turnpost(k,x,y,z,h,w=.112,metal=False):
    mat='iron'if metal else'case'
    k.cub(x,y,z+.044,w+.027,w+.027,.088,mat)
    k.cub(x,y,(z+.088+h+.097)/2,w,w,h+.097-z-.088,mat)
    k.cub(x,y,h+.118,w+.025,w+.025,.042,mat)
    k.cub(x,y,h+.148,w+.039,w+.039,.018,'brass'if metal else'oak')
    k.tube((x,y,h+.157),(x,y,h+.182),w*.44,mat,18,w*.43)
    k.tube((x,y,h+.182),(x,y,h+.204),w*.43,mat,18,w*.264)
    k.tube((x,y,h+.204),(x,y,h+.212),w*.264,mat,18,w*.08)
def picket(k,x,y,base,h,sx,sy,art='wrought iron'):
    r=.0127
    k.cub(x,y,base+.014,.056,.055,.028,'steel')
    first=len(k.v)
    shape=[(-r,-r),(r,-r),(r,r),(-r,r)]
    k.sweep([[(x+a,y+b,base+.028)for a,b in shape],[(x+a,y+b,h-.034+sx*a+sy*b)for a,b in shape]],'iron')
    note(k,first,4,2,art)
def panel(k,l,r,y,b,t):
    # Flat iron, mitred perimeter and paired diagonal straps, joined at a central rivet.
    for x in (l,r):k.cub(x,y,(b+t)*.5,.025,.032,t-b,'iron')
    for z in (b+.089,t-.074):k.cub((l+r)/2,y,z,r-l-.025,.027,.025,'iron')
    cx=(l+r)/2;cz=(b+t+.015)*.5
    span=(r-l)*.226
    for s in (-1,1):
        k.cub(cx+span*s,y,cz,.019,.03,span*2+.021,'steel')
        k.cub(cx,y,cz+span*s,2*span-.019,.03,.019,'steel')
    for j,(x,z) in enumerate([(l,b+.089),(r,b+.089),(r,t-.074),(l,t-.074)]):
        xd,y0,zd=x-cx,y+(.013 if j%2 else -.013),z-cz
        k.bar((cx,y0,cz),(x-.012*math.copysign(1,xd),y0,z-.011*math.copysign(1,zd)),.019,.019,'iron',(0,1,0))
        k.tube((x,y-.024,z),(x,y+.024,z),.021,'steel',12)
    k.tube((cx,y-.032,cz),(cx,y+.032,cz),.028,'brass',14)
def gallery(key,xx,y,z):
    k=Kit(key,'rail',IN,refs=SOURCES)
    for sign in [-1,1]:turnpost(k,xx*sign,y,z,z+1.006,.147)
    straight(k,(-xx,y,z+1.006),(xx,y,z+1.006),'landing string between necks',margin=.0735)
    for center in [-xx*.625,0.,xx*.625]:
        panel(k,center-xx*.25,center+xx*.25,y,z,z+.972)
    k.finish()
def stair(tag,a,b,width0,width1,low,upper,n):
    k=Kit('stair.'+tag,'stair',IN,refs=SOURCES,walk='both')
    t=(b-a)/(n-1);h=(upper-low)/n
    points=[(a,low if low in [B1,FLOOR] else low-.128)]
    for i in range(n-1):
        v=a+i*t;u=v+t;z=low+(i+1)*h
        points.extend([(v,z-.046),(u,z-.046)])
        for left,right,mat in [(width0,width0+.134,'ivory'),(width0+.134,width1-.134,'terracotta'),(width1-.134,width1,'ivory')]:
            k.box(left,right,u,v,z-.046,z,mat)
            k.box(left,right,v,v-.009*math.copysign(1.,t),z-h+.005,z-.046,mat)
        for j in range(3):
            y=v+math.copysign(.039+j*.014,t)
            k.box(width0+.019,width1-.019,y-.0027,y+.0027,z,z+.0009,'basalt')
    points.append((b,upper-h-.22))
    k.side(points,width0,width1,'plaster')
    k.box(width0,width1,b-.021*math.copysign(1,t),b,upper-h,upper,'terracotta')
    k.finish(check=(0,6,-1))
def stair_path(x,a,b,z0,z1,n):
    return [(x,a+(b-a)*(i+.5)/(n-1),z0+(z1-z0)*(i+1)/n)for i in range(n-1)]
def opening_return(j):
    lo=FLOOR+4.1*j;mid=lo+2.05;hi=lo+4.1
    return [(0.,-.211,lo),(0.,-1.491,lo)]+stair_path(0.,TOP,HALF,lo,mid,13)+[
        (0.,-5.671,mid),(0.,-6.546,mid),(2.544,-6.546,mid),(2.544,-5.651,mid)]+stair_path(2.544,HALF,TOP,mid,hi,13)+[(2.544,-1.434,hi),(2.544,-.182,hi),(0.,-.182,hi)]
def principal():
    for j,z in enumerate([FLOOR,F2,F3]):
        stair('central.%d'%j,TOP,HALF,-1.536,1.536,z,z+2.05,13)
        for sign in [-1,1]:
            l,r=sorted((1.631*sign,3.476*sign))
            stair('return.%d.%d'%(j,sign),HALF,TOP,l,r,z+2.05,z+4.10,13)
        deck=Kit('half.%d'%j,'stair',IN,refs=SOURCES,walk='both')
        mid=z+2.05
        deck.box(-3.476,3.476,-Y+T,HALF,mid-.179,mid,'ivory')
        for a in range(28):
            for b in range(10):
                x=-3.476+a*6.952/28;y=-Y+T+b*2.368/10
                deck.box(x+.002,x+6.952/28-.002,y+.002,y+2.368/10-.002,mid,mid+.0014,'terracotta'if (a+b)%2 else'ivory')
        deck.box(-3.476,3.476,HALF-.203,HALF-.024,mid-.372,mid-.179,'plaster')
        deck.finish(check=(0,6))
    for side in (-1,1):
        # The ground-level centre flight is flanked by solid stepped brick cheek walls.
        k=Kit('rake.cheek.'+str(side),'wall',IN,refs=SOURCES)
        k.side([(TOP,FLOOR),(HALF,FLOOR),(HALF,FLOOR+2.072),(TOP,F2-.083)],1.536*side,1.631*side,'ivory.brick')
        k.finish()
        rail=Kit('wreath.'+str(side),'rail',IN,refs=SOURCES)
        path=[];turns=[]
        # The scroll is tangent to both slopes. Its rise between the two tread centres
        # follows a cubic transition, preserving all 17 vertices of the handrail profile.
        for idx in range(6):
            dy=-1. if idx%2==0 else 1.
            x0=(INNER if dy<0 else OUTER)*side
            x1=(OUTER if dy<0 else INNER)*side
            start=(TOP if dy<0 else HALF)+dy*R*.5
            z=FLOOR+2.05*idx+H+.902
            for i in range(12):
                y=start+dy*R*i;level=z+i*H
                if idx==0 and i==0:
                    turnpost(rail,x0,y,FLOOR+H,level)
                    path.append((x0,y+dy*.056,level+.056*H/R,0.,dy))
                elif idx==5 and i==11:
                    turnpost(rail,x0,y,ATT-H,level)
                    path.append((x0,y-dy*.056,level-.056*H/R,0.,dy))
                elif i!=0 or idx==0:path.append((x0,y,level,0.,dy))
                if idx in [0,5]and ((idx==0 and i==0)or(idx==5 and i==11)):continue
                if idx==0 and i not in (1,4,7,10):continue
                for delta in ([0.]if idx==0 else[-.076,.076]):
                    if (i==0 and delta<0) or (i==11 and delta>0):continue
                    ypoint=y+dy*delta;h=level+delta*H/R;bottom=level-.902
                    if idx==0:
                        xwall=1.516*side
                        rail.cub(1.526*side,ypoint,h-.143,.02,.083,.13,'iron')
                        rail.tube((xwall,ypoint,h-.143),(x0,ypoint,h-.143),.015,'brass',12)
                        rail.cub(x0,ypoint,h-.137,.034,.035,.022,'brass')
                        first=len(rail.v);sl=[(-.013,-.013),(.013,-.013),(.013,.013),(-.013,.013)]
                        rail.sweep([[(x0+u,ypoint+v,h-.126)for u,v in sl],[(x0+u,ypoint+v,h-.034+dy*H/R*v)for u,v in sl]],'iron')
                        note(rail,first,4,2,'sill bracket')
                    else:picket(rail,x0,ypoint,bottom,h,0.,dy*H/R,'sloping spindle')
            if idx==5:continue
            start_index=len(path)-1
            r=abs(x1-x0)/2;dx=math.copysign(1,x1-x0)
            for m in range(1,37):
                t=m/36;angle=math.pi*t
                h=level+2*H*t*t*(3-2*t)+math.pi*r*H/R*(2*t**3-3*t*t+t)
                path.append((x0+dx*r*(1-math.cos(angle)),y+dy*r*math.sin(angle),h,dx*math.sin(angle),dy*math.cos(angle)))
            turns.append(dict(first=start_index,last=len(path)-1,plan_radius=r))
        grip(rail,path,'three-storey balustrade',curve=dict(turns=turns))
        rail.finish()
    gallery('attic.crossguard',1.718,-1.561,ATT)
def front():
    stair('basement',2.841,6.417,-1.337,1.337,B1,NORTH,14)
    for s in (-1,1):
        a,b=sorted([1.442*s,3.48*s])
        stair('lobby.'+str(s),6.417,4.527,a,b,NORTH,FLOOR,7)
        k=Kit('fore.stone.'+str(s),'wall',IN,refs=SOURCES)
        k.side([(2.82,B1),(6.417,B1),(6.417,NORTH),(4.527,FLOOR),(2.82,FLOOR)],s*1.337,s*1.442,'ivory.brick')
        k.box(s*1.442,s*3.48,4.303,4.527,B1,FLOOR-.217,'plaster')
        k.box(s*1.442,s*3.48,6.417,6.634,B1,NORTH-.16,'plaster')
        k.cub(s*1.648,2.591,(FLOOR+F2-.217)/2,.382,.415,F2-.217-FLOOR,'ivory.brick')
        k.cub(s*1.648,2.591,F2-.341,.445,.477,.247,'trim')
        k.finish()
        rail=Kit('entry.baluster.'+str(s),'rail',IN,refs=SOURCES)
        x=1.582*s
        for y,z in [(4.42,FLOOR),(6.554,NORTH)]:
            turnpost(rail,x,y,z,z+.971)
        straight(rail,(x,4.42,FLOOR+.971),(x,6.554,NORTH+.971),'entrance timber',margin=.056)
        for i in range(6):
            for off in [-.071,.071]:
                y=4.527+.315*(i+.5)+off
                z=FLOOR-(i+1)*(FLOOR-NORTH)/7
                pitch=(NORTH-FLOOR)/2.134
                picket(rail,x,y,z,FLOOR+.971+(y-4.42)*pitch,0.,pitch,'entrance spindle')
        straight(rail,(x,2.798,FLOOR+.971),(x,4.42,FLOOR+.971),'foyer landing',True,True,margin=.056)
        # Neck of the fixed wall socket at the north side of each lobby pier.
        rail.box(x-.05,x+.05,2.7985,2.854,FLOOR+.91,FLOOR+1.039,'steel')
        for j in range(10):picket(rail,x,2.913+j*.15,FLOOR,FLOOR+.971,0.,0.,'entrance spindle')
        rail.finish()
        back=Kit('rail.basement.'+str(s),'rail',IN,refs=SOURCES)
        x=1.224*s
        for y,z in [(2.722,B1),(6.56,NORTH)]:turnpost(back,x,y,z,z+.917)
        straight(back,(x,2.722,B1+.917),(x,6.56,NORTH+.917),'lower iron grip',margin=.056)
        for j in range(13):
            y=2.841+(j+.5)*(6.417-2.841)/13;z=B1+(NORTH-B1)*(j+1)/14
            pitch=(NORTH-B1)/(6.56-2.722)
            for dy in [-.065,.065]:
                picket(back,x,y+dy,z,B1+.917+(y+dy-2.722)*pitch,0.,pitch,'basement spindle')
        back.finish()
    gallery('foyer.crossguard',1.357,2.719,FLOOR)
def ext():
    for key in ('east','west'):
        d=ENTRIES[key];s=1 if key=='east'else -1
        t=(d['axis']-d['apron'])/(d['n']-1)
        h=(d['z']-d['first'])/(d['n']-1)
        for side in [-1,1]:
            rail=Kit('rail.out.'+key+'.'+str(side),'rail',OUT,refs=('DRAW','WORK','DESIGN'))
            y=(d['width']*.5-.087)*side
            x0=(d['apron']-.5*t)*s;x1=(d['axis']-.5*t)*s
            for x,z in [(x0,d['z']),(x1,d['first'])]:turnpost(rail,x,y,z,z+.935,.091,True)
            straight(rail,(x0,y,d['z']+.935),(x1,y,d['first']+.935),'exterior shoulders',margin=.0455)
            for j in range(1,d['n']-1):
                x=x0+s*j*t;z=d['z']-h*j
                for off in [-.074,.074]:
                    picket(rail,x+off,y,z,z+.935-off*s*h/t,-s*h/t,0.,'outdoor picket')
            rail.finish()
def stair_bond():
    # The paired limewashed brick walls read distinctly against the dark continuous grips.
    for side in [-1.,1.]:
        k=Kit('washbond.stair.'+str(side),'masonry',IN,refs=SOURCES)
        for j in range(170):
            z=FLOOR+.081*j+.003
            for i in range(26):
                y=-7.783+i*.244-(j%2)*.122
                a=max(-7.783,y+.003);b=min(-1.697,y+.24)
                if a+.016>=b:continue
                if z+.074>=31.32+(.442*(a+7.795)):continue
                k.box(3.476*side,3.468*side,a,b,z,z+.074,'ivory.brick')
        for j in range(46):
            z=FLOOR+.081*j+.003
            for i in range(17):
                y=-5.42+i*.242-(j%2)*.121
                a=max(-5.422,y+.003);b=min(-1.693,y+.239)
                if a+.017>=b:continue
                upper=FLOOR+2.06+(a-HALF)*.515
                lower=FLOOR+(TOP-b)*H/R+.069
                if z<lower or z+.074>upper:continue
                k.box(1.536*side,1.529*side,a,b,z,z+.074,'ivory.brick')
        k.finish()
def build():principal();front();ext();stair_bond()
