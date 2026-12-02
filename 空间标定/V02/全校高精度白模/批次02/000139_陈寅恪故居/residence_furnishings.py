"""家具、灯具、文献展柜和独立历史器物。"""

from mathutils import Vector
import math

from metric_geometry import MeshBuffer
from residence_dimensions import DOOR_X, EAST, EAVE, L0, L1, L2, NORTH, ROOMS


def place(builder, room, key, name, mesh, x, y, angle=0., z=None, evidence=("CY-03",), state="photo_estimated",
          role="furniture", walk="obstacle"):
    level=builder.room_index[room]["level"]
    if z is None:
        z={"L1":L1,"L2":L2,"B1":L0}[level]
    c,s=math.cos(angle),math.sin(angle)
    m=MeshBuffer()
    m.merge(mesh, lambda a,b,v: (x+c*a-s*b,y+s*a+c*b,z+v))
    return builder.emit(key,name,m,role,evidence,state,level,walk,room)


def frame_panel(mesh, w, h, low=.12, y=.0, depth=.03, material="panelling"):
    x0,x1=-w/2,w/2
    z0,z1=low,low+h
    for a,b,c,d in ((x0,x0+.044,z0,z1),(x1-.045,x1,z0,z1),(x0+.047,x1-.047,z0,z0+.045),
                    (x0+.047,x1-.047,z1-.044,z1)):
        mesh.box(a,b,y-depth,y+depth,c,d,"frame")
    mesh.box(x0+.046,x1-.046,y-depth*.73,y+depth*.46,z0+.045,z1-.044,material)


def exhibit_frame(w,h,low=1.30,items=3,kind="archive"):
    m=MeshBuffer()
    frame_panel(m,w,h,low,material="ivory")
    for i in range(items):
        size=(w-.19)/items
        x=-w/2+.101+i*size
        if kind=="portraits" or i%2==0:
            m.box(x,x+size*.63,-.036,-.024,low+.15*h,low+.71*h,"panelling")
            m.cushion(x+size*.312,-.039,low+.28*h,low+.66*h,size*.24,.012,.007,"stone_light")
        for j in range(6):
            hh=low+.115*h+j*h*.055
            count=.31 if i%2==0 else .77
            m.box(x+.025,x+size*count,-.042,-.030,hh,hh+.007,"lining")
    return m


def turned_leg(mesh,x,y,z,material="post"):
    mesh.lathe(x,y,[(.004,.029),(.047,.034),(.061,.026),(z*.56,.020),(z*.84,.035),(z,.044)],material,14)


def tea_table(w=.82,d=.54,h=.46):
    m=MeshBuffer()
    m.cushion(0,0,h-.047,h,w,d,.073,"post")
    m.cushion(0,0,h-.014,h+.004,w+.022,d+.015,.074,"lining")
    for x in (-w*.384,w*.384):
        for y in (-d*.359,d*.359):
            turned_leg(m,x,y,h-.038)
    for s in (-1.,1.):
        m.tube([(-w*.393,s*d*.361,.197),(w*.393,s*d*.361,.197)],.027,"post",n=10)
    return m


def bent_wicker(width=.77,depth=.72,is_settee=False):
    m=MeshBuffer()
    base=.455
    rear=depth*.375
    for s in (-1,1):
        x=s*width*.434
        m.tube([(x*1.04,-depth*.409,0),(x,-depth*.359,base-.011),(x,-depth*.382,.666),
                (x*.988,.021,.694),(x,rear,.7)], [.032,.035,.026,.026,.025],"post",n=14)
        m.tube([(x*1.04,depth*.435,0),(x,depth*.332,base-.011),(x*.943,rear+.103,.93)], [.035,.033,.025],"post",n=14)
        m.tube([(x,depth*.365,.255),(x,-depth*.348,.341)],.019,"post",n=10)
        for i in range(24):
            z=.054+i*.015
            angle=math.tau/14
            m.tube([(x+.036*math.cos(j*angle),-depth*.358+.036*math.sin(j*angle),z+j*.00043)
                    for j in range(15)],.0046,"lining",n=6,caps=False)
    m.cushion(0,-.036,.389,base,width*.931,depth*.887,.079,"post")
    m.cushion(0,-.031,base-.006,base+.094,width*.871,depth*.759,.112,"fabric")
    seed=width*.375
    outline=[(-seed,rear,base+.015),(-width*.447,rear+.055,.735),(-seed*.955,rear+.107,.982),
             (-seed*.68,rear+.123,1.019),(0.,rear+.137,1.036),(seed*.69,rear+.123,1.018),
             (seed*.958,rear+.106,.981),(width*.447,rear+.054,.735),(seed,rear,base+.016)]
    m.tube(outline,.029,"post",n=15)
    count=41 if is_settee else 24
    for k in range(count):
        f=(k+.5)/count*2-1
        x=f*seed
        top=1.025-.127*abs(f)**4
        m.tube([(x,rear-.002,base+.024),(x*1.081,rear+.057,.722),(x*.975,rear+.108,top)],.009,"panelling",n=7)
    for j in range(24):
        z=base+.032+j*.022
        x_max=width*(.430-.074*((z-.7)/.35)**4)
        m.tube([(x_max*(i/25*2-1),rear+.225*(z-base)+.006*math.sin(i*math.pi/2+j*math.pi),z)
                 for i in range(26)],.006,"lining" if j%3 else "post",n=6,caps=False)
    return m


