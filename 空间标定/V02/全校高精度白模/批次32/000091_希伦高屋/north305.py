"""Xilun lodge. The north entrance bay is constrained by the May 2026 NW photograph."""
from pathlib import Path
import sys
d=Path(__file__).resolve().parent;sys.path.insert(0,str(d.parent))
from revision32 import *
P=Rev(d,'希伦高屋 · 北门柱廊原位修订')
P.remove('院北接路','北门三级石阶','北门双白柱','北门校牌及砖墩收口','连檐压线与通风山花')
for k in ('L1','L2'):P.remove(k+'北 · 弓顶实墙',k+'北 · 深色木窗与百叶')
F=21.105;U=24.945;C=28.582;M=29.236;H=6.401
P.meta['paths']=[a for a in P.meta['paths']if a['id']!='GATE']
P.meta['site_contacts']=[a for a in P.meta['site_contacts']if a['id']!='entry']
P.path_paving('北向短接',(-1.344,1.344,9.003,11.94),6,7)
P.start('北门院径承托基层','site','support',basis='Site')
for j in range(6):
    for b in range(7):
        a=-1.344+j*.448;y=9.003+b*2.937/7
        P.panel([(x,r,P.ground(x,r)+.004)for x,r in [(a,y),(a+.448,y),(a+.448,y+2.937/7),(a,y+2.937/7)]],.047,'slate')
P.end()
P.start('柱廊石基','stair','support',basis='CC-91-1')
P.box(0,6.445,20.826,4.006,3.18,.558,'stone')
rise=(F-(P.ground(0,9.07)+.011))/3
for j in range(3):
 high=F-rise*(j+1)
 P.box(0,8.198+j*.327,(20.421+high)/2,3.013,.327,high-20.421,'stone')
P.end(.003)
P.contact('entry',.436,7.26,F)
steps=[(0,9.15+i*.179,P.ground(0,9.15+i*.179)+.012)for i in reversed(range(16))]
steps+=[(0,8.198+j*.327,F-rise*(j+1))for j in [2,1,0]]
steps+=[(0,7.738,F),(0,6.441,F),(0,5.89,F),(0,4.74,F),(0,3.22,F)]
P.route('GATE','L1',steps)
# Two separate west pairs. The projecting masonry returns have tall, narrow lateral openings.
for floor,z,top in [('L1',F,U),('L2',U,C)]:
    rows=[(-9.72,1.31,.814,2.571,.159),(-7.811,1.24,.825,2.593,.127),(-4.638,1.277,.764,2.59,.159),(-2.774,1.277,.764,2.59,.159),
          (0.,2.896,0.,top-z-.25,0.),(2.919,1.101,.743,2.63,.152),(5.279,1.123,.731,2.64,.149),(7.822,1.147,.766,2.474,.136),(9.949,1.131,.764,2.496,.137)]
    if z==U:
        rows=[(x,w,.536 if 2.5<x<6. else a,2.78 if 2.5<x<6. else b,r)for x,w,a,b,r in rows]
    P.start(floor+'北壁开间','wall',basis='CC-91-1')
    P.wall(0,4.745,pi,22.53,z,top-z,rows,.311);P.end()
    P.start(floor+'北壁窗套','window',basis='CC-91-1')
    for q in rows:
        if not q[0]:continue
        P.trim(0,4.745,pi,z,q,bars=2,panes=4)
    P.end(.0025)
    # fixed pair in each west window, including a lower bank beneath the central cross rail
    P.start(floor+'西翼实木百叶','window',basis='CC-91-1')
    for a,w,lo,hi,r in rows:
        if a<2.5:continue
        for sign in (-1,1):
            xc=-a+sign*(w-.019)/4
            for t in (-1,1):P.box(xc+t*(w/4-.037),4.856,z+(lo+hi)/2,.056,.069,hi-lo,'wood')
            for zz in [lo+.038,(hi+lo)/2,hi-.032]:
                P.box(xc,4.856,z+zz,w*.5-.023,.076,.067,'wood')
            for n in range(2):
                bottom=lo+.065+(hi-lo)*n/2;end=bottom+(hi-lo)/2-.116
                for zz in np.arange(bottom,end-.021,.047):
                    x0=xc-w/4+.044;x1=xc+w/4-.044
                    v=[(4.828,zz+.033),(4.886,zz),(4.897,zz+.017),(4.838,zz+.052)]
                    P.solid([(x0,y,z+p)for y,p in v],[(x1,y,z+p)for y,p in v],'wood')
    P.end(.001)
    P.start(floor+'前凸门间','wall',basis='CC-91-1')
    op=(0,1.58,0.,2.48,.316)
    P.wall(0,H-.164,pi,3.84,z,top-z,[op],.328)
    for side in [-1,1]:
        P.wall(side*1.756,5.483,side*pi/2,1.222,z,top-z,[(0,.558,.96,2.541,.094)],.328)
    P.end()
    P.start(floor+'前间门套与窄百叶','door',basis='CC-91-1')
    P.trim(0,H-.164,pi,z,op,kind='entry')
    for side in [-1,1]:
        P.trim(side*1.756,5.483,side*pi/2,z,(0,.558,.96,2.541,.094),bars=2,panes=4)
        for j in range(30):P.box(side*1.879,5.483,z+1.014+j*.05,.064,.496,.024,'wood')
    P.end(.002)
