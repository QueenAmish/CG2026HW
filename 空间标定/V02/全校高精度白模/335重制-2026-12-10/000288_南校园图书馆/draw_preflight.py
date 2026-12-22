"""Create the survey sheets from scratch, without source photographs or previous model data."""
from survey335 import *
from PIL import Image,ImageDraw,ImageFont
import functools
INK='#132f41'; GREY='#546976'; GRID='#DCE4E7'; LIGHT='#f7f9f8'; TEAL='#006C67'; OLIVE='#A8BE90'; WARM='#a45221'; OLD='#C45A47'; SKY='#477B9E'; BRICK='#AD795E'; CLINE='#425d6b'
@functools.lru_cache(None)
def font(sz,b=False):
    return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if b else '')+'.ttc',int(sz))
def tx(x,y,s,size=24,col=INK,anchor='la',bold=False):
    d.text((int(x),int(y)),str(s),font=font(size,bold),fill=col,anchor=anchor)
def ln(ps,col=INK,w=3):d.line([tuple(p) for p in ps],fill=col,width=w,joint='curve')
def poly(ps,fill,col=INK,w=2):d.polygon([tuple(p) for p in ps],fill=fill,outline=col,width=w)
def rect(x,y,x2,y2,fill,col=None,w=2):d.rectangle((min(x,x2),min(y,y2),max(x,x2),max(y,y2)),fill=fill,outline=col,width=w)
def dot(x,y,r=6,col=TEAL):d.ellipse((x-r,y-r,x+r,y+r),fill=col,outline='white',width=2)
def arrow(p,q,col=INK,w=3,s=13):
    p,q=np.array(p),np.array(q);v=q-p;v=v/np.linalg.norm(v);n=np.array([-v[1],v[0]])
    ln([p,q],col,w);poly([q,q-s*v+s*.4*n,q-s*v-s*.4*n],col,col)
def header(no,title,note,dim=(2140,1550)):
    global im,d
    im=Image.new('RGB',dim,LIGHT);d=ImageDraw.Draw(im)
    rect(0,0,dim[0],13,TEAL)
    tx(52,49,'335   /   广州南校园图书馆      ·      现场证据与几何预审    '+no,21,TEAL,bold=True)
    tx(50,91,title,43,INK,bold=True);tx(51,159,note,23,GREY);ln([(52,213),(dim[0]-52,213)],GRID,2)
def save(name):im.save(D/(name+'.png'),optimize=True)
def drawing(x0,y0,k):
    def p(u,v):return (round(x0+u*k),round(y0-v*k))
    return p
def outline(p,fill='#E6EDEE',w=3):
    poly([p(*q) for q in outer],fill,INK,w)
    poly([p(*q) for q in inner],'#e0ead9',TEAL,w)
def strokep(p,ps,col,w):ln([p(*q) for q in ps],col,w)
def area(p,uv,fill,col=None,w=2):
    a,b,c1,e=uv;rect(*p(a,b),*p(c1,e),fill,col,w)
def label(p,u,v,t,sz=20,col=INK,b=False):tx(*p(u,v),t,sz,col,'mm',b)
def compass(x,y,k):
    arrow((x,y),(x-17,y-76),INK,3,16);tx(x-19,y-102,'N',21,INK,'mm',True)
    arrow((x,y),(x,y-76),TEAL,2,10);tx(x+8,y-84,'V',18,TEAL)
    arrow((x,y),(x+78,y),TEAL,2,10);tx(x+85,y-9,'U',18,TEAL)
    ln([(x-16,y+45),(x-16+k*10,y+45)],INK,4);tx(x-16,y+51,'10 m',17,GREY)
def block(x,y,title,lines,step=39,sz=23):
    tx(x,y,title,26,TEAL,bold=True)
    for i,s in enumerate(lines):tx(x,y+50+i*step,s,sz,INK)
