from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from detail31 import *
P=Part(D,'东北区304 · 美臣屋二号')
Z=[18.73,21.61,25.03,28.45]
X=6.28;Y=5.98
L=['B1','L1','L2','A1']
# The low west porch, its side cheeks and the door are built around the shared centre line.
P.path_paving('西南校道短接',(-10.58,-8.916,-.91,1.45),5,5)
P.start('西门砖阶及门台','stair','support',basis='Photo')
P.box(-6.975,.27,21.19,1.39,2.52,.84,'brick')
for j in range(4):
    h=20.86+.15*(j+1);P.box(-8.756+j*.31,.27,(h+20.62)/2,.31,1.9,h-20.62,'stone')
P.end(.005)
P.start('门台砖栏与花板','balustrade',basis='Photo')
for s in (-1,1):
    y=.27+s*1.107
    P.box(-6.98,y,21.69,1.405,.274,.18,'brick')
    P.box(-6.98,y,22.37,1.455,.31,.108,'stone')
    for j in range(7):
        x=-7.56+j*.195
        for lo,hi,r0,r1 in [(21.778,21.886,.072,.043),(21.886,22.18,.043,.078),(22.18,22.323,.078,.048)]:
            P.rod((x,y,lo),(x,y,hi),r0,'tile',r1)
    for j in range(4):
        h=21.03+.15*j;P.box(-8.756+j*.31,y,(20.69+h)/2,.31,.267,h-20.69,'brick')
    P.box(-7.57,y,21.72,.212,.298,1.31,'brick')
P.end(.003)
for s in (-1,1):
    P.path_paving('南北檐下散水'+str(s),(-6.54,6.54,5.983 if s>0 else -6.341,6.341 if s>0 else -5.983),24,1)
    P.path_paving('东侧及西侧小径'+str(s),(6.282 if s>0 else -6.61,6.61 if s>0 else -6.282,-5.94,5.94),1,23)
for j,(a,b)in enumerate([(-5.2,6.15),(3.42,-6.14),(6.446,.17),(-6.46,-4.16)]):P.contact('base'+str(j),a,b,P.ground(a,b)+.012)
P.contact('porch',-6.74,.27,Z[1])
P.start('防潮基座与地窖四壁','wall')
for s in [-1,1]:
 P.box(s*6.13,0,20.04,.30,11.96,2.82,'slate')
 P.box(0,s*5.83,20.04,11.96,.30,2.82,'slate')
 for h,d in [(21.41,.12),(21.545,.105)]:
    P.box(s*6.15,0,h,.368,12.028,d,'stone');P.box(0,s*5.86,h,11.94,.307,d,'stone')
