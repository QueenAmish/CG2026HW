"""Historical office and teaching ranges of 537. Explicit per-floor, evidence-led room lists."""
from fabric537 import *
import bpy
from wall537 import stone_letters
from present537 import *
from roof537 import high
from fittings import washroom,basin,task_light
# No corridor partitions shared as a complete floor. Entries list exact doors,
# calibrated room boundaries and the role of each individually furnished space.
north={
'B1':[(-22.699,-16.43,-19.55,'coils','线圈及仪表库','store'),(-16.43,-13.081,-14.846,'plant','设备值守','service'),
 (-9.371,-1.685,-5.861,'archives','教学档案库','archive'),(-1.685,3.913,1.228,'dark','暗室准备','optics'),
 (3.913,9.371,6.54,'tools','机电维修','service'),(13.081,16.44,14.71,'store','电气器材','store'),
 (16.44,22.699,19.721,'register','实验领用登记','desk')],
'L1':[(-22.699,-16.43,-19.725,'101','101 教学事务办公室','office'),
 (-16.43,-13.081,-14.771,'stamp','资料阅览','desk'),(-9.371,-3.851,-6.66,'student','学生事务','office'),
 (-3.851,3.851,0,'hall','十友堂门厅','lobby'),(3.851,9.371,5.483,'109','109 研究生事务','office'),
 (13.081,16.44,14.72,'records','研究生档案','store'),(16.44,22.699,19.214,'reception','院务接待','office')],
'L2':[(-22.699,-13.081,-18.323,'physics','实验教学备课','lab'),
 (-9.371,-3.896,-7.481,'photon','光子学教研','office'),
 (-3.896,3.896,.165,'library','期刊与研读','library'),
 (3.896,9.371,6.185,'matter','凝聚态教研','office'),
 (13.081,16.41,14.728,'file','课程资料','archive'),(16.41,22.699,19.355,'graduate','研究生研修','office')],
'L3':[(-22.699,-16.445,-20.053,'speaker','报告人准备','desk'),
 (-16.445,-13.081,-14.74,'AV','音像控制准备','service'),(-9.371,-1.727,-5.454,'small','小班课堂','tutorial'),
 (-1.727,3.974,1.556,'seminar','理论讨论','office'),(3.974,9.371,6.565,'visiting','访问交流','desk'),
 (13.081,22.699,16.883,'institute','学术研修','library')]}
south={
'B1':[(-22.699,-16.452,-19.911,'old','旧仪器架库','store'),(-16.452,-11.477,-14.971,'reserve','测量准备','service'),
 (-11.477,-5.114,-8.341,'boards','电学教具','store'),(-5.114,1.811,-1.484,'paper','过刊保管','archive'),
 (1.811,8.42,4.114,'service','仪器整修','service'),(8.42,16.452,11.354,'stock','耗材库','store'),
 (16.452,22.699,19.002,'facilities','设备机房','service')],
'L1':[(-22.699,-16.452,-20.16,'career','教学交流','office'),
 (-16.452,-11.477,-14.628,'wash','盥洗间','washroom'),
 (-11.477,-1.425,-6.033,'107','107 会议室','meeting'),
 (-1.425,5.041,1.834,'staff','行政办公','office'),(5.041,11.483,8.225,'printing','档案与复制','print'),
 (11.483,16.452,13.86,'news','学院编辑室','desk'),(16.452,22.699,19.421,'exchange','外事联络','office')],
'L2':[(-22.699,-16.452,-19.642,'prep','光学实验准备','service'),
 (-16.452,-8.411,-13.114,'optical','光学实验室','optics'),(-8.411,1.908,-5.626,'electronics','电学演示室','lab'),
 (1.908,11.483,6.417,'theory','理论物理教研','library'),(11.483,16.452,13.8,'wash','盥洗间','washroom'),
 (16.452,22.699,19.62,'calibration','仪表计量','optics')],
'L3':[(-22.699,-16.452,-19.451,'library','文献阅读','library'),
 (-16.452,-9.522,-13.794,'quiet','教员休息','office'),(-9.522,9.522,7.368,'300','300 学术报告厅','lecture'),
 (9.522,16.452,13.778,'seminar2','研讨与备课','office'),(16.452,22.699,19.741,'class','课程辅导','tutorial')]}
