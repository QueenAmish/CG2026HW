"""Mason Lodge II. North portal, enclosed court and west return read independently of the former west-door scheme."""
from pathlib import Path
import sys
d=Path(__file__).resolve().parent;sys.path.insert(0,str(d.parent))
from revision32 import *
P=Rev(d,'美臣屋二号 · 陈耀真毛文书故居')
P.remove('西南校道短接','西门砖阶及门台','门台砖栏与花板','南北檐下散水1','入口铭牌与外墙明管','L1-N2')
for lv in ['L1','L2']:P.remove(lv+'西开洞砖墙',lv+'西窗格与门套',lv+'北开洞砖墙',lv+'北窗格与门套',lv+' · 旧檐砖带')
F=21.61;U=25.03;A=28.45;y=5.841;X=6.28;door=2.04
P.meta['site_contacts']=[v for v in P.meta['site_contacts'] if v['id']not in ('base0','porch')]
P.meta['paths']=[v for v in P.meta['paths']if v['id']!='street']
def wall(name,base,ang,span,z,ops):
 P.start(name+'砖壁','wall',basis='CC-89-1')
 P.wall(*base,ang,span,z,3.42,ops,.278);P.end()
 P.start(name+'实窗','window',basis='CC-89-2'if ang==pi else'CC-89-1')
 for x,w,b,t,r in ops:
    if w<.49 or b==0:continue
    P.trim(*base,ang,z,(x,w,b,t,r),bars=4 if w>1.16 else 2,panes=5)
 P.end(.002)
for z,lv in [(F,'首层'),(U,'二层')]:
 west=[(-3.457,1.387,.692,2.758,0),(.018,.562,1.005,2.594,0),(3.612,1.486,.668,2.747,0)]
 north=[(-4.526,1.313,.686,2.755,0),(-door,1.479,0,2.206,.653),(-.524,.398,1.037,2.065,0),(.952,.398,1.037,2.065,0),(2.534,1.11,.943,2.294,.508),(4.826,1.338,.644,2.752,0)]
 if lv=='二层':
    west=[(s,w,.781 if w>1 else .885,2.849,0)for s,w,b,t,r in west]
    north=[(-4.54,1.302,.746,2.785,0),(-door,.899,1.204,2.798,0),(-.41,1.405,.653,2.795,0),(2.412,1.21,.715,2.859,0),(4.916,1.38,.698,2.79,0)]
 wall(lv+'西',(-6.141,0),-pi/2,11.96,z,west)
 wall(lv+'北',(0,y),pi,12.00,z,north)
P.start('中段舊檐及砖带','trim',basis='CC-89-1')
for s in [-1,1]:
 for j in range(2):
    for i in range(107):P.box(-6.245+i*.117,s*6.005,U-.102+j*.187,.112,.083,.182,'brick_trim')
    for i in range(100):P.box(s*6.313,-5.923+i*.1196,U-.102+j*.187,.082,.114,.182,'brick_trim')
 P.box(s*6.284,0,U-.223,.11,11.997,.043,'stone')
 P.box(0,s*5.995,U-.223,12.66,.109,.044,'stone')
for x in [-5.928,-3.711,-1.583,1.025,3.447,5.899]:
 P.box(x,6.024,25.132,.195,.14,7.051,'brick')
for y0 in [-2.032,1.872]:
 P.box(-6.307,y0,25.03,.104,.226,6.785,'brick')
P.end(.0015)
P.start('北门券心扇窗及扇叶','door',basis='CC-89-2')
P.trim(0,y,pi,F,(-door,1.479,0,2.206,.653),kind='entry')
for j in range(18):
 a=j*pi/18;b=(j+1)*pi/18
 P.rod((door+.382*cos(a),5.947,F+2.183+.327*sin(a)),(door+.382*cos(b),5.947,F+2.183+.327*sin(b)),.019,'wood',n=9)
# Open against the inside reveals so that the corridor remains clear.
for u in (-1,1):
    x=door+u*.647
    for j in range(3):
        for off in (-.145,.145):
            P.box(x-u*.05,5.451+off,F+.394+j*.61,.041,.241,.47,'wood')
            P.box(x-u*.077,5.451+off,F+.394+j*.61,.019,.178,.411,'oldwood')
    P.rod((x,5.242,F+1.026),(x-u*.119,5.242,F+1.026),.037,'bronze')
