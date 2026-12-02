"""Room-specific white-model furnishings, fittings and evidence-linked motifs."""

import math

from blackstone_geometry import Face,MeshBuffer,Port
from blackstone_rooms import LEVELS,ROOMS


FUND=("BS-FUND",)
RECEPTION=("BS-ROOM25","BS-SYS23")


def put(builder,rid,key,name,mesh,x,y,rotation=0,source=FUND,state="inferred",role="furniture",walk="obstacle"):
    z=LEVELS[builder.room_index[rid]["level"]]
    a,b=math.cos(rotation),math.sin(rotation)
    out=MeshBuffer()
    out.merge(mesh,lambda u,v,t:(x+a*u-b*v,y+b*u+a*v,z+t))
    return builder.emit("BS-"+rid+"-"+key,name,out,role,source,state,
                        builder.room_index[rid]["level"],walk,rid)


def rounded_table(w,l,z=.74):
    m=MeshBuffer()
    m.cushion(0,0,z-.087,z,w,l,.098,"panelling")
    m.cushion(0,0,z-.027,z+.003,w+.014,l+.014,.082,"lining")
    for x in (-w*.395,w*.395):
        for y in (-l*.364,l*.364):
            m.lathe(x,y,[(.002,.046),(.045,.056),(.102,.033),(.209,.036),(.375,.042),
                         (z-.12,.051),(z-.078,.053)],"panelling",14)
    m.box(-w*.396,w*.396,-l*.351,-l*.289,z-.207,z-.073,"panelling")
    m.box(-w*.396,w*.396,l*.289,l*.351,z-.207,z-.073,"panelling")
    return m


def chair(w=.78,d=.86,h=1.13,wing=True):
    m=MeshBuffer()
    height=.45
    for x in (-w*.389,w*.389):
        for y in (-d*.368,d*.368):
            points=[(x*1.17,y*1.12,0),(x*1.11,y*1.04,.083),(x,y,.37)]
            m.tube(points,[.027,.033,.037],"panelling",12)
    m.cushion(0,0,.327,.474,w*.935,d*.899,.12,"panelling")
    m.cushion(0,-.035,.469,.582,w*.897,d*.720,.14,"fabric")
    m.cushion(0,d*.332,.438,h,w*.928,.163,.096,"fabric")
    for u in (-1,1):
        x=u*w*.42
        m.tube([(x,d*.365,.457),(x,d*.40,.747),(x*.96,d*.404,h-.067),(x*.85,d*.353,h+.004)],
               [.047,.061,.052,.034],"panelling",13)
        m.tube([(x,-d*.357,.457),(x*1.06,-d*.365,.611),
                (x*1.04,-d*.352,.685),(x,d*.314,.711)], [.052,.051,.075,.052],"panelling",13)
        m.tube([(x,-d*.353,.666),(x,-d*.327,.729),(x*.983,.02,.736),(x,d*.262,.747)],
               [.074,.071,.062,.053],"fabric",14)
        if wing:
            m.cushion(x*.93,d*.197,.652,h-.084,.119,.242,.060,"fabric")
    m.tube([(-w*.376,d*.29,h-.056),(-w*.301,d*.273,h+.011),(0,d*.302,h+.035),
            (w*.303,d*.285,h+.01),(w*.37,d*.289,h-.056)],.035,"panelling",12)
    for x in (-w*.213,0,w*.213):
        for z in (.743,.89,1.018):
            if z<h-.050:
                m.tube([(x,d*.269,z),(x,d*.245,z)],.014,"fabric_shadow",10)
    return m


