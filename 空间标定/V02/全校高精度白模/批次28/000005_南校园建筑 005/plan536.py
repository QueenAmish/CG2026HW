"""Five distinct arrangements, with surveyed building-specific stair and window axes."""
from align536 import *
from kit536 import Kit,IN
from openings536 import wall,door,opening_record
import instruments536 as eq
rooms={}
front={}
D=X-T
# B1 has a central descent but no southern stair shaft. Recorded numbers 208 and 312
# refer to use and level only, not to a measured position in the building.
PLAN=[
 ('B1',1,[-D,-17.71,-9.1,-3.48],[
    ('01','测量器材库','store',-21.58),('02','仪器维护','workshop',-16.04),('03','小型设备间','equipment',-6.612)]),
 ('B1',1,[3.48,9.094,17.707,D],[
    ('04','电工准备','bench',5.317),('05','教具保管','store',10.925),('06','仪器准备间','workshop',20.327)]),
 ('B1',-1,[-D,-14.82,-6.186,6.195,17.711,D],[
    ('07','洁具间','wash',-16.112),('08','计量仪器','store',-7.92),('09','光电仪器准备','optics',-4.163),
    ('10','力学器材库','store',9.139),('11','配套设备间','equipment',21.346)]),
 ('L1',1,[-D,-17.71,-11.96,-3.48],[
    ('101','盥洗','wash',-19.414),('102','教案与资料','archive',-14.151),('103','教学管理','office',-5.244)]),
 ('L1',1,[3.48,9.09,17.71,D],[
    ('104','前厅值班','office',5.211),('105','大学物理示范','bench',10.897),('106','电学仪器','electronics',19.293)]),
 ('L1',-1,[-D,-14.827,-3.476],[
    ('107','机械振动','pendulum',-23.941),('108','经典力学','bench',-5.422)]),
 ('L1',-1,[3.476,17.71,D],[
    ('109','光与测量教室','heritage',5.252),('110','备课与教具','workshop',19.514)]),
 ('L2',1,[-D,-17.71,-9.10,-3.59,3.59,11.95,20.58,D],[
    ('201','盥洗','wash',-19.173),('202','实验教师室','office',-16.024),('203','光学备品','store',-5.079),
    ('204','教学研讨','seminar',-2.241),('205','光电检测','electronics',5.428),('206','光学实验','optics',13.619),
    ('207','仪器准备','workshop',24.19)]),
 ('L2',-1,[-D,-11.952,-3.476],[
    ('208','208 会议室','meeting',-13.498),('209','透镜与成像','optics',-5.128)]),
 ('L2',-1,[3.476,14.812,D],[
    ('210','物理演示','bench',5.071),('211','探究学习','seminar',16.331)]),
 ('L3',1,[-D,-17.711,-11.95,-3.586,3.586,9.101,17.712,23.307,D],[
    ('301','盥洗','wash',-19.354),('302','教具资料','archive',-13.631),('303','物理教研','office',-5.02),
    ('304','集体备课','seminar',2.121),('305','实验管理','office',5.112),('306','波动与声学','bench',10.896),
    ('307','演示准备','workshop',19.119),('308','器材间','smallstore',24.608)]),
 ('L3',-1,[-D,-14.833,-6.189,-3.476],[
    ('309','教学实验','electronics',-16.73),('310','电子测量','bench',-7.82),('311','辅助器具','smallstore',-4.804)]),
 ('L3',-1,[3.476,17.711,D],[
    ('312','312 学术会议室','auditorium',5.068),('313','课程讨论','office',20.30)]),
 ('ATT',-1,[-18.192,-11.954,-6.162],[
    ('41','西阁资料','attic',-16.305),('42','西阁教具','attic',-7.926)]),
 ('ATT',-1,[6.162,11.954,18.192],[
    ('43','东阁仪器','attic',7.822),('44','东阁陈列','attic',16.183)])]
def register(key,level,label,use,z,state='inferred',refs=None):
    assert key not in rooms
    rooms[key]=dict(id=key,name=label,level=level,use=use,state=state,display_floor_z_m=z,source_ids=refs or ['DESIGN'])
