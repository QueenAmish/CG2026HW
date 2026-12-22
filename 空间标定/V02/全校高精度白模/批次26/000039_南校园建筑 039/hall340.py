"""The lecture theatre has a recessed entrance, a west secondary access and a north aisle."""
from math import pi,cos,sin
from joinery import partition
from fittings import (desk,chair,chair_mesh,shelf,equipment,strip,folio,
                 sample_table,washroom,basin,discussion,wall_screen,projector,copier)

def hall(d):
    z=d.z['L1']
    r=d.room('L1','hall','讲学厅','lecture',[-4.622,-1.528,8.066,3.366],[3.559,-1.872])
    d.rooms[r]['boundary_local']=[[-4.622,-3.366],[-1.463,-3.366],[-1.463,-1.528],[8.066,-1.528],[8.066,3.366],[-4.622,3.366]]
    # 2+2 seating on each side of the aisle, split by the entrance cross-aisle.
    rows=[-1.41,-.457,.496,1.449,2.402,4.761,5.714,6.667,7.62]
    for i,x in enumerate(rows):
        for j,y in enumerate([-.935,-.21,1.574,2.3]):
            p=d.fixture(r,f'chair.{i+1:02d}.{j+1}',(x,y),pi/2)
            chair_mesh(p,z,False,'linen')
            p.rod((.242,.139,z+.683),(.242,.398,z+.697),.015,'iron')
            p.rod((.244,.31,z+.703),(-.126,.31,z+.703),.016,'iron')
            p.chamfer(-.154,.281,.222,.461,z+.712,z+.746,.017,'oak')
            p.center(.227,-.243,z+.772,.028,.012,.044,'brass')
            if (i+2*j)%5==0:folio(p,-.036,.341,z+.746,'book2',.17,.206,.017)
            p.finish()
    d.model['lecture_seats']=dict(count=36,state='inferred',source='USE DESIGN',notes='两区各排 2+2，九排，南门横穿通道独立。')
    p=d.fixture(r,'dais',role='equipment');p.walk='both'
    p.chamfer(-4.598,-2.635,-3.131,1.368,z,z+.119,.047,'wood')
    # Distinct physical board edges and an additional non-slip lip on the aisle.
    for j in range(14):
        x0=-4.598+1.963*j/14
        p.block(x0,x0+1.963/14,-3.13,1.366,z+.119,z+.158,'oak' if j%3 else 'maple')
    p.block(-2.685,-2.649,-3.088,1.321,z+.158,z+.16,'brass')
    p.finish()
    p=d.fixture(r,'lectern',(-3.277,-1.772),0,'equipment')
    zz=z+.158
    p.chamfer(-.321,.318,-.434,.438,zz,zz+.063,.029,'wood')
    p.center(-.021,0,zz+.063,.42,.668,.824,'oak')
    p.center(.194,0,zz+.122,.038,.574,.688,'wood')
    p.rod((.211,0,zz+.487),(.231,0,zz+.487),.143,'brass',24)
    p.slab(-.341,.31,-.438,.438,lambda u,v:zz+.945+.123*u,lambda u,v:zz+1.011+.123*u,'oak')
    for j,s in enumerate((-1,1)):
        p.rod((.177,s*.29,zz+1.017),(.172,s*.17,zz+1.266),.011,'dark')
        p.rod((.172,s*.17,zz+1.266),(.027,s*.141,zz+1.314),.014,'iron')
        p.rod((.027,s*.141,zz+1.314),(-.042,s*.137,zz+1.331),.024,'dark')
    p.slab(-.126,.13,-.148,.148,lambda u,v:zz+1.011+.123*u,lambda u,v:zz+1.023+.123*u,'paper')
    p.finish()
    # Opaque roller screen installed on the short west wall, plus live broadcast equipment.
    p=d.fixture(r,'screen',(-4.5915,-.485),pi/2,'equipment')
    p.block(-1.548,1.548,-.092,-.061,z+1.023,z+2.789,'dark')
    p.block(-1.508,1.508,-.104,-.092,z+1.056,z+2.742,'board')
    for xx in (-1.313,1.313):p.center(xx,-.017,z+1.115,.064,.095,1.671,'iron')
    p.rod((-1.607,-.085,z+2.817),(1.607,-.085,z+2.817),.061,'iron',12)
    p.rod((-1.566,-.09,z+1.028),(1.566,-.09,z+1.028),.022,'wood',10)
    p.finish()
    projector(d,r,'projection',-.647,-.62,-pi*.5)
    p=d.fixture(r,'stream',role='equipment')
    p.block(7.821,8.053,.488,.877,z+2.21,z+2.242,'iron')
    p.block(8.012,8.056,.521,.85,z+2.047,z+2.228,'zinc')
    p.rod((7.918,.689,z+2.242),(7.918,.689,z+2.338),.116,'iron',14)
    p.chamfer(7.801,8.028,.571,.807,z+2.328,z+2.535,.057,'dark')
    p.rod((7.825,.689,z+2.434),(7.777,.689,z+2.434),.077,'iron',16)
    p.rod((7.777,.689,z+2.434),(7.764,.689,z+2.434),.051,'glazing',16)
    p.finish()
    for i,v in enumerate([-2.495,1.363]):
        p=d.fixture(r,'audio'+str(i),(-4.4785,v),pi/2,'equipment')
        p.center(0,.116,z+2.375,.156,.055,.254,'iron')
        p.chamfer(-.128,.128,-.15,.096,z+2.201,z+2.666,.014,'dark')
        for h,radius in [(2.338,.101),(2.562,.067)]:
            p.rod((0,-.149,z+h),(0,-.172,z+h),radius,'iron',16)
            p.rod((0,-.172,z+h),(0,-.184,z+h),radius*.374,'flint',12)
        p.finish()
    for i,x in enumerate([-3.228,1.566,4.576,6.945]):
        for j,v in enumerate((-.624,2.35)):strip(d,r,f'strip.{i}.{j}',x,v)
    d.path('lecture.to.dais','L1',[(3.559,.685,z),(-2.445,.685,z),(-2.793,.685,zz),(-3.625,.685,zz),(-4.149,.333,zz),(-4.149,-1.766,zz)],.235)
    d.path('lecture.to.back','L1',[(3.559,.685,z),(7.453,.685,z)])
    d.path('lecture.to.west','L1',[(3.559,.685,z),(-2.247,.685,z),(-2.247,2.283,z),(-3.127,2.283,z)])

