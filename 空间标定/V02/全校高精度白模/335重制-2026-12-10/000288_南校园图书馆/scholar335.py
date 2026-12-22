"""The two rooms at 335's southwest corner. Fixed shelving and doorway orientation from the four panorama faces."""
from objects335 import *
from shapely.affinity import translate
from reading335 import reader_table, upholstered_seat
SG=F+2.43
def arc(g,c,r,a,b,plane='y',w=.029,m=WOOD,n=25):
    x,y,z=c;pts=[]
    for t in np.linspace(a,b,n+1):
        pts.append((x+r*cos(t),y,z+r*sin(t)) if plane=='y' else (x,y+r*cos(t),z+r*sin(t)))
    g.curve(pts,w,m,8)
def vertical_shape(g,shape,y,d,m=BRICK):
    i=len(g.v);g.plate(shape,0,d,m)
    g.v[i:]=[(x,y-t,z) for x,z,t in g.v[i:]]
def archshelf(g,a,b,z,h,n,back=False):
    a=np.array(a);b=np.array(b);D=b-a;L=np.linalg.norm(D);u=D/L;v=np.array([-u[1],u[0]])
    if back:v=-v
    dx=L/n;rise=.301 if h>2.8 else .216
    for j in range(n):
        p=a+u*dx*j;q=p+dx*u
        shelf(g,p,q,z,h-rise,.383,8 if h>2.8 else 4,True)
        # A full-width individual arch on each bay, with a curved timber fascia.
        points=[(*(p+u*(dx*t)+v*.18),z+h-rise+rise*4*t*(1-t)) for t in np.linspace(0,1,13)]
        for one,two in zip(points,points[1:]):g.beam(one,two,.081,.083,WOOD)
        for x in (p,q):g.block(*x,z,.102,.43,h,WOOD)
        g.wall(p,q,z+h-.016,.105,.48,WOOD)
        g.wall(p,q,z+h+.09,.065,.50,STONE)
def lamp(g,x,y,z,s=.32):
    g.cyl(x,y,z,s*.51,.034,METAL,14);g.cyl(x,y,z+.034,s*.076,s*1.64,IRON,12)
    g.cyl(x,y,z+s*1.12,s*1.01,s*.64,GLAZE,16,s*.24)
    for t in np.arange(12)*tau/12:
        g.rod((x+cos(t)*s,y+sin(t)*s,z+s*1.12),(x+cos(t)*s*.23,y+sin(t)*s*.23,z+s*1.76),.009,METAL,6)
def chandelier(g,x,y,h,r=.46):
    g.cyl(x,y,h-.049,r*.34,.049,METAL,24)
    for j in range(7):
        z=h-.065-j*.064
        g.ellipse(x,y,z,.028,.019,.042,METAL,12,6)
    g.cyl(x,y,h-.923,.022,.46,METAL,14)
    g.ellipse(x,y,h-.918,r*.243,r*.243,.105,TRIM,32,12)
    for count, offset, radius, mid in ((9,0,r,h-.746),(7,.20,r*.67,h-.521)):
        for a in np.arange(count)*tau/count+offset:
            u=cos(a);v=sin(a)
            root=(x+u*.078,y+v*.078,mid-.115)
            outer=(x+u*radius,y+v*radius,mid)
            g.curve([(root[0]+u*radius*.84*t,root[1]+v*radius*.84*t,
                      root[2]-.13*sin(pi*t)+.115*t) for t in np.linspace(0,1,12)],.018,METAL,10)
            center=(outer[0],outer[1],mid+.049)
            g.ellipse(*center,.065,.065,.107,GLAZE,18,10)
            for facet in (-1,0,1):
                g.curve([(center[0]+u*.047*sin(pi*t)-v*facet*.030,
                          center[1]+v*.047*sin(pi*t)+u*facet*.030,
                          center[2]+.101*(2*t-1)) for t in np.linspace(.05,.95,11)],.010,STONE,8)
            thread=(outer[0],outer[1],mid-.016)
            g.rod(thread,(thread[0],thread[1],thread[2]-.117),.0055,METAL,8)
            g.ellipse(thread[0],thread[1],thread[2]-.122,.021,.019,.047,TRIM,12,8)