def writing_seat():
    b=MeshBuffer()
    w,d=.44,.448
    for x in (-.164,.164):
        for y in (-.143,.143):
            b.tube([(x*1.23,y*1.16,.008),(x,y,.445)],[.020,.031],"panelling",11)
        b.tube([(x,.145,.37),(x,.183,.721),(x,.159,.855)],.026,"panelling",11)
        b.tube([(x,-.171,.232),(x,.17,.238)],.017,"panelling",9)
    b.cushion(0,0,.407,.477,.45,.46,.093,"fabric")
    for z in (.56,.685,.813):
        b.cushion(0,.152,z-.04,z+.027,.395,.068,.035,"panelling")
    return b


def cabinet(width,depth,height,drawers=2):
    m=MeshBuffer()
    for x in (-width*.427,width*.427):
        for y in (-depth*.395,depth*.395):
            m.lathe(x,y,[(0,.021),(.045,.028),(.071,.034),(.145,.027),(.170,.038)],"panelling",10)
    m.box(-width*.5,width*.5,-depth*.5,depth*.5,.155,height-.056,"lining")
    m.box(-width*.516,width*.516,-depth*.529,depth*.529,height-.057,height-.012,"panelling")
    m.box(-width*.522,width*.522,-depth*.538,depth*.538,height-.013,height+.009,"lining")
    for s in (-1,1):
        x=s*(width*.5)
        m.box(x-.017,x+.017,-depth*.495,-depth*.446,.156,height-.043,"panelling")
    front=-depth*.502
    for i in range(drawers):
        z=.171+(height-.251)*i/drawers
        top=.171+(height-.251)*(i+1)/drawers-.017
        m.box(-width*.466,width*.466,front-.031,front+.001,z,top,"panelling")
        m.box(-width*.386,width*.386,front-.048,front-.029,z+.046,top-.037,"lining")
        m.tube([(-.062,front-.046,(z+top)*.5),(-.048,front-.080,(z+top)*.5-.007),
                (.041,front-.081,(z+top)*.5-.007),(.063,front-.046,(z+top)*.5)],.015,"iron",10)
    return m


def cupboard():
    m=cabinet(1.12,.54,1.97,2)
    for x in (-.23,.23):
        m.box(x-.219,x+.219,-.338,-.303,.395,1.839,"panelling")
        for z in (.57,1.211):
            m.cushion(x,-.335,z,z+.515,.349,.053,.027,"lining")
        m.tube([(x*.31,-.371,1.007),(x*.31,-.378,1.16)],.017,"iron",10)
    return m


def tea_service():
    m=MeshBuffer()
    m.cushion(0,0,0,.039,.737,.398,.07,"panelling")
    for x,y in ((-.235,-.073),(.18,-.061),(.02,.094)):
        m.lathe(x,y,[(.04,.077),(.05,.089),(.061,.092),(.065,.075),(.061,.018)],"ceramic",23)
        m.lathe(x,y,[(.063,.039),(.081,.04),(.128,.054),(.159,.056),
                     (.160,.048),(.126,.047),(.081,.031),(.072,.005)],"ceramic",22)
        c=[(x+.054+.049*math.sin(i*math.pi/10),y,.115+.037*math.cos(i*math.pi/10))
           for i in range(11)]
        m.tube(c,.011,"ceramic",10)
    x,y=-.122,.088
    m.lathe(x,y,[(.042,.077),(.057,.094),(.089,.113),(.144,.106),(.177,.085),
                (.187,.071),(.192,.064)],"ceramic",24)
    m.lathe(x,y,[(.192,.077),(.202,.078),(.213,.027),(.227,.020)],"ceramic",18)
    m.tube([(x+.08,y,.105),(x+.134,y,.137),(x+.166,y,.198)], [.032,.028,.021],"ceramic",12)
    m.tube([(x-.075,y,.07),(x-.139,y,.113),(x-.137,y,.163),(x-.073,y,.171)],.014,"ceramic",11)
    return m


def desk():
    m=rounded_table(1.32,.687,.755)
    for x in (-.397,.397):
        m.box(x-.263,x+.265,-.353,-.294,.531,.676,"panelling")
        m.tube([(x-.07,-.372,.607),(x+.073,-.379,.606)],.0134,"iron",9)
    return m