P.start('前间层板及梁肩','floor','support',basis='CC-91-1')
P.box(0,6.219,U-.114,4.012,2.972,.228,'stone')
P.end()
P.start('前廊北门双柱及梁头','column',basis='CC-91-1')
for side in [-1,1]:
 P.box(side*1.601,7.405,F+.082,.674,.646,.164,'stone')
 P.post(side*1.601,7.405,F+.158,U-.226-F-.158,.223)
for j in range(8):
 x=-1.816+.518*j
 P.box(x,7.81,U-.147,.127,1.013,.204,'stone')
P.box(0,7.68,U-.013,4.128,.125,.154,'white')
P.end(.003)
P.start('阳台菱形细铁花','railing',basis='CC-91-1')
for x in (-1.932,0,1.932):
 P.box(x,7.61,U+.49,.043,.044,1.005,'metal')
for line in (.104,.974):
 P.box(0,7.61,U+line,3.911,.058,.053,'metal')
 for side in [-1,1]:P.box(side*1.93,6.997,U+line,.05,1.289,.053,'metal')
for j in range(12):
 x=-1.93+.3217*j
 P.box(x,7.61,U+.542,.017,.021,.879,'metal')
 for s in [-1,1]:
    P.rod((x,7.612,U+.537),(x+.162,7.612,U+.527+s*.419),.009,'metal',n=8)
    P.rod((x+.322,7.612,U+.537),(x+.162,7.612,U+.527+s*.419),.009,'metal',n=8)
for s in [-1,1]:
 for y in np.linspace(6.443,7.497,9):P.box(s*1.931,y,U+.54,.019,.021,.89,'metal')
P.end(.001)
P.start('高低屋面之间的封檐','wall',basis='CC-91-1')
for s in [-1,1]:
 P.box(2.293,s*4.723,C+.36,18.086,.352,.755,'brick')
P.box(-6.598,.0,C+.364,.328,9.293,.749,'brick')
P.box(11.168,.0,C+.364,.309,9.321,.749,'brick')
P.box(0,5.491,C+.484,3.838,1.84,1.006,'brick')
P.box(0,5.712,C-.059,3.874,2.131,.118,'paint')
P.end()
P.start('组合青瓦主屋顶','roof',basis='CC-91-1')
P.hip(2.334,.12,20.278,11.661,M+.125,2.517,10.22)
# Lower west return and the higher entrance cover. Each eave has a continuous bearing.
P.hip(-8.63,.018,7.502,11.385,C+.119,2.211,1.16)
P.hip(0,5.621,5.461,3.512,C+1.117,.993,2.055)
for x,y,z in [(-5.611,2.746,32.044),(5.72,.379,32.434)]:
 P.box(x,y,(z+28.311)/2,.717,.762,z-28.311,'brick')
 P.box(x,y,z+.053,.946,.988,.114,'stone')
 P.box(x,y,z-.317,.839,.866,.079,'stone')
for s in [-1,1]:
 P.box(s*11.224,-4.69,U,.343,.362,.228,'brick_trim')
 P.box(s*11.11,4.791,U,.352,.29,.124,'brick_trim')
 for t in np.linspace(-4.43,4.46,11):
    z=(M if s>0 else C)
    P.rod((s*11.19,t,z-.72),(s*12.123,t,z+.026),.062,'wood',n=4)
# Ventilated triangular gable over the east return, immediately above the two arch bays.
for j in range(12):P.box(11.88-.119*j,-1.063,M+.171+.083*j,.197,3.75-.269*j,.062,'slate')
for side in [-1,1]:
 pt=(11.913,-1.063+side*2.011,M+.096);a=(11.77,-1.063,M+1.319)
 q=[pt,a,(9.802,-1.063,M+1.429),(9.809,-1.063+side*2.011,M+1.216)]
 if np.cross(np.array(q[1])-q[0],np.array(q[2])-q[0])[2]<0:q=q[::-1]
 P.panel(q,.142,'roof');P.rod(pt,a,.083,'wood')
P.end()
P.start('白柱后双匾与窗下通风','trim',basis='CC-91-1')
for h in [22.309,22.879]:
 P.box(-1.238,6.431,h,.648,.075,.504,'brushed')
for x in [-5.189,-2.939,4.479,7.876]:
 P.box(x,4.914,F+.23,.246,.058,.229,'tileBlue')
 for side in [-1,1]:P.rod((x-.111,4.957,F+.231+side*.111),(x+.11,4.957,F+.231-side*.111),.012,'tile',n=8)
for x in [-11.191,10.823]:
 P.rod((x,4.989,F-.164),(x,4.989,C-.01 if x<0 else M-.01),.055,'metal')
 for z in [F+.285,F+2.211,U+.11,U+2.57]:P.box(x,4.925,z,.136,.226,.035,'metal')
P.end(.002)
P.script('博雅学院铭牌','博雅学院',-1.238,6.468,22.886,.114,'ink')
P.script('通识教育部牌','通识教育部',-1.238,6.468,22.323,.088,'ink')
P.meta.update(entry_196=dict(threshold=P.pos(0,H,F),axis=P.m[1],front='north',confidence='photo_estimated'),street_route='GATE')
P.save()
