"""Room layout and tangible furnishings for 628 A, including the 2020 L2 rooms."""
import math

from mesh_parts import Batch, doorway, open_wall
from envelope_628 import shape_for


OFFICE_LAYOUTS = {
    "L3": ([(8.2,16.3,"office","企业办公 301"),(16.3,24.3,"project","制图工作室 302"),
            (24.3,32.3,"meeting","小会议 303"),(32.3,39.9,"office","企业办公室 305")],
           [(0.2,14.0,"office","西南弧面团队办公室"),(14.0,24.3,"office","南向独立办公 308A"),
            (24.3,32.3,"project","南向办公 308B"),(32.3,47.6,"office","租赁办公室"),(47.6,55.55,"print","共享文印"),
            (55.55,65.3,"meeting","南端小会议")]),
    "L4": ([(8.2,16.3,"office","运营办公室"),(16.3,30.65,"plant","北设备平台"),
            (30.65,39.9,"office","北侧项目办公")],
           [(0.2,14.0,"meeting","弧窗会议"),(14.0,24.3,"office","企业办公"),
            (24.3,39.9,"project","联合工位"),(39.9,47.6,"tea","茶水与短休"),
            (47.6,55.55,"office","企业办公"),(55.55,65.3,"archive","资料存放")]),
    "L5": ([(8.2,16.3,"office","孵化办公"),(16.3,24.3,"meeting","北侧洽谈"),
            (24.3,32.3,"project","工作室 503"),(32.3,39.9,"archive","样件与文件")],
           [(0.2,14.0,"project","弧窗工程工作室"),(14.0,24.3,"office","孵化办公"),(24.3,32.3,"office","项目办公"),
            (32.3,47.6,"project","团队工位"),(47.6,55.55,"office","小团队办公"),(55.55,65.3,"tea","茶水")]),
    "L6": ([(8.2,16.3,"office","北侧创业办公室"),(16.3,24.3,"office","北向办公"),
            (24.3,32.3,"front","181.74 平方米北套间前台/工作区"),
            (32.3,36.32,"meeting","北套间会议室"),(36.32,39.9,"manager","北套间经理室")],
           [(0.2,14.0,"office","西南弧窗办公室"),(14.0,24.3,"office","团队办公"),
            (24.3,32.3,"project","研发项目工位"),(32.3,39.9,"office","孵化办公室"),
            (39.9,55.55,"meeting","跨两开间项目会议"),(55.55,65.3,"office","东南向一组办公")]),
    "L7": ([(8.2,24.3,"office","北向联合办公"),(24.3,32.3,"archive","文件和样件"),(32.3,39.9,"meeting","北会议")],
           [(0.2,14.0,"front","弧面企业前台与办公"),(14.0,24.3,"project","研发办公 704"),
            (24.3,32.3,"office","小型企业办公"),(32.3,39.9,"office","南办公"),(39.9,47.6,"print","行政与文印"),
            (47.6,65.3,"office","东段孵化办公室")]),
    "L8": ([(8.2,16.3,"project","北研究工位"),(16.3,24.3,"office","独立办公"),
            (24.3,32.3,"demo","项目演示"),(32.3,39.9,"meeting","会议 804")],
           [(0.2,14.0,"meeting","圆弧洽谈"),(14.0,24.3,"office","南向创业工作室"),
            (24.3,32.3,"office","办公室 806"),(32.3,47.6,"project","工程共享长台"),
            (47.6,55.55,"archive","东货梯相邻储物"),(55.55,65.3,"office","南端办公")]),
    "L9": ([(8.2,16.3,"office","孵化办公室"),(16.3,24.3,"project","项目工位"),
            (24.3,32.3,"meeting","会议和会客"),(32.3,39.9,"office","企业办公")],
           [(0.2,14.0,"office","西南弧窗办公"),(14.0,24.3,"office","901 办公"),
            (24.3,32.3,"office","903 办公"),(32.3,39.9,"project","905 办公"),
            (39.9,47.6,"office","906 办公"),(47.6,55.55,"split","南向单隔间套间"),
            (55.55,65.3,"office","907 办公")]),
    "L10": ([(8.2,16.3,"meeting","联合项目会议"),(16.3,24.3,"office","初创办公"),
             (24.3,39.9,"project","北向研发组")],
            [(0.2,14.0,"project","西南研发工作间"),(14.0,24.3,"office","行政办公"),
             (24.3,32.3,"office","孵化办公"),(32.3,39.9,"archive","耗材和文件"),
             (39.9,47.6,"office","南向企业办公"),(47.6,55.55,"demo","小演示区"),
             (55.55,65.3,"office","南侧办公")]),
    "L11": ([(8.2,16.3,"office","企业办公室"),(16.3,24.3,"project","产品试制办公"),
             (24.3,32.3,"front","北向 181.74 平方米套间接待办公"),
             (32.3,39.9,"meeting","北套间会议")],
            [(0.2,14.0,"meeting","弧窗会议"),(14.0,24.3,"office","南向工作间"),
             (24.3,32.3,"print","办公文印"),(32.3,39.9,"office","独立办公室"),(39.9,47.6,"project","开发工作间"),
             (47.6,55.55,"office","东货梯对侧办公室"),(55.55,65.3,"meeting","东南洽谈")]),
    "L12": ([(8.2,24.3,"office","大租赁办公区 1205"),(24.3,32.3,"office","团队支持办公室"),
             (32.3,39.9,"manager","管理办公室")],
            [(0.2,14.0,"front","弧窗前台办公"),(14.0,24.3,"meeting","项目会议"),(24.3,39.9,"project","长条工位区 1206"),
             (39.9,47.6,"office","支持办公"),(47.6,55.55,"archive","资料库"),(55.55,65.3,"office","南端工作间")]),
    "L13": ([(8.2,16.3,"office","创业工位 1301"),(16.3,24.3,"project","共享研发"),
             (24.3,32.3,"demo","南校园创业项目演示"),(32.3,39.9,"office","创新企业工作间")],
            [(0.2,14.0,"meeting","创业圆桌"),(14.0,24.3,"office","孵化办公室"),(24.3,32.3,"project","初创工位"),
             (32.3,39.9,"office","小团队办公室"),(39.9,55.55,"project","项目协作"),
             (55.55,65.3,"office","南向 105.33 平方米无隔断办公室")]),
    "L14": ([(8.2,16.3,"demo","大学生创业园展示"),(16.3,24.3,"office","创业项目"),(24.3,32.3,"office","共享工位"),
             (32.3,39.9,"meeting","孵化导师会议")],
            [(0.2,14.0,"project","西南创业共享室"),(14.0,24.3,"office","项目办公室"),(24.3,32.3,"office","创业团队"),
             (32.3,39.9,"project","项目工位"),(39.9,47.6,"tea","共享茶水"),(47.6,55.55,"office","创业团队"),
             (55.55,60.05,"office","南向约45平方米小户型"),(60.05,65.3,"archive","样件和收纳")]),
    "L15": ([(8.2,16.3,"office","高层租赁办公室"),(16.3,24.3,"manager","经理室及接待"),
             (24.3,32.3,"project","高层工作室"),(32.3,39.9,"office","北向企业办公")],
            [(0.2,14.0,"arc_office","弧形 139 平方米不分隔办公"),(14.0,24.3,"office","管理配套"),
             (24.3,32.3,"office","企业办公"),(32.3,39.9,"meeting","南向会议"),(39.9,47.6,"office","办公室"),
             (47.6,51.7,"archive","高层档案"),(51.7,56.60,"manager","高层会客")]),
}