def chair(with_table=False):
    m=MeshBuffer()
    for sign in (-1,1):
        x=sign*.194
        m.tube([(x*1.13,-.25,0),(x,-.203,.438)], [.025,.027],"post",n=10)
        m.tube([(x*1.10,.244,0),(x,.192,.434),(x,.238,.826)], [.026,.032,.019],"post",n=10)
        m.tube([(x,-.203,.209),(x,.200,.234)],.019,"panelling",n=10)
    m.cushion(0,0,.412,.463,.447,.433,.052,"panelling")
    for z in (.594,.735,.814):
        m.cushion(0,.205,z-.037,z+.017,.410,.051,.025,"lining")
    m.tube([(-.193,-.19,.236),(.193,-.19,.236)],.018,"post",n=9)
    if with_table:
        m.cushion(-.085,-.238,.689,.736,.49,.320,.044,"panelling")
        m.tube([(-.201,-.184,.442),(-.248,-.239,.668),(-.251,-.28,.702)],.025,"post",n=11)
        m.box(-.234,-.195,-.398,-.084,.705,.723,"lining")
        m.tube([(-.201,.122,.494),(-.199,-.339,.696)],.017,"post",n=9)
    return m


def drawer_unit(w=.89,d=.46,h=1.02,n=4):
    m=MeshBuffer()
    m.box(-w*.5,w*.5,-d*.47,d*.5,.105,h-.043,"lining")
    for x in (-w*.391,w*.391):
        for y in (-d*.389,d*.389):
            turned_leg(m,x,y,.108)
    m.cushion(0,0,h-.048,h,w+.048,d+.043,.052,"post")
    for i in range(n):
        z=.120+(h-.163)*i/n
        top=z+(h-.163)/n-.009
        m.box(-w*.469,w*.469,-d*.5-.020,-d*.465,z,top,"panelling")
        m.box(-w*.405,w*.406,-d*.50-.025,-d*.5-.018,z+.024,top-.025,"lining")
        for x in (-w*.245,w*.245):
            m.tube([(x-.045,-d*.5-.026,(z+top)/2),(x-.034,-d*.5-.057,(z+top)/2-.015),
                    (x+.034,-d*.5-.057,(z+top)/2-.015),(x+.043,-d*.5-.026,(z+top)/2)],.011,"iron",n=8)
    return m


def shelves(w=1.16,d=.43,h=1.86,filled=True,archive=False):
    m=MeshBuffer()
    for x in (-w*.46,w*.46):
        m.box(x-.022,x+.022,-d*.5,d*.485,.04,h,"post")
    m.box(-w*.447,w*.445,d*.419,d*.49,.03,h,"lining")
    for j in range(6):
        z=.108+(h-.12)*j/5
        m.box(-w*.448,w*.447,-d*.51,d*.44,z-.028,z,"panelling")
        if filled and j < 5:
            pile_x=-w*.405+(j%2)*.056
            for i in range(11):
                width=.049+.003*(i*3%9)
                height=.166+.008*((i*7+j*5)%11)
                if archive:
                    width*=1.28
                    height*=.78
                m.box(pile_x,pile_x+width,-d*.47,-d*.47+.196,z+.003,z+height,"post" if i%4==2 else "panelling")
                m.box(pile_x+.003,pile_x+width-.003,-d*.47-.005,-d*.47+.023,z+.013,z+height-.012,"fabric")
                pile_x+=width+.008
                if pile_x+.084>w*.44:
                    break
    return m