def book_unit(w=1.73,h=1.73,stock=False):
    m=MeshBuffer()
    depth=.351
    for x in (-w/2,w/2):
        m.box(x-.036,x+.037,-.175,.176,.012,h,"panelling")
    m.box(-w/2,w/2,.156,.18,.012,h-.021,"lining")
    for j,z in enumerate((.10,.54,.98,1.39,h)):
        m.box(-w/2,w/2,-.177,.170,z-.034,z+.013,"panelling")
        if j==4:
            continue
        if stock:
            for l in range(3):
                x=-w*.33+w*.327*l
                m.cushion(x,-.014,z+.012,z+.264,w*.253,.292,.032,"equipment" if l%2 else "lining")
                m.box(x-w*.090,x+w*.091,-.169,-.158,z+.072,z+.151,"ivory")
                m.box(x-.048,x+.048,-.181,-.162,z+.12,z+.176,"panelling")
        else:
            for l in range(11):
                step=(w-.19)/11
                x=-w*.5+.095+l*step
                height=.165+.039*((j*33+l*17)%4)
                m.box(x,x+step-.014,-.14,.099,z+.013,z+.013+height,
                      ("ivory","fabric","lining","panelling","ivory")[l%5])
                for off in (.034,height-.036):
                    m.box(x+.017,x+step-.032,-.144,-.139,z+.014+off,z+.023+off,"stone_light")
    return m


def bed():
    m=MeshBuffer()
    width,l=1.54,2.054
    for x in (-width*.45,width*.45):
        for y in (-l*.436,l*.440):
            peak=1.035 if y>0 else .421
            m.lathe(x,y,[(0,.050),(.064,.052),(.113,.038),(.192,.045),
                        (.21,.055),(peak-.060,.038),(peak-.016,.055),(peak,.007)],"panelling",16)
    m.cushion(0,0,.149,.36,width,2.034,.083,"panelling")
    m.cushion(0,0,.329,.569,width*.947,l*.943,.116,"linen")
    m.cushion(0,.893,.404,.983,width*.903,.144,.106,"panelling")
    m.cushion(0,.835,.49,.938,width*.829,.081,.085,"fabric")
    for x in (-.346,.344):
        m.cushion(x,.634,.566,.732,.62,.434,.096,"ivory")
    m.cushion(0,-.236,.555,.622,width*.951,1.36,.136,"fabric")
    sheet=[]
    count=16
    for i in range(count+1):
        x=-.741+1.482*i/count
        z=.615+.012*math.sin(i*math.tau/5)
        sheet.append((x,-.914,z))
        sheet.append((x,-.938,.560+.018*math.cos(i*math.tau/4)))
        sheet.append((x,-.977,.493+.019*math.sin(i*math.tau/4)))
    patches=[]
    for i in range(count):
        for q in range(2):
            a=i*3+q
            patches.append((a,a+3,a+4,a+1))
    m.add(sheet,patches,"linen",True)
    m.tube([(-.695,-.576,.619),(-.482,-.571,.634),(-.134,-.559,.613),(.321,-.577,.634),(.691,-.572,.624)],
           .012,"ivory",10)
    return m


def curtain(width,height=2.02):
    m=MeshBuffer()
    y0=0.
    for sign in (-1,1):
        x0=sign*width*.288
        w=width*.395
        rows=[]
        for j in range(31):
            s=j/30
            x=x0+(s-.5)*w
            for i in range(8):
                v=i/7
                t=math.sin(s*math.tau*5.4+sign*.87*v)
                r=.035+.031*math.sin(v*math.pi)
                xx=x+(1-v)*.019*math.cos(s*math.tau*4)
                rows.append((xx,y0+t*r,height*v+.041*(1-v)*abs(t)+.035))
        poly=[]
        for j in range(30):
            for i in range(7):
                a=j*8+i
                poly.append((a,a+8,a+9,a+1))
        m.add(rows,poly,"linen",True)
    m.tube([(-width*.574,.005,height+.067),(width*.574,.005,height+.067)],.027,"panelling",12)
    for sign in (-1,1):
        m.tube([(sign*width*.565,0,height+.064),(sign*(width*.565+.071),0,height+.064)],
                [.047,.013],"lining",14)
    return m


