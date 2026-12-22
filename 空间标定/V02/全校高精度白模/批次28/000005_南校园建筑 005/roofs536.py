"""The repaired hall's north hip, stepped southern horizon and exposed attic timberwork."""
from align536 import *
from kit536 import Kit,IN,OUT
from openings536 import wall,win,opening_record,LIM
import gzip,random,math
ref=('AERIAL','WORK','DESIGN')
R=35.37;X0=27.938;Y0=9.826;K=18.108;P=(R-EAVES)/Y0;bed=.136
def mh(x,y):return R-max(abs(y)*P,(abs(x)-K)*(R-EAVES)/(X0-K))
def slope(item):
    key=item['key'];a,b,c=item['slope']
    z=lambda x,y:a*x+b*y+c
    under=Kit('cover.'+key,'roof',refs=ref,state='photo_estimated')
    for tri in item['tri']:
        pts=[(x,y,z(x,y))for x,y in tri]
        under.prism(pts,(0.,0.,-bed),'honey'if 'platform'not in key else'lead')
    under.finish(check=(0,2))
    if not item['runs']:return
    tile=Kit('tiles.'+key,'roof_tile',refs=ref)
    rng=random.Random(key);lips=0
    for j,(x,y,u,v)in enumerate(item['runs']):
        length=math.hypot(x-u,y-v);dx,dy=(u-x)/length,(v-y)/length
        h=z(x,y)
        def pt(s,d,t):
            X=x+dx*s-dy*d;Y=y+dy*s+dx*d
            return X,Y,z(X,Y)+t
        primary=key.startswith(('main.','lower.'))
        edge=(primary and abs(h-(22.107 if key.startswith('lower')else EAVES))<.014)
        stop=length-(.008 if length>.25 else .003)
        begin=0. if edge else .028
        arc=[(-.058,0.),(-.058,.024),(-.05,.047),(-.032,.062),(0,.071),(.032,.062),(.05,.047),(.058,.024),(.058,.0)]
        label='roof.'+str(rng.randrange(5))
        def strip(s,scale=1.):return [pt(s,d*scale,t*scale)for d,t in arc]
        tile.sweep([strip(begin),strip(stop)],label)
        for n in range(1,int((stop-.075)/.343)+1):
            s=n*.343
            tile.sweep([strip(s,1.105),strip(s+.034,1.01)],label)
            tile.sweep([[pt(ss,.057,t),pt(ss,.172,t),pt(ss,.172,0.),pt(ss,.057,0.)]for ss,t in [(s,.011),(s+.019,.004)]],'terracotta')
            lips+=1
        if edge:
            # Round barrel end and pointed pan drip, seen close up from the stairwell.
            tile.tube(pt(-.029,0,.009),pt(.003,0,.009),.072,label,14)
            tile.ring(pt(-.041,0,.009),pt(-.029,0,.009),.066,.052,'green.edge',14)
            tile.ring(pt(-.037,0,.009),pt(-.029,0,.009),.039,.03,'jade',12)
            for sign in [-1,1]:tile.bar(pt(-.034,.021*sign,-.009),pt(-.034,.021*sign,.03),.009,.012,'jade')
            wave=[(.056,.005),(.173,.005),(.166,-.038),(.144,-.054),(.114,-.089),(.08,-.055),(.06,-.038)]
            tile.sweep([[pt(s,d,t)for d,t in wave]for s in (-.035,.005)],label)
    tile.finish(attrs={'runs':len(item['runs']),'overlap_rows':lips})
