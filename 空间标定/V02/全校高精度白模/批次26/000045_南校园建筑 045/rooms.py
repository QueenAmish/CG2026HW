"""Allocate first-storey public activity, western upper offices and eastern service rooms by room, in 346 local metres."""
from office import *
NAMES={
'L1-V':('访客接待','service','OCE25'),'L1-W':('综合业务','office','OCE'),'L1-C':('进修访学','office','OCE'),
'L1-A':('材料审核','office','OCE25'),'L1-Q':('等候交流','lounge','DESIGN'),'L1-F':('文件与用印','archive','DESIGN'),
'L1-B':('盥洗','washroom','DESIGN'),'L1-H':('一楼讲学厅候选','lecture','HALL21'),'L1-S':('楼梯与前廊','circulation','DESIGN'),
'L2-W':('工作会议','meeting','DESIGN'),'L2-C':('培训项目工作室','office','DESIGN'),'L2-A':('负责人办公室','office','DESIGN'),
'L2-R':('进修资料查阅','study','DESIGN'),'L2-V':('开放交流廊','lounge','DESIGN'),'L2-S':('中间楼梯','stair','DESIGN'),
'L3-D':('文件档案','archive','DESIGN'),'L3-E':('设备支持','technical','DESIGN'),'L3-S':('上层楼梯前室','circulation','DESIGN')}
def fixtures():
    t='L1-W'
    for i,x in enumerate([1.58,3.212,4.869]):
        desk('applications.'+str(i),t,x,1.565,0.)
        desk('projects.'+str(i),t,x,2.434,0.,theta=math.pi)
    case('backfiles',t,7.131,2.15,0.,3.03,-math.pi/2,5,files=True)
    case('westfiles',t,.543,4.97,0.,2.14,math.pi/2,2,files=True)
    for room,points in [('L1-C',[8.718,10.441]),('L1-A',[14.473,16.105]),('L2-C',[8.855,10.521,12.148])]:
        z=L2 if 'L2'in room else 0.
        for i,x in enumerate(points):desk('desk.'+str(i),room,x,1.694,z)
        case('shelf',room,points[0]+.36,3.529,z,2.601,0.,5,glass=True)
    waiting_desk('L1-V')
    bench('guests','L1-V',16.623,7.318,0.,theta=math.pi,num=4)
    bench('waiting.A','L1-Q',23.147,.546,0.,num=5)
    bench('waiting.B','L1-Q',23.147,3.582,0.,theta=math.pi,num=5)
    lowtable('journals','L1-Q',23.159,2.04,0.)
    case('ink','L1-F',23.02,-2.541,0.,4.328,math.pi,3,files=True)
    case('archive','L1-F',22.988,-.377,0.,4.516,0.,5)
    case('index','L1-F',19.45,-2.034,0.,1.359,math.pi/2,4)
    wc('L1-B')
    lecture('L1-H')
    conf('L2-W',3.653,2.934,L2,4.067,1.334,5,'meeting')
    case('reference','L2-W',.568,3.103,L2,3.185,math.pi/2,2)
    case('minute','L2-W',3.741,5.971,L2,4.818,0,2,files=True)
    desk('principal','L2-A',15.817,1.574,L2,width=1.880)
    case('briefs','L2-A',15.771,3.531,L2,2.247,0.,5,glass=True)
    k=piece('guest','L2-A');chair(k,15.73,2.591,math.pi);k.finish((0,0,L2))
    conf('L2-R',21.88,2.198,L2,3.812,1.102,4,'desk')
    case('library','L2-R',19.27,2.159,L2,3.281,math.pi/2,5,glass=True)
    bench('waiting.1','L2-V',10.191,7.344,L2,math.pi,5)
    bench('waiting.2','L2-V',16.41,7.344,L2,math.pi,5)
    case('catalogue','L2-V',13.30,7.617,L2,2.611,0.,2)
    case('archive','L3-D',19.483,2.194,L3,3.318,math.pi/2,5)
    case('low','L3-D',21.311,.665,L3,2.801,math.pi,2,files=True)
    case('recent','L3-D',20.692,3.707,L3,1.66,0.,5,files=True)
    lowtable('inspection','L3-D',20.935,2.196,L3,1.319,.804)
    electrical('L3-E')
    desk('maintenance','L3-E',25.735,1.393,L3,0.,1.43)
def hung(name,room,ceiling,x,y):
    k=piece(name,room,'equipment',('DESIGN',))
    k.cub(0,0,-.023,1.2,.274,.046,'panel')
    k.cub(0,0,-.063,1.226,.286,.039,'nickel')
    for t in [-.064,.064]:k.tube((-.545,t,-.098),(.545,t,-.098),.024,'light',10)
    for t in [-.573,.573]:k.cub(t,0,-.099,.056,.262,.041,'panel')
    k.finish((x,y,ceiling))
