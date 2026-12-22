"""Two returns over the actual east-end landing. The west range stops below the second return."""
from cad import Kit,IN
from position import L1,L2,L3
import math
LEVELS=[L1,L2,L3]
X0=27.088; X1=28.641; X2=28.852;X3=30.448
MID=2.272
R=.292
def flight(k,ix,part,base,rise):
    up=1 if part else -1
    yy=MID if part else 4.90
    lo,hi=(X2,X3) if part else (X0,X1)
    profile=[(yy,base-.14)]
    h=Kit('rail.%d.%d'%(ix,part),'handrail',IN,refs=('DESIGN',))
    for i in range(9):
        z=base+rise*(i+1)
        y=yy+up*R*i;end=y+up*R
        profile.extend([(y,z),(end,z)])
        for t in (.047,.064):
            k.box(lo+.062,hi-.062,y+up*t,y+up*(t+.007),z,z+.0016,'basalt')
        if i>0:k.box(lo+.012,hi-.012,y,y-up*.009,z-.038,z-.006,'step')
    profile.append((yy+up*R*9,base+9*rise-.175))
    k.side(profile,lo,hi,'step')
    for x in [lo+.065,hi-.065]:
        top=[]
        for i in range(9):
            z=base+rise*(i+1)
            y=yy+up*R*(i+.45)
            h.tube((x,y,z),(x,y,z+.028),.047,'nickel',10)
            h.tube((x,y,z+.012),(x,y,z+.924),.019,'steel',10)
            if 0<i<9:
                h.tube((x,y-up*R*.51,z),(x,y-up*R*.51,z+.924-rise*.51),.012,'steel',8)
            top.append((x,y,z+.924))
        p=(x,yy,base+rise*.55+.924)
        q=(x,yy+up*9*R,base+rise*9.55+.924)
        h.tube(p,q,.036,'case',16)
        for dz in (-.667,-.39):
            h.tube((x,top[0][1],top[0][2]+dz),(x,top[-1][1],top[-1][2]+dz),.012,'steel',10)
        # Short horizontal returns at the outside of the runs.
        for endpoint,d in [(p,-1),(q,1)]:
            xx,y,z=endpoint
            h.elbow([(xx,y,z),(xx,y+up*d*.083,z),(xx,y+up*d*.113,z-.028),(xx,y+up*d*.113,z-.077)],.031,'case',(1,0,0),12)
    h.finish()
def stair():
    for i,(z,z1)in enumerate(zip(LEVELS,LEVELS[1:]),1):
        step=(z1-z)/20
        k=Kit('stair.return.%d'%i,'stair',IN,walk='both',refs=('NOV','DESIGN'))
        flight(k,i,0,z,step);flight(k,i,1,z+10*step,step)
        k.box(27.057,30.45,.30,MID,z+10*step-.185,z+10*step,'step')
        k.box(27.057,30.45,.30,.542,z+10*step-.376,z+10*step-.185,'stone')
        k.box(27.057,30.45,MID-.18,MID,z+10*step-.324,z+10*step-.185,'stone')
        k.finish(check=[-8,-1],attrs={'risers':20,'riser_m':step,'going_m':R})
    k=Kit('upper.protection','handrail',IN,refs=('DESIGN',))
    for i in range(13):
        x=27.09+i*.145
        k.tube((x,4.963,L3),(x,4.963,L3+1.062),.018,'steel',10)
        k.tube((x,4.963,L3),(x,4.963,L3+.029),.041,'nickel',10)
    k.bar((27.03,4.963,L3+1.063),(28.86,4.963,L3+1.063),.075,.054,'case')
    k.bar((27.03,4.963,L3+.276),(28.86,4.963,L3+.276),.025,.03,'steel')
    k.finish()
def route(i):
    z=LEVELS[i];rise=(LEVELS[i+1]-z)/20
    pts=[(27.875,5.614,z),(27.875,5.04,z)]
    pts.extend((27.875,4.90-(t+.50)*R,z+(t+1)*rise)for t in range(9))
    pts.extend([(27.875,2.108,z+10*rise),(27.875,1.281,z+10*rise),(29.623,1.281,z+10*rise),(29.623,2.108,z+10*rise)])
    pts.extend((29.623,MID+(t+.5)*R,z+(11+t)*rise)for t in range(9))
    pts.extend([(29.623,5.043,z+20*rise),(29.623,5.632,z+20*rise)])
    return pts