NORTH_EAST_OFFICES={
    "L3":((55.55,65.3,"office","东北向办公室 309"),),
    "L4":((55.55,65.3,"project","设备层同层办公配套"),),
    "L5":((55.55,65.3,"office","北端采光租赁室"),),
    "L6":((55.55,65.3,"manager","东北端小组主管兼洽谈"),),
    "L7":((55.55,65.3,"office","东北端企业办公室"),),
    "L8":((55.55,65.3,"project","东货梯邻近研发组"),),
    "L9":((55.55,65.3,"office","东北角办公单元"),),
    "L10":((55.55,65.3,"demo","东北侧多方演示"),),
    "L11":((55.55,65.3,"office","东端单间办公"),),
    "L12":((55.55,65.3,"project","东北端联合工作"),),
    "L13":((55.55,65.3,"meeting","创业园北向指导会议"),),
    "L14":((55.55,65.3,"office","创业园东北办公单元"),),
    "L15":((55.55,60.55,"office","东北退界办公"),),
}

L1 = (
    [(8.2,16.3,"security","园区值班接待"),(16.3,24.3,"office","一层企业服务"),
     (24.3,32.3,"office","商业办公配套"),(32.3,39.9,"print","快印工作间"),(55.55,65.3,"front","东大堂候客")],
    [(0.6,7.04,"service","西端服务储藏"),(7.04,18.4,"metro","地铁 B 口独立下行厅"),(18.4,30.5,"shop","一层商业服务"),
     (30.5,39.9,"shop","商务与访客服务"),(39.9,47.6,"demo","招商与展示"),
     (47.6,55.55,"office","小型企业服务"),(55.55,64.7,"print","打印与配套")])
L2 = (
    [(8.2,28.9,"assembly","多功能报告厅"),(28.9,39.9,"training","多功能培训室"),
     (55.55,65.3,"meeting_l2","一号会议室")],
    [(0.2,14.0,"reading","读书分享区"),(14.0,24.3,"exhibit","成果展厅"),
     (24.3,39.9,"admin","园区配套办公 201"),(39.9,47.6,"multi","配套活动室"),
     (47.6,55.55,"meeting","二号会议室"),(55.55,65.3,"front","园区运营及来访接待")])
B1 = (
    [(8.2,16.3,"electrical","停车配电"),(16.3,24.3,"storage","停车运维库"),
     (24.3,39.9,"parking","北车位带"),(55.55,65.3,"security","车场值守")],
    [(0.6,23.0,"ramp","西侧车库坡道口"),(23.0,39.9,"parking","南中段车位"),
     (39.9,55.55,"parking","东侧车位"),(55.55,64.7,"equipment","排烟及水泵间")])

RECORD_GROUPS={
    "assembly":("A-L2-PHOTO","A-2020-FURN","A-2020-AV"),
    "training":("A-L2-PHOTO","A-2020-FURN","A-2020-AV"),
    "reading":("A-L2-PHOTO","A-2020-AV"),
    "meeting_l2":("A-L2-PHOTO","A-L2-MEETING","A-2020-FURN"),
    "exhibit":("A-2020-AV","A-L2-PHOTO"),
    "admin":("A-2020-FURN","A-2020-AV"),
    "multi":("A-2020-FURN","A-2020-AV"),
    "arc_office":("A-2024-LEASE","A-2023-LEASE"),
    "split":("A-2024-LEASE","A-2023-LEASE"),
    "plant":("A-2020-HVAC",),
    "metro":("A-METRO","A-REPAIR"),
    "security":("A-REPAIR",),
    "parking":("A-REPAIR","A-MAP"),
    "ramp":("A-REPAIR",),
    "roofclass":("A-RF-ROOM",),
}

def centered(batch,x,y,z,a,b,c,mat):
    batch.center(x,y,z,a,b,c,mat)


def table(batch,x,y,z,w,d,h=.75,panel=False,turned=False):
    u,v=(d,w) if turned else (w,d)
    f=lambda xo,yo:(yo,xo) if turned else (xo,yo)
    centered(batch,x,y,z+h-.042,u,v,.042,"timber")
    for a in (-w/2+.09,w/2-.09):
        if panel:
            dx,dy=f(a,0)
            centered(batch,x+dx,y+dy,z,.051 if not turned else d-.09,d-.09 if not turned else .051,h-.048,"mechanical")
        else:
            for b in (-d/2+.081,d/2-.081):
                dx,dy=f(a,b)
                centered(batch,x+dx,y+dy,z,.044,.044,h-.048,"iron")
    if panel:
        dx,dy=f(0,d*.42)
        centered(batch,x+dx,y+dy,z+.15,w-.18 if not turned else .028,.028 if not turned else w-.18,h-.245,"tile")