def stacked_fireplace():
    m=MeshBuffer()
    face=Face((-1.07,0),(1.07,0))
    key=Port(.61,1.54,.154,.704,.430)
    m.merge(face.wall(.002,1.532,.421,[key],masonry=True),lambda x,y,z:(x,-y,z))
    arch=MeshBuffer()
    face.fan(arch,1.075,.704,.468,.43,.147,23,"brick",depth=-.051,offset=.011)
    m.merge(arch,lambda x,y,z:(x,-y,z))
    inside=MeshBuffer()
    inside.box(-.477,.477,-.460,-.431,.124,1.03,"stone_dark")
    inside.box(-.489,.488,-.425,.022,.105,.157,"stone_dark")
    inside.box(-.638,.638,-.424,.317,.012,.108,"stone")
    for s in (-1,1):
        x=s*.864
        inside.box(x-.112,x+.112,-.084,.142,.14,1.368,"stone_light")
        for k in range(4):
            d=.053*k
            inside.box(x-.135-d*.27,x+.136+d*.27,-.072,.182+d,.995+d,1.043+d,"lining")
    inside.box(-1.14,1.14,-.047,.231,1.416,1.55,"stone_light")
    inside.box(-1.18,1.18,-.062,.245,1.538,1.62,"lining")
    inside.box(-1.09,1.09,-.050,.126,1.617,1.657,"stone_dark")
    for x in (-.333,-.112,.112,.335):
        inside.tube([(x,-.276,.161),(x,-.241,.319),(x,-.183,.386),(x,-.077,.38),
                     (x,-.063,.224)],.015,"iron",10)
    inside.tube([(-.38,-.081,.379),(.402,-.081,.379)],.029,"iron",10)
    m.merge(inside,lambda x,y,z:(x,y,z))
    return m


def pantry_counter(width=2.50):
    m=cabinet(width,.615,.824,2)
    a=.29
    for x0,x1,y0,y1 in (
        (-width/2,a-.316,-.342,.343),(a+.314,width/2,-.342,.343),
        (a-.316,a+.314,-.342,-.201),(a-.316,a+.314,.193,.343),
    ):
        m.box(x0,x1,y0,y1,.8,.936,"ceramic")
    # Sink's visible inner pocket has a real below-rim cross section.
    ring=[(-.293,-.204),(.286,-.204),(.312,-.175),(.311,.169),
          (.285,.194),(-.294,.194),(-.316,.164),(-.317,-.171)]
    inner=[(x*.914,y*.89) for x,y in ring]
    l=[]
    for loop,z in ((ring,.947),(inner,.951),([(x*.79,y*.76) for x,y in inner],.847)):
        l.extend((x+a,y,z) for x,y in loop)
    m.add(l,[(j*8+i,j*8+(i+1)%8,(j+1)*8+(i+1)%8,(j+1)*8+i)
             for j in range(2) for i in range(8)],"equipment")
    m.add(l,[(16,17,18,19,20,21,22,23)],"equipment")
    m.tube([(a,.225,.951),(a,.225,1.104),(a,.19,1.151),(a,.144,1.158),
            (a,.072,1.123),(a,.065,1.087)],.018,"iron",12)
    for x in (-width*.39,-width*.1,width*.347):
        m.box(x-.027,x+.028,-.341,-.326,.20,.812,"ivory")
    x=-.54
    m.lathe(x,.042,[(.936,.116),(.944,.115),(.964,.114),(1.107,.105),
                    (1.147,.112),(1.162,.065)],"ceramic",22)
    m.tube([(x+.088,.039,1.012),(x+.193,.04,1.031),(x+.189,.041,1.088),(x+.059,.04,1.123)],.021,"iron",11)
    return m