def wing(side,name):
    center=12.177*side;left=center-6.281;right=center+6.281;front=-7.396;t=.266
    row=[center+x for x in (-4.266,-1.422,1.422,4.266)]
    z=32.234;high=33.61
    wall('attic.wall.'+name,('S',front),left,right,ATT,34.015-bed,[(x,1.49,z-.112,high,0.)for x in row],t)
    for i,x in enumerate(row):
        key='attic.'+name+'.'+str(i)
        win(key,('S',front),x,1.49,z,high,'attic',0.,t)
        opening_record(key,'attic.wall.'+name,('S',front),1.49,x,z,high,t,'window',0.)
    k=Kit('clerestory.'+name,'roof_trim',refs=ref)
    for x0,x1 in [(left,left+t),(right-t,right)]:
        k.box(x0,x1,front+t,-3.126,ATT,34.015-bed,'brick.silk')
        k.side([(-3.126,ATT),(-2.95,ATT),(-2.95,34.015-bed),(-3.126,34.015-bed)],x0,x1,'brick.silk')
    # The front apron has a pitched overhang and a row of actual visible tile noses.
    k.side([(front-.49,33.65),(front,33.88),(front,34.01),(front-.49,33.79)],left-.33,right+.33,'case')
    for j in range(58):
        x=left-.235+j*(right-left+.47)/57
        k.tube((x,front-.51,33.811),(x,front+.044,34.037),.063,'roof.1',8)
    for x0,x1 in [(left-.31,left),(right,right+.31)]:
        k.box(x0,x1,front,-2.935,33.796,33.979,'green.edge')
    for i in range(22):
        h=31.997+i*.081
        for j in range(52):
            x=left+.012+.239*j+.107*(i%2)
            if x+.231>right:continue
            if h+.074>z-.112 and h<high and any(abs(x+.115-u)<.869 for u in row):continue
            k.box(x,x+.231,front-.013,front,h,h+.074,'brick.'+str((3*i+j)%5))
    for x in [left+.158,right-.158]:k.box(x-.158,x+.158,front-.016,front,32.006,33.839,'brick.silk')
    # Frames at the two roof saddles and dedicated flashing to the flat cap.
    for x in (center-3.402,center+3.402):
        k.bar((x,-4.782,35.355),(x,-3.409,35.355),.078,.106,'lead')
    for y in (-4.782,-3.409):k.cub(center,y,35.365,6.803,.075,.089,'lead')
    k.finish()
    for i,cx in enumerate([side*10.011,side*14.343]):
        chimney('vent.'+name+'.'+str(i),cx,-4.1325)
def chimney(name,cx,y):
    k=Kit(name,'chimney',refs=ref)
    x0=cx-.438;x1=cx+.438;a=y-.3685;b=y+.3685
    k.box(x0,x1,a,b,ATT,35.312,'brick.dark')
    for lo,hi,r,material in [(35.312,35.437,0.,'brick.1'),(35.437,35.506,.059,'lead'),
                              (35.506,36.663,0.,'brick.3'),(36.663,36.744,.066,'sill'),(36.744,TOP,.043,'brick.dark')]:
        k.box(x0-r,x1+r,a-r,a+.162,lo,hi,material);k.box(x0-r,x1+r,b-.162,b+r,lo,hi,material)
        k.box(x0-r,x0+.168,a+.162,b-.162,lo,hi,material);k.box(x1-.168,x1+r,a+.162,b-.162,lo,hi,material)
    for j in range(14):
        h=35.513+.081*j
        for l in range(4):
            x=x0+.219*l
            for Y in (a,b):
                off=-.011 if Y==a else .011
                k.box(x+.002,x+.216,Y,Y+off,h,h+.074,'brick.'+str((j+l)%5))
    k.finish(check=(0,-1))

def little(s):
    u=2.053*s;w=.858;a=u-w;b=u+w;y=-4.353
    z=mh(u,y);name='light.'+str(s)
    wall('dormer.'+name,('S',y),a,b,z-.128,34.338,[(u,1.156,z+.036,34.227,0.)],.237)
    win(name,('S',y),u,1.156,z+.148,34.227,'attic',0.,.237)
    opening_record(name,'dormer.'+name,('S',y),1.156,u,z+.148,34.227,.237,'window',0.)
    k=Kit('dormer.cheeks.'+name,'roof_trim',refs=ref)
    k.front([(a,34.338),(u,34.794),(b,34.338)],y,y+.237,'brick.silk')
    for q,r in [(a,a+.142),(b,b-.142)]:
        end=(34.474-R)/P
        k.side([(y+.237,mh(q,y+.237)-.15),(end,34.324),(end,34.338),(y+.237,34.338)],q,r,'brick.dark')
        k.bar((q,y-.062,34.51),(u,y-.062,34.966),.153,.106,'roof.3')
    k.tube((u,y-.1,34.949),(u,(34.93-R)/P,34.949),.067,'green.edge')
    k.finish()
