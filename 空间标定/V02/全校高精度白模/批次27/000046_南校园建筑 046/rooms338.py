"""Modern office rooms in the two wings and the meeting range around the documented open court."""
from math import pi
from fabric import seq
from joinery import partition
from meeting338 import assemble as meeting_room
from courtyard338 import H,H0
from fittings import (desk,shelf,chair,table_mesh,discussion,wall_screen,projector,strip,folio,basin,
                     washroom,equipment,copier)

def office(d):
    # The through passage of the east wing opens into the court. Both office signs are visible on the main door.
    for label,y,side in [('party',2.608,1),('societies',-.57,-1)]:
        x0=6.649 if side==1 else 6.733
        partition(d,label,'L1',(x0,y),(11.828,y),[(9.14-(x0+11.828)/2,1.159,side,True)])
    partition(d,'documents','L1',(-8.816,2.178),(-6.649,2.178),[(.008,1.107,1,True)])
    for lv in ['B1','L1']:
        partition(d,'stair_returns',lv,(-8.884,1.146),(-8.884,7.07),t=.136)
    # This leaves a passage from both ends of the northwest stair onto an actual supporting floor.
    partition(d,'archive_door','B1',(-8.816,1.436),(-6.725,1.436),[(.019,1.098,1,False)])
    d.room('B1','stair','地下梯厅','circulation',[-11.836,-1.01,-6.725,1.37])
    r=d.room('B1','files','档案与防潮','archive',[-8.816,1.501,-6.725,7.07],[-7.751,1.436])
    for j,y in enumerate((3.484,5.691)):
        shelf(d,r,'archive.'+str(j),-8.501,y,pi/2,'archive',1.96,1.8)
    equipment(d,r,'humidity',-7.428,6.671)
    strip(d,r,'linear',-7.63,4.071,pi/2)
    p=d.fixture('B1.stair','service',(-10.634,-.629),pi,'equipment')
    p.center(0,0,H0,.962,.404,.1,'iron');p.center(0,0,H0+.1,1.022,.425,1.47,'zinc')
    for i in [-.231,.231]:
        p.center(i,-.221,H0+.173,.42,.026,1.289,'steel')
        p.center(i,-.247,H0+1.094,.311,.034,.178,'screen')
    p.finish()
    strip(d,'B1.stair','light',-8.063,.195)
    d.path('basement.to_files','B1',[(-7.727,.428,H0),(-7.751,1.272,H0),(-7.751,1.651,H0),(-7.727,2.578,H0),(-7.604,5.52,H0)],.233)
    # Interior gallery and two offices. Room positions are inferences, not a departmental directory.
    d.room('L1','pass','东门候厅','circulation',[6.725,-.485,11.122,2.516])
    d.room('L1','court','南向庭院','circulation',[-6.369,-5.197,6.369,1.535])
    strip(d,'L1.pass','porch',8.547,1.025)
    # Shallow wall benches and framed bulletin panels were observed in the oblique court record.
    for j,u in enumerate((7.626,)):
        p=d.fixture('L1.pass','bench'+str(j),(u,-.221))
        p.center(0,0,H+.398,1.399,.426,.058,'oak')
        for x in (-.591,.591):
            p.center(x,0,H,.073,.315,.398,'wood')
            p.center(x,-.173,H+.431,.041,.042,.376,'wood')
        p.center(0,-.19,H+.498,1.38,.046,.208,'wood');p.finish()
    p=d.fixture('L1.pass','notice',(7.543,2.5185),0,'equipment')
    p.center(0,0,H+1.129,1.521,.049,1.145,'oak')
    p.center(0,-.027,H+1.168,1.442,.011,1.058,'board')
    for i in range(4):
        p.center(-.518+i*.349,-.041,H+1.353,.258,.017,.377,'paper')
        p.center(-.518+i*.349,-.052,H+1.632,.192,.009,.026,'old')
    p.finish()
    north=d.room('L1','consult','民主党派办公室','office',[6.649,2.673,11.828,7.062],[9.14,2.608])
    for j,x in enumerate([8.427,10.417]):desk(d,north,'office'+str(j),x,6.393,kind='edit',w=1.648)
    shelf(d,north,'minutes',7.136,4.511,pi/2,'archive',2.443)
    shelf(d,north,'permanent',10.682,2.971,pi,'books',1.854,1.284)
    chair(d,north,'client',10.689,4.291,pi/2,False)
    strip(d,north,'suspended',9.37,4.596)
    d.path('east.office.north','L1',[(8.713,1.078,H),(9.14,1.078,H),(9.14,2.451,H),(9.14,2.854,H),(9.14,4.442,H)])
    south=d.room('L1','liaison','统战团体办公室','office',[6.725,-4.841,11.836,-.635],[9.14,-.57])
    desk(d,south,'workA',8.136,-4.142,pi,'edit',1.65)
    desk(d,south,'workB',10.418,-4.142,pi,'edit',1.66)
    copier(d,south,'print',11.211,-1.296,-pi/2)
    shelf(d,south,'folders',7.55,-.958,0,'archive',1.338,1.835)
    strip(d,south,'suspended',9.258,-2.696)
    d.path('east.office.south','L1',[(8.713,1.078,H),(9.14,1.078,H),(9.14,-.418,H),(9.14,-.797,H),(9.14,-2.437,H)])
    # North range, entirely behind the three-window central span.
    file=d.room('L1','reg','西北文档室','records',[-8.816,2.243,-6.649,7.062],[-7.7245,2.178])
    desk(d,file,'keeper',-7.557,6.447,kind='read',w=1.367)
    shelf(d,file,'records',-6.937,4.199,-pi/2,'archive',2.414)
    strip(d,file,'light',-7.718,4.494,pi/2)
    d.path('north.records','L1',[(-7.564,.513,H),(-7.7245,1.016,H),
        (-7.7245,2.015,H),(-7.7245,2.346,H),(-7.7245,4.74,H)],.236)
    meeting_room(d)
    # West wing office stays open to the return stair but has a distinct court door.
    west=d.room('L1','west','文献与综合事务','administration',[-11.836,-4.841,-6.725,1.146],[-6.369,.513])
    desk(d,west,'workA',-10.721,-4.108,pi,'read')
    desk(d,west,'workB',-8.636,-4.108,pi,'edit')
    shelf(d,west,'books',-7.049,-2.642,-pi/2,'books',2.798)
    shelf(d,west,'books2',-11.475,-2.163,pi/2,'archive',1.487,1.42)
    p=d.fixture(west,'reading',(-9.917,-1.457));table_mesh(p,H,1.694,.657)
    folio(p,.135,.011,H+.758,'book2');folio(p,-.248,-.081,H+.758,'book1');p.finish()
    chair(d,west,'reading_chair',-9.521,-.731,pi,False)
    strip(d,west,'strip',-9.163,-2.817)
    d.path('to_west_desk','L1',[(-7.933,.513,H),(-8.159,.513,H),(-8.159,-1.566,H)])
    # Low end rooms are reached from the court. Their presence and openings are legible;
    # functions are not labelled in a current source.
    r=d.room('L1','water','盥洗服务','washroom',[-11.836,-7.07,-9.112,-5.197],[-8.756,-6.323])
    washroom(d,r,'wc',-11.173,-5.592)
    basin(d,r,'basin',-10.116,-5.475,0)
    strip(d,r,'strip',-10.277,-6.317)
    r=d.room('L1','utility','后勤和设备','utilities',[9.112,-7.07,11.836,-5.197],[8.756,-6.323])
    # The east end utility light documented by 058 must remain unobstructed.
    p=d.fixture(r,'cabinet',(11.484,-6.185),-pi/2,'equipment')
    p.center(0,0,H,.829,.507,.077,'iron')
    p.chamfer(-.459,.459,-.293,.293,H+.077,H+1.058,.029,'zinc')
    p.center(0,0,H+1.058,.937,.597,.032,'steel')
    for x in (-.223,.223):
        p.center(x,-.302,H+.111,.413,.03,.901,'steel')
        p.center(x,-.329,H+.723,.226,.027,.124,'screen')
        for j in range(6):p.center(x,-.322,H+.214+.043*j,.307,.019,.014,'iron')
        p.center(x-.174,-.339,H+.491,.027,.031,.125,'iron')
    p.finish()
    shelf(d,r,'supplies',10.188,-5.526,0,'stock',1.496,1.317)
    strip(d,r,'strip',10.231,-6.187)