def desk(w=1.47,d=.83):
    m=MeshBuffer()
    for x in (-(w-.36)/2,(w-.36)/2):
        m.merge(drawer_unit(.409,d*.88,.687,3),lambda a,b,c:(a+x,b,c))
    m.cushion(0,0,.676,.760,w,d,.087,"post")
    m.box(-.36,.36,d*.27,d*.383,.268,.681,"panelling")
    m.cushion(-.23,.076,.760,.783,.487,.345,.022,"linen")
    m.box(.301,.527,-.16,.049,.760,.772,"lining")
    m.tube([(.26,-.023,.790),(.477,-.032,.790)],.005,"iron",n=7)
    return m


def manuscript_case(w=1.60,d=.63,h=.99,items=4):
    m=MeshBuffer()
    for x in (-w*.423,w*.423):
        for y in (-d*.346,d*.344):
            turned_leg(m,x,y,h-.17,"frame")
    m.box(-w*.468,w*.468,-d*.445,d*.434,h-.192,h-.091,"post")

    def slope(x,y,z):
        return (x,y,h+.283*y+z)

    m.box(-w*.46,w*.46,-d*.414,d*.414,-.074,-.038,"lining",matrix=slope)
    for x in (-w*.493,w*.467):
        m.box(x,x+w*.026,-d*.512,d*.512,-.051,.037,"frame",matrix=slope)
    for y in (-d*.513,d*.46):
        m.box(-w*.474,w*.476,y,y+d*.054,-.055,.042,"frame",matrix=slope)
    for scale in (-1,1):
        x=scale*w*.46
        m.tube([slope(x,-d*.474,.043),slope(x,d*.472,.043)],.006,"glass_light",n=8)
    for i in range(items):
        x=-w*.435+(i+.5)*w*.87/items
        pw=w*.73/items
        m.box(x-pw/2,x+pw/2,-d*.381,d*.38,-.036,-.027,"linen",matrix=slope)
        for j in range(13):
            y=-d*.323+j*d*.047
            m.box(x-pw*.427,x+pw*(.30+((i*5+j)%7)*.015),y,y+.005,-.027,-.023,"lining",matrix=slope)
    return m


def hearth(w=1.36):
    m=MeshBuffer()
    m.cushion(0,-.148,-.006,.054,w+.18,.63,.042,"stone")
    m.box(-w*.49,w*.49,.061,.22,.01,1.173,"plaster")
    for x in (-w*.495,w*.303):
        m.box(x,x+w*.186,-.113,.088,.041,.93,"frame")
        for dx in (.030,.065,.10):
            m.box(x+dx,x+dx+.012,-.128,-.107,.08,.89,"lining")
    m.box(-w*.49,w*.49,-.121,.086,.864,1.,"frame")
    m.box(-w*.319,w*.317,.048,.079,.054,.863,"stone_dark")
    for x in (-w*.298,w*.224):
        m.box(x,x+w*.076,-.034,.074,.085,.777,"alt")
    m.cushion(0,-.057,1.041,1.11,w+.35,.50,.04,"post")
    for x in (-w*.4,w*.4):
        m.lathe(x,.013,[(.755,.052),(.81,.044),(.877,.042),(.955,.077),(1.041,.111)],"frame",15)
    for i in range(11):
        x=-w*.212+i*w*.043
        m.tube([(x,-.056,.113),(x,-.093,.243),(x,-.063,.289)],.012,"iron",n=10)
    return m


def bed():
    m=MeshBuffer()
    for x in (-.667,.667):
        for y in (-.918,.925):
            m.lathe(x,y,[(0,.039),(.08,.045),(.13,.043),(.371,.045),(.489,.055),
                         (.623 if y<0 else .713,.053),(.657 if y<0 else .751,.033)],"post",20)
    for x in (-.663,.664):
        m.box(x-.043,x+.043,-.887,.896,.253,.407,"frame")
    m.box(-.664,.664,.862,.947,.354,.67,"post")
    m.box(-.655,.656,-.934,-.870,.319,.539,"frame")
    m.cushion(0,-.01,.384,.525,1.297,1.833,.103,"linen")
    for x in (-.277,.277):
        m.cushion(x,.561,.515,.642,.469,.351,.103,"linen")
    front=[]
    for j in range(28):
        x=-.660+1.32*j/27
        peak=.026*math.sin(j*.71)+.018*math.sin(j*.37)
        front.extend([(x,-.871,.545+peak*.46),(x,-.904,.482+peak*.41),(x,-.91,.326+peak)])
    m.add(front,[(3*j+k,3*(j+1)+k,3*(j+1)+k+1,3*j+k+1) for j in range(27) for k in range(2)],"linen",True)
    return m