def chair(batch,x,y,z,heading=0,wide=False,auditorium=False,report=False):
    seat=.525 if not wide else .585
    depth=.502 if not wide else .553
    def part(a,b,low,w,d,h,mat):
        co,si=math.cos(heading),math.sin(heading)
        batch.center(x+a*co-b*si,y+a*si+b*co,z+low,w,d,h,mat,heading)
    part(0,0,.435,seat,depth,.079,"upholstery")
    part(0,depth*.405,.49,seat,.071,.43 if auditorium else .387,"upholstery")
    for a in (-seat*.448,seat*.448):
        if auditorium:
            part(a,0.012,.04,.045,.205,.392,"iron")
            part(a,.024,.54,.073,.31,.052,"timber")
            part(a,.0,.016,.123,.205,.023,"trim")
        else:
            for b in (-depth*.352,depth*.36):
                part(a*.78,b,0,.032,.035,.433,"iron")
    if auditorium:
        part(0,depth*.35,.40,seat*.86,.025,.062,"timber")
    if report:
        part(0,depth*.271,.555,seat*.875,.064,.239,"upholstery")
        part(0,depth*.290,.793,seat*.737,.066,.087 if not wide else .155,"upholstery")
        for sign in (-1,1):
            part(sign*seat*.418,depth*.291,.56,seat*.08,.066,.230,"upholstery")
            if wide:
                part(sign*seat*.463,depth*.035,.54,.089,.308,.076,"upholstery")
                part(sign*seat*.44,depth*.188,.438,.033,.053,.118,"iron")


def display(batch,x,y,z,turned=False,size=.55):
    batch.center(x,y,z,.18,.14,.017,"iron")
    batch.center(x,y,z+.017,.055,.059,.152,"iron")
    batch.center(x,y,z+.168,.036 if turned else size,size if turned else .042,size*.61,"iron")


def shelf(batch,x,y,z,w,d=0.33,h=2.10,mode="books"):
    for a in (x-w/2+.026,x+w/2-.026):
        batch.center(a,y,z,.052,d,h,"timber")
    batch.center(x,y+d*.46,z,w,.026,h,"timber")
    for n in range(5):
        bottom=z+.10+n*h*.212
        batch.center(x,y,bottom,w,d,.040,"timber")
        if mode=="books" and n<4:
            for j in range(max(2,int(w/.092))):
                a=x-w*.5+.066+j*.078
                if a>x+w*.5-.04:
                    break
                b=.12+((j*17+n*13)%11)*.010
                batch.center(a,y+(j%3-1)*.013,bottom+.041,.042+(j%5)*.004,.145,b,
                             "upholstery" if j%5==1 else "porcelain" if j%3 else "timber")
    batch.center(x,y,z+h-.047,w,d,.047,"timber")


def soft_seat(batch,x,y,z,w=1.74,facing=1):
    batch.center(x,y,z+.09,w,.74,.27,"trim")
    batch.center(x,y,z+.355,w-.21,.61,.125,"upholstery")
    batch.center(x,y+.337*facing,z+.385,w,.135,.41,"upholstery")
    for v in (x-w*.46,x+w*.46):
        batch.center(v,y,z+.275,.132,.74,.330,"upholstery")
        for dy in (-.245,.255):
            batch.center(v,y+dy,z,.047,.047,.092,"iron")


def exhibit_case(batch,x,y,z,index):
    batch.center(x,y,z,.91,.64,.085,"iron")
    batch.center(x,y,z+.084,.83,.57,.79,"pavilion")
    batch.center(x,y,z+.874,.84,.59,.048,"trim")
    batch.center(x,y,z+.922,.29,.13,.12,"iron")
    for dx,dy in ((-.39,-.27),(.39,-.27),(-.39,.27),(.39,.27)):
        batch.center(x+dx,y+dy,z+.923,.024,.024,.48,"iron")
    batch.center(x,y,z+1.409,.82,.57,.021,"glass")
    if index%2:
        batch.tube((x-.16,y,z+1.04),(x+.14,y,z+1.23),.059,"trim",radius_top=.087,count=10)
        batch.center(x+.13,y,z+1.02,.065,.084,.175,"pavilion")
    else:
        batch.center(x,y,z+1.04,.29,.30,.038,"mechanical")
        for dy in (-.051,.050):
            batch.center(x,y+dy,z+1.076,.079,.066,.029,"iron")


def training(project,level,name,foot,z,source,clinic=False):
    x0,x1,y0,y1=foot
    batch=Batch(name+"-equipment","furniture",project.level_collections[level],source,"documented",name)
    if clinic:
        cols=4
        rows=4
        width=1.65
        z_top=z+3.16
        direction=False
    else:
        cols=3
        rows=6
        width=2.0
        z_top=z+3.40
        direction=True
    cx,cy=(x0+x1)/2,(y0+y1)/2
    for row in range(rows):
        for col in range(cols):
            x=x0+1.91+row*1.22 if direction else cx+(col-(cols-1)/2)*1.80
            y=cy+(col-(cols-1)/2)*2.61 if direction else y0+2.2+row*1.32
            table(batch,x,y,z,width,.45,panel=True,turned=direction)
            for j in (-.62,0,.62):
                chair(batch,x-.58 if direction else x+j,y+j if direction else y-.55,z,
                      math.pi/2 if direction else math.pi)
    if direction:
        batch.center(x1-1.25,cy,z,.70,2.0,.81,"timber")
        batch.center(x1-.25,cy,z+1.15,.056,3.05,1.65,"trim")
        batch.center(x1-3.45,cy,z_top,.36,.31,.118,"mechanical")
        batch.annular(cx,cy,2.23,2.77,z_top-.02,.11,"porcelain",32)
    else:
        batch.center(cx,y1-.53,z,1.83,.52,.84,"timber")
        batch.center(cx,y1-.22,z+1.20,2.60,.05,1.35,"trim")
    batch.finish()
    return [batch.name]