def signs(d,r,x,y,s,title,source):
    z=d.z[r.split('.')[0]]
    p=d.piece(r+'.sign','nameplate','in',source,at=(x,y),ang=0 if s>0 else pi)
    p.center(0,-.019,z+1.509,.641,.042,.192,'red')
    p.center(0,-.043,z+1.518,.623,.009,.174,'cream')
    stone_letters(p,title,0,-.048,z+1.592,min(.081,.537/len(title)),'ink')
    p.finish()
def corridor(d,lv):
    z=d.z[lv];t=d.ceiling[lv]
    r=d.room(lv,'hallway','东西向长廊与两座梯厅','circulation',[-22.699,-1.296,22.699,1.296])
    d.path(lv+'.corridor',lv,[(-21.633,0,z),(-STAIR,0,z),(0,0,z),(STAIR,0,z),(21.671,0,z)],.428)
    # White transverse downstand beams and shaded lamps follow the college corridor record.
    for j,x in enumerate([-20.97,-17.84,-13.561,-8.812,-4.361,0,4.361,8.812,13.561,17.84,20.97]):
        p=d.piece(r+f'.beam.{j}','girder','in','DETAIL DESIGN',level=lv)
        p.block(x-.108,x+.108,-1.341,1.341,t-.239,t+.004,'ceiling');p.finish()
    for j,x in enumerate([-19.054,-15.931,-11.203,-6.484,-2.183,2.183,6.484,11.203,15.931,19.054]):
        strip(d,r,'lamp'+str(j),x,0)
    # The photo shows a dark timber dado, shoulder rail, repeating sconces and framed prints.
    for s,items in [(1,north[lv]),(-1,south[lv])]:
        p=d.piece(f'{lv}.wainscot.{s}','trim','in','DETAIL DESIGN',level=lv)
        for j,(a,b,x,tag,name,use) in enumerate(items):
            if use=='lobby':continue
            windows=[(x-.673,x+.673)]
            if use=='meeting':windows=[(x-1.01,x+1.01)]
            if use=='lecture':windows=[(-8.128,-6.609),(6.609,8.128)]
            extents=[(a,b)]
            for l,r1 in windows:
                extents=[(u1,v1)for u,v in extents for u1,v1 in ((u,l),(r1,v))if u1+.012<v1 and u1>=u and v1<=v]
            for u,v in extents:
                p.center((u+v)/2,s*1.289,z+.094,v-u,.027,1.026,'skirt')
                p.center((u+v)/2,s*1.279,z+1.113,v-u,.044,.051,'wood')
                if v-u<1.846:continue
                t0=(u+v)/2
                p.center(t0,s*1.286,z+2.321,.228,.038,.182,'bronze')
                p.center(t0,s*1.235,z+2.343,.262,.08,.141,'light')
                p.center(t0,s*1.211,z+2.384,.279,.081,.067,'brass')
                side=1 if t0>x else -1
                if abs(t0-x)>1.67:
                    p.center(t0,s*1.28,z+1.364,.536,.052,.737,'oak')
                    p.center(t0,s*1.249,z+1.39,.502,.018,.686,'paper')
                    for m0 in range(5):
                        p.center(t0,s*1.239,z+1.437+.052*m0,.339,.004,.006,'iron')
                    p.center(t0,s*1.238,z+1.753,.363,.006,.253,'book2' if j%2 else 'book1')
        p.finish()
