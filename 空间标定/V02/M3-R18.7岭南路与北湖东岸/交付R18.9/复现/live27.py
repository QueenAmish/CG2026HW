import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from sector27 import *
from facade23 import finish,make,mix,maprange,matnoise,scale,feed,colarr
from mathutils import Vector
from mathutils.bvhtree import BVHTree
east=next((SCHOOLS/'批次30').glob('000133*'));retail=next((SCHOOLS/'批次30').glob('000275*'))
sys.path.insert(0,str(east));sys.path.insert(0,str(retail))
import basis351 as a351,basis275 as a275
period='照明 · 00 时段';toggle='照明 · 351 商服'
def drive(data,prop,values):
 d=data.driver_add(prop).driver;d.type='SCRIPTED'
 for arg,name,initial in [('phase',period,0.),('enabled',toggle,1.)]:
    v=d.variables.new();v.name=arg;v.type='CONTEXT_PROP'
    t=v.targets[0];t.context_property='ACTIVE_SCENE';t.data_path='["'+name+'"]'
    t.use_fallback_value=True;t.fallback_value=initial
 a,b,c=values;d.expression=f'enabled*({a:.4f} if phase<0.5 else ({b:.4f} if phase<1.5 else {c:.4f}))'
def tags(o,k,name):
 o['component_id']='R189/'+name+'/'+k;o['entity_id']='SYSU-SC-ENV-NE';o['part_id']='SYSU-SC-'+name+'-'+k;o['geometry_revision']='SYSU-SC-189-'+name+'-01';o['evidence']='inferred'
def lamp(col,ident,center,theta,length,width,kw,tone):
 lamp=bpy.data.lights.new('商服照明 · '+ident,'AREA')
 lamp.shape='RECTANGLE';lamp.size=length;lamp.size_y=width;lamp.color=tone;lamp.energy=kw[0]
 lamp.spread=math.radians(143)
 o=bpy.data.objects.new(lamp.name,lamp);o.location=center;o.rotation_euler.z=theta;col.objects.link(o)
 tags(o,ident,'TRADE');drive(lamp,'energy',kw)
 o['r189_watts']=kw;o['source']='灯盘和服务时段工作推定，未作照度标定'
 return o
def materials(code):
 records=[]
 for j,h in enumerate(['837c6e','b3a994','a09683','bbae9b','afa28e','bdb4a2','c79f45','d4d0b8','6e5942']):
    if code=='351' and j<6:h=['766d61','b4aa98','a69883','baae99','afa491','b4afa0'][j]
    m=finish('granite',h);m.name='R189 · '+code+(' · 路面标线 'if 5<j<8 else ' · 水磨石路板 ')+h
    m['source']='园东路近景·2023同向视频与同址入口旧照，铺面状态推定';del m['r185_basis']
    g=m.node_tree;bs=g.nodes.get('Principled BSDF');orig=bs.inputs[0].links[0].from_socket
    world=make(g,'NewGeometry',-1914,1579).outputs['Position']
    flow=matnoise(g,world,.68,-1137,1302,'地表受潮与使用痕迹')
    dust=maprange(g,flow,.21,.73,.68,1.141,-801,1235)
    c=mix(g,.67,orig,dust,-497,850,'MULTIPLY');feed(g,bs.inputs[0],c)
    records.append(m)
 return records
def floor_mesh(name,tags_key,col,mats):
 d=np.load(TEMP/(name+'.npz'));v=d['v'];f=d['f']
 me=bpy.data.meshes.new('实铺 · '+name);me.from_pydata(v.tolist(),[],f.tolist());me.update()
 for m in mats:me.materials.append(m)
 me.polygons.foreach_set('material_index',d['mi'])
 assert not me.validate()
 obj=bpy.data.objects.new('园东路 · '+tags_key,me);col.objects.link(obj)
 tags(obj,name,'STONES');obj['source']='园东路步行影像 07:38 / 351 同址超市与站点照片，2023地面与道路模式，板宽色彩推定'
 obj['r189_surface']=len(f);obj['r189_flag']=1
 return obj
def bind(col,name):
 g=bpy.data.collections.new('R18.9 · '+name);col.children.link(g)
 return g