def porcelain_suite():
    m=MeshBuffer()
    m.cushion(0,-.058,.002,.38,.386,.558,.118,"ceramic")
    # Oval visible WC rim and bowl instead of a singular solid primitive.
    profiles=[(.374,.165,.254),(.443,.207,.30),(.482,.208,.300),
              (.488,.178,.278),(.464,.153,.258),(.405,.119,.218),(.374,.059,.17)]
    v=[(a*math.cos(j*math.tau/34),-.083+b*math.sin(j*math.tau/34),z)
        for z,a,b in profiles for j in range(34)]
    m.add(v,[(34*i+j,34*i+(j+1)%34,34*(i+1)+(j+1)%34,34*(i+1)+j)
             for i in range(len(profiles)-1) for j in range(34)],"ceramic",True)
    m.cushion(0,.252,.475,.807,.416,.243,.064,"ceramic")
    m.cushion(0,.264,.798,.829,.43,.261,.074,"linen")
    m.lathe(.107,.272,[(.82,.029),(.843,.022)],"iron",14)
    return m


def lamp():
    m=MeshBuffer()
    m.lathe(0,0,[(.0,.155),(.041,.15),(.059,.092),(.124,.055),(.167,.047),(.263,.04),
                 (1.172,.026),(1.216,.061)],"iron",19)
    m.lathe(0,0,[(1.166,.25),(1.212,.246),(1.471,.137),(1.484,.139)],"ivory",24,bottom=False,top=False)
    for z,r in ((1.173,.25),(1.482,.14)):
        m.lathe(0,0,[(z-.008,r),(z+.008,r)],"panelling",26,bottom=False,top=False)
    m.lathe(0,0,[(1.2,.026),(1.245,.066),(1.32,.069),(1.363,.018)],"light",19)
    return m


def pendant():
    m=MeshBuffer()
    m.tube([(0,0,4.57),(0,0,4.37),(0,0,4.20)],.030,"iron",10)
    m.lathe(0,0,[(4.49,.045),(4.55,.143),(4.588,.152)],"iron",18)
    m.lathe(0,0,[(3.85,.115),(3.899,.196),(3.97,.205),(4.11,.155),(4.173,.082)],
            "glass_light",22)
    m.lathe(0,0,[(3.839,.045),(3.864,.114),(3.9,.134),(3.922,.04)],"iron",16)
    m.lathe(0,0,[(3.97,.064),(4.097,.066),(4.157,.031)],"light",16)
    for i in range(6):
        a=i*math.tau/6
        x,y=.21*math.cos(a),.21*math.sin(a)
        m.tube([(x*.44,y*.44,3.87),(x*.86,y*.86,3.95),(x,y,4.08),(x*.87,y*.87,4.172),
                (x*.36,y*.36,4.194)],.017,"iron",10)
    return m


