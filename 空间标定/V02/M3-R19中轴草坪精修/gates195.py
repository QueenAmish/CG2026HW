from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from module195 import *
from ground195 import terrain
from grove194 import Geometry
def paint(P,sx,sy,sz,w,h,mat,normal='N',th=.027):
 P.box(sx,sy,sz,w if normal=='N'else th,th if normal=='N'else w,h,mat)
def serial(P,n,x,y,z,normal='N'):
 P.start('门牌底板'+str(n),'sign',walk='')
 paint(P,x,y,z,.294,.187,'indigo',normal)
 for d in [-.124,.124]:
    for h in [-.066,.066]:
        if normal=='N':P.rod((x+d,y+.012,z+h),(x+d,y+.019,z+h),.0071,'stainless')
        else:P.rod((x-.012,y+d,z+h),(x-.019,y+d,z+h),.0071,'stainless')
 P.end(.0022)
 P.label('门牌'+str(n),str(n),x if normal=='N'else x-.013,y+.013 if normal=='N'else y,z,.093,'paper',normal,style='simhei.ttf',thick=.003)
def nurse(s):
    P=columns(s,80,'INF-NORTH');ctr=11.472802;wall=10.25531;front=wall+2.39+.266
    for i in (-1,1):
        x=ctr+1.89*i
        P.start('亭柱牌板'+str(i),'sign',walk='')
        paint(P,x,front+.009,22.683,.428,1.304,'porcelain',th=.025)
        for l in [-1,1]:
            P.box(x+.197*l,front+.022,22.684,.008,.006,1.26,'green')
            P.box(x,front+.022,22.684+.625*l,.401,.006,.009,'green')
        P.end(.0014)
        txt='護養院' if i==-1 else '馬應彪夫人護養院'
        step=1.119/len(txt)
        P.label('竖铭'+str(i),'\n'.join(txt),x,front+.0205,22.68,1.073,'green','N',thick=.006)
    serial(P,279,ctr+1.89,wall+2.39+.248,23.607)
    P.start('门廊圆吸顶灯与门侧护墙','equipment',room='L1-Lobby')
    for i in [-1,1]:
        x=ctr+i*2.01
        P.box(x,wall+1.518,21.413,.225,2.887,.58,'oak')
        P.box(x,wall+1.528,21.721,.258,2.946,.05,'walnut')
        for j in range(14):
            P.box(x-i*.118,wall+.218+j*.208,21.531,.016,.189,.287,'beech')
    P.rod((ctr,11.672,24.075),(ctr,11.672,24.143),.198,'brushed',n=32)
    P.rod((ctr,11.672,24.046),(ctr,11.672,24.077),.174,'inactive',n=32)
    P.light('porch-279',ctr,11.672,24.031,10.4,.3,.3,(1.,.85,.7),False)
    P.end(.002)
    P.start('等候厅服务板','sign',room='L1-Lobby',walk='')
    P.label('门厅服务牌','候 诊',9.63,6.383,23.094,.079,'paper')
    P.label('登记服务牌','登 记',13.33,6.383,23.094,.079,'paper')
    return P.lights
def clinic(s,objects):
    P=columns(s,124,'CLINIC-2024-DOOR')
    for name in ['entry-name-cn','entry-name-en']:
        o=objects[name];p=P.frame.inv(xyz(o));p[:,0]=21.82+(p[:,0]-21.82)*1.344
        if name=='entry-name-cn':p[:,2]=23.183+(p[:,2]-23.183)*1.121
        p[:,1]-=.0037
        p[:,:2]=p[:,:2]@P.frame.T+P.o
        o.data.vertices.foreach_set('co',p.astype('f').ravel());o.data.update()
    P.start('门楣石框与挡雨滴水','trim')
    for x in [20.598,23.042]:
        P.box(x,11.478,23.139,.045,.087,.567,'edge_stone')
    P.box(21.82,11.503,23.428,2.525,.176,.044,'porcelain')
    for i in [-1,1]:
        x=21.82+i*1.39
        P.box(x,11.432,21.855,.147,.043,.326,'dh')
        P.box(x,11.472,21.855,.111,.096,.229,'inactive')
        P.box(x,11.477,21.991,.154,.126,.041,'dh')
        P.box(x,11.474,21.721,.154,.122,.041,'dh')
    P.end(.002)
    P.start('门厅值班台与候诊灯','equipment',room='L1-N04')
    for j,x in enumerate((19.45,22.994)):
        P.batten('disp-'+str(j),x,8.479,22.797,1.229,21.2)
    P.batten('deskline',21.812,5.079,22.797,1.312,15.4)
    P.box(18.357,8.923,20.52,.735,.049,.206,'green')
    P.box(18.379,9.317,20.845,.56,.395,.027,'paper')
    for j in range(4):
        P.box(18.307+j*.044,9.29,20.868,.033,.137,.022,'tealbook')
    P.end(.003)
    P.label('登记','挂 号',18.357,8.899,20.52,.1,'paper','S',room='L1-N04')
    P.start('首层引导灯牌','sign',room='L1-N04',walk='')
    P.box(21.798,7.726,22.213,1.765,.062,.296,'green')
    for x in (21.032,22.564):P.rod((x,7.726,22.35),(x,7.726,22.801),.015,'brushed')
    P.end(.002)
    P.label('导诊','候 诊    ｜    挂 号',21.798,7.757,22.213,.127,'paper','N',style='simhei.ttf',room='L1-N04')
    # Harsh red had been inherited from the distant display material on the 1950s block.
    for m in bpy.data.materials:
        if not m.name.startswith('R194 · 124 · brick') or not m.node_tree:continue
        for a in m.node_tree.nodes:
            if a.type=='TEX_BRICK':
                a.inputs['Color1'].default_value=(.281,.145,.083,1)
                a.inputs['Color2'].default_value=(.443,.263,.154,1)
                a.inputs['Mortar'].default_value=(.348,.273,.208,1)
    return P.lights
def markers(s):
    P=columns(s,89,'MASON-304');serial(P,304,-6.306,1.501,23.672,'W')
    P.start('券门题额与门旁告示','sign',walk='')
    paint(P,-6.369,.27,24.661,1.673,.303,'walnut','W',.033)
    P.box(-6.334,-1.158,23.171,.012,.322,.19,'green')
    P.end(.002)
    P.label('旧居院额','美 臣 屋 二 号',-6.385,.27,24.667,.137,'card','W')
    P=columns(s,91,'BOYA-2023-HALL');serial(P,305,1.232,4.913,22.974)
    P.start('院名底板','sign',walk='')
    paint(P,-1.544,4.975,22.705,.473,.788,'putty',th=.028)
    P.end(.002)
    P.label('院名','博\n雅\n学\n院',-1.544,4.988,22.705,.671,'ink','N')
    P=columns(s,115,'BS-ROOM');P.start('侧墙号牌','sign',walk='')
    serial(P,306,-8.622,-.233,22.833,'W')
    P=columns(s,81,'SOC-103');P.start('廊道层灯','equipment')
    for j,x in enumerate([-15.6,-9.776,-3.913,3.913,9.778,15.61]):
        P.batten('gallery2-'+str(j),x,3.973,22.417,1.11,11.4,active=j in (1,4))
    P.end(.002)
    return P.lights
def run(s):
    index={key(o):o for o in s.objects}
    all_lights=nurse(s)+clinic(s,index)+markers(s)
    wr('廊灯与入口标识',dict(lights=all_lights,assumption='美臣屋、博雅学院及内部标字为识别性推定。护养院竖牌以现有通行方案配图中文字。'))
    s.view_layers[0].update()