def split(level,side,left,right,code,label,use,x,first,last):
    z=LEVELS[level];key=level+'-'+code
    hi={'B1':FLOOR-.217,'L1':F2-.217,'L2':F3-.217,'L3':ATT-.217,'ATT':33.83}[level]
    y=1.521 if side>0 else -1.683
    t=.176
    p=('N'if side>0 else'S',y)
    yback=(Y-T)*side if level!='ATT'else -7.13
    width=1.089 if use=='smallstore'else 1.486 if use in ('meeting','auditorium','heritage','optics')else 1.303
    flat=2.507 if level=='B1'else 2.383 if level=='ATT'else 2.679
    arc=0. if level=='ATT'else .312
    name='room.'+key
    wall(name,p,left,right,z,hi,[(x,width,z,z+flat,arc)],t,True)
    door(key,p,x,width,z,z+flat,t,False,arc,2.176 if level=='ATT' else 2.271)
    opening_record(key,name,p,width,x,z,z+flat,t,'door',arc)
    front[key]=(x,y,side)
    k=Kit('crosswall.'+key,'wall',IN,refs=('HALL','DESIGN'))
    a,b=sorted([y,yback])
    if level!='ATT':
        if not first:k.box(left-.081,left+.081,a,b,z,hi,'plaster')
    else:
        # Partitions within the two raised attic lanterns follow their pitched tops.
        if not first:
            k.side([(-7.13,z),(y,z),(y,34.286),(-3.409,35.201),(-4.782,35.201),(-7.13,33.925)],left-.071,left+.071,'plaster')
        if first:k.box(left,left+.085,-3.356,y,z,33.832,'plaster')
        if last:k.box(right-.085,right,-3.356,y,z,33.832,'plaster')
        k.box(left,right,y,y+.176,33.83,34.344,'plaster')
    if k.v:k.finish()
    # Each doorway gets a plinth return, a frame stop and a small enamel designation block.
    sk=Kit('splay.'+key,'trim',IN,wall=p,refs=('HALL','DESIGN'))
    for l,r in [(left,x-.5*width-.04),(x+.5*width+.04,right)]:
        sk.box(l,r,-t-.018,-t,z,z+.128,'dado')
    sign=1 if x<.5*(left+right) else -1
    tag=x+sign*(width*.5+.289)
    sk.cub(tag,-t-.017,z+1.748,.427,.034,.139,'greenwall')
    sk.cub(tag,-t-.037,z+1.75,.278,.006,.018,'ivory')
    sk.finish()
    evidence=['DESIGN']
    if code in ('208','312'):evidence+=['L'+code]
    if use in ('bench','optics','electronics','heritage','workshop'):evidence+=['PHYS','LAB']
    register(key,level,label,use,z,'documented'if code in ('208','312')else'inferred',evidence)
    rooms[key].update(layout_state='inferred',fixture_state='inferred',clear_bounds_local_m=[left,right,y,yback])
    eq.place(key,use,left,right,y,yback,x,z)
def build():
    for row in PLAN:
        level,side,limits,names=row
        for i,(a,b)in enumerate(zip(limits,limits[1:])):
            split(level,side,a,b,*names[i],i==0,i==len(names)-1)
    for level,z in LEVELS.items():
        register(level+'-H',level,('长廊与双分楼梯'if level!='B1'else'半地下过厅和长廊'),'circulation',z)
        k=Kit('hall.piers.'+level,'wall',IN,refs=('HALL','DESIGN'))
        cap={'B1':FLOOR-.217,'L1':F2-.217,'L2':F3-.217,'L3':ATT-.217,'ATT':33.721}[level]
        for x in ([-3.586,3.586]if level!='ATT'else[-3.586,3.586]):
            for y in (-1.488,1.397):
                k.cub(x,y,(cap+z)/2,.308,.318,cap-z,'ivory.brick')
                k.cub(x,y,cap-.106,.414,.439,.212,'plaster')
        if level!='ATT':
            for x in (-23.36,-17.706,-11.978,-6.22,-3.624,3.624,6.22,11.978,17.706,23.36):
                k.cub(x,-.068,cap-.118,.216,2.912,.236,'plaster')
        else:
            for side in (-1.,1.):
                k.box(side*18.192,side*20.671,-1.621,-1.477,z,33.887,'plaster')
                k.box(side*20.482,side*20.671,-1.478,3.428,z,33.857,'plaster')
                k.box(side*3.476,side*6.162,-1.675,-1.478,z,33.882,'plaster')
            k.box(-20.671,20.671,3.428,3.58,z,33.589,'plaster')
        k.finish()
        eq.corridor(level,z,cap)
    # The two doors below the upper returns on the entrance level belong to small stores.
    for s in [-1,1]:
        key='L1-U'+('W'if s<0 else'E');left,right=sorted((1.631*s,3.476*s))
        xc=2.54*s;p=('S',-1.779)
        wall('room.'+key,p,left,right,FLOOR,F2-.217,[(xc,.928,FLOOR,FLOOR+2.983,0.)],.149,True)
        door(key,p,xc,.928,FLOOR,FLOOR+2.983,.149,False,0.,2.232)
        opening_record(key,'room.'+key,p,.928,xc,FLOOR,FLOOR+2.983,.149,'door',0.)
        k=Kit('under.return.'+str(s),'wall',IN,refs=('HALL','DESIGN'))
        k.box(left,right,-3.932,-3.764,FLOOR,FLOOR+2.66,'plaster')
        k.side([(-3.764,FLOOR+2.506),(-1.779,FLOOR+3.357),(-1.779,FLOOR+3.489),(-3.764,FLOOR+2.635)],left,right,'plaster')
        # Step away from transom at the door head, retaining the stair soffit as the finish.
        k.finish()
        register(key,'L1','梯下教具储物','store',FLOOR)
        front[key]=(xc,p[1],-1)
        eq.low_store(key,xc,-3.433,FLOOR)
    # Full-depth south cheeks separate the stair void from the two wings.
    for s in [-1.,1.]:
        k=Kit('stair.end.'+str(s),'wall',IN,refs=('HALL','DESIGN'))
        k.box(3.476*s,3.638*s,-Y+T,-1.683,FLOOR,31.449,'ivory.brick')
        k.side([(-Y+T,31.449),(-1.683,31.449),(-1.683,34.424),(-Y+T,31.668)],3.476*s,3.638*s,'ivory.brick')
        k.finish()
    # The opening in the north floor stops at the brick reveal.
    for s in [-1.,1.]:
        k=Kit('vestibule.wall.'+str(s),'wall',IN,refs=('HALL','DESIGN'))
        k.box(s*3.48,s*3.651,1.521,Y-T,B1,F2-.217,'ivory.brick')
        k.finish()