def spiral(rid):
    x=22.28;y=6.70;n=15;h=SG-F;r=1.205;rir=.131;dt=1.72*pi/n;t0=pi/2-dt*n;walk=[]
    g=fixture(rid,'SPIRAL','stair','SCHOLAR CAMP23 PANORAMA','photo_estimated')
    ra=fixture(rid,'SPIRAL-IRON','railing','CAMP23 PANORAMA','photo_estimated')
    ra.cyl(x,y,F,.122,3.603,IRON,24)
    def p(t,r):return (x+r*cos(t),y+r*sin(t))
    for j in range(n):
        a=t0+j*dt;b=a+dt;z=F+h*(j+1)/n
        outline=[p(t,r) for t in np.linspace(a,b,5)]+[p(t,rir) for t in np.linspace(b,a,5)]
        g.footprint(outline,z-.085,.085,WOOD)
        ra.cyl(*p((a+b)*.5,r-.026),z,.018,.975,METAL,8)
        ra.rod((*p(a,r-.026),z+.975-.5*h/n),(*p(b,r-.026),z+.975+.5*h/n),.034,METAL,10)
        ra.rod((*p(a,.122),z-.112),(*p(a,r-.077),z-.051),.037,IRON,8)
        walk.append((*p((a+b)*.5,.851),z))
    walk=[(*p(t0-dt*.447,.851),F),*walk,(22.01,7.551,SG),(21.29,7.67,SG)]
    path('SCHOLAR-SPIRAL','SG',walk,.175,connection=['L1','SG'])
    rise.append(dict(id='SCHOLAR-SPIRAL',uvz=walk[1:-2],riser_m=h/n,walking_radius=.851,levels_m=[F,SG]))
    bands['sg']=walk
