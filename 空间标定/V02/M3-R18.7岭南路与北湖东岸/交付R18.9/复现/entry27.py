import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from neighborhood27 import *
from mathutils import Vector
def assemble(i):
 p=NEXT[i];p.parent.mkdir(exist_ok=True,parents=True)
 src=SOURCES[i]
 tmp=p.parent/f'edition_189_{i}.blend'
 assert not tmp.exists()or tmp.stat().st_nlink==1
 shutil.copyfile(src,tmp)
 s=op(tmp);s.view_layers[0].update()
 assert len(bpy.data.libraries)==132 and not any(o.is_missing for o in bpy.data.libraries)
 public(s)
 if (W/'复核/路口/street.json').exists():
    from surgery28 import local
    local(s)
 s['照明 · 219 工作灯']=1
 s.id_properties_ui('照明 · 219 工作灯').update(min=0,max=1,description='启用试验厅按时段分组工作灯，0 全关，1 启用。')
 s['照明 · 351 商服']=1
 s.id_properties_ui('照明 · 351 商服').update(min=0,max=1,description='启用园东路商服照明。')
 with bpy.data.libraries.load(str(LIB/'新增入图库/SCX000103.blend'),link=True,relative=True)as (a,b):
    assert {'R172_Out_000103','R172_In_000103'}<=set(a.collections)
    b.collections=['R172_Out_000103','R172_In_000103']
 for obj in b.collections:s.collection.children.link(obj)
 for code in ['000133']+(['000275']if with_market()else []):
    names=['R172_Out_'+code,'R172_In_'+code]
    with bpy.data.libraries.load(str(LIB/('新增入图库/SCX'+code+'.blend')),link=True,relative=True)as (a,b):
        assert set(names)<=set(a.collections)
        b.collections=names
    for obj in b.collections:s.collection.children.link(obj)
 group=bpy.data.collections.new('R18.9 · 英东与拖曳水池');s.collection.children.link(group)
 for key,(x,y,lens)in {'顺客隆与南翼':([569.93,174.13,16.36],[557.28,177.15,16.93],31.),'快递站前':([488.81,208.96,14.19],[498.,210.02,14.25],28.),'园东商街':([564.,204.,15.34],[574.,211.6,16.4],25.),'临场长墙':([557.36,-281.205,18.235],[499.848,-289.132,24.199],28.),'东门与球场':([554.,-281.25,19.5],[518.,-292.,18.34],31.),'贴水长廊':([518.,-293.,18.55],[390.,-287.15,17.9],26.),'英东远望':([554.,-226.5,66.],[436.,-278.,16.],33.)}.items():
    cam=bpy.data.cameras.new('场景 · '+key);cam.lens=lens;cam.clip_start=.024;cam.clip_end=3300.
    ob=bpy.data.objects.new(cam.name,cam);ob.location=x;ob.rotation_euler=(Vector(y)-Vector(x)).to_track_quat('-Z','Y').to_euler();ob['component_id']='R189/CAM/'+key;group.objects.link(ob)
 if (W/'复核/路口/网球地形.json').exists():
    from court28 import attach
    attach(s)
 if (W/'工作/路口/toe28.npz').exists():
    from bow28 import bind,corner
    bind(s)
    corner(s)
 s['r189_market']=bool(with_market())
 s['r189_edition']='R18.9';s['r189_prior']=digest(src)
 s.view_layers[0].update()
 print('assembly',i,len(bpy.data.libraries),len(s.objects),flush=True)
 assert len(bpy.data.libraries)==134+int(with_market())+int(s.get('r189_tennis',False))
 saved(p)
 if tmp.name==f'edition_189_{i}.blend' and digest(tmp)==digest(src):tmp.unlink()
if __name__=='__main__':assemble(int(sys.argv[-1]))
