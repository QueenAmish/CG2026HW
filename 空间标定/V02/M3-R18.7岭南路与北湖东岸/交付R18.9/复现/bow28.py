import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from sites28 import *
from facade23 import finish,make,feed,mix,maprange,colarr,scale,matnoise
def bind(s):
 added=[]
 for k in ['000278','000290','000114']:
    name='R17_In_'+k
    if name in s.collection.children_recursive:continue
    p=LIB/'实网格'/(k+'.blend')
    if bpy.data.collections.get(name):g=bpy.data.collections[name]
    else:
        with bpy.data.libraries.load(str(p),relative=True,link=True)as (a,b):
            assert name in a.collections
            b.collections=[name]
        g=b.collections[0]
    s.collection.children.link(g);added.append(name)
 print('basement returns',added,flush=True)
 support=np.load(SR/'toe28.npz')
 m=bpy.data.meshes.new('松涛园 · 南弧延伸基础与三级踏步承托')
 m.from_pydata(support['v'].tolist(),[],support['f'].tolist())
 for h in ['a3917d','c0b09d']:
    mat=finish('granite',h);mat.name='松涛园 · 石质勒脚 '+h;del mat['r185_basis']
    g=mat.node_tree;bs=g.nodes.get('Principled BSDF');sock=bs.inputs[0]
    v=make(g,'NewGeometry',-1371,1350).outputs['Position']
    d=matnoise(g,scale(g,v,(1.,1.,.28),-1268,1183),6.5,-1040,1313,'沿墙冲刷')
    x=maprange(g,d,.15,.83,.83,1.11,-731,1285)
    val=mix(g,.52,sock.links[0].from_socket,x,-476,962,'MULTIPLY')
    feed(g,sock,val)
    m.materials.append(mat)
 m.polygons.foreach_set('material_index',support['mi']);m.update()
 assert not m.validate()
 obj=bpy.data.objects.new('松涛园 · 阶底承重墙与收边',m)
 obj['part_id']='SYSU-SC-DRAFT-PART-000278';obj['entity_id']='SYSU-SC-DRAFT-BLDG-000278';obj['geometry_revision']='SYSU-SC-DRAFT-GEOM-000278-R001'
 obj['component_id']='R189/359/contact';obj['evidence']='inferred';obj['source']='359 SOUTH, #278 saved edge footprint and campus #73 soil'
 s.collection.objects.link(obj)
 s['r189_return']=True

def corner(s):
 from live27 import floor_mesh,materials,drive,tags
 import live27
 col=bpy.data.collections.new('松涛园 · 曲廊铺石与门前物件');s.collection.children.link(col)
 mats=materials('359')
 floor_mesh('ARC359_tiles','松涛园南门石带',col,mats).name='松涛园 · 南弧放射状石缝'
 data=np.load(SR/'359planters.npz');m=bpy.data.meshes.new('松涛园 · 门口散尾叶和活动立牌');m.from_pydata(data['v'].tolist(),[],data['f'].tolist())
 palette={'band':'e09b50','pot':'774129','soil':'554139','olive':'758446','palm':'47753a','dark':'36582a','blue':'33557b','paper':'e3dfca','ink':'797b80','frame':'57514c','stem':'706a38'}
 for name in read(TALK/'松涛门前盆栽.json')['labels']:
    mat=finish('iron'if name=='frame'else 'ashlar',palette[name]);mat.name='松涛南廊 · '+name;del mat['r185_basis']
    if name in ('olive','palm','dark'):
        bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Specular IOR Level'].default_value=.21;bs.inputs['Subsurface Weight'].default_value=.061
    m.materials.append(mat)
 m.polygons.foreach_set('material_index',data['mi']);m.polygons.foreach_set('use_smooth',data['sm'])
 m.update();assert not m.validate()
 o=bpy.data.objects.new(m.name,m);col.objects.link(o);tags(o,'pots','CH359');o['source']='ST359-S / 开业旧照'
 old=live27.toggle;live27.toggle='照明 · 松涛南门'
 s[live27.toggle]=1;s.id_properties_ui(live27.toggle).update(min=0,max=1,description='餐厅入口开业照明推定，深夜关灯')
 for j,(x,y)in enumerate([(397.32,305.7),(405.9,305.9),(397.12,312.64),(405.35,312.1),(410.19,317.83)]):
    lamp=bpy.data.lights.new('松涛 · 临门天花 %d'%j,'AREA');lamp.shape='RECTANGLE';lamp.size=4.7;lamp.size_y=3.;lamp.energy=119 if j<2 else 88;lamp.color=(1.,.917,.83)
    o=bpy.data.objects.new(lamp.name,lamp);col.objects.link(o);o.location=(x,y,17.118);tags(o,'lamp%d'%j,'CH359')
    live27.drive(lamp,'energy',(lamp.energy,153 if j<3 else 89,0))
 live27.toggle=old

