"""Rooms of the fifth dormitory. Seminar room faces west so all tall windows remain free."""
from math import pi,cos,sin
from fabric import seq
from joinery import partition,jamb_panel,door
from fittings import (strip,chair,chair_mesh,sample_table,wall_screen,projector,desk,shelf,
                     washroom,basin,copier,equipment,folio,table_mesh)

def seminar(d,r):
    z=d.z['L1'];sx=-1.054
    # Twenty writing chairs with four separate row pitches, a through aisle and a rear technical table.
    for row,u in enumerate([2.137,3.368,4.599,5.83]):
        for col,v in enumerate([-.804,-.041,1.859,2.632,3.405]):
            p=d.fixture(r,'seminar.seat.'+str(row+1)+'.'+str(col+1),(u,v),pi/2)
            chair_mesh(p,z,False,'linen')
            p.rod((.248,.12,z+.699),(.248,.348,z+.706),.014,'iron',8)
            p.rod((.248,.348,z+.703),(.01,.348,z+.703),.014,'iron',8)
            p.chamfer(-.077,.278,.235,.466,z+.711,z+.738,.026,'maple')
            if (row+col)%3==0:folio(p,.091,.352,z+.738,'book2',.214,.157,.018)
            p.finish()
    d.model['seat_count']=dict(room=r,quantity=20,state='inferred',arrangement='四排，每排二加三，前向西，中央连通')
    wall_screen(d,r,'projection_screen',sx+.0305,1.028,pi/2,3.175)
    projector(d,r,'ceiling_projector',3.746,1.124,-pi/2)
    for j,y in enumerate((-.932,2.981)):
        p=d.fixture(r,'speaker'+str(j),(-.9085,y),pi/2,'equipment')
        p.center(0,.117,z+2.282,.183,.057,.257,'zinc')
        p.chamfer(-.149,.149,-.169,.103,z+2.109,z+2.611,.018,'iron')
        for center,radius in [(2.292,.114),(2.507,.062)]:
            p.rod((0,-.168,z+center),(0,-.186,z+center),radius,'dark',16)
            p.rod((0,-.186,z+center),(0,-.212,z+center),radius*.36,'zinc',12)
        p.finish()
    p=d.fixture(r,'rostrum',(.583,3.23),pi*.5,'equipment')
    p.chamfer(-.352,.352,-.272,.268,z,z+.059,.037,'wood')
    p.center(.0,-.185,z+.059,.553,.068,.934,'oak')
    for u in (-.271,.271):p.center(u,.001,z+.059,.058,.375,.921,'maple')
    p.center(0,.041,z+.537,.483,.319,.044,'wood')
    p.slab(-.381,.381,-.269,.291,lambda x,y:z+.953-.18*y,lambda x,y:z+1.003-.18*y,'oak')
    p.center(0,.269,z+.952,.671,.024,.031,'brass')
    p.rod((.26,-.169,z+1.009),(.26,-.169,z+1.334),.013,'iron')
    p.rod((.26,-.169,z+1.334),(.167,.016,z+1.369),.011,'iron')
    p.rod((.172,.014,z+1.369),(.141,.081,z+1.377),.018,'dark')
    p.finish()
    desk(d,r,'technical_station',7.456,2.873,-pi*.5,'edit',1.573)
    # Here the video desk chair is on the west side of the shallow rear table.
    shelf(d,r,'handouts',7.668,-.674,-pi/2,'books',1.953,1.284)
    strip(d,r,'front_east',1.83,-.728,pi/2)
    strip(d,r,'front_west',1.83,2.778,pi/2)
    strip(d,r,'rear_east',5.417,-.728,pi/2)
    strip(d,r,'rear_west',5.417,2.778,pi/2)
    d.path('seminar.public.aisle','L1',[(.412,-3.21,z),(.412,-1.762,z),(.412,.907,z),(6.715,.907,z)],.319)
    d.path('seminar.rostrum','L1',[(.412,-1.654,z),(.412,1.623,z),(.421,2.564,z)],.275)

def interview(d,r,x,y):
    z=d.z['L1'];p=d.fixture(r,'interview_table',(x,y))
    p.rod((0,0,z),(0,0,z+.051),.392,'iron',20)
    p.rod((0,0,z+.051),(0,0,z+.707),.074,'zinc',14)
    p.rod((0,0,z+.707),(0,0,z+.762),.683,'maple',32)
    p.chamfer(-.072,.072,-.053,.102,z+.762,z+.811,.013,'iron')
    p.center(0,.004,z+.811,.093,.074,.005,'screen')
    for xx in [-.04,0,.04]:p.rod((xx,-.026,z+.813),(xx,-.026,z+.82),.01,'steel',8)
    folio(p,-.278,.195,z+.762,'book3',.152,.246,.024)
    folio(p,.307,-.156,z+.762,'book1',.18,.258,.018)
    p.finish()
    for i,a in enumerate([0,pi/2,pi,-pi/2]):chair(d,r,'guest'+str(i),x+sin(a)*1.048,y-cos(a)*1.048,a,False)
    shelf(d,r,'conversation_log',-2.977,3.966,0,'archive',2.731,.856)
    strip(d,r,'light',x,y)