P.end(.003)
# The six cobalt ceramic vents form two vertical stacks around the departmental tablets.
P.start('蓝釉六格透花','window',basis='CC-89-2')
for x in [-.952,.524]:
 for k in range(3):
    z=F+1.208+.343*k
    for s in [-1,1]:
        P.box(x+s*.18,5.909,z,.042,.133,.339,'tileBlue')
        P.box(x,5.909,z+s*.151,.32,.133,.039,'tileBlue')
    for j in range(4):
        a=j*pi*.5
        def at(u,v):return (x+u*cos(a)-v*sin(a),5.946,z+u*sin(a)+v*cos(a))
        P.tube([at(.145,-.109),at(.075,-.06),at(.035,0),at(.075,.06),at(.145,.109)],.018,'tileBlue',8)
 P.box(x,5.776,F+1.551,.389,.027,1.028,'glass')
 for t in (-1,1):P.box(x,5.96,F+1.551+t*.564,.544,.119,.089,'brick_trim')
P.end()
P.start('北门墙额和立管','trim',basis='CC-89-2')
P.box(door,6.024,F+3.02,1.568,.099,.326,'wood')
P.box(door-.968,6.108,F+2.599,.251,.065,.157,'indigo')
for j in range(3):P.box(-.197,6.006,F+1.421+.409*j,.783,.071,.397,'brushed')
P.box(3.653,6.013,F+2.564,.322,.203,.388,'metal')
P.rod((3.603,6.115,F+.183),(3.603,6.115,F+2.427),.041,'stone')
P.tube([(3.458,6.095,F+2.486),(3.458,6.095,U+1.186),(3.415,6.095,U+1.235),(2.518,6.095,U+1.235),(2.472,5.943,U+1.235)],.021,'indigo')
for x in [-6.185,6.17]:
 P.rod((x,6.058,20.892),(x,6.058,29.342),.068,'tile')
 for z0 in [21.381,22.753,24.581,26.56,28.51]:
    P.rod((x,6.058,z0),(x,6.058,z0+.059),.085,'metal')
    P.box(x,5.991,z0+.028,.068,.146,.048,'metal')
 P.tube([(x,6.059,21.024),(x,6.06,20.909),(x,6.136,20.809),(x,6.296,20.761)],.064,'tile')
for x in [-5.565,5.422]:
 for z0 in [23.843,26.868]:P.condenser(x,5.986,z0)
for x in [-3.06,.923,3.021]:
 P.box(x,5.996,24.647,.051,.078,.103,'metal')
P.rod((-6.18,6.057,24.649),(6.18,6.057,24.649),.014,'metal')
P.rod((-6.334,-5.806,21.033),(-6.334,-5.806,29.304),.058,'tile')
P.end(.0016)
P.script('陈耀真毛文书故居题额','陈耀真毛文书故居',door,6.073,F+3.018,.139)
P.script('304蓝牌','304',door-.968,6.14,F+2.597,.086,'paper')
for j,body in enumerate(['公共行政评论','中国公共管理研究中心','廉政与治理研究中心']):
 P.script('研究牌'+str(j),body,-.197,6.041,F+1.424+j*.409,.054,'ink')
# Open casements beyond the original window plane.
P.start('转角外开木扇','window',basis='CC-89-2')
for x,z,w,h,angle in [(1.607,U+1.273,.797,1.455,.796),(-1.046,U+.719,.617,2.008,1.037)]:
 for zz in [z+j*(h-.042)/5 for j in range(6)]:P.box(x+w*.5*cos(angle),5.982+w*.5*sin(angle),zz,w,.047,.043,'wood',angle)
 for dx in [.015,w*.49,w-.02]:P.box(x+dx*cos(angle),5.98+dx*sin(angle),z+.5*h,.041,.052,h,'wood',angle)
 P.box(x+w*.5*cos(angle),5.99+w*.5*sin(angle),z+.48*h,w-.054,.014,h-.088,'glass',angle)
 P.box(x,5.901,z+h*.5,.047,.175,h,'wood')