def gable():
    k=Kit('south.stair.gable','wall',refs=('HALL','AERIAL','DESIGN'))
    # Continuous crest over the two independently cut pitches, from the narrow
    # gable's coping into the valley against the tall campus-facing roof.
    k.box(-.116,.116,-Y-.204,-3.113,33.751,33.933,'brick.dark')
    k.tube((0,-Y-.247,33.935),(0,-3.11,33.935),.083,'roof.1',16)
    for j in range(15):
        v=-Y-.204+j*.346;k.ring((0,v,33.935),(0,v+.029,33.935),.093,.082,'green.edge',16)
    k.front([(-3.476,31.86),(3.476,31.86),(3.476,31.867),(0.,33.759),(-3.476,31.867)],-Y,-Y+T,'brick.silk')
    for sign in (-1,1):
        x=sign*3.476
        k.bar((0,-Y-.01,33.879),(x,-Y-.01,32.003),.486,.211,'stone')
        k.bar((0,-Y-.01,34.005),(x,-Y-.01,32.129),.526,.086,'green.edge')
        k.box(x,x-sign*.28,-Y+T,(32.003-R)/P,31.38,31.867,'brick.silk')
        k.box(x,x+sign*.844,-Y-.171,-Y+.23,31.639,31.817,'stone')
        k.box(x,x+sign*.844,-Y-.209,-Y+.23,31.817,31.926,'green.edge')
        k.bar((x,-Y,31.703),(sign*1.553,-Y0,30.936),.178,.135,'green.edge')
        k.bar((x,-Y,31.541),(sign*1.553,-Y0,30.789),.137,.199,'case')
        k.box(sign*3.476,sign*1.553,-Y0,-Y0+.084,30.499,30.727,'oil')
        k.plan([(x,-Y),(sign*1.553,-Y0),(sign*3.476,-Y0)],30.53,30.657,'case')
    for j in range(29):
        h=31.436+.078*j
        width=(33.737-h-.078)*3.476/1.892
        for t in range(-15,16):
            x=t*.235+(j%2)*.118
            if abs(x+.114)>width-.117 or (abs(x+.115)<.853 and h<31.884):continue
            k.box(x,x+.226,-Y-.017,-Y,h,h+.071,'brick.'+str((j+t)%5))
    k.finish()
def hips():
    k=Kit('joint.hips','roof_ridge',refs=ref)
    for n in range(128):
        x=-K+n*K/64;k.box(x,x+K/64-.003,-.146,.146,R+.139,RIDGE,'green.edge')
        k.box(x,x+K/64,-.119,.119,R-.112,R+.139,'roof.2')
        for s in [-1,1]:k.box(x+.006,x+K/64-.008,s*.119,s*.134,R+.032,R+.112,'roof.'+str(n%5))
    for sx in (-1,1):
        for sy in (-1,1):
            k.bar((K*sx,0,R+.042),(X0*sx,Y0*sy,EAVES+.055),.217,.151,'roof.1')
            k.tube((K*sx,0,R+.101),(X0*sx,Y0*sy,EAVES+.122),.078,'green.edge',12)
            k.bar((X*sx,Y*sy,22.846),(27.523*sx,9.531*sy,22.182),.185,.136,'green.edge')
            for j in range(4):
                x=(.93+j*.32)
                k.tube((sx*(X0-x),sy*(Y0-x),EAVES+.457*x+.129),(sx*(X0-x+.009),sy*(Y0-x+.045),EAVES+.457*x+.174),.106,'roof.4',10)
        # Low-relief running beast and cloud scrolls, modelled as a documented design candidate.
        for j in (-1,1):
            y=j*.157;xx=sx*(K-.56)
            k.ring((xx,y*.72,R+.069),(xx,y*1.18,R+.069),.093,.057,'jade',20)
            for a,b,c,d in [(-.03,.0,-.125,-.036),(-.125,-.036,-.168,-.116),(.049,.033,.183,.129),(.183,.129,.301,.086)]:
                k.tube((xx+sx*a,y,R+.063+b),(xx+sx*c,y,R+.063+d),.033,'green.edge',9)
            k.tube((xx+.299*sx,y,R+.147),(xx+.382*sx,y,R+.175),.059,'jade',10,.035)
    k.finish()