def meeting_entry(d,fr,lv,a,b,x):
    z=d.z[lv];h=2.379;r=.897;top=z+h+.955
    p=d.piece(lv+'.wall.107','partition','in','ROOM107 DESIGN',at=fr[0],ang=fr[1],level=lv)
    jamb_panel(p,a,b,0,W,z,d.ceiling[lv],[(x-r,x+r,z,top)],'cream')
    angle=seq(pi,0,32)
    for u,v in zip(angle,angle[1:]):
        def pt(t,dr=0):return (x+(r+dr)*cos(t),z+h+(r+dr)*sin(t))
        p.extrude([pt(u),pt(v),(pt(v)[0],top),(pt(u)[0],top)],0,W,'cream','xz')
        p.extrude([pt(u,.018),pt(v,.018),pt(v,-.052),pt(u,-.052)],-.023,W+.023,'pale','xz')
        p.extrude([(x,z+h),pt(u,-.05),pt(v,-.05)],.067,.079,'glazing','xz')
        p.extrude([pt(u,-.402),pt(v,-.402),pt(v,-.436),pt(u,-.436)],.036,.091,'pale','xz')
    for u in seq(.123,pi-.123,6):
        p.beam((x,.063,z+h), (x+.862*cos(u),.063,z+h+.862*sin(u)),.039,.033,'cream')
    p.finish()
    door(d,'L1.door.107',*fr,x,z,2*r,h,W,1,True,False,lv,'cream',False,False,source='ROOM107 DESIGN')
def furniture(d,r,kind,a,b,s,lv,doorx):
    x=(a+b)/2;z=d.z[lv];width=b-a
    angle=0 if s>0 else pi
    # Setbacks depend on the actual shoulders of this building, and on each desk span.
    wall=(S-T-.009 if max(abs(a),abs(b))>M else Y-T-.009)
    back=s*(wall-.611)
    if kind=='meeting':conference(d,r);return
    if kind=='lecture':lecture(d,r);return
    if kind=='lobby':
        # The historical tablet is on a clear side of the entrance bay.
        from wall537 import stone_letters
        p=d.fixture(r,'commemoration',(-3.726,4.016),pi/2,'equipment');p.source='DETAIL HIST DESIGN'
        p.center(0,0,z+.914,2.266,.105,1.138,'wood')
        p.center(0,-.057,z+.937,2.206,.018,1.092,'red')
        for n,ch in enumerate('十友堂記'):
            stone_letters(p,ch,.869,-.067,z+1.878-.194*n,.148,'gold')
        # Entry plaques follow the photo's title and vertical typesetting. The
        # abbreviated text below is an editorial rendering of the college history.
        summary=['民國十八年','嶺南大學','農學院落成','校友林護','蔡昌李煜堂','李星衢','馬應彪','梅彩迺','黃世煦','黎拾義','鄒敏初','鄒殿邦','各捐萬元','爰名十友堂','一九五二年','中山大學','遷入康樂園','物理學科','居此研習']
        for k,col in enumerate(summary):
            for l,ch in enumerate(col):
                stone_letters(p,ch,.639-k*.089,-.067,z+1.895-l*.142,.061,'gold')
        for zz in (.985,1.987):p.center(0,-.069,z+zz,2.068,.006,.011,'gold')
        p.finish()
        shelf(d,r,'publications',3.506,4.412,-pi/2,'books',2.846,1.283)
        strip(d,r,'overhead',0,4.597,pi/2)
        return
    if kind in ('office','desk','print'):
        if width>5.28:
            desk(d,r,'A',x-1.158,back,angle,'edit',1.747)
            desk(d,r,'B',x+1.158,back,angle,'read',1.689)
        else:desk(d,r,'desk',x,back,angle,'edit',1.621)
        if width>4.05:
            left=doorx>x or x>13
            u=a+.401 if left else b-.401
            if kind=='print':copier(d,r,'print',u,3.318*s,pi/2 if left else -pi/2)
            else:shelf(d,r,'files',u,3.511*s,pi/2 if left else -pi/2,'archive',1.975,1.381)
    elif kind in ('service','store','archive'):
        if kind!='service':
            for k,u in enumerate([x-.598,x+.598] if width<4.2 else [x-width*.286,x,x+width*.286]):
                shelf(d,r,'rack'+str(k),u,s*(wall-.497),angle,'archive',min(1.482,width*.259),1.827)
        else:
            for i,xx in enumerate([x-.919,x+.919]if width>=4.6 else [x]):
                equipment(d,r,'rack'+str(i),xx,s*(wall-.537),angle)
        if width>4.72:
            side=-1 if doorx>x else 1
            sample_table(d,r,'check',x+side*width*.246,s*3.692,angle,True)
    elif kind in ('optics','lab'):
        for j,xx in enumerate([x-1.488,x+1.488]if width>6.25 else [x]):
            bench(d,r,'optics'+str(j),xx,back,angle)
            seat(d,r,'observer'+str(j),xx,s*(wall-1.543),angle)
        u=x+(1 if doorx<x else -1)*width*.26
        desk(d,r,'logger',u,s*2.072,angle+pi,'edit',1.554)
    elif kind=='library':
        for j,u in enumerate((a+.381,b-.381)):
            shelf(d,r,'books'+str(j),u,s*4.149,pi/2 if j==0 else -pi/2,'books',2.884,1.977)
        sample_table(d,r,'reading',x,s*4.44,angle)
        for j,xx in enumerate([x-.596,x+.596]):
            seat(d,r,'seat'+str(j),xx,s*3.608,angle)
    elif kind=='tutorial':
        for j,y in enumerate([3.396,4.897]):
            for k,xx in enumerate([x-1.089,x+1.089]):
                p=d.fixture(r,f'pupil.{j}.{k}',(xx,s*y),angle)
                table_mesh(p,z,1.672,.576);folio(p,.285,0,z+.758,'book1');p.finish()
                for m in [-1,1]:seat(d,r,f'seat.{j}.{k}.{m}',xx+m*.412,s*(y-.615),angle)
        p=d.fixture(r,'blackboard',(x,s*(wall-.044)),angle,'equipment')
        p.center(0,0,z+.88,3.987,.089,1.381,'wood')
        p.center(0,-.049,z+.931,3.89,.017,1.287,'green')
        p.center(0,-.079,z+.886,3.969,.124,.043,'steel')
        p.finish()
    elif kind=='washroom':
        washroom(d,r,'wc',x-.813,back,angle)
        basin(d,r,'basin',x+.857,s*(wall-.278),angle)
    strip(d,r,'lamp',x,s*3.825)
