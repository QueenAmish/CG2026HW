import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from ground27 import *
from mathutils import Vector
east=next((SCHOOLS/'批次30').glob('000133*'))
def with_market():
 return (TEMP/'retail-ready.json').exists()
def extras():return ('351','275') if with_market()else ('351',)
def suppress(s,local=False):
 by={str(cid(o)):o for o in s.objects if not o.library}
 seen=set()
 for prefix in extras():
    for rec in read(TRACE/(prefix+'避让.json')):
        src=rec['lib']
        if (src=='local')!=local:continue
        j=rec['j'];k=rec['key'];pt=np.asarray(rec['pos'])
        if (k,j)in seen:continue
        seen.add((k,j))
        o=by.get(k)
        if not o or j>=len(o.data.vertices)or np.linalg.norm(np.array(o.matrix_world@o.data.vertices[j].co)-pt)>.00015:
            candidates=[]
            for obj in by.values():
                if obj.get('r17_garden_role')!=rec['role'] or not len(obj.data.vertices):continue
                nearest=np.linalg.norm(xyz(obj)-pt,axis=1)
                if nearest.min()<.00014:candidates.append((obj,int(nearest.argmin())))
            assert len(candidates)<=1,(k,j,'duplicated tree')
            if not candidates and local:continue
            assert candidates,(k,j)
            o,j=candidates[0]
        if o.data.library or o.data.users>1:o.data=o.data.copy()
        assert not o.library and not o.data.library and np.linalg.norm(np.array(o.matrix_world@o.data.vertices[j].co)-pt)<.00016
        sc=o.data.attributes.get('plant_scale') or o.data.attributes['ground_scale']
        if sc.data_type=='FLOAT_VECTOR':sc.data[j].vector=(0,0,0)
        else:
            assert sc.data_type=='FLOAT'
            sc.data[j].value=0.
        o['r189_hold_'+prefix]=o.get('r189_hold_'+prefix,0)+1
 print('kept anchor records',local,len(seen),flush=True)
def grove(s):
 green(s);suppress(s)
 by={str(cid(o)):o for o in s.objects}
 target=bpy.data.collections.new('R18.9 · 蒲园与园西林缘')
 bpy.data.collections['R18_Grove'].children.link(target)
 p=np.load(TEMP/'streetplants.npz')['p']
 records=[]
 for k in sorted(set(p[:,3].astype(int))):
    i=np.flatnonzero(p[:,3]==k);q=p[i];n=len(i);w=q[:,4]*q[:,5]
    proto=by['R182/PLANT/%02d'%k]
    me=bpy.data.meshes.new('生活区 · 群落 %02d'%k);me.from_pydata(q[:,:3].tolist(),[],[])
    rng=np.random.default_rng(80211+int(k))
    def setvalue(name,t,attr,v):me.attributes.new(name,t,'POINT').data.foreach_set(attr,v.ravel())
    setvalue('plant_scale','FLOAT_VECTOR','vector',np.c_[w,w*rng.uniform(.83,1.08,n),q[:,4]].astype('f'))
    setvalue('plant_variant','INT','value',rng.integers(0,4 if k>=20 else 3,n,dtype='i'))
    setvalue('plant_rotation','FLOAT_VECTOR','vector',np.c_[rng.uniform(-.023,.023,(n,2)),q[:,6]].astype('f'))
    setvalue('r189_anchor','INT','value',i.astype('i'))
    if k>=20:setvalue('plant_lod_bias','FLOAT','value',rng.uniform(-3.,4.,n).astype('f'))
    me.update();obj=proto.copy();obj.data=me
    for m in list(obj.modifiers):
        if m.type=='NODES'and m.node_group.name.startswith(('R185','R186')):obj.modifiers.remove(m)
    for prop in list(obj.keys()):
        if prop.startswith(('r185','r186','r187','r188','r189')):del obj[prop]
    obj.name='R189 · 园西 · '+proto.name[:28]
    obj['component_id']='R189/GROVE/%02d'%k;obj['part_id']='SYSU-SC-WEST-PLANTS-%02d'%k;obj['entity_id']='SYSU-SC-ENV-WEST';obj['geometry_revision']='R189-WEST-01'
    obj['evidence']='inferred';obj['source']='2021 west air survey and road/terrain cutouts';obj['r189_count']=n;target.objects.link(obj)
    records.append(dict(key=str(cid(obj)),n=n))
 write(TRACE/'西片群落装配.json',dict(hosts=records,trees=int((p[:,3]>=20).sum()),count=len(p),grove=len(bpy.data.collections['R18_Grove'].all_objects)))
def geography(s):
 ground(s)
 ground(s,[61],'351')
 if with_market():ground(s,[61],'275')
def public(s):
 ground(s,[69],'351')
 guard(False,extras()+(('353','tennis') if (W/'复核/路口/网球地形.json').exists() else ()))
 suppress(s,True)
def edge(k):
 s=op(east/'scene.blend');s.view_layers[0].update()
 assert digest(east/'scene.blend')==read(east/'主审指纹.json')['scene_hash']
 db={str(cid(o)):o for o in s.objects}
 for nm in ['rim','dorm','post_approach','shop']:
    o=db['351/site/'+nm];v=np.load(TEMP/f'contour351_{nm}.npz')['v']
    assert np.max(abs(xyz(o)-np.load(TEMP/f's351_{nm}.npz')['v']))<.00015
    m=np.array(o.matrix_world.inverted())
    coords=v@m[:3,:3].T+m[:3,3]
    o.data.vertices.foreach_set('co',coords.astype('f').ravel());o.data.update()
    assert np.max(abs(xyz(o)-v))<.00015
    o['r189_grade']='校道和墙边原位同高过渡'
    o['r189_surface']=len(o.data.polygons)
 name=read(TRACE/'219地形改接.json')[0]['mat']
 with bpy.data.libraries.load(str(LIB/'南校园地表与景观.blend'),link=False)as (a,b):
    assert name in a.materials;b.materials=[name]
 db['351/site/rim'].data.materials[0]=b.materials[0]
 from live27 import merchant
 merchant(s,db)
 print('shop and post',len(db),[c.name for c in bpy.data.collections if c.name.startswith('R172_')],flush=True)
 for nm in ['shop','dorm','post_approach']:
    ob=db['351/site/'+nm]
    print('pads',nm,[m.name for m in ob.data.materials],flush=True)
 print('lights',[(o.name,o.data.energy)for o in s.objects if o.type=='LIGHT'][:12],flush=True)
 p=LIB/'新增入图库/SCX000133.blend'
 assert not p.exists()or p.stat().st_nlink==1
 save(p,True)
if __name__=='__main__':
 for t in sys.argv[sys.argv.index('--')+1:]:
    if t=='east':edge(t)
    else:
        name,task={'green':('岭南林下.blend',grove),'terrain':('南校园地表与景观.blend',geography),'turf':('校园地被生境R183.blend',lambda s:guard(True,extras()))}[t]
        safe_lib(name,task)