def porcelain():
    m=MeshBuffer()
    m.lathe(-.31,.08,[(.012,.135),(.05,.144),(.193,.111),(.24,.136),(.357,.163),(.408,.179),
                       (.432,.188),(.438,.164),(.397,.128),(.352,.092),(.339,.01)],"ceramic",30)
    m.cushion(-.31,.244,.399,.726,.291,.153,.066,"ceramic")
    m.lathe(.27,.078,[(.003,.112),(.026,.123),(.218,.061),(.654,.06),(.722,.129),(.776,.239),
                     (.801,.247),(.803,.219),(.771,.187),(.744,.104)],"ceramic",24)
    m.tube([(.282,.207,.797),(.282,.207,.892),(.282,.125,.892),(.282,.103,.864)],.014,"iron",n=12)
    return m


def old_gramophone():
    m=MeshBuffer()
    m.cushion(0,0,0,.161,.455,.370,.046,"post")
    m.lathe(.011,-.040,[(.158,.009),(.170,.150),(.180,.151),(.184,.127),(.189,.084),(.202,.039)],"iron",40)
    m.tube([(.157,.090,.169),(.171,.107,.275),(.113,.059,.290),(.082,-.022,.226)], [.020,.020,.018,.010],"iron",n=12)
    m.tube([(.156,.097,.181),(.159,.2,.353),(.10,.267,.449),(-.034,.286,.529)],.022,"iron",n=15)
    m.lathe(-.044,.29,[(.472,.032),(.508,.058),(.559,.095),(.622,.155),(.689,.204),(.710,.218),
                      (.716,.205),(.698,.193),(.631,.146),(.561,.080),(.513,.043)],"stone_dark",32)
    return m


def lighting(builder):
    def chandelier(level, x, y, ceiling, room, lavish=False):
        m=MeshBuffer()
        suspend=.42 if lavish else .27
        m.lathe(0,0,[(-suspend,.011),(-suspend+.031,.086),(-.026,.051),(.00,.093)],"post",18)
        m.lathe(0,0,[(-suspend-.123,.071),(-suspend-.151,.144),(-suspend-.186,.164),
                     (-suspend-.219,.132),(-suspend-.25,.086)],"light",24)
        if lavish:
            for j in range(5):
                a=math.tau*j/5
                u,v=math.cos(a),math.sin(a)
                m.tube([(u*.048,v*.048,-.473),(u*.129,v*.129,-.544),(u*.271,v*.271,-.529),
                        (u*.329,v*.329,-.453),(u*.348,v*.348,-.401)],.018,"iron",n=10)
                m.lathe(u*.348,v*.348,[(-.414,.043),(-.402,.062),(-.349,.077),(-.286,.064),(-.265,.035)],"light",17)
        place(builder,room,"LAMP-"+room,"吊灯及顶座",m,x,y,z=ceiling,role="equipment",walk=None)
    chandelier("L1",3.52,1.02,L2-.24,"L1-HALL",True)
    for room,x,y in (("L1-E-NORTH",9.18,4.61),("L1-E-SOUTH",9.26,.08),("L1-DOCENT",-2.57,.39),
                     ("L1-W-LOBBY",-6.70,.84),("L1-W-SUPPORT",-10.04,2.32),("L1-W-WC",-6.57,-.84),
                     ("L1-VERANDA",6.25,-4.58)):
        chandelier("L1",x,y,L2-.232,room)
    for room,x,y in (("L2-N-HALL",3.57,4.84),("L2-LIVING",3.76,.7),("L2-BED",8.63,1.29),
                     ("L2-STUDY",9.2,-3.91),("L2-CLASS",-4.0,-4.06),("L2-EXHIBIT",-2.1,.09),
                     ("L2-W-WC",-7.0,1.83),("L2-W-LOBBY",-3.98,4.69),("L2-W-SUPPORT",-10.09,2.14)):
        chandelier("L2",x,y,EAVE-.136,room)