P.end(.003)
entr=[(-9.95,.27,P.ground(-9.95,.27)+.012),(-9,.27,P.ground(-9,.27)+.012)]+[(-8.756+j*.31,.27,21.01+j*.15)for j in range(4)]+[(-7.37,.27,21.61),(-6.57,.27,21.61),(-5.5,.27,21.61),(-2.6,.27,21.61)]
P.route('street','L1',entr)
for i,(k,z) in enumerate(zip(L,Z)):
    P.level(k,z)
    P.start(k+' · 净空楼板','floor','support')
    if i==0:P.box(0,0,z-.09,12.04,11.39,.18,'stone')
    else:
        for s in (-1,1):P.box(0,s*3.7475,z-.085,12.54,4.445,.17,'floor')
        P.box(-3.1375,0,z-.085,6.265,3.05,.17,'floor');P.box(5.4425,0,z-.085,1.655,3.05,.17,'floor')
    P.end()
    if i<3:
        top=Z[i+1];dh=(top-z)/20
        P.start(k+' · 双跑至'+L[i+1],'stair','support')
        path=[(-2.6,.27,z),(-1.35,-.752,z),(-.22,-.752,z)]
        for j in range(20):
            x=.165+.33*(j if j<10 else 19-j);y=-.753 if j<10 else .753
            high=z+dh*(j+1)
            P.box(x,y,high-.119,.33,1.426,.238,'wood');path.append((x,y,high))
            if j==9:
                P.box(3.95,0,high-.109,1.30,2.99,.218,'wood')
                path.extend([(3.946,-.753,high),(3.946,.753,high)])
        P.end(.002);path.extend([(-.25,.753,top),(-1.37,.753,top),(-2.6,.27,top)])
        P.route(k+'-'+L[i+1],L[i+1],path)
        if i==0:P.route('lower','B1',path[::-1])
        P.start(k+' · 梯心实木护栏','railing')
        for j0 in [0,10]:
            def point(j):return (.165+.33*(j if j0==0 else 9-j),-.067 if j0==0 else .067,z+(j+j0+1)*dh+.924)
            P.rod(point(0),point(9),.054,'wood',n=14)
            for j in range(10):
                x,y,h=point(j);P.box(x,y,h-.46,.052,.056,.935,'wood')
        P.end(.002)
    if i>0:
        P.start(k+' · 梯井东栏','wall')
        P.box(4.668,0,z+.521,.148,3.09,1.042,'wood')
        if i==3:
            for d in [-1,1]:P.box(2.29,d*1.557,z+.48,4.64,.15,.96,'wood')
            P.box(-.045,-.755,z+.48,.09,1.54,.96,'wood')
        P.end()
    if i==3:continue
    H=Z[i+1]-z
    for sy in (-1,1):
        ops=[(-3.67,1.088,0,2.224,0),(-.83,1.036,0,2.224,0)]
        P.start(k+' · 廊墙'+str(sy),'wall')
        P.wall(0,sy*1.61,0,12.02,z,H-.17,ops,.164,'paint')
        P.box(-2.07,sy*3.71,z+(H-.17)/2,.13,4.04,H-.17,'paint')
        P.end()
        P.start(k+' · 内门'+str(sy),'door')
        for op in ops:P.trim(0,sy*1.61,pi if sy<0 else 0,z,(op[0]*sy,*op[1:]),kind='room')
        P.end(.003)
        for j in [0,1]:
            cx=-4.02 if j==0 else 1.87;cy=sy*3.72
            room=('S'if sy==-1 else'N')+str(j+1);entry=ops[j][0]
            P.route(k+room,k,[(-2.56,0,z),(entry,sy*.68,z),(entry,sy*1.62,z),(entry,sy*2.14,z)])
            if i==0:
                P.furniture(k,room,'archive'if j else 'utility','文献密架'if j else '设备柜室')
                for x in ([.42,2.2,4.13]if j else [-5.18,-3.55]):P.shelf(x,sy*5.12,z,pi if sy<0 else 0,1.32,1.89,j==1)
                if j:
                    for x in [2,4.1]:P.shelf(x,sy*3.25,z,pi if sy<0 else 0)
                else:
                    P.box(-4.86,cy,z+.64,.92,.61,1.28,'metal')
                    for l in range(9):P.box(-4.39,cy,z+.28+l*.065,.031,.408,.027,'joint')
            elif i==1 and j==1 and sy>0:
                P.furniture(k,room,'meeting','资料讨论室')
                P.desk(2.31,3.675,z,0,False,3.58,1.07)
                for side in [-1,1]:
                    for x in [1.1,2.,2.9,3.8]:P.chair(x,3.675+side*.862,z,pi if side<0 else 0)
                P.box(-1.946,3.98,z+1.55,.082,2.108,1.17,'slate')
            else:
                P.furniture(k,room,'office','调研室'if j else'教员办公室')
                for x in ([.4,2.48,4.59]if j else [-4.47]):
                    P.desk(x,sy*4.29,z,pi if sy>0 else 0);P.chair(x,sy*3.65,z,pi if sy>0 else 0)
                P.shelf(5.7 if j else -2.426,sy*3.11,z,-pi/2,1.432)
            P.done()
    if i==0:continue
    for side,ox,oy,ang,l,centers in [('西',-6.141,0,-pi/2,11.96,[-4.31,-2.32,-.27,2.37,4.55]),('东',6.141,0,pi/2,11.96,[-4.15,-1.24,1.09,3.88]),('南',0,-5.841,0,12.005,[-4.61,-2.67,.14,3.08,4.89]),('北',0,5.841,pi,12.005,[-4.51,-2.72,0,3.52])]:
        ops=[]
        for j,x in enumerate(centers):
            door=side=='西' and j==2 and i==1
            if door:ops.append((x,1.55,0,2.20,.64))
            else:
                narrow=(side in ('东','西')and j in [1,3])or (side=='北'and j==2)
                ops.append((x,.802 if narrow else 1.205,1.01 if narrow else .824,2.61 if i==1 else 2.585,0))
        P.start(k+side+'开洞砖墙','wall',basis='Photo');P.wall(ox,oy,ang,l,z,H,ops,.278);P.end()
        P.start(k+side+'窗格与门套','window',basis='Photo')
        for op in ops:P.trim(ox,oy,ang,z,op,kind='entry'if op[2]==0 else'window',bars=2 if op[1]<1. else 3,panes=5)
        P.end(.002)
    P.start(k+' · 旧檐砖带','trim',basis='Photo')
    for s in [-1,1]:
        for h,t,r in [(H-.146,.059,.063),(H-.068,.092,.115)]:
            P.box(0,s*(Y+.5*r),z+h,2*X+r*2,r,t,'brick_trim');P.box(s*(X+r/2),0,z+h,r,2*Y,t,'brick_trim')
    P.end(.003)