def furnish_guest(builder,rid,rect):
    x0,x1,y0,y1=rect
    x,y=(x0+x1)*.5,(y0+y1)*.5
    length=y1-y0
    if length<3.:
        bx,by=x0+1.1,y-.25
        angle=.5*math.pi
        desk_pos=(x1-.727,y-.58)
        closet_pos=(x1-.696,y1-.345)
        night=(x0+.32,y1-.27)
    else:
        bx,by=x,y1-1.223
        angle=0.
        desk_pos=(x+.03,y0+.521)
        closet_pos=(x0+.614,y0+1.37)
        night=(x1-.366,y1-.365)
    desk_turn=0.
    chair_pos=(desk_pos[0],desk_pos[1]+.698,math.pi)
    closet_turn=0.
    if rid == "F2-room1":
        chair_pos=(desk_pos[0],desk_pos[1]+.561,math.pi)
        closet_pos=(closet_pos[0],closet_pos[1]+.092)
    if rid == "F2-room2":
        closet_pos=(-5.55,-6.385)
        closet_turn=math.pi
        desk_pos=(-3.954,-5.994)
        desk_turn=-math.pi/2
        chair_pos=(-4.661,-5.982,-math.pi/2)
    if rid in {"F2-room3","F2-room4"}:
        desk_pos=(x1-.377,y0+1.35)
        desk_turn=-math.pi/2
        chair_pos=(desk_pos[0]-.683,desk_pos[1]-.067,math.pi/2)
        closet_pos=(x0+.605,y0+1.93)
    if rid == "F3-room5":
        # The bedroom's rear communicating opening serves the wardrobe
        # vestibule.  Set the bed against the west wall, clear of its approach.
        bx,by=-6.985,5.874
        angle=math.pi/2
        night=(-7.827,6.997)
        closet_pos=(-7.561,4.426)
        desk_pos=(-6.843,3.451)
        chair_pos=(-6.843,4.134,math.pi)
    put(builder,rid,"bed","客房有框床、软包床头和枕被",bed(),bx,by,angle)
    put(builder,rid,"nightstand","客房独立床头抽屉",cabinet(.456,.399,.57,2),*night)
    put(builder,rid,"wardrobe","双扇衣柜与独立黄铜形拉手",cupboard(),*closet_pos,closet_turn)
    put(builder,rid,"desk","客房写字几案",desk(),*desk_pos,desk_turn)
    put(builder,rid,"deskChair","客房写字台用木椅",writing_seat(),*chair_pos)