def furnishings(builder, site):
    for values in ROOMS:
        builder.room(*values)
    lighting(builder)
    # Room names and display subjects follow the museum tour and guide boards.
    items = [
        ("L1-HALL","HALL-FRAME","正厅东墙题写与馆导览牌",exhibit_frame(2.41,.78,1.45,4),6.12,1.25,-math.pi/2),
        ("L1-E-NORTH","SCHOLAR-BOARDS","历任居住学者展板",exhibit_frame(2.42,.930,1.22,3,"portraits"),10.54,5.776,0.),
        ("L1-E-NORTH","NORTH-ARCHIVE-CABINET","北室低架与册页",shelves(1.06,.36,.95,True,True),10.46,3.03,-math.pi/2),
        ("L1-E-SOUTH","EAST-FIREPLACE","圆门旁旧壁炉与实底盘",hearth(1.53),10.95,1.698,0.),
        ("L1-E-SOUTH","EAST-FIREPLACE-FRAMES","壁炉架上两张展照",exhibit_frame(1.62,.55,1.26,2,"portraits"),10.93,1.79,0.),
        ("L1-E-SOUTH","EAST-LOW-CASE","南室木格柜",shelves(1.31,.41,1.12,True,True),11.30,-.98,-math.pi/2),
        ("L1-DOCENT","DOCENT-DESK","讲解员桌、翻页目录和书写盒",desk(1.47,.73),-2.26,1.65,0.),
        ("L1-DOCENT","DOCENT-SEAT","讲解员木椅",chair(),-2.25,2.37,math.pi),
        ("L1-DOCENT","DOCENT-BOOKCASE","讲解资料柜及分类册",shelves(1.48,.455,1.81,True,True),-4.10,-.64,math.pi/2),
        ("L1-W-LOBBY","WEST-ENTRY-CABINET","西过厅值守柜",drawer_unit(.98,.43,.90,3),-8.03,.834,math.pi/2),
        ("L1-W-SUPPORT","WEST-CABINETS","西附跨储存架",shelves(1.75,.559,1.94,True,True),-11.40,3.43,math.pi/2),
        ("L1-W-SUPPORT","WEST-PACKING","西附跨周转台",tea_table(1.19,.58,.74),-10.08,1.91,0.),
        ("L1-W-WC","L1-FIXTURE","西配套卫生设备",porcelain(),-6.91,-.83,0.),
        ("L2-BED","BED-HISTORIC","旧式木床、床单与枕",bed(),7.80,-.61,math.pi/2),
        ("L2-BED","BED-WOOD-GLASS-CASE","卧室陈列玻框柜",shelves(.94,.40,1.46,True),9.21,5.58,0.),
        ("L2-BED","BED-HEARTH","卧室烟火位与痕迹",hearth(1.41),11.32,3.99,-math.pi/2),
        ("L2-BED","BED-DRESSER","卧室镜斗柜及镜框",drawer_unit(.88,.49,1.02,5),11.28,2.43,-math.pi/2),
        ("L2-BED","BED-COUPLE-FRAME","卧室合影纪念框",exhibit_frame(.671,.58,1.62,1,"portraits"),9.17,5.871,0.),
        ("L2-LIVING","LOUNGE-SETTEE","二楼藤编双人椅",bent_wicker(1.67,.76,True),4.95,.41,-math.pi/2),
        ("L2-LIVING","LOUNGE-ARMCHAIR","二楼藤单椅",bent_wicker(),4.88,1.84,-math.pi/2),
        ("L2-LIVING","LOUNGE-TABLE","藤椅前低桌及层沿",tea_table(.912,.60,.458),3.72,.56,-math.pi/2),
        ("L2-LIVING","LOUNGE-FRAMED","客厅题字和镜框",exhibit_frame(1.73,.53,1.65,3),5.94,.40,-math.pi/2),
        ("L2-N-HALL","LOUNGE-CONSULT","起居通道玻门边小柜",shelves(.73,.29,1.26,True,True),5.49,3.72,-math.pi/2),
        ("L2-STUDY","STUDY-DESK","书房双侧抽屉写字桌",desk(1.54,.83),10.37,-4.05,-math.pi/2),
        ("L2-STUDY","STUDY-CHAIR","书桌后靠椅",chair(),9.65,-4.02,math.pi/2),
        ("L2-STUDY","STUDY-STACKS","书房低层原木书架",shelves(1.33,.34,1.63,True),10.65,-5.22,math.pi),
        ("L2-CLASS","CLASS-BOARD","西课室小黑板及粉笔托",exhibit_frame(1.21,.66,1.36,0),-5.31,-2.47,math.pi),
        ("L2-CLASS","CLASS-LECTURER-SEAT","黑板下授课藤椅",bent_wicker(.69,.69),-7.49,-3.33,math.pi/2),
        ("L2-EXHIBIT","EXHIBIT-GALLERY-A","手稿展桌·两层框边",manuscript_case(1.7,.741,1.035,4),-3.76,-.12,0.),
        ("L2-EXHIBIT","EXHIBIT-GALLERY-B","著述展台·活页与册本",manuscript_case(1.59,.745,1.038,3),-2.09,-.12,0.),
        ("L2-EXHIBIT","EXHIBIT-PRINT-CABINET","学术展出版物层架",shelves(.95,.372,1.45,True,True),-5.12,1.27,math.pi/2),
        ("L2-EXHIBIT","EXHIBIT-BIOGRAPHY-FRAMES","生平题录与展签",exhibit_frame(2.36,.81,1.35,3),-2.66,2.810,0.),
        ("L2-W-WC","L2-OLD-WC","隔门内可辨卫生用具",porcelain(),-7.14,2.10,0.),
        ("L2-W-LOBBY","PREP-CHEST","展厅西侧过厅周转柜",drawer_unit(.81,.406,.91,3),-4.42,5.525,0.),
        ("L2-W-SUPPORT","WEST-TALL-SHELF","二层西附跨文献储架",shelves(1.63,.525,1.91,True,True),-11.37,2.06,math.pi/2),
        ("L2-W-SUPPORT","WEST-OLD-SIDE-DESK","二层西附跨小桌",desk(1.14,.59),-9.70,.58,math.pi),
        ("B1-STORE","B1-CASEWORK","地下室木箱、历史器具与搁架",shelves(2.04,.37,1.78,True,True),-4.94,-1.975,0.),
        ("B1-STORE","B1-WORK-SURFACE","仓储工具台",tea_table(.90,.43,.76),-3.20,-3.64,math.pi),
    ]
    for room,key,name,m,x,y,a in items:
        state="inferred" if builder.room_index[room]["state"] == "inferred" or room=="L1-DOCENT" else "photo_estimated"
        place(builder,room,key,name,m,x,y,a,state=state)
    for row in range(2):
        for k in range(5):
            x=-5.86 + k*.79 + .024*row
            y=-5.286+row*.938
            place(builder,"L2-CLASS",f"CLASS-DESK-{row+1}-{k+1}",f"课室带桌板旧椅 {row+1}-{k+1}",
                  chair(True),x,y,-math.pi/2,evidence=("CY-02","CY-03","CY-09","CY-13"))
    for i,(x,y) in enumerate(((10.05,-5.84),(4.2,-5.84),(-3.25,-5.84),(-6.75,-5.84))):
        place(builder,"L1-VERANDA",f"VERANDA-ARCHIVE-{i}","砖柱旁的廊下照片展框",exhibit_frame(.64,.369,1.43,1),
              x,y,math.pi,role="equipment",evidence=("CY-03",))
    firefighters=MeshBuffer()
    firefighters.box(-.415,.415,-.258,.246,.028,.663,"frame")
    firefighters.box(-.389,.387,-.279,-.263,.085,.626,"glass_mid")
    for x in (-.195,.196):
        firefighters.lathe(x,-.031,[(.048,.067),(.073,.081),(.355,.079),(.412,.046),(.454,.025)],"panelling",18)
        firefighters.tube([(x,-.056,.432),(x+.074,-.037,.429),(x+.079,-.033,.167)],.010,"iron",n=10)
    place(builder,"L1-HALL","HALL-FIRE-CABINET","近门玻面消防柜",firefighters,1.67,5.813,0.,role="equipment")
    place(builder,"L1-HALL","HALL-BENCH","正厅藤椅与旁几",bent_wicker(.74,.701),5.47,-.80,-math.pi/2)
    radio=drawer_unit(.86,.548,.79,3)
    radio.merge(old_gramophone(),lambda a,b,c:(a,b,c+.793))
    place(builder,"L2-LIVING","LOUNGE-RECORD-PLAYER","留声机、唱针与木柜",radio,5.57,-1.02,-math.pi/2,
          evidence=("CY-03","CY-06"),state="inferred",role="equipment")
    for room,x,y in (("L1-LOOSE-STORE",-13.75,-7.88),("L1-LOOSE-WORK",-16.48,-7.88)):
        place(builder,room,"SHELF-"+room,"低屋内工具架及物料",shelves(1.03,.36,1.53,True,True),x,y,math.pi,
              site["loose_annex_grade_m"]+.141,evidence=("CY-05",),state="inferred")
