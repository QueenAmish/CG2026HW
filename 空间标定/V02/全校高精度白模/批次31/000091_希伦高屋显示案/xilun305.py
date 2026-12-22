from pathlib import Path
import sys
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent))
from detail31 import *
P=Part(D,'希伦高屋 · 北门与南廊')
F=21.105;U=24.945;C=28.582
P.level('L1',F);P.level('L2',U)
P.path_paving('院北接路',(-1.36,1.36,7.65,11.94),6,9)
P.start('北门三级石阶','stair','support',basis='Photo')
P.box(0,5.799,(F+20.44)/2,4.4,1.822,F-20.44,'stone')
for j in range(3):
 top=20.684+(F-20.684)*j/3
 P.box(0,7.53-j*.331,(top+20.43)/2,3.296,.331,top-20.43,'stone')
P.end(.005)
P.route('GATE','L1',[(0,y,P.ground(0,y)+.012)for y in [11.65,10.48,9.48,8.16]]+[(0,7.53-j*.331,20.684+(F-20.684)*j/3)for j in range(3)]+[(0,6.46,F),(0,5.35,F),(0,4.46,F),(0,3.22,F)])
P.start('高台石座','site','support')
P.box(0,0,20.397,22.85,9.986,1.074,'stone')
for s in (-1,1):
 P.box(s*11.506,0,20.639,.16,10.014,.188,'slate')
 P.box(0,s*5.109,20.621,22.846,.246,.223,'slate')