def structure():
    k=Kit('eaves.bearings','eave',refs=ref)
    # Lower board underside in the two long elevations. Rake, fascia and
    # solid shoulder are cut to the same measured plane, including at the hip.
    under=lambda v:22.811-.136-(22.811-22.107)*(v-Y)/(9.531-Y)
    for j in (-1.,1.):
        ah=mh(X,0)-bed
        k.box(j*X,j*(X-T),-Y+T,Y-T,LIM,ah,'brick.silk')
        k.box(j*X,j*(X0-.081),-Y,Y,30.521,30.652,'case')
        k.box(j*X0,j*(X0-.081),-Y0,Y0,30.477,30.743,'oil')
        for a,b in ([(-X,X)]if j>0 else[(-X,-3.476),(3.476,X)]):
            k.box(a,b,j*Y,j*(Y-T),LIM,mh(0,Y)-bed,'brick.silk')
            k.box(a,b,j*Y,j*(Y0-.081),30.526,30.642,'case')
            k.box(a,b,j*Y0,j*(Y0-.081),30.477,30.743,'oil')
            for ix in range(int((b-a)/.372)):
                x=a+.178+.372*ix
                k.bar((x,j*(Y-.12),30.318),(x,j*(Y0-.045),30.529),.083,.12,'fascia')
        for a,b in ([(-27.523,27.523)]if j>0 else[(-27.523,-3.39),(3.39,27.523)]):
            k.box(a,b,j*9.453,j*9.531,21.836,21.971,'case')
            k.box(a,b,j*9.457,j*9.526,21.814,21.836,'oil')
        k.box(j*27.445,j*27.523,-9.453,9.453,21.836,21.971,'case')
        k.box(j*27.449,j*27.517,-9.453,9.453,21.814,21.836,'oil')
        for s in (-1.,1.):
            k.box(s*X,s*(X0-.081),j*Y,j*(Y0-.081),30.526,30.642,'case')
            # End of the long cornice now meets the side return at the mitre.
            k.box(s*X,s*(X0-.081),j*Y0,j*(Y0-.081),30.477,30.743,'oil')
            if j<0.:
                k.sweep([[(s*x,y,30.649),(s*(x+.093),y,30.649),
                           (s*(x+.093),y,mh(x,y)-bed),(s*x,y,mh(x,y)-bed)]for x,y in [(3.476,-Y),(1.553,-Y0)]],'oil')
        for i in range(42):
            y=-Y+.14+i*.386
            k.bar((j*(X-.102),y,30.331),(j*(X0-.037),y,30.515),.083,.125,'fascia')
        for x in [-24.42,-22.,-19.14,-16.24,-13.41,-10.54,-7.68,-4.76,0.,4.76,7.68,10.54,13.41,16.24,19.14,22.,24.42]:
            # Bearing occurs over masonry piers, away from the centre of a window.
            if abs(x)<.002:continue
            u=x+1.322*(1 if x>0 else -1)
            v=9.453
            k.side([(j*Y,under(Y)),(j*v,under(v)),(j*v,under(v)-.109),(j*Y,under(Y)-.109)],u-.073,u+.073,'case')
            k.side([(j*Y,21.715),(j*(Y+.166),21.715),(j*(Y+.166),under(Y+.166)-.109),
                    (j*Y,under(Y)-.109)],u-.081,u+.081,'case')
            # A shaped triangular console bears directly beneath the raking member.
            k.side([(j*(Y+.166),21.805),(j*8.509,21.907),(j*8.725,21.967),
                    (j*9.04,22.038),(j*9.04,under(9.04)-.109),
                    (j*(Y+.166),under(Y+.166)-.109)],u-.051,u+.051,'oil')
            k.box(u-.067,u+.067,j*Y,j*9.587,30.389,30.526,'case')
            k.box(u-.076,u+.076,j*Y,j*(Y+.177),29.873,30.389,'case')
            k.side([(j*(Y+.177),29.956),(j*8.567,30.055),(j*8.828,30.245),(j*9.201,30.321),
                    (j*9.201,30.389),(j*(Y+.177),30.389)],u-.055,u+.055,'oil')
    k.finish()
    # The high stairwell exposes paired heavy rafters, purlins and transverse ties.
    for side in (-1,1):
        k=Kit('loft.structure.'+str(side),'truss',IN,refs=('HALL','HALL2','DESIGN'))
        for x in [side*1.286,side*3.375]:
            k.bar((x,-7.796,31.401),(x,0.,35.046),.162,.237,'case')
        for i in range(17):
            x=side*(.129+i*.204)
            k.bar((x,-6.867,mh(x,-6.867)-.246),(x,-.04,R-.235),.069,.099,'oak')
        for x in [6.207,8.778,12.354,16.307,18.57,21.083,23.984]:
            u=x*side;h=mh(u,0)-.329
            if h>33.622:
                k.cub(u,0.,33.487,.173,7.041,.213,'plaster')
                for v in (-3.325,3.325):
                    k.box(u-.071,u+.071,v-.071,v+.071,ATT,33.3805,'case')
                k.cub(u,0.,(h+33.478)*.5,.135,.153,h-33.478,'case')
                for y in [-3.52,3.52]:k.bar((u,y,33.402),(u,0.,h),.145,.171,'beech')
            if h>34.021:
                k.bar((u,7.752,mh(u,7.75)-.224),(u,0.,h),.097,.155,'case')
        k.finish()
    k=Kit('loft.gable.ties','truss',IN,refs=('HALL','DESIGN'))
    for y in [-7.386,-6.526,-5.666,-4.806,-3.946,-3.086,-2.226,-1.366,-.506]:
        z=mh(3.46,y)-.375
        if y<-6.15:
            for s in (-1.,1.):
                k.bar((s*3.439,y,z),(0.,y,33.199),.142,.162,'case')
        else:k.box(-3.491,3.491,y-.071,y+.071,z-.119,z+.063,'case'if y<-3.5 else'plaster')
    k.finish()
    for sign in (-1,1):
        k=Kit('small.cowl.'+str(sign),'equipment_roof',OUT,refs=ref)
        for j,(xx,yy)in enumerate([(10.4,4.23),(12.41,4.15),(14.828,4.31),(4.687,-3.514)]):
            x=sign*xx;h=mh(x,yy);r=.112 if j<3 else .143
            k.tube((x,yy,h-.14),(x,yy,h+.134),r+.076,'lead',16,r+.043)
            k.tube((x,yy,h+.134),(x,yy,h+.494),r,'steel',20)
            k.ring((x,yy,h+.494),(x,yy,h+.553),r+.022,r-.018,'nickel',18)
            for dx in (-1,1):k.cub(x+dx*(r-.002),yy,h+.595,.022,.024,.084,'iron')
            k.tube((x,yy,h+.637),(x,yy,h+.726),.209,'lead',20,.103)
            k.tube((x,yy,h+.726),(x,yy,h+.745),.11,'steel',20)
        k.finish()
def make():
    with gzip.open(HERE/'屋面分水线.json.gz','rt',encoding='utf8')as stream:pieces=json.load(stream)
    for obj in pieces:slope(obj)
    for s,label in [(-1,'W'),(1,'E')]:wing(s,label);little(s)
    gable();hips();structure()
