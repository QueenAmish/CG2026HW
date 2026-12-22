import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from angles24 import *
from mathutils import Matrix
import math
from facade23 import finish
from ground20 import matnoise,maprange,mix,feed,make
group='R18.6 · 中央草坪纪念物与园路'
labels=dict(terrace='铜像 · 双梯与雕栏',pedestal='铜像 · 四面束腰莲瓣台座',poles='中轴 · 双旗杆',statue='孙中山铜像 · Tripo 岭南原址',platform='惺亭 · 环台与石栏',columns='惺亭 · 八柱与梁枋',roof='惺亭 · 八面蓝瓦与脊兽',bell='惺亭 · 悬钟与架梁',paving='草坪 · 接道与环形分缝石板',title='惺亭 · 横匾',leaf='中轴 · 剪形小叶灌木',branches='中轴 · 花木枝架')
palette=dict(soil='59442e',ash='b6a58e',pearl='caba9e',stone='938570',path1='ac9e8d',path2='b6a794',path3='a99b89',edge='bdb19e',joint='534a40',shade='615b52',red='964839',wine='722f24',darkred='532720',timber='715237',umber='4c3121',ivory='d7c389',bronzed='654d30',gold='907248',iron='312e2d',deep='1e2841',glazed='293855',tilebase='9b673d',tileedge='c0955c',tilewarm='ab7546',metal='c1c2bd',wire='837c6a',scarlet='b01f17',silk='eeeade',statue='4a4235',branch='65513a',oldleaf='365126',leaf='4c692b',lime='739443',bud='96aa4f',litter='856843')
def material(k,final):
 if not final:
    m=bpy.data.materials.new('诊断 '+k);m.diffuse_color=(.56,.575,.582,1);return m
 h=palette[k];typ='glaze' if k in ('glazed','deep')else 'woodbuff' if k in ('timber','red','branch','darkred','wine') else 'granite'
 m=finish(typ,h);m.name='R186 · '+k;m['evidence']='photo_estimated';del m['r185_basis']
 g=m.node_tree;bs=g.nodes.get('Principled BSDF')
 if k in ('metal','bronzed','gold','iron','wire','statue'):
    bs.inputs['Metallic'].default_value=.79 if k!='statue'else .81
    p=make(g,'NewGeometry',-1800,-900).outputs['Position']
    patina=matnoise(g,p,14.1 if k=='statue'else 4.61,-1280,-1080)
    feed(g,bs.inputs['Roughness'],maprange(g,patina,.245,.76,.28,.57,-650,-1053))
    if k in ('bronzed','statue'):
        v=bs.inputs[0].links[0].from_socket
        q=mix(g,maprange(g,patina,.35,.767,0.,.53,-815,-1354),v,colarr('3c5a4e'),-246,290);feed(g,bs.inputs[0],q)
 if k in ('oldleaf','leaf','lime','bud'):
    bs.inputs['Specular IOR Level'].default_value=.22
    out=g.nodes.get('Material Output');t=make(g,'BsdfTranslucent',144,-371);feed(g,t.inputs[0],bs.inputs[0].links[0].from_socket)
    a=make(g,'MixShader',491,42);a.inputs[0].default_value=.18;feed(g,a.inputs[1],bs.outputs[0]);feed(g,a.inputs[2],t.outputs[0]);feed(g,out.inputs[0],a.outputs[0])
 return m
def tag(o,key):
 o['component_id']='R186/AXIS/'+key
 k='3053884416'if key in ('platform','columns','roof','bell','title')else '5472095124'if key in ('statue','pedestal','terrace')else 'LAWN'
 o['entity_id']='SYSU-SC-LANDMARK-'+k;o['part_id']=o['entity_id']+'-'+key.upper()
 o['geometry_revision']='SYSU-SC-R186-'+key.upper()+'-01';o['evidence']='photo_estimated' if k!='LAWN'else 'inferred';o['sources']='XT MAP'if k=='3053884416'else 'W12 W26 MAP A19'
 if key=='statue':o['origin']='Tripo 0594eb1f-880c-49b6-8a6d-10f0757aec06';o['license_reference']='瑞丽江的河水 / CC BY-SA 4.0'
