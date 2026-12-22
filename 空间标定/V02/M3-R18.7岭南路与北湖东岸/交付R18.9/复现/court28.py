import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from sites28 import *
from live27 import tags,materials,drive
from facade23 import finish,feed,make,mix,maprange,matnoise,scale,colarr
import math
from mathutils import Vector
field='英东南 · 广寒宫网球场.blend'
def paint(k,tint):
 kind='iron'if k in ['green','wire','net','plate','zinc']else 'ashlar'if k in ('granite','joint','foot')else 'teak' if k=='wood'else 'granite'
 m=finish(kind,tint);del m['r185_basis'];m.name='英东 · '+k;m['surface_basis']='同址影像蓝绿外场 / 施工细节推定'
 if k in ('blue','play','chalk'):
    g=m.node_tree;bs=g.nodes.get('Principled BSDF')
    pos=make(g,'NewGeometry',-1750,1773).outputs['Position']
    a=bs.inputs[0].links[0].from_socket
    var=matnoise(g,pos,.34,-1310,1610,'草木边与场边缓慢褪色')
    light=maprange(g,var,.17,.82,.83,1.21,-978,1550)
    c=mix(g,.67,a,light,-657,1321,'MULTIPLY')
    feed(g,bs.inputs[0],c)
    for n in g.nodes:
        if n.type=='BUMP':
            n.inputs['Distance'].default_value=.00085;n.inputs['Strength'].default_value=.27
    bs.inputs['Specular IOR Level'].default_value=.255
 if k=='wire':
    bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Metallic'].default_value=.25
 return m
def mount(col,mats,tag,title,slots,src):
 d=np.load(SR/(src+'.npz'));v=d['v'].astype('f');f=d['f'].astype('i')
 obm=bpy.data.meshes.new('网球 · '+title)
 obm.vertices.add(len(v));obm.vertices.foreach_set('co',v.ravel())
 obm.loops.add(f.size);obm.loops.foreach_set('vertex_index',f.ravel())
 obm.polygons.add(len(f));obm.polygons.foreach_set('loop_start',np.arange(len(f),dtype='i')*3)
 for k in slots:obm.materials.append(mats[k])
 obm.polygons.foreach_set('material_index',d['mi'].astype('i'));obm.update(calc_edges=True)
 assert not obm.validate(verbose=True),src
 o=bpy.data.objects.new('广寒宫网球场 · '+title,obm);col.objects.link(o)
 tags(o,tag,'TENNIS')
 o['source']='2024 AERIAL-173 + ESRI-227556 + ITF 2025'
 o['evidence']='photo_estimated' if tag=='playing'else 'inferred'
 return o
def fixtures(s,col,r):
 A=np.array(r['orientation']);origin=np.array(r['origin'])
 L='照明 · 网球场'
 s['照明 · 00 时段']=0;s[L]=1
 pts=[]
 for i,item in enumerate(next(t for t in r['parts'] if t['name']=='lamps')['meta']):
    x,y,z=item['p'];d=item['sign'];xy=np.array([x,y])@A+origin
    aim=np.array([x+(.8 if i%2 else -.8),y-8.6*d])@A+origin
    light=bpy.data.lights.new('网球 · 场灯 %02d'%i,'AREA');light.shape='RECTANGLE';light.size=.983;light.size_y=.173
    light.color=(.889,.939,1.);light.spread=math.radians(114.);light.energy=0.
    o=bpy.data.objects.new(light.name,light);col.objects.link(o);tags(o,'L%02d'%i,'TENNIS')
    o.location=(*xy,z-.027)
    o.rotation_euler=(Vector((*aim,z-7.37))-o.location).to_track_quat('-Z','Y').to_euler()
    import live27
    old=live27.toggle;live27.toggle=L
    drive(light,'energy',(0.,456 if i<6 else 0.,0.));live27.toggle=old
    pts.append(o.name)
 return pts
def run():
 bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
 col=bpy.data.collections.new('R189_Tennis');s.collection.children.link(col)
 palette={'blue':'41698e','play':'387865','chalk':'dedbd0','grey':'a29f95','joint':'716a5c','granite':'aba595',
 'green':'274e45','wire':'2c413a','plate':'475450','tape':'d8d3bc','zinc':'8b918e','foot':'7f7f76','black':'303433','wood':'856247','white_roof':'e3ddc9','light':'babebe'}
 mats={n:paint(n,h)for n,h in palette.items()};r=read(TALK/'球场器械.json')
 w=mount(col,mats,'playing','四场丙烯酸、发球区与线位',['blue','play','chalk','grey','joint'],'singles28')
 items={'service':'四道球网、不锈钢紧线扣和压带','fence':'周边焊网及双门洞','lamps':'场边投光灯','court_canopies':'三座场间遮阳棚和坐凳','fore':'沿街两处入口'}
 for item in r['parts']:
    mount(col,mats,item['name'],items[item['name']],item['materials'],item['name'])
 fixtures(s,col,r)
 p=LIB/field;assert not p.exists()or p.stat().st_nlink==1
 saved(p);print('ground and nets',len(col.objects),len(w.data.polygons),flush=True)
def attach(s):
 p=LIB/field
 with bpy.data.libraries.load(str(p),link=True,relative=True)as(a,b):
    assert 'R189_Tennis'in a.collections;b.collections=['R189_Tennis']
 s.collection.children.link(b.collections[0]);s['照明 · 网球场']=1
 s.id_properties_ui('照明 · 网球场').update(min=0,max=1,description='活动时段左三组场灯，日间和深夜关闭')
 s['r189_tennis']=True
if __name__=='__main__':run()