def rounded_outline(x0,x1,y0,y1,r,steps=10):
    pts=[]
    for x,y,k in ((x1-r,y0+r,-1),(x1-r,y1-r,0),(x0+r,y1-r,1),(x0+r,y0+r,2)):
        for i in range(steps+1):
            a=(k+i/steps)*math.pi/2
            pts.append((x+r*math.cos(a),y+r*math.sin(a)))
    return pts


def rendered_hall_band(batch,outer,inner,low,high,finish):
    count=len(outer)
    vertices=[(x,y,z) for z in (low,high) for ring in (outer,inner) for x,y in ring]
    faces=[]
    for i in range(count):
        j=(i+1)%count
        faces.extend(((i,j,count+j,count+i),(2*count+i,3*count+i,3*count+j,2*count+j),
                      (i,2*count+i,2*count+j,j),(count+i,count+j,3*count+j,3*count+i)))
    batch.surface(vertices,[f[::-1] for f in faces],finish)


def face_trim_x(batch,xlow,xhigh,yz,finish):
    if sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(yz,yz[1:]+yz[:1]))<0:
        yz=yz[::-1]
    n=len(yz)
    vertices=[(x,y,h) for x in (xlow,xhigh) for y,h in yz]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    batch.surface(vertices,faces,finish)


def hall_perimeter(project,level,name,foot,z,source):
    x0,x1,y0,y1=foot
    dest=project.level_collections[level]
    xleft,xright=x0+.105,x1-2.81
    ylo,yhi=y0+.10,y1-.12
    zlow=z+3.219
    wd=1.10
    soft=Batch(name+"-soft-corner-ceiling-surround","equipment",dest,source,"photo_estimated",name)
    outer=rounded_outline(xleft,xright,ylo,yhi,2.54)
    inner=rounded_outline(xleft+wd,xright-wd-.15,ylo+wd,yhi-wd,2.54-wd)
    rendered_hall_band(soft,outer,inner,zlow,zlow+.168,"soffit_white")
    lip=rounded_outline(xleft+wd-.086,xright-wd-.064,ylo+wd-.086,yhi-wd+.086,2.54-wd+.086)
    rendered_hall_band(soft,lip,inner,zlow+.167,zlow+.278,"trim")
    for j in range(10):
        x=xleft+2.18+j*(xright-xleft-4.36)/9
        for y in (ylo+.438,yhi-.438):
            soft.tube((x,y,zlow-.008),(x,y,zlow+.022),.054,"trim",14)
            soft.tube((x,y,zlow+.119),(x,y,z+3.731),.023,"iron",8)
    soft.finish()

    rig=Batch(name+"-ceiling-ducts-tracks-and-cassettes","equipment",dest,source,"photo_estimated",name)
    center=(y0+y1)/2
    rig.box((x0+1.12,center-.49,z+3.497),(x1-2.60,center+.49,z+3.735),"mechanical")
    for x in (x0+3.15,x0+9.72,x0+15.44):
        rig.center(x,center,z+3.36,.96,4.42,.347,"mechanical")
        rig.center(x,center,z+3.339,.912,4.44,.061,"trim")
        for flank in (-1,1):
            yy=center+flank*1.70
            rig.center(x,yy,z+3.278,.65,.61,.083,"trim")
            for jj in range(5):
                rig.center(x,yy-.236+.112*jj,z+3.269,.57,.014,.016,"iron")
            rig.tube((x+.47,yy,z+3.399),(x+.47,yy,z+3.728),.027,"iron",9)
    for k in range(5):
        x=x0+2.40+k*3.50
        rig.center(x,center,z+3.47,.087,8.00,.057,"iron")
        for j in (-1,1):
            for off in (1.28,2.37):
                yy=center+j*off
                rig.center(x,yy,z+3.403,.63,.62,.065,"trim")
                rig.center(x,yy,z+3.390,.55,.53,.013,"porcelain")
            yy=center+j*3.10
            rig.tube((x,yy,z+3.469),(x,yy,z+3.728),.021,"iron",9)
            rig.tube((x,yy,z+3.323),(x,yy,z+3.468),.049,"iron",10)
            rig.tube((x,yy,z+3.303),(x,yy,z+3.329),.039,"trim",10)
    for j in (-1,1):
        y=center+j*2.979
        rig.box((x0+2.10,y-.030,z+3.565),(x1-1.93,y+.030,z+3.625),"iron")
    for j in (-1,1):
        y=center+j*4.154
        for x in (x0+4.81,x0+8.75,x0+12.56,x0+16.48):
            rig.tube((x,y,z+3.166),(x,y,z+3.730),.047,"iron",8)
            rig.center(x,y,z+2.93,.44,.61,.361,"iron")
            rig.center(x,y-j*.316,z+2.974,.369,.031,.283,"soffit")
    rig.finish()
    return [soft.name,rig.name]


