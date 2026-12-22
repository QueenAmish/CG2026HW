"""The compact two-flight return of the east stair, upper floor opening and low-west interior landing."""
from cad import Kit,IN
from position import *
R=.281;H=F2/20.;U=2.75;M=U+9*R
A=2.246;B=3.611
def build():
    k=Kit('return.half','stair',IN,walk='both',refs=('DESIGN','SYS'))
    k.box(M,7.055,1.642,4.221,10*H-.151,10*H,'oak')
    for x in [M+.06,6.93]:
        k.box(x-.063,x+.063,1.641,4.223,10*H-.352,10*H-.151,'case')
    for y in [1.694,4.156]:
        k.box(M+.001,M+.119,y-.051,y+.051,0.,10*H-.352,'case')
        k.box(M-.01,M+.131,y-.073,y+.073,0.,.102,'basalt')
    k.finish(check=[5])
    for tag,x0,sgn,y0,y1,base in [('up',U,1,1.665,2.851,0),('back',M,-1,2.946,4.216,10*H)]:
        k=Kit('flight.'+tag,'stair',IN,walk='both',refs=('DESIGN','SYS'))
        # Solid oak risers and a structural diagonal web; nine intermediate treads, the tenth on the landing.
        prof=[(x0,max(0.,base-.12))]
        for i in range(9):
            t=x0+sgn*i*R;u=t+sgn*R;z=base+(i+1)*H
            prof.extend([(t,z-.039),(u,z-.039)])
            k.box(t,u,y0,y1,z-.039,z,'oak')
            k.box(t,t-sgn*.016,y0,y1,z-.041,z-.005,'beech')
            k.box(t+sgn*.039,t+sgn*.051,y0+.046,y1-.046,z,z+.001,'case')
        prof.append((x0+9*sgn*R,base+9*H-.189))
        k.front(prof,y0,y1,'case')
        end=x0+9*sgn*R
        k.box(end-.027*sgn,end,y0,y1,base+9*H,base+10*H,'oak')
        k.finish(check=[5])
    from joints324 import rails
    rails(R,H,U,M)
def east_route():
    return [(1.615,A,0),(2.565,A,0)]+[(U+(i+.5)*R,A,H*(i+1))for i in range(9)]+[(M+.169,A,H*10),(6.182,A,H*10),(6.182,B,H*10),(M+.168,B,H*10)]+[(M-(i+.5)*R,B,H*(i+11))for i in range(9)]+[(2.58,B,F2),(1.438,B,F2),(1.438,1.147,F2),(0.,1.147,F2)]
def wing_route():
    return [(-1.87,1.144,0.),(-6.412,1.11,0.),(-7.18,1.022,0.),(-7.477,.987,0.),(-7.820,.884,UP/4),(-8.163,.883,UP*.5),(-8.532,.882,3*UP/4),(-8.89,.89,UP),(-9.658,.89,UP),(-10.94,.89,UP)]