P.start('阁楼矮墙与托檐','wall',basis='Photo')
for s in [-1,1]:
    P.box(s*6.143,0,28.941,.272,11.96,.982,'brick');P.box(0,s*5.845,28.941,12.02,.27,.982,'brick')
    for x in np.linspace(-5.64,5.64,15):
        P.box(x,s*6.48,29.165,.105,1.04,.152,'wood')
        P.rod((x,s*5.96,28.49),(x,s*6.802,29.155),.073,'wood',n=4)
        P.box(s*6.765,x,29.165,1.048,.104,.151,'wood')
        P.rod((s*6.24,x,28.494),(s*7.123,x,29.155),.075,'wood',n=4)
P.end()
P.start('双烟囱和瓦顶','roof',basis='Photo');P.hip(0,0,14.56,13.87,29.424,2.966,1.71)
for x,y,t in [(-3.677,2.37,32.51),(3.2,-3.81,31.83)]:
    P.box(x,y,(29.05+t)/2,.58,.67,t-29.05,'brick')
    for dz,d in [(0,.774),(-.166,.701)]:P.box(x,y,t+dz,d,d+.06,.087,'brick_trim')
    P.box(x,y,t+.068,.45,.515,.055,'joint')
P.end()
P.furniture('A1','loft','storage','阁楼资料箱与修护工作台')
for x,y in [(-2,2.54),(-2.74,2.61),(-3.65,2.5),(.71,-2.4),(2.23,-2.45)]:
    P.box(x,y,28.73,.691,.55,.56,'wood');P.box(x,y,29.027,.723,.57,.058,'wood_light')
P.desk(-3.65,-.641,28.45,pi/2,False);P.chair(-4.26,-.62,28.45,pi/2);P.done()
P.start('入口铭牌与外墙明管','trim',basis='Photo')
P.box(-6.323,.27,24.651,.076,1.58,.258,'wood')
P.box(-6.307,-1.157,23.17,.05,.357,.249,'bronze')
for sy in [-1,1]:
 for sx in [-1,1]:
    x=sx*6.352;y=sy*5.51
    P.rod((x,y,20.98),(x,y,29.242),.061,'metal')
    for z in [21.66,24.31,26.51,28.42]:P.box(x,y,z,.215,.142,.037,'metal')
P.end()
P.meta['building_name']='美臣屋二号 · 304';P.meta['model_scope']='B1 L1 L2 A1，层高、房间布局、立面推定'
P.meta['subgrade']=[-6.132,-5.821,6.132,5.821]
P.save()