def report_hall(project,level,name,foot,z,source):
    x0,x1,y0,y1=foot
    dest=project.level_collections[level]
    y=(y0+y1)/2
    stage_x=x0+2.10
    stage_w=8.61
    stage_level=z+.24
    stage=Batch(name+"-stage-equipment","equipment",dest,source,"photo_estimated",name)
    stage.center(stage_x,y,z,3.72,stage_w,.24,"pavilion")
    stage.center(x0+3.96,y,z+.211,.065,stage_w,.031,"trim")
    stage.center(x0+3.86,y-2.88,z,.45,1.22,.12,"trim")
    stage.center(x0+1.31,y+2.80,z+.24,.61,.69,1.06,"timber")
    stage.center(x0+.44,y,z+1.14,.092,5.80,2.10,"trim")
    for dy in (-2.91,2.91):
        stage.center(x0+3.49,y+dy,stage_level,.155,.104,.018,"iron")
    stage.finish()

    monitor=Batch(name+"-floor-return-screen-and-footing","equipment",dest,source,"photo_estimated",name)
    xi=x0+2.88
    for side in (-1,1):
        yy=y+side*.40
        monitor.center(xi+.30,yy,stage_level,.68,.10,.053,"iron")
        monitor.tube((xi+.34,yy,stage_level+.043),(xi+.37,yy,stage_level+.233),.030,"iron",8)
    monitor.center(xi+.34,y,stage_level+.052,.118,.956,.057,"iron")
    monitor.tube((xi+.36,y,stage_level+.088),(xi+.355,y,stage_level+.421),.056,"iron",10)
    base_screen=stage_level+.213
    mon=[(xi,y-.659,base_screen),(xi,y+.659,base_screen),
         (xi+.278,y+.659,base_screen+.606),(xi+.278,y-.659,base_screen+.606)]
    def screen_plate(mesh,poly,depth,mat):
        mesh.surface(poly+[(x+depth,py,h) for x,py,h in poly],
                     [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)
    screen_plate(monitor,mon,.045,"iron")
    smaller=[(xi+.015,y-.631,base_screen+.026),(xi+.015,y+.631,base_screen+.026),
             (xi+.263,y+.631,base_screen+.580),(xi+.263,y-.631,base_screen+.580)]
    screen_plate(monitor,[(x-.021,yy,h) for x,yy,h in smaller],.027,"monitor")
    monitor.finish()

    wedges=Batch(name+"-floor-monitor-wedges","equipment",dest,source,"photo_estimated",name)
    for dy in (-3.52,3.52):
        xx=x0+3.39
        yy=y+dy
        low,rise,half_x,half_y=.102,.354,.342,.407
        points=[(xx-half_x,yy-half_y,stage_level),(xx+half_x,yy-half_y,stage_level),
                (xx+half_x,yy+half_y,stage_level),(xx-half_x,yy+half_y,stage_level),
                (xx-half_x,yy-half_y,stage_level+low),(xx+half_x,yy-half_y,stage_level+rise),
                (xx+half_x,yy+half_y,stage_level+rise),(xx-half_x,yy+half_y,stage_level+low)]
        wedges.surface(points,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],"iron")
        panel=[(xx-half_x+.046,yy-half_y+.04,stage_level+low+.024),
               (xx+half_x-.052,yy-half_y+.04,stage_level+rise-.013),
               (xx+half_x-.052,yy+half_y-.04,stage_level+rise-.013),
               (xx-half_x+.046,yy+half_y-.04,stage_level+low+.024)]
        wedges.surface(panel,[(0,1,2,3)],"soffit")
    wedges.finish()

    trim_ids=hall_perimeter(project,level,name,foot,z,source)
    front=Batch(name+"-32-loose-chairs-and-tables","furniture",dest,source,"documented",name)
    for row in range(4):
        x=x0+5.03+row*1.16
        for col in range(4):
            yy=y+(col-1.5)*1.57
            table(front,x,yy,z,1.5,.50,h=.75,panel=True,turned=True)
            if row==0:
                front.center(x-.269,yy,z+.126,.055,1.548,.603,"timber")
                front.center(x-.300,yy,z+.253,.021,1.335,.312,"pavilion")
                for width,h in ((1.394,.246),(1.394,.570)):
                    front.center(x-.317,yy,z+h,.027,width,.032,"trim")
                for yedge in (-.69,.69):
                    front.center(x-.319,yy+yedge,z+.253,.032,.029,.324,"trim")
                for n in (-1,0,1):
                    dy=yy+n*.244
                    dy_shape=[(dy-.188,z+.406),(dy,z+.467),(dy+.188,z+.406),(dy,z+.343)]
                    face_trim_x(front,x-.342,x-.319,dy_shape,"timber")
                    dy_insert=[(dy-.131,z+.406),(dy,z+.450),(dy+.131,z+.406),(dy,z+.362)]
                    face_trim_x(front,x-.349,x-.340,dy_insert,"trim")
            for side in (-1,1):
                chair(front,x+.57,yy+side*.37,z,-math.pi/2,wide=True,report=True)
        if row==0:
            front.center(x-.265,y,z+.711,.119,6.279,.042,"trim")
            front.center(x-.284,y,z+.094,.055,6.268,.047,"pavilion")
            for spacing in (-1.57,0,1.57):
                front.center(x-.306,y+spacing,z+.133,.039,.060,.571,"pavilion")
    front.finish()

    seats=Batch(name+"-108-auditorium-chairs","furniture",dest,source,"documented",name)
    for row in range(9):
        x=x0+9.93+row*.93
        for block in (-1,1):
            for k in range(6):
                yy=y+block*(.84+k*.582)
                chair(seats,x,yy,z,-math.pi/2,auditorium=True,report=True)
    seats.finish()
    return [stage.name,monitor.name,wedges.name,*trim_ids,front.name,seats.name]


