import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edition26base import *
from mathutils import Vector
from facade23 import finish
import math
def store(p):
 p.parent.mkdir(exist_ok=True,parents=True)
 assert p.resolve().is_relative_to(EXT.resolve())
 if p.exists():
    assert p.stat().st_nlink==1,p
 save(p,False)
def base(name):return OUT/'装配'/name
def linked(name):
 p=base(name);s=op(p);s.view_layers[0].update()
 return s
def guard(garden):
 n=0
 for o in list(bpy.data.objects):
    if o.library or not str(cid(o)).startswith(('R185/MASK/new/','R185/MASK/short/')):continue
    k=int(cid(o)[-1]);m=o.data;pts=xyz(o);m.calc_loop_triangles();f=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',f.ravel())
    u=np.load(DATA/('mask%d.npz'%k));m.clear_geometry()
    m.from_pydata(np.r_[pts,u['v']].tolist(),[],np.r_[f,u['f']+len(pts)].tolist());m.update()
    o['r188_footprint']=len(u['f']);n+=1
 assert n==(2 if garden else 1)
def off(s,lib):
 by={str(cid(o)):o for o in s.objects};n=0
 for a in read(CHECK/'退植.json'):
    if a['lib']!=lib:continue
    o=by[a['key']];j=a['index'];m=o.data
    if m.users>1 or m.library:o.data=m.copy();m=o.data
    assert np.linalg.norm(np.array(o.matrix_world@m.vertices[j].co)-a['pos'])<.00021
    m.attributes['plant_scale'].data[j].vector=(0,0,0);o['r188_retired']=o.get('r188_retired',0)+1;n+=1
 print('hold',lib,n,flush=True)
def geo():
 name='南校园地表与景观.blend';src=base(name);s=linked(name);off(s,name)
 p=EXTG/name;tmp=EXTG/'R188_新植与地面联动.blend'
 # The original R18.7 library stays read-only. Replace just this project's own staged directory entry.
 assert p.resolve().parent==EXTG.resolve() and p.name==name
 if p.exists()and p.stat().st_nlink>1:assert p.samefile(src)
 store(tmp);before=digest(src);os.replace(tmp,p)
 assert not p.samefile(src) and digest(src)==before
 share=read(CHECK/'共享基线.json');share.pop('装配/'+name,None);write(CHECK/'共享基线.json',share)
def turf():
 name='校园地被生境R183.blend';s=linked(name);guard(True);store(EXTG/name)
def green():
 name='岭南林下.blend';s=linked(name);off(s,name)
 by={str(cid(o)):o for o in s.objects}
 g=bpy.data.collections.new('R18.8 · 北湖院落林缘');bpy.data.collections['R18_Grove'].children.link(g)
 p=np.load(DATA/'plants.npz')['p'];rng=np.random.default_rng(511)
 for k in sorted(set(p[:,3].astype(int))):
    proto=by['R182/PLANT/%02d'%k]
    ix=np.flatnonzero(p[:,3]==k);q=p[ix];n=len(q)
    me=bpy.data.meshes.new('R188 · 土坡与步口%02d'%k);me.from_pydata(q[:,:3].tolist(),[],[])
    def attr(key,typ,field,a):me.attributes.new(key,typ,'POINT').data.foreach_set(field,a.ravel())
    w=q[:,4]*q[:,5]
    attr('plant_scale','FLOAT_VECTOR','vector',np.c_[w,w*rng.uniform(.84,1.084,n),q[:,4]].astype('f'))
    attr('plant_rotation','FLOAT_VECTOR','vector',np.c_[rng.uniform(-.026,.026,(n,2)),q[:,6]].astype('f'))
    attr('plant_variant','INT','value',rng.integers(0,4 if k>=20 else 3,n,dtype='i'))
    attr('r188_index','INT','value',ix.astype('i'))
    if k>=20:attr('plant_lod_bias','FLOAT','value',rng.uniform(.91,1.22,n).astype('f'))
    me.update();o=proto.copy();o.data=me
    for m in list(o.modifiers):
        if m.type=='NODES'and m.node_group.name.startswith(('R185','R186')):o.modifiers.remove(m)
    for prop in list(o.keys()):
        if prop.startswith(('r185','r186','r187','r188')):del o[prop]
    o.name='R188 · 院内外种植%02d'%k;o['component_id']='R188/COURT/PLANTS/%02d'%k;o['part_id']='286.PLANTS.%02d'%k
    o['entity_id']='SYSU-SC-ENV-NE';o['evidence']='inferred';o['r188_count']=n;o['geometry_revision']='R188-01';g.objects.link(o)
 print('plants',len(p),len(g.objects),flush=True)
 write(CHECK/'树组装配.json',dict(counts={cid(o):len(o.data.vertices)for o in g.objects},grove=len(bpy.data.collections['R18_Grove'].all_objects)))
 store(EXTG/name)