def row(d,lv,s,program):
    z=d.z[lv];t=d.ceiling[lv]
    for j,(a,b,x,tag,name,kind) in enumerate(program):
        core=abs((a+b)/2)<M
        key=f'{lv}.{tag}';y=s*LIP
        lo=a+W/2 if j and abs(a-program[j-1][1])<1.e-5 else a
        hi=b-W/2 if j+1<len(program) and abs(b-program[j+1][0])<1.e-5 else b
        if hi!=b:
            out=Y-T if abs(b)<M-T else S-T
            partition(d,tag+'.divider',lv,(b,s*(LIP+W/2)),(b,s*out),t=W)
        width=hi-lo;ds=[x] if kind!='lecture' else [-7.368,7.368]
        if kind=='meeting':
            # Reverse U to put the door on the corridor face, opening into the hall.
            meeting_entry(d,((0,-LIP+W/2),pi),lv,-b,-a,-x)
        elif kind!='lobby':
            partition(d,tag+'.corridor',lv,(a,y),(b,y),
                 [(v-(a+b)/2,1.119 if kind!='lecture' else 1.319,s,True) for v in ds],t=W)
        outer=(Y if core else S)-T-.009
        room=d.room(lv,tag,name,kind if kind!='lobby' else 'circulation',[lo,min(s*outer,s*(LIP+W/2)),hi,
                     max(s*outer,s*(LIP+W/2))],[x,y] if kind!='lobby' else [0,Y])
        furniture(d,room,kind,lo,hi,s,lv,x)
        src='ROOM107 CONF DESIGN' if tag=='107' else 'ROOM300 COUNCIL DESIGN' if tag=='300' else 'USE DESIGN'
        if kind!='lobby':
            side=1 if x<=(a+b)/2 else -1
            if kind=='lecture':side=1
            signs(d,room,x+side*(1.407 if kind=='meeting' else 1.011),s*(LIP-W*.5),s,name,src)
        for i,v in enumerate(ds):
            if kind!='lobby':
                d.path(key+'.access.'+str(i),lv,[(v,0,z),(v,s*1.134,z),(v,s*1.608,z),
                    (v,s*1.96,z),(v,s*2.356,z)],.232)