P.end()
for j,(x,y)in enumerate([(11.49,0),(-11.49,0),(3,5.11),(2,-5.11)]):P.contact('foot'+str(j),x,y,20.733 if j<2 else 20.7325)
P.contact('entry',0,5.56,F)
P.start('北门双白柱','column','obstacle',basis='Photo')
for x in [-1.728,1.728]:P.post(x,6.224,F,3.225,.236)
P.box(0,5.78,F+3.332,4.65,2.168,.214,'white')
P.box(0,6.775,F+3.463,4.732,.17,.116,'stone')
P.box(0,5.83,F+3.53,4.72,2.152,.069,'tile')
for x in (-1.977,1.977):P.rod((x,6.485,F+3.43),(x,4.88,F+4.446),.042,'metal')
P.end(.005)
for lv,z,top in [('L1',F,U),('L2',U,C)]:
 h=top-z
 P.start(lv+' · 门厅楼板','floor','support')
 if lv=='L1':P.box(0,0,z-.093,22.67,9.833,.186,'floor')
 else:
    for x in (-6.35,6.35):P.box(x,0,z-.092,9.97,9.833,.184,'floor')
    P.box(0,3.571,z-.092,2.73,2.691,.184,'floor')
    P.box(0,-3.322,z-.092,2.73,3.189,.184,'floor')
 P.end()
 front=[(x,1.277,.764,2.59,.159)for x in [-9.85,-7.09,-4.638,-2.774,2.86,5.69,7.65,9.555]]
 front.append((0,1.86,0,2.676,.33)if lv=='L1'else(0,1.644,.784,2.62,.158))
 south=[(x,1.218,.772,2.58,.158)for x in [-7.75,-3.37,3.44,7.46]]+[(x,1.242,0,2.468,.126)for x in [-9.935,-5.5,5.55,9.748]]
 for side,ox,oy,ang,length,ops in [('北',0,4.745,pi,22.53,front),('南',0,-1.898,0,22.53,south),('西',-11.183,1.42,-pi/2,6.35,[(-1.87,1.39,.768,2.6,.14),(.28,1.09,.76,2.58,.13),(2.036,.968,.85,2.59,.11)]),('东',11.183,1.42,pi/2,6.35,[(-1.74,1.163,.811,2.49,.17),(.073,1.21,.79,2.54,.174),(2.144,1.193,.815,2.57,.177)])]:
    P.start(lv+side+' · 弓顶实墙','wall',basis='Photo');P.wall(ox,oy,ang,length,z,h,ops,.311);P.end()
    P.start(lv+side+' · 深色木窗与百叶','window',basis='Photo')
    for op in ops:
        P.trim(ox,oy,ang,z,op,kind='entry'if op[2]==0 else 'window',bars=3,panes=4)
        if op[2]>0 and side in ['南','东']:
            for s in [-1,1]:
                r=op[0]+s*(op[1]*.5+.131)
                def v(u):return (ox+cos(ang)*u+.191*sin(ang),oy+sin(ang)*u-.191*cos(ang))
                P.box(*v(r),z+1.692,.228,.048,1.831,'wood',ang)
                for j in range(18):P.box(*v(r),z+.881+j*.094,.204,.084,.021,'slate',ang)
    P.end(.002)
 # Passage in the north half feeds the deep end rooms directly. Two south side galleries are open.
 for side in [-1,1]:
    P.start(lv+'翼间墙'+str(side),'wall')
    P.wall(side*1.458,1.435,pi/2,6.38,z,h-.18,[(1.631,1.162,0,2.387,0)],.16,'paint')
    P.wall(side*6.771,1.424,pi/2,6.34,z,h-.18,[(1.65,1.094,0,2.367,0)],.14,'paint')
    P.end()
    P.start(lv+'室门'+str(side),'door')
    for x in (1.458,6.771):P.trim(side*x,1.425,-side*pi/2,z,(-side*1.65,1.07,0,2.345,0),kind='room')
    P.end(.002)
    for j in [0,1]:
        num=('E' if side==1 else'W')+str(j+1)
        cx=side*(4.15 if j==0 else 8.93)
        if lv=='L1' and side<0 and j==0:
            P.furniture(lv,num,'reception','博雅接待室')
            P.desk(-4,.85,z,pi,True,2.2);P.chair(-4,.19,z,pi)
            for x in [-3.51,-4.44]:P.chair(x,1.55,z)
            P.shelf(-2.78,-1.413,z,pi)
        elif lv=='L2'and j==0:
            P.furniture(lv,num,'seminar','读书小组研讨室'if side<0 else '教师小会议室')
            P.box(side*1.603,.174,z+1.606,.11,2.99,1.36,'slate')
            for yy in [-1.342,1.69]:P.box(side*1.62,yy,z+1.6,.15,.049,1.463,'wood')
            P.box(side*1.655,.174,z+.894,.222,3.08,.068,'wood_light')
            for x in [-1.2,0,1.2]:
                for y in [-.45,1.11]:
                    P.desk(cx+x,y,z,-side*pi*.5,False,1.185,.53);P.chair(cx+x+side*.426,y,z,-side*pi/2)
            P.shelf(cx+side*.16,4.311,z,0,2.15)
        elif j==1 and side==-1:
            P.furniture(lv,num,'reading','阅览与书库')
            P.desk(cx,.117,z,.0,False,2.03,.85)
            for y in [-.655,.878]:
                for x in [-.5,.5]:P.chair(cx+x,y,z,pi if y<0 else 0)
            for y in [1.57,3.46]:P.shelf(-10.669,y,z,pi/2,1.72,2.125)
        else:
            P.furniture(lv,num,'office','学院办公室')
            for y in [0.,1.58]:
                P.desk(cx,y,z,pi/2);P.chair(cx-.695,y,z,pi/2)
            P.shelf(cx+.71,4.31,z,0,1.932)
        P.done()
        P.route(lv+num,lv,[(0,3.255,z),(side*.96,3.07,z),(side*2.4,3.07,z),(cx,3.075,z)])
        if lv=='L2' and j==1:
            t=9.748 if side>0 else -9.935
            P.route(lv+'-porch'+num,lv,[(cx,3.075,z),(t,2.665,z),(t,-1.12,z),(t,-1.87,z),(t,-3.21,z)])
P.start('宽梯与折返平台','stair','support')
path=[(0,3.22,F),(-.688,2.49,F)]
for i in range(22):
    j=i if i<11 else 21-i
    x=-.681 if i<11 else .681;y=2.218-.13-j*.26;top=F+(U-F)*(i+1)/22
    P.box(x,y,top-.114,1.307,.285,.228,'wood')
    path.append((x,y,top))
    if i==10:
        P.box(0,-1.187,top-.119,2.709,1.089,.238,'wood')
        path.extend([(-.681,-1.298,top),(.681,-1.298,top)])
path.extend([(.681,2.487,U),(0,3.214,U)])
P.end(.003);P.route('F-U','L2',path)
P.start('梯侧握杆与廊栏','railing')
for off in (0,11):
 def hand(j):
    return (-.058 if off==0 else .058,2.088-.26*(j if off==0 else 10-j),F+.931+(off+j+1)*(U-F)/22)
 P.rod(hand(0),hand(10),.049)
 for j in range(11):
    x,y,z=hand(j);P.box(x,y,z-.465,.049,.051,.943,'wood')