def bicycles(s,g,db):
 # Reuse only the hand-built single-cycle component, anchoring both wheels and the support to this forecourt.
 sys.path.insert(0,str(r17))
 import cycles348_171 as cy
 cy.codes();cy.Q=np.stack([a351.AXIS,a351.NORTH]);cy.O=np.asarray(a351.ORIGIN);cy.P='R189/351/'
 s.view_layers[0].update()
 keep=[o for o in g.objects if o.get('r189_flag')]+[db['351/site/'+k]for k in ['shop','post_approach','dorm']]
 trees=[]
 for o in keep:
    m=o.data;m.calc_loop_triangles()
    trees.append((str(cid(o)),BVHTree.FromPolygons(xyz(o),[tuple(t.vertices)for t in m.loop_triangles],all_triangles=True)))
 def get(p):
    hits=[(float(v.z),n)for n,t in trees if(v:=t.ray_cast((float(p[0]),float(p[1]),16.5),(0,0,-1),6.0)[0])is not None]
    return max(hits,default=(None,''))
 where=[(60.175,.476,88.,.971,'sky',False,1,1),(61.223,.513,-86.,.953,'jet',True,0,-1),
        (59.124,.524,85.,.961,'ivory',False,0,-1),(-2.28,44.79,73.1,.979,'lime',False,1,1)]
 audit=[]
 for i,row in enumerate(where):
    o=cy.bicycle(i,row,g,get)
    o.name=['园东 · 车架旁蓝车','园东 · 深色通勤车','园东 · 奶白通勤车','取件口 · 黄绿车'][i]
    tags(o,'cycle%02d'%i,'351');o['source_record_id']='POST-GROUND-HIST / SHOP-GROUND-2019 / 2023路侧影像；车位组、款式与车数推定。'
    s.view_layers[0].update();points=[]
    for j in o['r171_wheel_and_stand']:
        world=o.matrix_world@o.data.vertices[j].co;h,origin=get(world[:2]);err=world.z-h
        assert abs(err)<.013,(i,j,err)
        points.append(dict(j=j,h=h,support=origin,coordinate=list(world),diff=err))
    audit.append(dict(key=str(cid(o)),points=points))
 write(TRACE/'门外单车.json',audit)
def merchant(s,db):
 g=bind(bpy.data.collections['R172_Out_000133'],'松园路站前和超市')
 mats=materials('351')
 for k,n in [('shop','顺客隆前坪'),('post_approach','校园收寄口'),('dorm','南翼门坪')]:
    db['351/site/'+k].data.materials[0]=mats[0]
    floor_mesh('STONE351_'+k,n,g,mats)
 bicycles(s,g,db)
 theta=math.atan2(a351.AXIS[1],a351.AXIS[0])
 for i,(p,l,w,kw)in enumerate([((51.25,3.96,17.921),3.7,2.9,(182,225,0)),((45.63,3.8,17.921),3.85,2.98,(189,198,0)),((36.41,3.76,17.92),3.85,2.98,(126,177,0)),
          ((2.82,42.2,14.843),3.1,3.24,(116,136,0)),((8.01,44.02,14.84),3.66,3.1,(88,108,0)),((20.99,1.9,17.91),1.81,2.01,(34,66,14))]):
    lamp(g,'351-%02d'%i,a351.world(*p),theta,l,w,kw,(1.,.923,.794)if i<3 else (.92,.978,1.))
def arcade():
 s=op(retail/'scene.blend');s.view_layers[0].update()
 assert digest(retail/'scene.blend')==read(retail/'主审指纹.json')['scene_hash']
 g=bind(bpy.data.collections['R172_Out_000275'],'园东连续铺面与商店')
 mats=materials('275')
 for k,n in [('return','柱间坡口收边'),('base','商街铺面灰缝基层'),('sidewalk','实铺人行道'),('line','园东路慢行标线')]:
    floor_mesh('STONE275_'+k,n,g,mats)
 z=math.atan2(a275.ALONG[1],a275.ALONG[0])
 taps=[]
 for o in list(s.objects):
    if o.type!='MESH' or 'ceiling_lights'not in str(cid(o)):continue
    v=xyz(o);slots=[i for i,m in enumerate(o.data.materials)if 'light_opal'in m.name.lower()or m.get('surface_key')=='light_opal']
    if not slots:continue
    pieces=set()
    for face in o.data.polygons:
        if face.material_index in slots:pieces.update(face.vertices)
    pos=v[sorted(pieces)]
    if not len(pos):continue
    local=(pos[:,:2]-a275.ORIGIN)@np.array(a275.INWARD)
    for j,d in enumerate(sorted(set(np.round(local,1)))):
        if j%2:continue
        q=pos[(local>=d-.06)&(local<d+.25)]
        if len(q)<3:continue
        pt=(q.min(0)+q.max(0))*.5;pt[2]=q[:,2].min()-.018
        if any(np.linalg.norm(pt-u)<.35 for u in taps):continue
        taps.append(pt)
        day=(32 if pt[2]<17. else 16) if j<4 else 15
        lamp(g,'275-%02d'%len(taps),pt,z,.923,.147,(day,day*1.17,0),[(1.,.852,.676),(.953,.974,1.),(1.,.92,.84)][(len(taps)//3)%3])
 with bpy.data.libraries.load(str(TEMP/'trees-M.blend'),link=False)as (src,dst):
    assert 'R189_Grove275'in src.collections;dst.collections=['R189_Grove275']
 g.children.link(dst.collections[0])
 assert not any(im.users and im.source=='FILE' and not im.packed_file for im in bpy.data.images)
 print('commercial lights',len(taps),flush=True)
 assert 20<=len(taps)<=60,len(taps)
 write(TRACE/'商铺吊顶灯位.json',taps)
 p=LIB/'新增入图库/SCX000275.blend'
 assert not p.exists()or p.stat().st_nlink==1
 save(p,True)
if __name__=='__main__':arcade()
