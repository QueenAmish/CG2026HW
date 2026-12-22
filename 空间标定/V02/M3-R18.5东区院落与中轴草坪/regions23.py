import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base23 import *
from cut23 import fix
from mathutils import Vector
ANGLES={
'英东田径场':([269.,-246.,156.],[375.,-158.,15.],33.,372.),
'英东看台':([341.,-151.,18.75],[354.,-132.,16.80],32.,126.),
'怀士堂正面':([34.,-85.,19.6],[28.,-142.,23.1],39.,142.),
'东区宿舍':([547.,207.,78.],[631.,263.,19.5],35.,239.),
'图书馆西侧':([131.75,68.04,23.05],[165.9,61.9,28.26],27.,109.),
'怀士堂广场':([36.2,-83.9,31.7],[28.1,-129.8,21.0],26.,131.),
'门廊与台阶':([30.55,-118.65,18.83],[28.7,-132.77,21.7],31.,56.),
'东区步道':([565.82,270.37,14.48],[585.12,272.21,13.34],28.,129.),
'东区街角':([571.26,253.66,25.3],[582.9,273.9,13.02],25.,93.),
'东区街角俯视':([559.1,257.,47.],[582.,271.5,12.5],36.,141.),
'坡顶山花':([27.4,-118.9,30.12],[21.7,-131.11,30.12],44.,62.),
'草坪南端':([36.9,-108.91,24.55],[29.2,-127.35,18.57],28.,91.),
'怀士堂南侧':([21.43,-192.6,21.3],[25.,-148.,24.8],35.,112.)
}
def scene(i):
 p=path23(i)
 if digest(p)!=digest(was(p)):shutil.copyfile(was(p),p)
 s=op(p)
 rec=fix(s,'local');assert not any(r[0]=='miss'for r in rec)
 assert len(bpy.data.libraries)==129
 s['r185_edition']='R18.5';s['r185_source']=digest(was(p));s['r185_scope']='Huaishi forecourt and façade, axis margins, eastern residential canopy and paths'
 col=bpy.data.collections.new('R18.5 · 建筑与场地核对');s.collection.children.link(col)
 for name,(a,b,lens,r)in ANGLES.items():
    data=bpy.data.cameras.new('场地复核 · '+name);data.clip_start=.035;data.clip_end=4230;data.lens=lens
    cam=bpy.data.objects.new(data.name,data);cam.location=a;cam.rotation_euler=(Vector(b)-Vector(a)).to_track_quat('-Z','Y').to_euler()
    cam['component_id']='R185/CAMERA/'+name;cam['evidence']='inferred';col.objects.link(cam)
 g=next(m.node_group for o in s.objects if cid(o)=='R171/TURF/DISPERSION' for m in o.modifiers if m.type=='NODES' and m.node_group.get('r182_avoid'))
 from clear23 import mask
 mask(g,False)
 from stands23 import clear,sportmask
 rec0=clear(s,False);sportmask(g)
 write(QA/('看台分区%d.json'%i),rec0)
 from framing23 import shape_trees
 write(QA/('树池修订%d.json'%i),shape_trees(s))
 s.view_layers[0].update()
 save23(p);write(QA/('局部切分%d.json'%i),rec)
 print('SAVED',i,p.name,flush=True)
if __name__=='__main__':
 for arg in sys.argv[sys.argv.index('--')+1:]:scene(int(arg))