P.box(-.671,2.242,U+.51,1.374,.125,1.03,'wood')
P.end()
# Real arcade shoulders and brick piers. East and west return two arches each.
P.start('南廊底层砖拱','wall',basis='Photo')
P.wall(0,-4.732,0,22.623,F,U-F,[(i*3.167,2.52,.0,1.924,1.197)for i in range(-3,4)],.392)
for s in [-1,1]:
 P.wall(s*11.128,-3.288,pi/2,2.486,F,U-F,[(-.595,.958,0,2.36,.48),(.595,.958,0,2.36,.48)],.386)
P.end()
P.start('南廊坐凳花栏与柱础','balustrade',basis='Photo')
def gap(x,y,a,span,z,n,upper):
 def here(t):return (x+t*cos(a),y+t*sin(a))
 P.box(x,y,z+.136,span,.268,.272,'brick',a)
 P.box(x,y,z+.814,span+.015,.337,.113,'stone',a)
 for i in range(n):
    u,v=here(-span*.5+(i+.5)*span/n)
    if upper:
        for l,h,r,s in [(.27,.333,.081,.082),(.333,.425,.062,.05),(.425,.567,.05,.075),(.567,.726,.075,.036),(.726,.768,.083,.083)]:
            P.rod((u,v,z+l),(u,v,z+h),r,'tile',s,10)
    else:P.box(u,v,z+.518,span/n*.43,.237,.506,'brick',a)
for j in range(-3,4):
    gap(3.167*j,-4.729,0,2.54,F,7,False);gap(3.167*j,-4.729,0,3.084,U,14,True)
for s in [-1,1]:
    for t in [-.595,.595]:
        gap(s*11.13,-3.288+t,pi/2,.968,F,3,False)
        gap(s*11.13,-3.288+t,pi/2,1.195,U,6,True)
    P.box(s*11.097,-4.674,U+(C-U)/2,.491,.472,C-U,'brick')
    P.post(s*11.128,-3.433,U,C-U-.215,.131)
    P.post(s*11.128,-3.15,U,C-U-.215,.131)
for i in [-2.5,-1.5,-.5,.5,1.5,2.5]:
    for t in (-.144,.144):P.post(i*3.167+t,-4.715,U,C-U-.215,.128)
P.box(0,-4.705,C-.112,22.78,.441,.231,'white')
for s in [-1,1]:P.box(s*11.132,-3.276,C-.11,.392,2.571,.229,'white')
P.end()
P.start('连檐压线与通风山花','roof',basis='Photo')
P.hip(0,.185,24.842,11.807,C+.139,2.812,13.33)
for side in [-1,1]:
    # The small gable faces sit under the return of the hipped roof.
    for j in range(13):
        x=side*(11.65-.108*j)
        P.box(x,-1.063,C+.22+j*.088,.141,3.82-.277*j,.076,'slate')
    a=(side*11.82,-3.12,C+.122);b=(side*11.82,.987,C+.122);t=(side*11.73,-1.063,C+1.41)
    for i,f in enumerate((a,b)):
        u=list(f);u[0]=side*9.58;u[2]=C+1.405 if i else C+1.30
        r=(side*9.516,-1.063,C+1.59)
        poly=[f,t,r,tuple(u)]
        if np.cross(np.array(t)-f,np.array(r)-f)[2]<0:poly=poly[::-1]
        P.panel(poly,.133,'roof');P.rod(f,t,.091,'wood')
    for v in np.linspace(-4.29,4.34,9):
        P.rod((side*11.26,v,C-.75),(side*12.125,v,C-.049),.066,'wood',n=4)
    P.box(side*5.74,1.16,C+1.76,.811,.727,3.55,'brick')
    P.box(side*5.74,1.16,C+3.565,1.026,.909,.142,'stone')
P.end()
P.start('北门校牌及砖墩收口','trim',basis='Photo')
P.box(-1.544,4.922,22.705,.49,.086,.806,'bronze')
for s in (-1,1):
 P.box(s*11.217,4.772,F+3.757,.465,.369,7.514,'brick_trim')
 P.box(s*11.15,-1.972,F+3.757,.396,.405,7.514,'brick_trim')
 P.rod((s*10.642,4.976,F),(s*10.642,4.976,C),.056,'metal')
 for z in (U-.06,U+.087,F+.014):
    P.box(0,s*4.919,z,22.846,.129,.102,'brick_trim');P.box(s*11.348,0,z,.117,9.717,.101,'brick_trim')
P.end(.003)
P.meta['building_name']='希伦高屋 · 305';P.meta['model_scope']='R19.4 独立替代显示，保留原编号和旧版091'
P.save()