def study(d):
    x=d.x-d.t;y=d.y-d.t;z=d.z
    a=-4.943;b=x
    def doorline(lv,centres):
        partition(d,'gallery',lv,(a,-2.171),(b,-2.171),
            [(u-(a+b)*.5,w,1,g) for u,w,g in centres])
    def divider(lv,key,u):
        partition(d,key,lv,(u,-2.106),(u,y))
    def room(lv,code,name,use,left,right,u):
        v=d.room(lv,code,name,use,[left,-2.106,right,y],[u,-2.171])
        start={'B1':-5.762,'L1':-2.35,'L2':-7.234}[lv]
        d.path('to_'+v,lv,[(start,-3.212,z[lv]),(u,-3.212,z[lv]),(u,-2.536,z[lv]),(u,-1.879,z[lv]),(u,-1.185,z[lv])])
        if lv!='L1':
            strip(d,v,'strip_A',(left+right)*.5,-.31)
            strip(d,v,'strip_B',(left+right)*.5,2.499)
        return v
    for lv in z:
        for j,u in enumerate([-6.212,-2.318,1.28,5.628]):
            strip(d,lv+'.landing','gallery_light'+str(j),u,-3.214)
    # Source material is brought down the west stair to collection, sorting and conditioned storage.
    doorline('B1',[(-2.5,1.257,False),(1.515,1.198,True),(5.859,1.213,False)])
    divider('B1','west_stack',-.657);divider('B1','storage',3.843)
    a1=room('B1','cases','往期稿件与调查资料','archive',a,-.722,-2.5)
    for i,v in enumerate([-.851,1.078,3.007]):
        shelf(d,a1,'box_W'+str(i),-4.588,v,pi*.5,'archive',1.679)
        shelf(d,a1,'box_E'+str(i),-1.046,v,-pi*.5,'archive',1.679)
    shelf(d,a1,'records',-2.807,3.974,0,'books',2.155,.962)
    a2=room('B1','sort','编务资料与访谈整理','processing',-.592,3.778,1.515)
    desk(d,a2,'filing',.539,3.719,kind='edit')
    sample_table(d,a2,'returns',1.473,.615)
    copier(d,a2,'scan',3.138,2.974,-pi*.5)
    shelf(d,a2,'scanned',3.431,-.488,-pi*.5,'archive',2.228,1.544)
    a3=room('B1','plant','耗材和除湿设备','utilities',3.908,x,5.859)
    equipment(d,a3,'rack_A',4.89,3.925);equipment(d,a3,'rack_B',6.455,3.925)
    for i,v in enumerate([-.631,1.693]):shelf(d,a3,'tools'+str(i),7.621,v,-pi*.5,'stock',1.952)
    shelf(d,a3,'cables',4.27,.341,pi*.5,'stock',2.886,1.456)
    # Salons need a different, broad twin-leaf doorway.
    h=2.641;corners=[(-3.258,1.18),(.412,1.738)]
    p=d.piece('L1.gallery_salon','partition','in','DESIGN',level='L1')
    jamb_panel(p,a,b,-2.236,-2.106,z['L1'],z['L2']-.2,[(u-w/2,u+w/2,z['L1'],z['L1']+h) for u,w in corners],'wall')
    p.finish()
    for ix,(u,w) in enumerate(corners):
        door(d,'L1.portal'+str(ix),(0,-2.236),0,u,z['L1'],w,h,.13,1,ix==1,False,'L1','oak')
    divider('L1','salon_back',-1.119)
    b1=room('L1','oral','口述访谈','interview',a,-1.184,-3.258)
    interview(d,b1,-3.088,1.048)
    b2=room('L1','salon','学术沙龙讲座间','seminar',-1.054,b,.412)
    seminar(d,b2)
    # Upper analysis room, small team office and a separate washroom.
    doorline('L2',[(-3.092,1.136,True),(1.465,1.35,True),(6.22,1.064,False)])
    divider('L2','team',-1.143);divider('L2','service',4.659)
    c1=room('L2','office','学报编辑与研究办公室','research',a,-1.208,-3.092)
    desk(d,c1,'researcher',-3.648,3.648,kind='edit')
    desk(d,c1,'assistant',-4.403,.445,pi/2,'read',1.568)
    shelf(d,c1,'yearbooks',-1.568,1.988,-pi/2,'books',2.57)
    c2=room('L2','data','编辑校核与社会调查数据处理','research',-1.078,4.594,1.465)
    for i,u in enumerate([.011,1.806,3.601]):desk(d,c2,'analyst'+str(i),u,3.663,kind='art',w=1.656)
    desk(d,c2,'visiting',3.337,-1.467,pi,'edit',1.751)
    shelf(d,c2,'reports',-.75,.113,pi*.5,'archive',2.577,1.612)
    copier(d,c2,'printer',4.044,.759,-pi/2)
    c3=room('L2','wash','盥洗与储物','washroom',4.724,x,6.22)
    basin(d,c3,'basinA',7.682,-.45,-pi*.5)
    basin(d,c3,'basinB',7.682,.471,-pi*.5)
    washroom(d,c3,'wc_W',5.534,y-.351)
    washroom(d,c3,'wc_E',7.093,y-.351)
    p=d.fixture(c3,'lavatory_screen')
    hh=z['L2']
    p.block(6.276,6.358,2.06,y-.011,hh,hh+2.157,'board')
    p.block(4.742,4.934,2.064,2.133,hh,hh+2.141,'board')
    p.block(6.01,6.657,2.064,2.133,hh,hh+2.141,'board')
    p.block(7.74,x-.012,2.064,2.133,hh,hh+2.141,'board')
    for xx in [4.934,7.687]:p.block(xx,xx+.047,2.149,3.18,hh+.09,hh+2.086,'wall')
    p.finish()