def furnishings(builder):
    for rid,_,_,use,rect in ROOMS:
        if use=="lodging":
            furnish_guest(builder,rid,rect)
    put(builder,"B1-stock","shelf-1","带箱板的地下备品架",book_unit(2.36,1.9,True),-7.37,-6.01,-.5*math.pi)
    put(builder,"B1-stock","shelf-2","袋与布草置放架",book_unit(1.74,1.73,True),-6.56,-3.27)
    put(builder,"B1-stock","storetable","备品检修工作台",rounded_table(1.29,.72,.951),-6.52,-7.32)
    put(builder,"B1-utility","workbench","地下室清洁器皿台",pantry_counter(2.12),-4.06,-3.32)
    put(builder,"B1-utility","machine","独立电器设备柜",cabinet(.76,.655,1.28,3),-1.27,-7.46)

    put(builder,"F1-foyer","reception","西门内门厅接待台",cabinet(1.34,.53,.98,3),-7.16,.83)
    put(builder,"F1-foyer","lamp","室内入口悬吊六面灯",pendant(),-6.51,-.98,role="equipment",walk=None)
    put(builder,"F1-foyer","coat","入门旁独立挂衣架",lamp(),-7.71,-2.15,role="equipment")

    rid="F1-salon"
    hearth=MeshBuffer()
    hearth.merge(stacked_fireplace(),lambda x,y,z:(x*.721,y,z))
    put(builder,rid,"fireplace","灰砖镶边、券洞、台楣和实体炉膛",hearth,-5.824,-9.463,
        source=("BS-ROOM18","BS-SYS23"),state="photo_estimated",role="equipment")
    for n,(x,y,t) in enumerate(((-7.154,-7.12,2.16),(-4.741,-7.23,-2.22)),1):
        put(builder,rid,"wingchair-"+str(n),"有弧扶手的接待高背软包椅 "+str(n),chair(),x,y,t,
            RECEPTION,"photo_estimated")
    put(builder,rid,"tea-table","接待会见用低茶台",rounded_table(1.42,.72,.483),-5.93,-7.02,
        source=RECEPTION,state="photo_estimated")
    serve=MeshBuffer()
    serve.merge(tea_service(),lambda x,y,z:(x,y,z+.491))
    put(builder,rid,"tea-set","雕立的茶具、壶和托盘",serve,-5.95,-7.027,source=RECEPTION,
        state="photo_estimated",role="equipment",walk=None)
    put(builder,rid,"drapery","会见窗真实褶帘",curtain(1.49),-7.96,-8.41,math.pi/2,
        RECEPTION,"photo_estimated",role="furniture",walk=None)
    put(builder,rid,"lamp","会客厅高脚软罩灯",lamp(),-4.22,-8.65,role="equipment")
    put(builder,rid,"supplemental","西墙小型储物柜",cabinet(.95,.426,.872,3),-7.81,-3.78,math.pi/2)

    put(builder,"F1-side","desk","相邻会谈室几案",desk(),-6.41,2.62)
    for i,x in enumerate((-7.23,-5.70)):
        put(builder,"F1-side","c"+str(i),"小会谈室雕脚软椅 "+str(i+1),writing_seat(),x,3.51,math.pi)
    put(builder,"F1-office","desk","带独立抽面和斜脚的值事桌",desk(),-6.709,5.68)
    put(builder,"F1-office","chair","北面值事木椅",writing_seat(),-6.713,6.39,math.pi)
    put(builder,"F1-office","books","值事间分层柜和书脊实体",book_unit(1.48,1.62),-7.84,7.11,-math.pi/2)
    put(builder,"F1-conference","meeting","北翼会议用小型长桌",rounded_table(1.26,2.68,.78),.08,7.46)
    for n,y in enumerate((6.44,7.46,8.46)):
        put(builder,"F1-conference","chair-west-"+str(n),"会议桌完整西侧座椅 "+str(n+1),writing_seat(),-.957,y,.5*math.pi)
        put(builder,"F1-conference","chair-east-"+str(n),"会议桌完整东侧座椅 "+str(n+1),writing_seat(),1.107,y,-.5*math.pi)
    put(builder,"F1-pantry","kitchen","有龙头和凹盆的茶水工作台",pantry_counter(2.54),3.83,9.30,role="equipment")
    put(builder,"F1-pantry","cart","布草车和低柜",cabinet(.924,.556,.824,2),4.93,6.19,math.pi/2,role="equipment")
    put(builder,"F1-restroom","wc","有陶瓷存水箱和盆沿的白模便器",porcelain_suite(),7.19,9.097,role="equipment")
    put(builder,"F1-restroom","sink","配矮柜和龙头的洗手盆台",pantry_counter(1.43),6.35,6.16,math.pi/2,role="equipment")

    put(builder,"F2-vault","settee","拱顶内低扶手会客椅",chair(.82,.847,1.05),6.982,8.115,math.pi,role="furniture")
    put(builder,"F2-vault","table","复原历史房间展示小几",rounded_table(.771,.602,.51),6.859,7.23)
    put(builder,"F2-vault","book","可辨厚度与书肋的展读柜",book_unit(1.22,1.58),5.42,9.132)
    put(builder,"F2-vault","lamp","拱室靠端落地灯",lamp(),7.91,6.29,role="equipment")
    put(builder,"F2-reading","chair","回廊读书软包靠椅",chair(.79,.84,1.04),-6.981,2.537,math.pi)
    put(builder,"F2-reading","books","回廊阅读用地落书柜",book_unit(1.414,1.72),-7.59,3.66)
    put(builder,"F2-wait","chair","方塔二层会候椅",chair(.77,.81,1.057),-7.18,8.61,math.pi)
    put(builder,"F2-wait","low-table","方塔二层低边台",rounded_table(.654,.619,.606),-6.77,6.71)
    put(builder,"F3-lobby","柜组","塔楼前室备品柜与独立拉手",cupboard(),-6.46,9.052)
    put(builder,"F3-lobby","footrest","候客前室低座",cabinet(.525,.398,.473,2),-7.53,8.293)
