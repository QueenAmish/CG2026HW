"""Editable, room-scoped furniture and equipment for the library."""
from fabric import *
from portal import leaf
R={}
def assign(rid,x,y,preferred=False):
    if preferred or rid not in R:R[rid]=(x,y)
def panel_door(g,a,b,z,h,dist0,width=1.6,sign=1,th=.17,glass=False,source='P1'):
    # dist0 is the hinge/door centre along a unit direction from a.
    p=np.array(a);q=np.array(b);L=np.linalg.norm(q-p);u=(q-p)/L;v=np.array([-u[1],u[0]])*sign
    x=p+u*(dist0-width/2);y=p+u*(dist0+width/2)
    g.wall(p,x,z,h,th,WALL);g.wall(y,q,z,h,th,WALL)
    g.wall(x,y,z+2.41,h-2.41,th,WALL)
    for r in (x,y):
        g.block(*r,z,.19,.19,2.41,WOOD);g.block(*r,z,.215,.207,.125,STONE)
    g.wall(x,y,z+2.30,.11,th+.065,WOOD)
    for e,f in [(p,x),(y,q)]:
        g.wall(e,f,z,.116,th+.027,STONE);g.wall(e,f,z+h-.159,.139,th+.047,TRIM)
    start=x+u*.093;end=start+v*(width-.18)
    if glass:leaf(g,*start,*end,z,2.284)
    else:
        g.wall(start,end,z+.018,2.255,.057,WOOD)
        g.wall(start+v*.14,end-v*.14,z+.26,1.79,.068,STONE)
        for side in [-1,1]:
            pt=end-v*.12+u*side*.064
            g.rod((*pt,z+.89),(*(pt-v*.14),z+.89),.019,METAL,8)
    center=p+u*dist0
    doors.append(dict(id=g.id+'-'+str(len(doors)),level=g.meta['group'],kind='inside',centre_uvz=[*center,z],width_m=width-.19,tangent=u.tolist()))
    return tuple(center)
def partition(rid,a,b,door_at,sign=1,width=1.6,glass=True,code='OPENING'):
    rr=rooms[rid];level=rr['level'];n=int(level[-1]) if level.startswith('L') else 0
    z=Z[level];h=ZP[n]-z-.235 if n else F-z-.27
    g=Mesh(rid+'-'+code,'wall',' '.join(rr['source_ids'])+' DESIGN',level=level)
    x,y=panel_door(g,a,b,z,h,door_at,width,sign,glass=glass)
    return x,y
def walls(key,pts,level,src='DESIGN',h=None):
    z=Z[level]
    if not h:h=ZP[int(level[-1])]-z-.235 if level.startswith('L') else F-z-.27
    g=Mesh(key,'wall',src,level=level)
    for a,b in zip(pts,pts[1:]):
        g.wall(a,b,z,h,.172,WALL);g.wall(a,b,z,.12,.197,STONE)
    return g
def table(g,x,y,z,w=2.4,d=1.15,desk=False,edge=WOOD):
    g.block(x,y,z+.705,w,d,.063,edge);g.block(x,y,z+.651,w-.105,d-.102,.054,STONE)
    for dx in [-1,1]:
        for dy in [-1,1]:
            u=x+dx*(w*.5-.092);v=y+dy*(d*.5-.092)
            g.block(u,v,z,.068,.068,.651,METAL)
            g.block(u,v,z,.081,.081,.047,DARK)
        g.block(x+dx*(w/2-.10),y,z+.48,.053,d-.16,.105,WOOD)
    if desk:
        g.block(x+w/2-.312,y,z+.078,.381,d-.24,.563,WOOD)
        g.block(x+w/2-.312,y,z,.336,d-.29,.08,DARK)
        for j in range(3):
            g.block(x+w/2-.312,y-d/2+.104,z+.105+j*.174,.364,.038,.154,WALL)
            g.block(x+w/2-.312,y-d/2+.078,z+.21+j*.174,.139,.023,.021,METAL)
def chair(g,x,y,z,face=1,arms=False,tone=WOOD):
    # Face +v if sign is positive.
    g.block(x,y,z+.43,.486,.477,.058,tone)
    for dx in [-.192,.192]:
        for dy in [-.187,.187]:g.block(x+dx,y+dy,z,.036,.036,.43,METAL)
        g.beam((x+dx,y-.19*face,z+.42),(x+dx,y-.247*face,z+.865),.038,.036,METAL)
        if arms:
            g.block(x+dx*1.28,y+.061*face,z+.478,.035,.036,.18,METAL)
            g.block(x+dx*1.28,y,z+.64,.06,.402,.043,tone)
    g.block(x,y-.23*face,z+.656,.461,.058,.207,tone)
    seats[g.meta['room_id']]+=1