def material(k,h):
 m=finish('iron'if k=='steel'else 'teak' if k=='oak' else 'granite',h)
 m.name='R188 · '+k;del m['r185_basis'];m['origin']='392 / 394 outdoor detail · inferred'
 if k=='pond':
    bs=m.node_tree.nodes.get('Principled BSDF')
    for q in ['Base Color','Roughness']:
        for link in list(bs.inputs[q].links):m.node_tree.links.remove(link)
    bs.inputs[0].default_value=(.028,.081,.071,1);bs.inputs['Roughness'].default_value=.144
    bs.inputs['IOR'].default_value=1.333;bs.inputs['Transmission Weight'].default_value=.516
    m.diffuse_color=(.074,.217,.206,1)
 return m
def shared(o,k):
 o['component_id']='R188/COURT/'+k
 o['entity_id']='SYSU-SC-ENV-NE';o['part_id']='SYSU-SC-NE-GARDEN-'+k;o['geometry_revision']='SYSU-SC-NE-GARDEN-R188-01';o['evidence']='inferred';o['basis']='CAD21 / AIR21 / AIR24 / ORTHO'
def court():
 s=op(B29/'scene.blend');g=bpy.data.collections.new('R188_Court');s.collection.children.link(g)
 materials={k:material(k,h)for k,h in dict(mortar='665c4b',ash='b9b2a2',sand='b4a998',grain='ada497',edge='a29883',granite='a59581',road='756f66',pond='638379',liner='44534a',steel='3a4039',oak='866746',line='c2b9a0',shadow='514940',stone='a1907c',limestone='c3b39c',concrete='a79880').items()}
 for key,title in [('bed','顺坡基层'),('paths','花岗岩步道'),('court','内院石板'),('kerb','转角与平接收口'),('forecourt','北侧车行与落客区')]:
    d=np.load(DATA/(key+'.npz'));v=d['v'];f=d['f'];n=int(d['top'])
    me=bpy.data.meshes.new(title);me.vertices.add(len(v));me.vertices.foreach_set('co',v.ravel());me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel())
    me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(len(f),dtype='i')*3)
    for k in ['mortar','ash','sand','grain','edge','granite','road']:me.materials.append(materials[k])
    me.polygons.foreach_set('material_index',d['mat'].ravel());me.update(calc_edges=True);me.polygons.foreach_set('use_smooth',np.zeros(len(f),'?'))
    if me.validate():print('validated',key,flush=True)
    o=bpy.data.objects.new('392/394 · '+title,me);o['r188_top']=n;shared(o,key);g.objects.link(o)
 for k,row in read(DATA/'pool.json.gz').items():
    if not row['v']:continue
    me=bpy.data.meshes.new('R188 · '+k);me.from_pydata(row['v'],[],row['f']);me.update()
    lst=sorted(set(row['m']))
    for a in lst:me.materials.append(materials[a])
    me.polygons.foreach_set('material_index',np.asarray([lst.index(n)for n in row['m']],'i'))
    me.polygons.foreach_set('use_smooth',np.asarray(row['smooth'],'?'));me.validate();me.update()
    o=bpy.data.objects.new('内院及北广场 · '+k,me);shared(o,k);g.objects.link(o)
 write(CHECK/'院落装配.json',dict(objects={cid(o):len(o.data.polygons) for o in g.objects}))
 store(EXTG/'新增入图库/SCX000286.blend')
def retire():
 s=linked('原位体量与屋面.blend');prior=next(o for o in s.objects if str(cid(o))=='SYSU/R172/000286/body')
 prior.hide_render=prior.hide_viewport=True;prior['r188_replaced']='CAD21 392 and 394'
 store(EXTG/'原位体量与屋面.blend')
def copy28():
 for k in CODES:
    p=Path('新增入图库')/('SCX'+k+'.blend')
    a=base(p);t=EXTG/p
    if not t.exists():shutil.copyfile(a,t)
    assert not a.samefile(t)
if __name__=='__main__':
 for command in sys.argv[sys.argv.index('--')+1:]:
    {'geo':geo,'turf':turf,'green':green,'court':court,'retire':retire,'copy28':copy28}[command]()