def make():
    Z['SG']=SG
    rw=room('L1-SCH-W','L1','学人文库西厢 · 五联书墙与沙发','special','SCHOLAR PANORAMA WEST19',bounds=[9.34,.62,16.63,9.20])
    re=room('L1-SCH-E','L1','学人文库东厢 · 双层架、旋梯及长桌','special','SCHOLAR PANORAMA CAMP23',bounds=[16.63,.62,25.64,9.20])
    rg=room('SG-UPPER','SG','学人文库东厢铁夹廊','archive','SCHOLAR PANORAMA CAMP23',bounds=[17.20,.62,25.54,9.07])
    assign(rw,15.33,5.14);assign(re,17.27,5.14);assign(rg,21.29,7.67)
    frame=Mesh('SCH-BRICK-ENCLOSURE','wall','SCHOLAR CAMP23 PANORAMA',level='L1')
    frame.box(9.25,.06,F,9.42,9.295,F+4.345,BRICK)
    frame.box(25.56,.1,F,25.75,9.30,F+4.345,BRICK)
    frame.box(9.25,9.095,F,25.75,9.298,F+4.345,BRICK)
    # Replace the north enclosure panel by a cut wall and a deep arched oak door.
    del frame.v[-8:];del frame.f[-6:];del frame.m[-6:];frame.splits.pop()
    center=16.09;yy=9.295;spring=F+2.38
    opening=rect(center-.98,F-.1,center+.98,spring).union(Point(center,spring).buffer(.98,quad_segs=20))
    vertical_shape(frame,rect(9.34,F,25.75,F+4.345).difference(opening),yy,.203,BRICK)
    glass=Mesh('SCH-PORTAL','door','SCHOLAR CAMP23 PANORAMA',level='L1')
    vertical_shape(glass,Point(center,spring).buffer(.95,quad_segs=24).intersection(rect(14,spring,18,spring+1)),9.22,.133,WOOD)
    for side in (-1,1):
        n=center+side*.99
        frame.block(n,9.18,F,.135,.227,2.38,WOOD)
        # Both leaves visibly open inward. The panel mouldings return on the room side.
        glass.block(n+side*.028,8.61,F+.013,.077,.96,2.32,WOOD)
        for dh,h1 in [(.144,.35),(.57,.303),(1.04,1.09)]:
            glass.block(n+side*.028,8.61,F+dh,.098,.734,h1,BOOK)
            glass.block(n+side*.028,8.61,F+dh+.029,.118,.66,h1-.052,WOOD)
        glass.block(n-side*.061,8.23,F+1.09,.045,.051,.46,METAL)
    arc(glass,(center,9.02,spring),1.047,0,pi,w=.101,m=WOOD,n=48)
    for j in range(33):
        a=pi*j/33;b=a+pi/33-.009
        glass.beam((center+1.135*cos(a),9.015,spring+1.135*sin(a)),(center+1.135*cos(b),9.015,spring+1.135*sin(b)),.186,.138,BRICK)
    glass.rod((center,9.087,spring+.395),(center,9.039,spring+.395),.24,METAL,40)
    arc(glass,(center,9.031,spring+.395),.182,0,tau,w=.014,m=TRIM,n=36)
    doors.append(dict(id='SCH-PORTAL',level='L1',kind='inside',centre_uvz=[center,9.18,F],tangent=[1,0],width_m=1.79))
    # Glazed roundels are real openings, each with its own geometric leadwork and arched cabinet.
    south=rect(9.33,F,26.05,F+4.345)
    for ii,x in enumerate([14.36,17.90]):
        # Each built-in casement belongs to the south enclosure. Room furnishings stay separate.
        m=Mesh('SCH-SOUTH-ROUNDEL-'+('WEST','EAST')[ii],'window','SCHOLAR PANORAMA',
               'photo_estimated',level='L1',detail=('L1-SCH-W','L1-SCH-E')[ii])
        z=F+2.093;r=.944
        south=south.difference(Point(x,z).buffer(r,quad_segs=20))
        m.rod((x,.04,z),(x,.091,z),r,GLAZE,64)
        for radius,width,mat in [(r,.07,WOOD),(r*.53,.025,BOOK),(r+.095,.023,STONE)]:
            arc(m,(x,.365,z),radius,0,tau,w=width,m=mat,n=52)
        for h in [0,pi/2]:
            m.rod((x-r*cos(h),.39,z-r*sin(h)),(x+r*cos(h),.39,z+r*sin(h)),.037,WOOD,10)
        if ii == 0:
            # The campus landscape roundel has low curved terrain bands and a small pitched figure.
            for row,k in enumerate((-.67,-.56,-.40,-.22,.34,.55)):
                half=sqrt(r*r-(abs(k)+.095)**2)*.94
                m.curve([(x+u,.155,z+k+.063*sin((4.+row*.6)*u+.3*row)) for u in np.linspace(-half,half,21)],.009,BOOK,8)
            for bx,bz,size in ((-.28,-.25,.25),(.25,-.07,.18)):
                m.box(x+bx-size,.108,z+bz-.19,x+bx+size,.146,z+bz+.03,STONE)
                m.curve([(x+bx-size-.03,.16,z+bz+.027),(x+bx,.16,z+bz+.18),
                         (x+bx+size+.03,.16,z+bz+.027)],.013,METAL,8)
        else:
            # The second photo shows an architectural panel with narrower upright openings.
            for side in range(-2,3):
                bx=side*.212;h0=.36-.10*abs(side)
                m.box(x+bx-.095,.112,z-.36,x+bx+.095,.148,z+h0,STONE)
                m.curve([(x+bx-.060,.173,z-.25),(x+bx-.060,.173,z+h0-.10),
                         (x+bx,.173,z+h0-.038),(x+bx+.058,.173,z+h0-.10),
                         (x+bx+.058,.173,z-.25)],.011,BOOK,8)
            for k in (-.53,-.40,.07):
                m.rod((x-.56,.172,z+k),(x+.56,.172,z+k),.012,METAL,8)
        arc(m,(x,.24,z+.063),1.347,0,pi,w=.071,m=WOOD,n=37)
        for s in [-1,1]:
            m.block(x+s*1.345,.23,F,.105,.465,2.18,WOOD)
            for h0 in [.38,.73,1.08,1.61,2.12]:
                span=.345 if h0>1.08 else 1.322
                m.block(x+s*(1.301-span*.5),.229,F+h0,span,.45,.043,WOOD)
        shelf(m,(x-1.27,.286),(x+1.27,.286),F,.975,.39,3,True)
    vertical_shape(frame,south,.01,.206,BRICK)
    west=fixture(rw,'FIVE-ARCHES','furniture','SCHOLAR PANORAMA','photo_estimated')
    archshelf(west,(9.65,8.83),(9.65,1.0),F,3.68,5)
    archshelf(west,(9.90,.842),(12.87,.842),F,3.68,2)
    archshelf(west,(13.19,8.84),(9.90,8.84),F,3.68,2)
    west.rod((9.88,4.914,F+2.005),(9.974,4.914,F+2.005),.342,IRON,40)
    arc(west,(9.978,4.914,F+2.005),.299,0,tau,'x',.022,TRIM,36)
    for j in range(8):
        t=j*pi/4;west.rod((9.988,4.914,F+2.005),(9.988,4.914+.204*cos(t),F+2.005+.204*sin(t)),.013,TRIM,6)
    s=fixture(rw,'SALON','furniture','SCHOLAR PANORAMA','photo_estimated')
    for side in [-1,1]:
        couch(s,12.99,4.93+side*2.19,F,2.48,-side)
        upholstered_seat(s,10.814,4.93+side*.50,F,-side)
        for u,dx in ((12.14,-.021),(12.93,.043),(13.84,-.026)):
            s.ellipse(u,4.93+side*2.53,F+.627+dx,.175,.105,.177,BOOK,20,8)
        table(s,10.884,4.93+side*1.583,F,.762,.744);lamp(s,10.884,4.93+side*1.583,F+.768,.292)
    couch(s,14.57,1.26,F,2.22,1)
    east=fixture(re,'LONG-READING','furniture','SCHOLAR CAMP23 PANORAMA','photo_estimated')
    reader_table(east,20.25,4.568,F,4.735,1.405)
    for x in np.linspace(18.28,22.15,6):
        for side in (-1,1):upholstered_seat(east,x,4.568+side*1.036,F,-side)
    for x in [18.80,20.29,21.78]:lamp(east,x,4.57,F+.768,.343)
    for a,b in [((19.42,.85),(25.03,.85)),((25.28,1.08),(25.28,8.52)),((25.03,8.79),(20.62,8.79))]:
        shelf(east,a,b,F,1.895,.43,5,True)
    table(east,18.35,8.26,F,1.93,.63,True);chair(east,18.98,7.53,F,1);terminal(east,18.12,8.33,F+.768)
    for x in [18.23,19.48]:
        east.block(x,9.035,F+1.65,1.09,.117,.813,WOOD);east.block(x,8.962,F+1.71,.97,.043,.677,STONE)
    # A local upper floor. Its cut opening in the main 2F slab is protected with a closed top.
    sg=fixture(rg,'GALLERY','floor','CAMP23 SCHOLAR PANORAMA','photo_estimated')
    ring=unary_union([rect(19.20,.62,25.54,2.10),rect(24.07,2.08,25.54,7.77),rect(20.13,7.31,25.54,9.04)]).difference(rect(22.28,7.30,23.56,8.08))
    sg.plate(ring,SG-.155,.155,WOOD)
    high=fixture(rg,'UPPER-ARCHES','furniture','PANORAMA CAMP23','photo_estimated')
    archshelf(high,(19.64,.852),(24.99,.852),SG,1.74,4)
    archshelf(high,(25.25,1.09),(25.25,8.53),SG,1.74,5)
    archshelf(high,(24.99,8.79),(20.43,8.79),SG,1.74,3)
    sg2=fixture(rg,'CURLED-RAILS','railing','CAMP23 PANORAMA','photo_estimated')
    for a,b in [((19.22,.65),(19.22,2.11)),((19.22,2.11),(24.03,2.11)),((24.03,2.11),(24.03,7.29)),((24.03,7.29),(23.55,7.29)),((20.16,7.31),(21.76,7.31)),((20.16,7.31),(20.16,9.02))]:
        u=unit(np.array(b)-a);L=dist(a,b);v=np.array(a)
        for t in [.067,.86,.973]:sg2.wall(a,b,SG+t,.04,.041,IRON)
        for t in np.linspace(0,L,ceil(L/.395)+1):sg2.cyl(*(v+t*u),SG,.016,.99,IRON,8)
        for t in np.arange(.24,L-.10,.39):
            for s in [-1,1]:
                sg2.curve([(*(v+u*(t+.07*s+.073*cos(t1))),SG+.51+.245*sin(t1)) for t1 in np.linspace(0,tau,12)],.010,IRON,6)
    spiral(re)
    ceiling=Mesh('SCH-CLOSED-SKY','ceiling','CAMP23 PANORAMA DESIGN',level='L1')
    ceiling.box(17.16,.57,F+4.33,25.53,10.14,F+4.58,BOOK)
    for u in np.arange(9.74,25.58,1.80):
        ceiling.box(u,.64,F+4.20,u+.169,9.08,F+4.335,BOOK)
        for v in [1.42,3.7,6.46,8.36]:
            ceiling.block(u+.077,v,F+4.121,.149,.149,.080,METAL);ceiling.block(u+.077,v,F+4.109,.091,.091,.012,TRIM)
    chandelier(ceiling,12.53,4.95,F+4.33,.46);chandelier(ceiling,18.39,4.69,F+4.33,.43);chandelier(ceiling,21.45,4.69,F+4.33,.43)
    target('scholar_west',(16.21,4.90,F+1.505),(9.69,4.90,F+1.94),22,inside=True,size=[1600,1250])
    target('scholar_east',(16.0,4.70,F+1.506),(25.19,4.64,F+1.96),21,inside=True,size=[1600,1250])
    target('scholar_roundels',(16.15,5.78,F+1.61),(16.14,.32,F+1.76),23,inside=True)
    target('scholar_portal',(16.60,4.49,F+1.59),(16.67,9.11,F+1.83),21,inside=True)
    target('scholar_spiral',(18.13,6.35,F+1.68),(22.61,6.61,F+1.56),24,inside=True)
    target('floor_SG',(21.67,5.0,SG+21),(21.67,5,SG),ortho=15.8,up=[*T[1],0],size=[1620,1130],top=SG+1.31,bottom=SG-.23,inside=True,cut_plane=[[[0,0,SG+1.31],[0,0,1]]])