P.end(.0015)
# Gate faces north. Access turns off the western path in front of the pierced court wall.
P.start('北门砖台及登阶','stair','support',basis='CC-89-2')
P.box(1.619,7.038,20.899,3.498,2.165,1.422,'brick')
nose=10.002
y0=P.ground(.65,nose+.069)+.012
n=7
path=[]
for j in range(n):
 yy=nose-(j+.5)*.27;hi=y0+(F-y0)*(j+1)/n
 P.box(.686,yy,(hi+20.232)/2,1.62,.27,hi-20.232,'brick')
 P.box(.686,yy+.068,hi-.026,1.614,.116,.054,'brick_trim')
 path.append((.686,yy,hi))
P.end(.002)
P.start('西院围墙花格及门边矮栏','balustrade',basis='CC-89-1')
P.box(-3.144,8.19,20.952,5.973,.284,1.713,'brick')
P.box(-5.988,7.09,21.23,.314,2.16,2.265,'brick')
for j in range(4):
 x=-5.976+j*1.894
 P.box(x,8.19,21.356,.253,.359,2.323,'brick_trim')
for j in range(3):
 for f in range(7):
    x=-5.723+1.894*j+f*.232
    for t in [-1,1]:
        P.box(x+t*.102,8.19,22.064,.022,.163,.556,'stone')
        P.rod((x+t*.096,8.19,21.826),(x,8.19,22.061),.014,'stone')
        P.rod((x,8.19,22.061),(x+t*.096,8.19,22.316),.014,'stone')
P.box(-3.13,8.19,22.412,6.04,.371,.144,'stone')
P.box(-6.019,7.113,22.404,.382,2.156,.141,'stone')
P.box(2.447,8.068,21.306,1.776,.296,1.082,'brick')
P.box(2.447,8.064,22.273,1.871,.314,.128,'brick_trim')
P.box(3.24,6.987,21.929,.254,2.159,.669,'brick')
for j in range(5):
    x=1.731+.35*j
    for a,b,r0,r1 in [(21.83,21.925,.084,.054),(21.925,22.049,.054,.09),(22.049,22.165,.09,.046),(22.165,22.216,.047,.071)]:
        P.rod((x,8.057,a),(x,8.057,b),r0,'tile',r1,14)
for j in range(7):
    yy=nose-(j+.5)*.27;top=y0+(F-y0)*(j+1)/n+.176
    for x in [-.192,1.578]:P.box(x,yy,(top+20.291)/2,.159,.269,top-20.291,'brick_trim')
P.end(.0018)
P.path_paving('西侧校道转北门',(-10.528,1.46,10.004,11.462),30,4)
P.start('北径砖缝基层','site','support',basis='Site')
for a,b in zip(np.linspace(-10.528,1.46,31)[:-1],np.linspace(-10.528,1.46,31)[1:]):
 for l,r in zip(np.linspace(10.004,11.462,5)[:-1],np.linspace(10.004,11.462,5)[1:]):
    P.panel([(x,y,P.ground(x,y)+.004)for x,y in [(a,l),(b,l),(b,r),(a,r)]],.037,'slate')
P.end()
P.path_paving('透花墙外砖带',(-6.154,-.281,8.354,10.003),19,5)
P.contact('court',-2.8,9.26,P.ground(-2.8,9.26)+.012);P.contact('entry',2.041,6.198,F)
route=[(x,10.713,P.ground(x,10.713)+.012)for x in np.linspace(-10.432,.687,42)]
route+=[(.687,10.134,P.ground(.687,10.134)+.012)]+path+[(.69,7.41,F),(2.04,7.2,F),(2.04,6.06,F),(2.04,4.53,F),(-.83,4.45,F),(-.83,1.569,F),(-.83,.421,F),(-2.6,.27,F)]
P.route('street','L1',route)
P.furniture('L1','N2','meeting','前厅东侧讨论区')
P.desk(4.229,3.544,F,0,False,1.589,.754)
for s in [-1,1]:
 for x in [3.744,4.665]:P.chair(x,3.544+.719*s,F,pi if s==-1 else 0)
P.shelf(5.681,3.67,F,-pi/2,1.77,1.886)
P.meta['rooms']=[r for r in P.meta['rooms']if r['id']!='L1/N2'];P.done()
P.meta.update(entry_196=dict(threshold=P.pos(door,5.97,F),axis=P.m[1],front='north',confidence='photo_estimated'),street_route='street',garden_boundary_local=[[-6.36,5.96],[3.52,5.96],[3.52,8.27],[1.68,8.27],[1.68,11.5],[-10.61,11.5],[-10.61,9.99],[-6.36,9.99]])
P.save()