def install(col,key,me,mats):
 o=bpy.data.objects.new(labels[key],me);col.objects.link(o);tag(o,key)
 for m in mats:me.materials.append(m)
 return o
def loadpart(col,k,palette):
 me=bpy.data.meshes.new(labels[k]);data=read(WD24/(k+'.json.gz'))
 if k=='paving':
    v=[];f=[];mi=[]
    for key,d,x in data:
        n=len(x);j=len(v);v.extend(x);v.extend([[u,h,z-d]for u,h,z in x])
        f.append(list(range(j,j+n)));f.append(list(range(j+2*n-1,j+n-1,-1)))
        for i in range(n):
            b=(i+1)%n;f.append([j+i,j+i+n,j+b+n,j+b])
        mi.extend([key]*(n+2))
 else:v=data['v'];f=data['f'];mi=data['mi']
 names=sorted(set(mi));ids={a:j for j,a in enumerate(names)}
 me.from_pydata(v,[],f);me.update()
 o=install(col,k,me,[palette[a]for a in names]);me.polygons.foreach_set('material_index',np.array([ids[a]for a in mi],'i'))
 valid=not me.validate(clean_customdata=False)
 if k in ('columns','bell','roof','platform','terrace','poles','branches'):
    import bmesh
    bm=bmesh.new();bm.from_mesh(me);bm.normal_update()
    for f in bm.faces:
        f.smooth=all(len(e.link_faces)==2 and e.calc_face_angle(3.14)<.88 for e in f.edges)
    bm.to_mesh(me);bm.free();me.update()
 print(k,len(me.polygons),valid,flush=True)
 return o
def effigy(col,m):
 t=np.load(WD24/'statue.npz');v=t['v'].astype(float);f=t['f'];v[:,:2]=v[:,:2]@np.array([R,N])+S;v[:,2]+=21.107
 me=bpy.data.meshes.new(labels['statue']);me.vertices.add(len(v));me.vertices.foreach_set('co',v.astype('f').ravel())
 me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel());me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype='i'))
 me.polygons.foreach_set('use_smooth',np.ones(len(f),bool));me.update(calc_edges=True)
 o=install(col,'statue',me,[m['statue']])
 return o
def title(col,m):
 c=bpy.data.curves.new('匾额','FONT');c.body='亭  惺';c.align_x='CENTER';c.align_y='CENTER'
 c.font=bpy.data.fonts.load('C:/Windows/Fonts/simkai.ttf' if Path('C:/Windows/Fonts/simkai.ttf').exists()else 'C:/Windows/Fonts/simsun.ttc',check_existing=True)
 c.size=.291;c.extrude=.003;c.resolution_u=6
 o=bpy.data.objects.new('刻字',c);col.objects.link(o);bpy.context.view_layer.update()
 me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
 ob=install(col,'title',me,[m['iron']]);p=P-N*(2.96*math.cos(math.pi/8)+.274)
 ob.matrix_world=Matrix([[R[0],0,-N[0],p[0]],[R[1],0,-N[1],p[1]],[0,1,0,18.585+3.772],[0,0,0,1]])
 bpy.data.objects.remove(o,do_unlink=True)
 font=c.font;bpy.data.curves.remove(c)
 if font and not font.users:bpy.data.fonts.remove(font)
def main(final):
 if final:
    s=op(RD)
 else:
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
 col=bpy.data.collections.new(group)
 (bpy.data.collections['R18_Road']if final else s.collection).children.link(col)
 mats={k:material(k,final)for k in palette}
 for k in labels:
    if k in ('statue','title')or k in ('branches','leaf')and not final:continue
    loadpart(col,k,mats)
 effigy(col,mats);title(col,mats);s.view_layers[0].update()
 stats={cid(o):dict(name=o.name,faces=len(o.data.polygons),verts=len(o.data.vertices))for o in col.objects}
 if final:
    count=len(bpy.data.collections['R18_Road'].all_objects);print('count',count,flush=True)
    write(CHECK24/'装配.json',dict(components=stats,roads=count));save24(active24(RD))
 else:
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(WD24/'中性预审.blend'),compress=True)
    write(CHECK24/'白模构件.json',stats)
if __name__=='__main__':main('final'in sys.argv)