def sheet1():
    header('01','两扇读者门的落位','冻结平面、道路、馆方一层导览与相机移动方向独立检验。底图使用建筑轴，图上方偏离投影北方向 12.40°。',(2350,1650))
    p=drawing(479,1492,8.76)
    for u in range(-40,111,10):
        ln([p(u,-7),p(u,140)],GRID,1);label(p,u,-10,str(u),17,GREY)
    for v in range(0,141,10):
        ln([p(-44,v),p(110,v)],GRID,1);label(p,-49,v,str(v),17,GREY)
    for r in c['nearby_roads']:
        pts=to_uv(r['geometry_local']['coordinates'])
        # Draw ground context along the two approaches only.
        if r['osm_id'].endswith(('488','501','531','541')):
            from shapely.geometry import LineString,box
            q=LineString(pts).intersection(box(-44,-7,110,140))
            if not q.is_empty:
                for seg in getattr(q,'geoms',[q]):
                    strokep(p,seg.coords,'#CCD3D5',16);strokep(p,seg.coords,'#FFFFFF',3)
    outline(p)
    for a in fit:dot(*p(*a),5,SKY)
    for i,(x,y) in enumerate(zip(targets,fit)):strokep(p,[x,y],SKY,2)
    for u,v,t in [(35,122,'北区阅览翼'),(48,95,'连接翼'),(62,87,'聚贤厅上方平顶'),(18,57,'新书及书库'),(45,37,'绿庭'),(49,16,'南翼'),(16,6,'学人文库')]:label(p,u,v,t,19,INK,True)
    for idx,(key,(u,v)) in enumerate(axes.items()):
        s=1 if key=='west' else -1
        ov=old[key][1];ou=old[key][0]
        strokep(p,[(ou,ov),(ou-s*26,ov)],OLD,4);dot(*p(ou,ov),8,OLD)
        label(p,ou-s*15,ov+3,'旧轴  %.2f'%ov,18,OLD,True)
        start=(u-s*(24 if s==1 else 25),v)
        arrow(p(*start),p(u,v),TEAL,6,19);dot(*p(u,v),8,TEAL)
        label(p,u-s*13,v-3.7,('西门' if s==1 else '东门')+'  %.2f'%v,20,TEAL,True)
    strokep(p,[w0,w1,(0,lineV(0))],WARM,3)
    for i,a in enumerate([w0,w1]):
        dot(*p(*a),8,WARM);label(p,a[0]+1,a[1]+3,'0'+str(i+1),18,WARM,True)
    for r in audit['emergency_markers']:
        x,y=p(*r['guide_projected_uv']);poly([(x,y-10),(x-9,y+7),(x+9,y+7)],'#D88B43',WARM)
    compass(169,395,8.76)
    block(1515,267,'西门移至西南实翼',[
     '馆方导览直接标“向中央草坪”。',
     '点取两侧门边中点 (664, 444) px，',
     '以 23 处外墙、圆塔和天井转角配准。',
     '独立拟合得到 V = %.2f m。'%checks['west'][1],
     '两次拍摄点相隔 19 秒，移动连线延至',
     'U = 0 时为 V = %.2f m，支持同一翼。'%lineV(0),
     'R03 的平台轴落在西侧书库凹口。',
     '现方案南移 %.2f m，接近横向校道。'%(-audit['gate_checks']['west']['delta_v_m'])])
    block(1515,690,'东门保留第二读者入口身份',[
     '一层图上端两门边中点 (378, 129) px，',
     '配准得到 V = %.2f m。西侧对应电子阅览，'%checks['east'][1],
     '沿绿庭北缘再转南可到 4 号总服务台。',
     '右转复印、乘梯上二层与馆方说明吻合。',
     '东门门轴暂取 %.2f m。东侧外阶短坡接校道。'%A,
     '四个橙三角是导览应急符号的投影，',
     '不能直接据此判定货运口或常开状态。'])
    block(1515,1080,'如何理解误差',[
     '图面上东、左北，以中央草坪及学生宿舍判读。',
     '图中没有印制方位针。蓝线为配准偏差。',
     '同名点误差中位数 %.2f m，最大 %.2f m。'%(np.median(err),err.max()),
     '两组手机的 GPS 和罗盘均无可靠精度声明。',
     '西门机位移动方向只作交叉检查，不能当光轴。',
     '2021 年两处 GPS 贴近或落在主体内。',
     '本次借其看构造，未按照片坐标直接放门。'])
    tx(1515,1495,'P1  ·  W26a/b  ·  W21  ·  E21  ·  R03  ·  V01',20,GREY)
    save('01_入口与旧轴')