def furnishings(project,level,room,foot,z,kind,source):
    ident=room["id"]
    x0,x1,y0,y1=foot
    x,y=(x0+x1)/2,(y0+y1)/2
    width,depth=x1-x0,y1-y0
    if kind=="assembly":
        return report_hall(project,level,ident,foot,z,source)
    if kind in ("training","roofclass"):
        return training(project,level,ident,foot,z,source,clinic=kind=="roofclass")
    evidence="documented" if kind in RECORD_GROUPS else "inferred"
    role="equipment" if kind in ("plant","electrical","equipment","metro","ramp") else "furniture"
    batch=Batch(ident+"-fitout",role,project.level_collections[level],source,evidence,ident)
    if kind in ("meeting","manager") and width<4.9:
        table(batch,x,y,z,min(width-1.0,1.83),.82,panel=True)
        for yy,rotation in ((y-.80,math.pi),(y+.80,0)):
            for xx in (x-.48,x+.48):
                chair(batch,xx,yy,z,rotation)
        shelf(batch,x,y1-.32,z,min(width-.9,1.81),.39,h=1.47,mode="store")
        display(batch,x+.32,y-.10,z+.755,size=.51)
    elif kind in ("meeting","meeting_l2","manager"):
        n=max(2,min(5,int(width/2.4)))
        for j in range(n):
            xxx=x+(j-(n-1)/2)*1.45
            table(batch,xxx,y-1.26,z,1.41,.69,panel=True)
            table(batch,xxx,y+1.26,z,1.41,.69,panel=True)
            chair(batch,xxx,y-1.91,z,math.pi)
            chair(batch,xxx,y+1.91,z)
        for j in (-1,1):
            xxx=x+j*(n*.72+.28)
            table(batch,xxx,y,z,.72,1.80,panel=True)
            chair(batch,xxx+j*.58,y,z,-j*math.pi/2)
        batch.center(x,y1-.45,z+1.20,min(width-1.00,3.3),.071,1.31,"trim")
        batch.center(x,y+.10,z+2.94,.38,.31,.115,"mechanical")
        for j in range(3):
            batch.center(x+(j-1)*1.63,y,z+3.05,1.30,1.85,.08,"porcelain")
    elif kind in ("reading",):
        # Seats, treads, shelf wall and projection follow the 2024 A2 photograph.
        x,y=8.09,6.40
        for j in range(4):
            zz=z+.158*j
            yy=y+j*.92
            batch.center(x,yy,z,8.13,.90,.151+(.158*j),"timber")
            for c in range(7):
                xxx=x+(c-3)*.96
                if (j+c)%11!=0:
                    batch.center(xxx,yy,zz+.153,.66,.64,.36,
                                 ("upholstery","trim","pavilion","mechanical")[(j+c)%4])
            batch.center(x,yy-.452,z+.02,.65,.035,.109,"trim")
        for j in range(7):
            shelf(batch,x+(j-3)*1.11,10.35,z,.98,.35,2.66)
        batch.center(x,y+1.10,z+3.15,.41,.29,.12,"iron")
        batch.center(x-2.77,y-2.05,z,1.34,1.32,.037,"paving")
    elif kind in ("exhibit","demo"):
        for j in range(4):
            xx=x+(j%2-.5)*min(3.0,width*.39)
            yy=y+(j//2-.5)*3.0
            exhibit_case(batch,xx,yy,z,j)
        for j in range(4):
            yy=y+(j-1.5)*1.40
            batch.center(x1-.42,yy,z+.61,.18,.93,1.36,"timber")
            batch.center(x1-.301,yy,z+.71,.051,.80,1.16,"pavilion")
        if kind=="demo":
            for j in (-1,1):
                soft_seat(batch,x+j*.94,y1-1.7,z,w=1.62)
    elif kind in ("garage","parking","ramp"):
        for row in range(2):
            for j in range(max(1,int(width/2.8))):
                xx=x0+1.46+j*2.75
                yy=y0+.65+row*(depth-1.30)
                batch.center(xx,yy,z,1.70,.17,.088,"concrete")
                batch.center(xx-.91,yy+.19,z+.006,.047,1.08,.008,"trim")
                batch.center(xx+.91,yy+.19,z+.006,.047,1.08,.008,"trim")
        batch.center(x1-.56,y1-.57,z,.51,.43,1.06,"mechanical")
        batch.tube((x0+.39,y+.32,z+2.76),(x1-.22,y+.32,z+2.76),.178,"mechanical")
        for j in range(3):
            ux=x0+.90+j*(width-1.8)/3
            batch.center(ux,y+.32,z+2.47,.42,.49,.12,"iron")
    elif kind=="plant":
        for j in range(4):
            if level=="RF":
                xx=x+(j%2-.5)*2.3
                yy=y+(j//2-.5)*1.72
            else:
                xx=x-3.45+j*2.27
                yy=y1-1.36
            batch.center(xx,yy,z,1.69,1.14,.175,"paving")
            batch.center(xx,yy,z+.173,1.55,1.012,1.11,"mechanical")
            for k in range(7):
                batch.center(xx,yy-.393+k*.121,z+1.28,1.35,.028,.025,"iron")
            batch.tube((xx-.31,yy-.484,z+.63),(xx-.31,yy-.96,z+.64),.051,"iron",8)
    elif kind in ("electrical","equipment","service","storage","archive"):
        for j in range(4):
            xx=x+(j-1.5)*min(1.30,width*.21)
            if kind in ("electrical","equipment"):
                batch.center(xx,y1-1.18,z,.86,.65,2.12,"pavilion")
                batch.center(xx,y1-1.515,z+.34,.80,.024,1.65,"mechanical")
                batch.center(xx+.31,y1-1.552,z+.94,.036,.058,.112,"iron")
            else:
                shelf(batch,xx,y1-1.18,z,1.06,.36,2.06,mode="books" if kind=="archive" else "store")
        for j in (-1,1):
            table(batch,x+j*.93,y-.53,z,1.46,.70,panel=True)
    elif kind=="tea":
        batch.center(x,y1-.65,z,min(width-1.3,3.95),.59,.90,"timber")
        batch.center(x,y1-.65,z+.89,min(width-1.3,3.95),.66,.053,"trim")
        batch.center(x-1.24,y1-.63,z+.94,.51,.45,.46,"mechanical")
        batch.center(x+1.11,y1-.64,z+.94,.46,.46,.39,"iron")
        table(batch,x,y-.74,z,1.57,.83)
        chair(batch,x-.48,y-1.57,z,math.pi)
        chair(batch,x+.48,y+.06,z)
    elif kind=="print":
        for j in range(3):
            xx=x+(j-1)*1.46
            batch.center(xx,y1-.92,z,.81,.74,.71,"mechanical")
            batch.center(xx,y1-.92,z+.72,.74,.57,.29,"porcelain")
            for k in range(3):
                batch.center(xx,y1-1.297,z+.34+k*.14,.61,.018,.026,"iron")
        table(batch,x,y-.96,z,1.91,.86)
        shelf(batch,x,y0+.70,z,2.11,.47,h=1.55,mode="store")
    elif kind in ("front","security","shop"):
        ux=x
        uy=y+(1.95 if kind=="shop" else 1.6)
        batch.center(ux,uy,z,min(3.85,width-1.2),.81,.96,"pavilion")
        batch.center(ux,uy,z+.95,min(3.95,width-1.18),.89,.061,"timber")
        batch.center(ux-.54,uy,z+1.019,.49,.29,.067,"mechanical")
        display(batch,ux+.66,uy,z+1.009,size=.49)
        if kind!="shop":
            soft_seat(batch,ux+max(1.2,width*.25),y-.94,z,w=1.79)
            table(batch,ux-.52,y-1.34,z,1.19,.66,h=.39)
        else:
            for j in (-1,1):
                shelf(batch,ux+j*1.31,y-.74,z,1.08,.45,h=1.90,mode="store")
    elif kind=="metro":
        for ux in (10.84,16.89):
            batch.center(ux,3.35,z,.15,7.85,1.12,"pavilion")
            batch.tube((ux,.21,z+.91),(ux,7.05,z+.91),.039,"iron")
        batch.center(13.9,7.25,z,.96,.50,1.23,"mechanical")
        batch.center(13.9,7.25,z+1.228,.71,.45,.083,"iron")
    elif kind in ("multi",):
        for row in range(4):
            for colt in range(3):
                yy=y0+1.78+row*1.50
                xx=x+(colt-1)*2.14
                table(batch,xx,yy,z,1.96,.45,panel=True)
                for j in (-.53,.53):
                    chair(batch,xx+j,yy+.60,z)
        batch.center(x,y1-.35,z+1.21,2.60,.067,1.30,"trim")
    else:
        if kind=="arc_office" or x0<.50 and y0<3.0:
            x0,x1,y0,y1=4.10,12.93,3.40,10.42
            x,y=(x0+x1)/2,(y0+y1)/2
            width,depth=x1-x0,y1-y0
        if kind=="split":
            # The 9th-floor south suite has an internal return and an actual side opening.
            walls=Batch(ident+"-single-interior-return","wall",project.level_collections[level],source,"photo_estimated",walk="obstacle")
            open_wall(walls,"X",4.89,x0+.13,x0+3.32,z,z+2.85,.114,[(x0+2.07,1.03,2.13)])
            walls.box((x0+3.268,.31,z),(x0+3.38,4.94,z+2.85),"porcelain")
            walls.finish()
            d=Batch(ident+"-suite-open-leaf","door",project.level_collections[level],source,"photo_estimated",walk="obstacle")
            doorway(d,"X",4.89,x0+2.07,1.03,z,2.13,-1)
            d.finish()
            table(batch,x0+1.58,2.22,z,1.78,.73)
            chair(batch,x0+1.58,3.04,z)
            y0=5.4
        if kind=="admin":
            rows,cols=4,5
        else:
            rows=3 if kind=="project" and depth>8 else 2
            cols=max(1,min(5,int(width/2.31)))
        if x0<15.1 and y0<3.0:
            y0=3.7
        for row in range(rows):
            yy=y0+1.12+row*(depth-2.80)/max(1,rows-1)
            yy=min(yy,y1-1.16)
            for j in range(cols):
                if kind=="admin" and row==3 and j==4:
                    continue
                xx=x+(j-(cols-1)/2)*min(2.57,(width-1.13)/max(1,cols))
                desk_w=min(1.80,max(1.11,(width-1.10)/max(1,cols)-.14))
                table(batch,xx,yy,z,desk_w,.67,panel=kind=="admin")
                chair(batch,xx,yy+.63,z)
                display(batch,xx+.25,yy-.13,z+.751)
                batch.center(xx-.42,yy-.095,z,.39,.51,.56,"mechanical")
        for j in (-1,1):
            shelf(batch,x+j*.57,y1-.35,z,.96,.35,h=1.48,mode="store")
    batch.finish()
    return [batch.name]


def base_floor_rooms(project,level,spec,z,top):
    dest=project.level_collections[level]
    key_src=("A-2024-LEASE","A-LAYOUT-INFER")
    wall=Batch(level+"-lease-walls","wall",dest,key_src,"inferred",walk="obstacle")
    door=Batch(level+"-open-room-frames","door",dest,key_src,"inferred",walk="obstacle")
    outline=shape_for(project,level)
    opt=tuple(spec[0])+NORTH_EAST_OFFICES.get(level,())
    primary=2.12
    for is_north,entries in zip((True,False),(opt,spec[1])):
        front=14.72 if is_north else 11.62
        lo,hi=(14.72,26.4) if is_north else (.43,11.62)
        for i,(a,b,kind,name) in enumerate(entries,1):
            side="N" if is_north else "S"
            roomid=f"{level}-{side}{i:02}"
            if kind=="plant":
                roomid="L4-PLANT"
            source=RECORD_GROUPS.get(kind, key_src)
            known=kind in RECORD_GROUPS or (level=="L6" and is_north and a>=24.3) or (level=="L11" and is_north and a>=24.3)
            if level in ("L13","L14") and kind in ("office","demo","project"):
                source=tuple(set(source)|{"A-INCUBATE"})
            if level=="L13" and not is_north and a>=55.55:
                known=True
            room=project.room(roomid,level,name,kind,"documented" if known else "inferred",source,
                              [a,b,lo,hi])
            special_portal=kind in ("assembly","training","multi","admin","parking","ramp","metro")
            width=1.72 if special_portal else 1.05
            center=a+min((b-a)*.54,5.2)
            if kind=="assembly":
                centers=[a+3.01,b-1.87]
            elif kind=="parking":
                centers=[a+2.7,b-2.7] if b-a>9 else [center]
            else:
                centers=[center]
            corridor_independent=level=="L1" and kind in ("metro",)
            keys=[] if corridor_independent else [(v,width,2.42 if special_portal else primary) for v in centers]
            a1=a+.025
            b1=b-.021
            open_wall(wall,"X",front,a1,b1,z,top,.133,keys,"porcelain")
            for dc,dw,dh in keys:
                doorway(door,"X",front,dc,dw,z,dh,1 if is_north else -1)
                room.setdefault("door_locations",[]).append([dc,front,z])
                room["door_approach"]=[dc,front,z]
                room["door_clear_width_m"]=round(dw-.11,3)
            if i<len(entries):
                nxt=entries[i][0]
                if abs(nxt-b)<.12:
                    if is_north:
                        wall.box((b-.066,front-.035,z),(b+.067,26.59,top),"porcelain")
                    else:
                        yy=[]
                        for c,d in zip(outline,outline[1:]+outline[:1]):
                            if min(c[0],d[0])<=b<=max(c[0],d[0]) and abs(c[0]-d[0])>.004:
                                yy.append(c[1]+(d[1]-c[1])*(b-c[0])/(d[0]-c[0]))
                        y=(min(yy)+.165) if yy else .47
                        wall.box((b-.066,y,z),(b+.067,front+.035,top),"porcelain")
            if level=="L1" and kind in ("metro","service"):
                hi_room=11.43
                lo_room=.8
            elif b<24.4 and not is_north:
                lo_room=2.86 if b>=14.1 else 1.63
                hi_room=11.55
            else:
                lo_room=lo+.22
                hi_room=hi-.19
            room["fixture_ids"]+=furnishings(project,level,room,(a+.26,b-.26,lo_room,hi_room),z,kind,source)
            if kind=="plant":
                open_wall(wall,"X",26.33,a+.14,b-.13,z,top,.127,[(25.20,1.0,2.07)])
                doorway(door,"X",26.33,25.20,1.0,z,2.07,1)
    wall.finish()
    door.finish()


def lobby_fit(project,z):
    dest=project.level_collections["L1"]
    meta=("A-REPAIR","A-MAP","A-LAYOUT-INFER")
    for side,x in (("W",3.91),("E",61.73)):
        key=f"L1-{side}-HALL"
        room=project.room(key,"L1",f"{'西' if side=='W' else '东'}大堂","lobby","documented",meta,None)
        set_=Batch(key+"-fittings","furniture",dest,meta,"inferred",key)
        set_.center(x,10.15,z,2.16,.70,1.02,"pavilion")
        set_.center(x,10.15,z+1.02,2.21,.76,.052,"timber")
        display(set_,x+.31,10.17,z+1.073,size=.43)
        soft_seat(set_,x,15.93,z,w=1.72)
        set_.center(x-.85,16.75,z,.42,.42,.68,"trim")
        set_.center(x+.67,10.49,z+.23,.11,.63,.60,"mechanical")
        set_.finish()
        room["fixture_ids"].append(set_.name)


def roof_floor_rooms(project,z):
    dest=project.level_collections["RF"]
    src=("A-RF-ROOM","A-ESRI","A-LAYOUT-INFER")
    walls=Batch("RF-west-classroom-enclosure","wall",dest,src,"inferred",walk="obstacle")
    frame=Batch("RF-west-classroom-frames","window",dest,src,"inferred",walk="obstacle")
    pane=Batch("RF-west-classroom-glass","window",dest,src,"inferred")
    x0,x1,y0,y1=8.16,23.84,15.99,25.04
    end=z+3.23
    open_wall(walls,"X",y1,x0,x1,z,end,.22,[])
    open_wall(walls,"Y",x0,y0,y1,z,end,.22,[(20.34,1.20,2.27)])
    open_wall(walls,"Y",x1,y0,y1,z,end,.22,[])
    from envelope_628 import window
    for lo,hi in zip((x0,12.12,16.06,19.95),(12.12,16.06,19.95,x1)):
        u=lo+.20
        r=hi-.19
        walls.box((lo,y0-.075,z),(hi,y0+.13,z+.89),"porcelain")
        walls.box((lo,y0-.075,z+2.54),(hi,y0+.13,end),"porcelain")
        walls.box((lo,y0-.075,z+.89),(u,y0+.13,z+2.54),"porcelain")
        walls.box((r,y0-.075,z+.89),(hi,y0+.13,z+2.54),"porcelain")
        window(frame,pane,(0,y0-.075),(1,0),u,r,z+.89,z+2.54,2,True,depth=.108)
    cap=Batch("RF-west-classroom-flat-roof","roof",project.roof,src,"inferred")
    cap.box((x0-.12,y0-.166,end),(x1+.12,y1+.17,end+.282),"porcelain")
    cap.finish()
    walls.finish()
    frame.finish()
    pane.finish()
    d=Batch("RF-west-classroom-entry","door",dest,src,"inferred",walk="obstacle")
    doorway(d,"Y",x0,20.34,1.20,z,2.27,1)
    d.finish()
    room=project.room("RF-CLASS","RF","天台西侧多媒体课室","roofclass","documented",src,[x0,x1,y0,y1])
    room["fixture_ids"].extend(furnishings(project,"RF",room,(x0+.27,x1-.27,y0+.26,y1-.22),z,"roofclass",src))
    room["door_approach"]=[x0,20.34,z]
    room["door_axis"]="Y"
    room["door_clear_width_m"]=1.09
    equip=project.room("RF-PLANT","RF","天台机电与检修区","plant","inferred",("A-ESRI","A-GOOGLE","A-LAYOUT-INFER"),[55.1,60.29,17.8,24.5])
    equip["fixture_ids"]+=furnishings(project,"RF",equip,(55.18,60.21,18.8,23.3),z+.76,"plant",equip["source_ids"])