def lights():
    for suite,h,items in [('L1',3.43,[('W',[(x,y)for x in [1.99,5.241]for y in [1.941,4.722]]),
      ('C',[(10.26,2.22)]),('A',[(15.791,2.236)]),('V',[(10.802,5.93),(15.531,5.93)]),('Q',[(23.01,2.63)]),
      ('B',[(27.04,-1.52)]),('F',[(22.64,-1.34)]),('H',[(x,y)for x in [20.77,23.84,27.08,29.35]for y in [8.59,11.69]]),
      ('S',[(20.86,5.37),(25.18,5.37),(28.762,5.647)])]),('L2',6.75,[('W',[(2.348,3.065),(5.203,3.065)]),
      ('C',[(9.387,2.043),(12.598,2.043)]),('A',[(16.627,2.16)]),('R',[(21.505,2.63),(24.571,2.63)]),
      ('V',[(10.58,5.819),(15.445,5.819)]),('S',[(20.86,5.344),(25.18,5.344),(28.762,5.647)])]),
      ('L3',9.70,[('E',[(25.36,2.247)]),('D',[(21.236,2.24)]),('S',[(21.918,5.337),(25.758,5.337),(28.75,5.611),(28.72,1.60)])])]:
        for r,loc in items:
            for i,(x,y) in enumerate(loc,1):hung('lamp.%d'%i,suite+'-'+r,h,x,y)
    for level,z in [('L1',0.),('L2',L2)]:
        k=piece('landing.lamp',level+'-S','equipment',('DESIGN',))
        k.box(30.335,30.454,.847,1.791,z+3.815,z+3.954,'steel')
        k.box(30.302,30.335,.913,1.726,z+3.83,z+3.925,'light')
        k.finish()
def build():fixtures();lights()

def details():
    from cad import labels
    # Individual, non-numbered notice case in the reception hall, anchored on the actual solid partition.
    k=piece('notices','L1-V','equipment')
    k.box(8.178,10.956,4.0,4.102,1.093,2.209,'case')
    k.box(8.211,10.921,4.102,4.128,1.125,2.177,'fabric')
    for i in range(5):
        p=8.565+i*.504
        k.cub(p,4.134,1.614,.398,.012,.604,'canvas')
        k.cub(p,4.142,1.807,.306,.004,.029,'enamel')
        for j in range(7):k.cub(p-.006,4.141,1.735-.05*j,.223+.043*(j%2),.004,.008,'pipe')
    k.finish()
    k=piece('form_rack','L1-Q','furniture')
    for x in [25.506,26.068]:
        k.cub(x,3.371,.033,.091,.521,.066,'steel')
        k.bar((x,3.371,.061),(x,3.651,1.28),.029,.035,'nickel')
    for i in range(3):
        y=3.292+.092*i;z=.232+.355*i
        k.cub(25.787,y+.061,z,.597,.225,.033,'steel')
        k.cub(25.787,y-.051,z+.069,.584,.024,.133,'enamel')
        for j in (-.134,.134):k.cub(25.787+j,y+.061,z+.146,.252,.07,.268,'trim')
    k.finish()
    k=piece('display','L2-W','equipment')
    k.box(.30,.37,2.759,3.994,L2+1.11,L2+2.190,'ink')
    k.box(.37,.382,2.801,3.947,L2+1.175,L2+2.135,'display')
    k.finish()
    for r,z,h in [('L1',L1,3.43),('L2',L2,3.13),('L3',L3,2.76)]:
        k=piece('level_marker',r+'-S','equipment')
        k.cub(27.00,4.873,z+1.623,.162,.032,.38,'enamel')
        k.box(26.927,27.073,4.889,4.894,z+1.465,z+1.499,'trim')
        k.finish()
        labels('marker.'+r,[(r[-1],27.0,.032,z+1.66,.113,.212,.004,'chalk',1)],('N',4.857),IN,r+'-S')
        k=piece('hall_light',r+'-S','equipment')
        y=6.615 if r=='L1'else 6.4
        k.cub(26.727,y-.064,z+2.417,.62,.129,.211,'panel')
        k.cub(26.727,y-.137,z+2.417,.568,.019,.168,'safety')
        k.finish()
        if r=='L3':continue
        k=Kit('landing.guard.'+r,'handrail',IN,refs=('DESIGN',))
        k.rod([(30.466,1.061,z+2.18),(30.492,1.061,z+2.18),(30.492,3.636,z+2.18),(30.466,3.636,z+2.18)],.018,'joinery')
        k.rod([(30.466,1.061,z+2.685),(30.492,1.061,z+2.685),(30.492,3.636,z+2.685),(30.466,3.636,z+2.685)],.021,'joinery')
        for j in range(20):k.tube((30.492,1.061+j*.135,z+2.18),(30.492,1.061+j*.135,z+2.685),.008,'joinery',8)
        if r=='L2':
            k.rod([(27.447,.30,z+2.672),(27.447,.399,z+2.672),(29.683,.399,z+2.672),(29.683,.30,z+2.672)],.019,'steel')
        k.finish()