def sheet2():
    header('02','从草坪和宿舍方向进馆','按同栋影像重画。钢框、开扇、柱间凹深和石阶数均为方案估算。左侧为西门，右侧为东门。',(2300,1660))
    for start in (60,1170):
        rect(start,256,start+1050,923,'#FFFFFF',GRID)
    x=585;y=843;k=29
    def r(a,b,c,h,f,col=INK,w=2):rect(x+a*k,y-b*k,x+c*k,y-h*k,f,col,w)
    def l(points,col=INK,w=2):ln([(x+a*k,y-b*k) for a,b in points],col,w)
    r(-15,0,15,16.2,'#F3E6DC')
    for a in [-14,-7.5,7.5,14]:r(a-.6,5,a+.6,14,'#D9BBA8',BRICK)
    r(-6.50,4.65,6.50,14.2,'#C7DBE8')
    for a in [-6.5,-5.15,-4.2,-2.6,-1.1,1.1,2.6,4.2,5.15,6.5]:l([(a,4.65),(a,14.2)],CLINE,4 if abs(a)==1.1 else 2)
    for h in [5.95,6.8,8.25,9.15,10.24,11.92,13.22]:l([(-6.5,h),(6.5,h)],CLINE,3)
    for a in [-11,11]:
        for i in range(6):r(a-3.3,13.75+i*.31,a+3.3,13.89+i*.31,'#FFFFFF')
    r(-16,15.9,16,16.3,'#e1e6e0');r(-16,4.12,16,4.71,'#e1e6e0')
    l([(-16,4.43),(16,4.43)],BRICK,3)
    r(-14.95,0,14.95,4.07,'#c3d8e0')
    for j in range(-7,8):l([(1.78*(j+.5),0),(1.78*(j+.5),3.86)],CLINE,3)
    l([(-14.95,2.16),(14.95,2.16)],INK,4);r(-.89,.02,.89,2.16,'#FFFFFF')
    for j in [-1,1]:
        a=j*2.76
        r(a-.28,0,a+.28,3.92,'#EEF1F1')
        for z in [3.45,3.6,3.75]:l([(a-.28,z),(a+.28,z)],INK,3)
        for q in [3.28,7.72,12.16]:
            a=j*q;r(a-.45,0,a+.45,4.12,'#D9BBA8',BRICK);r(a-.47,0,a+.47,.56,'#E2E5E1');r(a-.55,3.86,a+.55,4.12,'#E2E5E1')
    for i,word in enumerate('圖書館'):tx(x+(i-1)*3.1*k,y-5.25*k,word,33,INK,'mm',True)
    for i in range(31):
        margin=6.2 if i<16 else 6.9
        l([(-margin-i*.042,-i*.064),(margin+i*.042,-i*.064)],GREY,1)
    tx(90,282,'W   /   通长柱廊与单组折面窗',26,TEAL,bold=True)
    tx(90,330,'立面展开示意    大阶踏面在下方剖面逐级表达',19,GREY)
    x=1690;y=848;k=44
    r(-11,0,11,11.15,'#F3E6DC')
    r(-11,0,11,4.29,'#c4d9e4')
    for a in [-10,-8,-6,6,8,10]:
        for h1,h2 in [(0,3.9),(4.83,7.62),(8.04,10.87)]:
            r(a-.64,h1,a+.64,h2,'#C4D7E0')
            l([(a,h1),(a,h2)])
    r(-3.6,0,3.6,8.33,'#C4D7E0');r(-3.6,3.84,3.6,5.36,'#EDF0EB')
    for a in [-3.6,-2.7,-1.8,-.9,0,.9,1.8,2.7,3.6]:l([(a,0),(a,8.33)],CLINE,4)
    for z in [2.23,3.77,4.11,5.36,6.44]:l([(-3.6,z),(3.6,z)],INK,4)
    for a in [-2.7,-.9]:r(a+.05,0,a+1.75,2.22,'#FFFFFF')
    for j in [-1,1]:
        r(j*3.65,0,j*4.71,11.15,'#D7B299',BRICK)
        for h1,h2 in [(0,.65),(3.37,3.57)]:r(j*3.6,h1,j*4.78,h2,'#e3e6df')
        r(j*3.61,4.03,j*11.04,4.51,'#e3e6df')
    r(-3.63,7.32,3.63,11.14,'#C2D7E3')
    for j in range(9):l([(-3.6+.90*j,7.32),(-3.6+.90*j,11.14)])
    for z in [8.03,8.90,10.33]:l([(-3.6,z),(3.6,z)])
    core=lambda a:4.36+.93*(1-(a/3.73)**2)
    p0=np.linspace(-3.73,3.73,81)
    poly([(x+a*k,y-core(a)*k) for a in p0]+[(x+a*k,y-(core(a)+.73)*k) for a in p0[::-1]],'#C89D84',INK,3)
    for a in p0[::2]:l([(a,core(a)),(a*1.05,core(a)+.73)],BRICK,1)
    for i in range(4):l([(-2.6,-.155*(i+1)),(3,-.155*(i+1))],INK,2)
    l([(-4.42,-.73),(-3.58,0),(-2.60,0),(-3.43,-.73),(-4.42,-.73)],CLINE,3)
    tx(1200,282,'E   /   砖券与后退的八格玻璃屏',26,TEAL,bold=True)
    tx(1200,324,'中央挑窗下留出格栅顶和券上净空',19,GREY)
    for a1,s1,rs in [(74,'西门剖面  ·  向东入馆',['下 15 级、上 16 级，中央平台、收分侧石和草坡。','砖柱在前，带环圆柱和玻璃门分列其后。','三格上亮同宽，中央通口，两侧另有侧扇。']), (1190,'东门剖面  ·  向西入馆',['四级短阶，南侧有一条直达同一门台的斜坡。','砖券、格栅天花和二层内栏杆分出三个深度。','内屏连续八跨，开口集中在中线偏南。'])]:
        block(a1,976,s1,rs,36,22)
    for i,(u,v) in enumerate([(96,1425),(1210,1425)]):
        q=lambda a,b:(u+37*a,v-37*b)
        def line2(ps,col=INK,w=3):ln([q(*xy) for xy in ps],col,w)
        if not i:
            h0=-4.35;a=2.4
            line2([(0,h0),(a,h0)],GREY)
            for n in range(31):
                h1=h0+4.35/31
                line2([(a,h0),(a,h1),(a+.316,h1)],TEAL,3);a+=.316;h0=h1
                if n==14:line2([(a,h0),(a+1.45,h0)],TEAL);a+=1.45
            line2([(a,0),(26.5,0)],TEAL,5)
            for h in [15.2,17.7,18.6]:line2([(h,0),(h,4.12)],INK,5)
            line2([(13.6,4.12),(26.5,4.12)],INK,8)
            tx(*q(20,2.4),'西门大厅',20,TEAL)
        else:
            line2([(0,-.62),(6,-.62)],GREY)
            for n in range(4):line2([(6+n*.4125,(n-4)*.155),(6+n*.4125,(n-3)*.155),(6+(n+1)*.4125,(n-3)*.155)],TEAL)
            line2([(7.65,0),(26,0)],TEAL,5);line2([(8.2,0),(8.2,4.35)],INK,9);line2([(13.6,0),(13.6,7.3)],SKY,5)
            line2([(13.6,4.5),(26,4.5)],INK,7);line2([(8.2,7.3),(26.0,7.3)],CLINE,7)
            tx(*q(15,2.7),'东入口与电子阅览',20,TEAL)
    save('02_双门构造')
