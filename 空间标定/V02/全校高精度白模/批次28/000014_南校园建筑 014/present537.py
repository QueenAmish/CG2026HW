"""Room-specific furnishings. 107 uses photographic evidence, 300 uses attendance and title."""
from fabric537 import *
from fittings import desk,shelf,chair_mesh,table_mesh,screen,keypad,strip,folio,equipment,copier,chair,sample_table
from gooseneck import microphone
def seat(d,r,k,x,y,angle,cloth='leather'):
    p=d.fixture(r,k,(x,y),angle)
    chair_mesh(p,d.z[r.split('.')[0]],False,cloth);p.finish()
def conference(d,r):
    # The 2024 photo has a black and white floor, fluted pilasters, timber table
    # and a double-leaf arched fanlight set opposite a line of high-backed chairs.
    z=F;x=-6.016;y=-4.577
    p=d.fixture(r,'conference',(x,y))
    p.source='ROOM107 CONF DESIGN'
    p.chamfer(-3.545,3.545,-.845,.845,z+.687,z+.781,.186,'wood')
    p.center(0,0,z+.781,6.976,.451,.004,'dark')
    for u in [-3,-1.51,0,1.51,3]:
        p.center(u,0,z,.218,1.062,.053,'dark')
        p.center(u,0,z+.053,.126,1.008,.659,'wood')
        p.center(u,0,z+.785,.223,.161,.008,'steel')
        p.center(u,0,z+.793,.178,.121,.003,'screen')
    p.finish()
    p=d.fixture(r,'speech',(x,y),0,'equipment')
    p.source='ROOM107 CONF DESIGN'
    for s in (-1,1):
        for j,u in enumerate(seq(-3.086,3.086,9)):
            if j%2==0:microphone(p,u+.143,s,z+.781,j)
            if j%3:
                folio(p,u-.135,s*.597,z+.781,'book3' if j%2 else 'book2',thickness=.014)
            seat(d,r,f'chair.{s}.{j}',x+u,y+s*1.106,pi if s>0 else 0)
        for j,t in enumerate([-.368,.368]):seat(d,r,f'endchair.{s}.{j}',x+s*3.894,y+t,pi*s/2)
    p.chamfer(-.671,-.276,-.151,.151,z+.785,z+.809,.019,'ink')
    p.beam((-.474,.144,z+.801),(-.474,.218,z+1.058),.389,.017,'ink')
    p.beam((-.474,.138,z+.818),(-.474,.202,z+1.042),.367,.007,'screen')
    p.finish()
    # Projection surface at the east end. Wall screen and short-throw bracket.
    p=d.fixture(r,'presentation',(-1.595,y),-pi/2,'equipment');p.source='ROOM107 CONF DESIGN'
    p.center(0,0,z+1.018,3.24,.072,1.837,'blackwood')
    p.center(0,-.041,z+1.051,3.164,.015,1.767,'board')
    p.center(0,.064,z+1.221,2.572,.067,1.467,'iron')
    p.center(0,.063,z+2.932,.177,.066,.212,'steel')
    sweep(p,'projection-arm',[(0,.056,z+3.033),(0,-.385,z+3.033),(0,-.385,z+2.946)],.021,'steel',bend=.045)
    p.chamfer(-.166,.166,-.534,-.256,z+2.843,z+2.972,.026,'cream')
    p.rod((0,-.276,z+2.894),(0,-.235,z+2.894),.043,'glazing',14)
    for u in (-2.067,2.067):
        p.center(u,-.006,z+2.184,.267,.205,.637,'blackwood')
        for h in [2.353,2.628]:p.rod((u,-.09,z+h),(u,-.123,z+h),.092,'ink',12)
    p.finish()
    for j,xx in enumerate([-10.811,-8.257,-4.052,-1.801]):
        p=d.fixture(r,f'sconce.{j}',(xx,-1.558),0,'equipment');p.source='ROOM107 DESIGN'
        p.center(0,.045,z,.123,.086,3.472,'cream')
        for u in (-.049,-.024,0,.024,.049):
            p.rod((u,0,z+.174),(u,0,z+3.325),.012,'marble',10)
        p.center(0,-.021,z+1.826,.147,.063,.162,'bronze')
        sweep(p,'wall-lamp',[(0,.012,z+1.884),(0,-.119,z+1.884),(0,-.119,z+2.04)],.011,'bronze',bend=.039)
        p.rod((0,-.119,z+1.983),(0,-.119,z+2.171),.054,'light',10,.093)
        p.rod((0,-.119,z+2.153),(0,-.119,z+2.189),.099,'bronze',10,.067)
        p.finish()
    for j,u in enumerate((-8.264,-5.511,-2.738)):strip(d,r,'light.'+str(j),u,y,pi/2)