def terminal(g,x,y,z,sign=1):
    g.block(x,y,z,.257,.172,.027,METAL);g.block(x,y,z+.02,.061,.071,.217,METAL)
    g.block(x,y,z+.158,.51,.057,.325,IRON);g.block(x,y-sign*.033,z+.175,.477,.012,.29,GLAZE)
    g.block(x,y-sign*.247,z,.379,.141,.024,DARK);g.block(x+.27,y-sign*.23,z,.064,.104,.032,METAL)
def folio(g,x,y,z,i=0):
    g.block(x,y,z,.256,.329,.029,BOOK if i%3 else METAL)
    g.block(x,y,z+.008,.25,.335,.019,PAPER)
    g.block(x,y,z+.029,.256,.329,.005,WOOD if i%2 else BOOK)
def deskline(g,x,y,z,N=3,pcs=False,lamp=False,arms=False):
    w=N*.84+.29;d=1.32 if pcs else 1.14
    table(g,x,y,z,w,d)
    for j in range(N):
        u=x+(.5+j-N*.5)*.84
        for s in [-1,1]:
            chair(g,u,y+s*(d/2+.36),z,-s,arms)
            if pcs:terminal(g,u,y+s*.131,z+.768,-s)
            elif (j+s)%3:folio(g,u-.16,y+s*.348,z+.768,j)
    if lamp:
        g.block(x,y,z+.768,w-.16,.094,.064,METAL)
        for j in [-1,1]:g.cyl(x+j*(w*.5-.22),y,z+.829,.016,.371,IRON,8)
        g.block(x,y,z+1.193,w-.33,.108,.061,STONE)
def books(g,a,b,z,h=.241,depth=.173,detailed=False,variant=0):
    a=np.asarray(a,float);b=np.asarray(b,float);u=b-a;L=np.linalg.norm(u)
    if L<.08:return
    u/=L;v=np.array([-u[1],u[0]]);r=0;j=variant
    while r<L-.035:
        w=min((.041+.012*(j%4)) if detailed else (.18+.083*(j%4)),L-r)
        H=h*(.80+.045*((j*3+variant)%5))
        g.wall(a+r*u,a+(r+w-.004)*u,z,H,depth,[BOOK,PAPER,STONE,WOOD,METAL,GLAZE,STONE][j%7])
        if detailed and j%3==0:g.wall(a+(r+.002)*u+v*depth/2,a+(r+w-.006)*u+v*depth/2,z+.038,.008,.006,TRIM)
        r+=w;j+=1
def shelf(g,a,b,z,H=1.94,depth=.48,n=5,detailed=False,both=False):
    a=np.array(a,dtype=float);b=np.array(b,dtype=float);d=b-a;L=np.linalg.norm(d);u=d/L;v=np.array([-u[1],u[0]])
    g.wall(a,b,z,.083,depth-.042,DARK);g.wall(a,b,z+.083,H-.10,.036,WOOD)
    count=max(1,round(L/1.13))
    for t in np.linspace(0,L,count+1):
        c=a+u*t;g.wall(c-v*depth*.5,c+v*depth*.5,z+.07,H-.074,.043,WOOD)
    for i in range(n+1):
        h=z+.096+(H-.131)*i/n
        g.wall(a,b,h,.035,depth,STONE if i not in (0,n) else WOOD)
        if i==n:continue
        for s in ([1,-1] if both else [1]):
            for j in range(count):
                lo=a+u*(j*L/count+.036)+s*v*depth*.248;hi=lo+u*(L/count-.071)
                books(g,lo,hi,h+.035,min(.29,(H-.131)/n-.047),depth*.41,detailed,(i*3+j)%9)
def kiosk(g,x,y,z,w=.76,d=.56):
    g.block(x,y,z,w,d,.095,DARK);g.block(x,y,z+.095,w-.063,d-.073,.88,STONE)
    g.block(x,y,z+.975,w+.06,d+.087,.083,WOOD)
    terminal(g,x,y+.051,z+1.058)
    g.block(x,y-d/2+.019,z+.718,w*.58,.064,.097,METAL)
def cabinet(g,x,y,z,w=2.42,h=2.02,n=5,m=5,glass=False):
    d=.44;g.block(x,y,z,w-.09,d-.03,.10,METAL);g.block(x,y,z+.10,w,d,h-.10,WOOD)
    for i in range(n):
        for j in range(m):
            dy=(h-.12)/m;dx=w/n
            xx=x-w*.5+(i+.5)*dx;zz=z+.112+j*dy
            g.block(xx,y-d*.5-.015,zz,dx-.021,.031,dy-.019,GLASS if glass else WALL)
            g.block(xx+dx*.27,y-d*.5-.042,zz+dy*.46,.048,.034,.058,METAL)
            if m>2:g.block(xx,y-d*.5-.038,zz+dy*.70,.157,.012,.033,EDGE)