def sheet3():
    header('03','五张导览、主要楼梯与两条到馆路线','上为建筑北端，右为建筑东侧。局部轮廓对齐冻结图，房间与标高保留推定属性。',(2420,1700))
    for idx in range(5):
        x=58+idx*475
        tx(x,253,'0%d  F'%(idx+1),29,TEAL,bold=True)
        p=drawing(x+25,1114,5.37)
        outline(p,'#EAF0F1',2)
        def fill(box,text,clr='#CEDDE5',sz=19):
            a,b,x2,y2=box;area(p,box,clr,CLINE,1);label(p,(a+x2)/2,(b+y2)/2,text,sz)
        if idx<4:
            fill((27.4,10.0,69.9,21.5),['资源建设','馆办及会议','古籍修复','台湾文献'][idx],'#E9D9C9')
            fill((10.9,108,54.5,137.6),['参考阅览','外文与 A–C','人文 D–K','特藏厅'][idx],'#D4E4DC')
            fill((2.3,48.3,23.9,67.7),['新书','现刊','保存本','保存本'][idx])
            fill((41.0,82.2,56.9,106),['查新','社科','社科','特藏'][idx],'#D4E4DC')
            fill((64.9,28.5,74.9,52),['业务','技术','文书','特藏'][idx],'#E5D2BF',17)
            fill((13.0,.4,25.8,10.7),['学人','过刊','保存','保存'][idx],'#E5D2BF',17)
            if idx==0:
                for a,b,t in [(7.6,5.7,'互借'),(20.25,35,'总台'),(54,73,'电子'),(10.5,23.5,'西厅')]:label(p,a,b,t,16,TEAL)
                for pts in [[(-4,W),(12,W),(16,W),(16,56),(29,56),(29,68.5),(48,68.5)],[(83,A),(48,A)]]:
                    strokep(p,pts,TEAL,4);arrow(p(*pts[-2]),p(*pts[-1]),TEAL,3,12)
            else:
                label(p,16,21,['','过刊阅览','保存本','保存本阅览'][idx],17)
                label(p,50,67,['','现报','流通','特藏'][idx],18)
        else:
            for b in [(0,0,26.2,33.4),(26.2,9.46,70.5,24.82),(8.2,33,24.35,47.57),(61.78,24.82,70.49,53.5),(70.49,27.1,75.2,57.8)]:
                area(p,b,'#FBFCFC',GRID,1)
            fill((11.1,108,54.8,137.6),'珍藏馆','#D4E4DC')
            fill((40.4,82.4,57.3,106.2),'珍藏','#D4E4DC')
            fill((56.9,82.4,73.1,98.1),'聚贤厅','#E5D2BF')
            fill((53.2,71.5,60.7,81.5),'贵宾','#E5D2BF',15)
            label(p,14,57,'天台',19);label(p,51,22,'下方为坡屋面',17,GREY)
        for u,v in [(35.4,72),(39,50.5),(68.2,60.5),(58.3,126.6)]:
            area(p,(u-2.1,v-3,u+2.1,v+3),'white',TEAL,2)
            for q in range(1,6):strokep(p,[(u-1.9,v-3+q),(u+1.9,v-3+q)],TEAL,1)
        if idx<4:
            area(p,(16.3,11.4,23.3,14.7),'white',TEAL,2)
            for q in range(1,7):strokep(p,[(16.3+q,11.4),(16.3+q,14.7)],TEAL,1)
        rows=[['西向主阶通西厅，互借在南','经学人文库、绿庭到新书区','东入口右转复印及乘梯','电子阅览和参考区相接'],['南边为连续办公室及会议室','天井东侧为信息技术','北区外文、A–C 和中区现报','西侧过刊与现刊分列'],['南翼临窗设修复工作台','分出水洗、工具、扫描工位','东段文书及数字化','北区 D–K，西侧保存本'],['特藏厅设展屏、手稿陈列桌','北区分出纪念与校史空间','南翼台湾文献','保存本与书库 6 联系'],['西南与南翼不铺满五层','中央平台通塔，西侧设天台','北翼珍藏，东端聚贤厅','前厅、贵宾室和侧梯连通']][idx]
        for j,t in enumerate(rows):tx(x,1164+43*j,t,21,INK)
    ln([(55,1380),(2360,1380)],GRID,3)
    block(58,1412,'标高与书库另列',[
     '地下密集库 / 负一层。西区书库 1–8 使用独立索引；平面、精确插层高度及目录间的用途冲突另表登记。',
     '图示开间、走廊、楼梯宽度与设备不具测绘属性。入口和主要竖向核心优先依据馆方图，模型复核须从校道实走。',
     '来源  P1–P5  ·  CAT  ·  BOOK  ·  ACTION  ·  WORK  ·  LECTURE  ·  RARE  ·  PAPER'],40,22)
    save('03_分层与通行')