def lecture(d,r):
    z=F3
    # Entrance at both ends of the south room. Nine rows of six give 54 working
    # seats with two clear side aisles and a 1.03 m centre aisle.
    y=-4.447
    for row in range(9):
        x=-5.743+1.366*row
        for s in (-1,1):
            p=d.fixture(r,f'writing.{row}.{s}',(x,y+s*1.327),-pi/2)
            p.source='ROOM300 COUNCIL DESIGN'
            table_mesh(p,z,1.804,.39,'oak','blackwood',.041)
            for j,u in enumerate((-.596,0,.596)):
                if (row+j)%3==1:folio(p,u,.005,z+.758,'book2' if s==1 else 'book1',.217,.262,.021)
                seat(d,r,f'seat.{row}.{s}.{j}',x+.493,y+s*1.327-u,pi/2,'linen')
            p.finish()
    # A shallow raised stage on the west return. The north and south edges retain aisles.
    p=d.piece('L3.300.stage','platform','in','COUNCIL ROOM300 DESIGN',r,'L3',walk='both')
    p.block(-9.217,-6.982,-6.741,-2.361,z,z+.126,'wood')
    p.block(-9.217,-6.982,-6.741,-2.361,z+.126,z+.153,'oak');p.finish()
    p=d.fixture(r,'lectern',(-7.745,y+1.217),pi/2,'equipment')
    p.source='ROOM300 DESIGN'
    p.center(0,0,z+.153,.762,.563,.067,'dark')
    p.center(0,0,z+.217,.661,.461,.889,'wood')
    p.center(0,0,z+1.106,.795,.561,.059,'oak')
    p.center(0,-.021,z+1.165,.631,.333,.013,'board')
    for s in (-1,1):
        u=s*.254
        p.rod((u,.171,z+1.157),(u,.171,z+1.193),.03,'iron',14)
        sweep(p,'lectern.tube.'+str(s),[(u,.171,z+1.183),(u,.171,z+1.428),(u,-.084,z+1.598)],.008,
              'blackwood',bend=.085,n=18)
        end=np.array((u,-.084,z+1.598));v=np.array((0,-.255,.170));v/=np.linalg.norm(v)
        spindle(p,'head.'+str(s),end-v*.026,end+v*.056,
            [(0,.011,'blackwood'),(.014,.011,'red'),(.023,.012,'blackwood'),(.032,.018,'foam'),(.069,.018,'foam'),
            (.078,.014,'foam'),(.082,.005,'foam')],18)
    p.finish()
    p=d.fixture(r,'projection',(-9.3455,y),pi/2,'equipment')
    p.center(0,0,z+.841,3.805,.072,2.208,'blackwood')
    p.center(0,-.042,z+.883,3.724,.012,2.125,'board')
    p.center(0,.064,z+1.43,2.815,.067,1.117,'iron')
    p.center(0,-.077,z+.739,3.901,.103,.061,'wood')
    for side in (-1,1):
        u=2.376*side
        p.center(u,-.021,z+2.199,.315,.25,.693,'ink')
        for h in [2.402,2.698]:p.rod((u,-.117,z+h),(u,-.158,z+h),.118,'iron',18)
    p.finish()
    p=d.fixture(r,'beam',(-3.026,y),0,'equipment')
    t=d.ceiling['L3']
    p.center(0,0,t-.057,.244,.271,.057,'iron')
    sweep(p,'hanging',[(0,0,t-.031),(0,0,t-.287)],.026,'steel')
    p.chamfer(-.169,.169,-.211,.211,t-.391,t-.259,.027,'ceramic')
    p.rod((-.151,0,t-.339),(-.198,0,t-.339),.048,'screen',16)
    p.finish()
    for x in [-5.86,-1.89,2.31,6.074]:
        for s in [-1,1]:strip(d,r,'lamp'+str(x)+str(s),x,y+s*1.4)
    d.rooms[r]['seating']=dict(count=54,state='inferred',source_ids=['COUNCIL','ROOM300'])
    d.path('L3.300.to-stage','L3',[(7.368,-1.96,z),(7.368,y,z),(-6.864,y,z),(-7.101,y,z+.153),(-7.684,y,z+.153)],.23)
    for side in (-1,1):
        yy=y+side*2.608
        d.path(f'L3.300.aisle.{side}','L3',[(7.368,y,z),(7.368,yy,z),(-6.621,yy,z)],.253)
def bench(d,r,name,x,y,ang):
    # Individual metre-scale optics bench, clamp riders, lens carriers and detector.
    p=d.fixture(r,name,(x,y),ang,'equipment');z=d.z[r.split('.')[0]]
    for u in [-.917,.917]:
        for v in [-.291,.291]:
            p.rod((u,v,z),(u,v,z+.692),.079,'ink',12)
            p.rod((u,v,z+.661),(u,v,z+.756),.096,'zinc',14)
    p.chamfer(-1.147,1.147,-.442,.442,z+.74,z+.847,.037,'steel')
    for k in range(4):
        for j in range(17):
            p.rod((-1.013+j*.126,-.351+k*.234,z+.845),(-1.013+j*.126,-.351+k*.234,z+.848),.008,'ink',8)
    for v in [-.065,.065]:p.center(0,v,z+.847,2.024,.048,.039,'iron')
    for i,u in enumerate([-.838,-.47,-.098,.519,.861]):
        p.center(u,0,z+.879,.147,.229,.058,'blackwood')
        p.rod((u,0,z+.916),(u,0,z+1.09),.018,'steel',14)
        if i in (0,4):p.center(u,0,z+1.062,.186,.17,.162,'ink')
        else:
            p.rod((u-.021,0,z+1.145),(u+.021,0,z+1.145),.091,'iron',20)
            p.rod((u-.028,0,z+1.145),(u+.028,0,z+1.145),.064,'glazing',22)
    p.finish()