def counter(g,x,y,z,w,d=.82):
    g.block(x,y,z,w-.15,d-.065,.11,DARK)
    g.block(x,y,z+.11,w,d,.842,WOOD)
    g.block(x,y,z+.952,w+.162,d+.126,.067,TRIM)
    for i in range(ceil(w/.91)):
        n=ceil(w/.91);g.block(x-w/2+(i+.5)*w/n,y-.5*d-.016,z+.168,w/n-.035,.028,.686,WALL)
def couch(g,x,y,z,w=2.44,face=1):
    for i in [-1,1]:
        for j in [-1,1]:g.block(x+i*(w*.5-.12),y+j*.34,z,.076,.076,.15,METAL)
    g.block(x,y,z+.13,w,.89,.20,WOOD)
    g.block(x,y-face*.385,z+.33,w-.08,.132,.548,BOOK)
    for s in [-1,1]:g.block(x+s*(w/2-.081),y,z+.33,.162,.86,.313,WOOD)
    n=max(1,round(w/.78));d=(w-.34)/n
    for i in range(n):
        xx=x-w/2+.17+(i+.5)*d
        g.block(xx,y+face*.05,z+.33,d-.027,.735,.141,STONE)
        g.block(xx,y-face*.292,z+.46,d-.025,.141,.397,STONE)
    seats[g.meta['room_id']]+=n
def display(g,x,y,z,w=2.25,d=.88):
    g.block(x,y,z,w-.29,d-.17,.08,DARK)
    g.block(x,y,z+.08,w-.20,d-.15,.689,WOOD)
    g.block(x,y,z+.769,w,d,.048,STONE)
    for a in [-1,1]:
        g.block(x+a*(w/2-.022),y,z+.817,.044,d,.306,GLASS)
        g.block(x,y+a*(d/2-.019),z+.817,w-.052,.038,.306,GLASS)
        for b in [-1,1]:g.block(x+a*(w/2-.026),y+b*(d/2-.025),z+.817,.044,.048,.318,METAL)
    g.block(x,y,z+1.123,w,d,.028,GLASS)
    for j in range(max(1,int(w/.495))):folio(g,x-w/2+.308+j*.48,y,z+.817,j)
def posters(g,x,y,z,n=5,width=1.0):
    for j in range(n):
        xx=x+(j-(n-1)*.5)*width
        g.block(xx,y,z,width-.018,.16,2.18,METAL)
        g.block(xx,y-.091,z+.46,width-.093,.031,1.54,PAPER)
        for s in [0,1]:
            g.block(xx,y-.117,z+1.74-s*.105,width*.80,.019,.035,BOOK)
            g.block(xx-.176,y-.117,z+.72+s*.42,width*.31,.018,.304,GLAZE)
        for i in range(8):g.block(xx+.17,y-.116,z+.73+i*.088,width*.283,.017,.018,STONE)
        g.block(xx,y,z,width-.04,.486,.064,IRON)
def printer(g,x,y,z):
    g.block(x,y,z,.77,.63,.078,METAL);g.block(x,y,z+.078,.76,.612,.829,WALL)
    for h in [.103,.325,.554]:
        g.block(x,y-.31,z+h,.7,.032,.187,STONE);g.block(x,y-.342,z+h+.118,.23,.034,.03,DARK)
    g.block(x,y+.11,z+.91,.76,.4,.135,IRON);g.block(x,y,z+1.04,.79,.67,.098,TRIM)
    g.block(x,y+.04,z+1.138,.49,.4,.056,STONE);g.block(x+.44,y,z+.91,.28,.5,.04,METAL)
def hygiene(g,x,y,z,n=3):
    for j in range(n):
        u=x+j*1.15
        g.block(u,y,z,.33,.414,.38,STONE);g.ellipse(u,y-.129,z+.38,.208,.286,.102,TRIM)
        g.block(u,y+.245,z+.35,.387,.16,.447,WALL)
        g.block(u-.52,y-.34,z+.122,.047,1.37,1.795,STONE)
        g.block(u+.10,y-1.01,z+.122,.75,.05,1.755,WALL)
    g.block(x+.5,y-2.85,z,.271,.37,.79,TRIM);g.block(x+.5,y-2.85,z+.79,1.31,.552,.105,STONE)
    g.rod((x+.5,y-3.02,z+.90),(x+.5,y-3.02,z+1.10),.018,METAL);g.rod((x+.5,y-3.02,z+1.1),(x+.5,y-2.85,z+1.10),.018,METAL)