def loft(d):
    # All low roof slopes are storage margins. The main circulation track stays by the ridge.
    z=A
    d.room('ATT','access','双梯之间的检修廊','circulation',[-13.11,-1.42,13.11,1.529])
    d.path('ATT.walk','ATT',[(-12.131,0,z),(0,0,z),(12.131,0,z)],.267)
    for s in (-1,1):
        # Storage rooms under the hips have a real entrance from the ridge aisle.
        x=s*13.31
        p=d.piece('loft.gable.'+str(s),'partition','in','DESIGN HIST',level='ATT')
        for a,b in [(-6.072,-.591),(.591,6.072),(-.591,.591)]:
            ys=seq(a,b,max(3,int((b-a)/.188)))
            for u,v in zip(ys,ys[1:]):
                p.slab(x-.073,x+.073,u,v,z+(2.263 if a==-.591 else 0),
                    lambda x,y:high(x,y)-.113,'wood')
        p.finish()
        door(d,'loft.door.'+str(s),(x+.073,0),pi/2,0,z,1.182,2.263,.146,side=-s,level='ATT',wood='wood',glazed=False)
        rid=d.room('ATT','west' if s<0 else 'east','西檐检修库' if s<0 else '东檐检修库','maintenance',
                   [min(x,s*21.74),-4.186,max(x,s*21.74),4.186],[x,0])
        for j in (-1,1):
            shelf(d,rid,'low.'+str(j),s*17.531,2.11*j,0 if j==1 else pi,'stock',3.914,1.221)
        d.path('attic.store.'+str(s),'ATT',[(s*12.131,0,z),(s*13.148,0,z),(s*13.567,0,z),(s*17.083,0,z)])
    for x in (-7.134,-2.408,2.408,7.134):
        p=d.piece('loft.frame.'+str(x),'truss','in','DESIGN HIST')
        p.block(x-.068,x+.068,-2.939,2.939,31.064,31.228,'wood')
        for s in [-1,1]:
            p.center(x,s*2.758,z,.177,.177,2.262,'wood')
            p.beam((x,s*2.753,30.52),(x,s*1.964,31.158),.116,.109,'wood')
            r=seq(0,2.759,7)
            for u,v in zip(r,r[1:]):
                p.slab(x-.081,x+.081,*sorted([u*s,v*s]),lambda x,y:high(x,y)-.248,
                        lambda x,y:high(x,y)-.113,'wood')
            p.center(x,s*2.758,31.173,.163,.168,high(x,s*2.758)-31.398,'wood')
        p.center(x,0,31.171,.139,.139,high(x,0)-31.373,'wood')
        p.finish()
    for x in [-4.794,0,4.794]:
        p=d.piece('loft.sill.'+str(x),'joinery','in','NORTH DESIGN')
        p.center(x,5.639,high(0,5.753)-.166,2.297,.247,.124,'wood');p.finish()
def rooms(d):
    for lv in LVS[:-1]:
        corridor(d,lv);row(d,lv,1,north[lv]);row(d,lv,-1,south[lv])
    loft(d)
    for f in list(bpy.data.fonts):
        if 'simhei' in f.filepath.lower():bpy.data.fonts.remove(f,do_unlink=True)