def sheet4():
    header('04','分坡、退台、立面开间','以连续航拍的绿庭、双层檐、圆塔和屋顶机房定向。实线为拟设构造，文字列出实拍可见项和仍需推定的计数。',(2360,1650))
    p=drawing(90,1454,8.25)
    outline(p,'#e9ece8')
    for a,b,c1,e,name,clr in [(-.5,-.4,26.3,33.5,'西门翼','#D3E3DE'),(7.9,33.5,24.8,47.55,'连坡','#D3E3DE'),(26.2,9.2,70.7,25.2,'南翼低檐','#D3E3DE'),(61.4,25.2,75.4,57.8,'东廊','#D3E3DE'),(0,47.55,24.5,68.4,'书库','#C3D9D2'),(24.3,68.5,39.2,81.8,'露台','#E6DAC8'),(39,67,57.7,123,'北脊','#BFD6CE'),(10.6,106.5,56,127.8,'高檐','#BFD6CE'),(10.6,127.8,56,138.4,'低檐','#D3E3DE'),(57.7,82.6,73.4,98.36,'平顶','#E6DAC8'),(57.5,110.2,62.9,128.2,'','#E6DAC8'),(39,58,79.44,82.6,'东横翼','#C3D9D2')]:
        area(p,(a,b,c1,e),clr,INK,2);w,h=c1-a,e-b
        if clr!='#E6DAC8':
            if w>=h:q0=(a+h*.4,(b+e)/2);q1=(c1-h*.4,(b+e)/2);legs=[[(a,b),q0,(a,e)],[(c1,b),q1,(c1,e)]]
            else:q0=((a+c1)/2,b+w*.4);q1=((a+c1)/2,e-w*.4);legs=[[(a,b),q0,(c1,b)],[(a,e),q1,(c1,e)]]
            for line in [*legs,[q0,q1]]:strokep(p,line,TEAL,2)
        if name:label(p,(a+c1)*.5,(b+e)*.5-2,name,17,INK,True)
    for i in range(10):strokep(p,[(18+3.15*i,127.6),(18+3.15*i,131.8)],CLINE,5)
    area(p,(17.4,25.5,22.5,31.8),'white',SKY,3)
    for j in range(1,5):strokep(p,[(17.4+j,25.55),(17.4+j,31.6)],SKY,1)
    dot(*p(23.9,78.5),35,TEAL);label(p,23.9,78.5,'塔',18,'#FFFFFF',True)
    label(p,42,35,'庭院留空',21,TEAL,True);compass(136,395,8.25)
    for j,(t,caption,num) in enumerate([
      ('西   W','西南翼实墙与折窗同檐；下方柱廊向北延伸。书库凹口保留。',14),
      ('东   E','门下层有宽廊、排水管、实梁；上层砖墩间隔窄长窗。东北端平顶。',16),
      ('北   N','双檐之间约十道斜撑清楚。低层树冠遮挡，窗轴暂随阅览网格。',10),
      ('南   S','天窗靠西，横脊和檐沟向东延伸。下层按修复室采光与轴距推定。',13)]):
        x=891;y=282+310*j
        tx(x,y,t,25,TEAL,bold=True);tx(x+145,y,caption,22,INK)
        w=1315;h=174
        rect(x,y+78,x+w,y+78+h,'#E5E8E7',CLINE,2)
        for i in range(num):
            dx=w/num;u=x+(i+.5)*dx
            for level in range(4):
                if j==0 and 8<=i<=11 or j==1 and 5<=i<=7:continue
                f=y+83+level*43;rect(u-.30*dx,f,u+.30*dx,f+31,'#BDCFCF',CLINE,2);ln([(u,f),(u,f+31)],CLINE,2)
        rect(x-10,y+65,x+w+10,y+77,TEAL)
        if j==0:
            l=x+w*8/num;r=x+w*12/num
            rect(l,y+79,r,y+197,'#C2D6E0',CLINE)
            rect(l,y+198,r,y+252,'#B4C9D6',CLINE)
            for i in range(10):ln([(l+(r-l)*i/9,y+80),(l+(r-l)*i/9,y+252)],CLINE,2)
            rect(x,y+194,x+w,y+204,'#FFFFFF',CLINE)
            for i in range(14):rect(x+20+i*96,y+204,x+31+i*96,y+251,BRICK)
        if j==1:
            l=x+w*5/num;r=x+w*8/num
            rect(l,y+80,r,y+251,'#BACED8',CLINE)
            for i in range(9):ln([(l+(r-l)*i/8,y+82),(l+(r-l)*i/8,y+250)],CLINE,3)
            ln([(xx,y+166-23*(1-((xx-(l+r)/2)/((r-l)/2))**2)) for xx in range(int(l),int(r+1))],BRICK,12)
        if j==2:
            rect(x+34,y+39,x+w-50,y+52,TEAL);rect(x+60,y+53,x+w-74,y+65,CLINE)
            for i in range(10):ln([(x+210+i*93,y+53),(x+200+i*93,y+83)],'#FFFFFF',6)
    tx(53,1558,'开间图为分区读图示意，遮挡面只标节奏，不能把图上重复格数当作可核实的摄影计数。具体构造详见逐面清单。',22,GREY)
    save('04_屋面与开间')
if __name__=='__main__':
    sheet1();sheet2();sheet3();sheet4()