def lecture(d):
    hall(d)
    for lv in d.z:
        strip(d,lv+'.stairs','light',-6.694,2.432)
    left=-4.622;right=8.066
    for lv in ['B1','L2']:
        z=d.z[lv];air=1.091
        if lv=='B1':
            doors=[(-3.379,1.151,False),(.383,1.297,True),(3.991,1.176,False),(6.808,1.089,False)]
            splits=[-1.775,2.363,5.52]
        else:
            doors=[(-3.103,1.162,True),(1.695,1.301,True),(6.775,1.144,True)]
            splits=[-1.133,4.437]
        partition(d,'gallery',lv,(left,air),(right,air),[(u-(left+right)/2,w,-1,g)for u,w,g in doors])
        for j,u in enumerate(splits):partition(d,'room.'+str(j),lv,(u,-3.366),(u,air-.065))
        for j,(l,r) in enumerate(zip([left]+[v+.065 for v in splits],[v-.065 for v in splits]+[right])):
            u=doors[j][0]
            title,kind=([('文献与档案','archive'),('会务设备收纳','storage'),('除湿与维保','utilities'),('盥洗间','washroom')]
               if lv=='B1' else [('历史人类学资料','research'),('研讨室','meeting'),('访学资料编录','office')])[j]
            rid=d.room(lv,str(j+1),title,kind,[l,-3.366,r,air-.065],[u,air])
            d.path('visit.'+rid,lv,[(-6.598,2.283,z),(u,2.283,z),(u,1.547,z),(u,.56,z),(u,-.037,z)],.24)
            strip(d,rid,'room_light',(l+r)/2,-1.063)
            if lv=='B1':
                if j==0:
                    shelf(d,rid,'doc1',-4.321,-1.257,pi/2,'archive',3.127)
                    shelf(d,rid,'doc2',-2.193,-1.253,-pi/2,'archive',3.137)
                elif j==1:
                    shelf(d,rid,'cases',1.981,-1.246,-pi/2,'stock',3.671)
                    for i,q in enumerate([-2.445,-1.589,-.771]):chair(d,rid,'spare'+str(i),-.912,q,0,False)
                elif j==2:
                    equipment(d,rid,'climate',3.427,-3.006,pi);equipment(d,rid,'power',4.706,-3.006,pi)
                    shelf(d,rid,'service',2.824,-.669,pi/2,'stock',1.877,1.371)
                else:
                    basin(d,rid,'sink',7.792,-.596,-pi*.5)
                    washroom(d,rid,'toilet',6.523,-3.004,pi)
                    pp=d.fixture(rid,'panel')
                    pp.block(7.055,7.118,-3.341,-1.737,z,z+2.033,'board')
                    pp.finish()
            elif j==0:
                desk(d,rid,'study',-3.703,-2.786,pi,'read')
                shelf(d,rid,'periodicals',-1.539,-1.584,-pi/2,'books',2.83)
                shelf(d,rid,'notes',-4.286,-.711,pi/2,'archive',1.555,1.216)
            elif j==1:
                discussion(d,rid,'discussion',1.467,-1.667,3.357,4)
                shelf(d,rid,'bookcase',4.025,-1.377,-pi/2,'books',2.613,1.389)
            else:
                desk(d,rid,'catalog',5.902,-2.695,pi,'edit')
                copier(d,rid,'copy',7.52,-1.367,-pi/2)
                shelf(d,rid,'records',4.885,-.617,pi/2,'archive',2.28)
        for j,x in enumerate([-3.506,-.053,3.286,6.594]):strip(d,lv+'.stairs','hall_light'+str(j),x,2.24)
