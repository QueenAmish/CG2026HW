import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from axis24 import *
def run():
 s=op(WD24/'before_extra.blend' if (WD24/'before_extra.blend').exists()else active24(GREEN));col=bpy.data.collections['R18_Grove']
 assert not any(str(cid(ob)).startswith('R186/PLANT/')for ob in s.objects)
 by={str(cid(o)):o for o in s.objects}
 g=bpy.data.collections.new('R18.6 · 校道边缘地被与树群');col.children.link(g)
 d=np.load(WD24/'vegetation.npz');p=d['p'];rng=np.random.default_rng(211860)
 arc=np.load(WD24/'canopy.npy');profiles={int(t[0]):t for t in arc}
 counts={};rown=[]
 for k in sorted(set(p[:,3].astype(int))|set(range(20,25))):
    proto=by['R182/PLANT/%02d'%k]
    if k>=20:
        me=proto.data;ids=np.empty(len(me.vertices),'i');me.attributes['r182_id'].data.foreach_get('value',ids)
        for j,t in enumerate(ids):
            if t not in profiles:continue
            if any(a in me.attributes and me.attributes[a].data[j].value for a in ['r186_hold','r185_hold']):continue
            scale=me.attributes['plant_scale'].data[j];prev=np.array(scale.vector)
            if min(prev)<.003:continue
            scale.vector=prev*profiles[t][4:7];rown.append(dict(k=cid(proto),vertex=j,id=int(t),xyz=me.vertices[j].co[:],old=prev,new=scale.vector[:],height=profiles[t][1]))
        me.update()
    ix=np.flatnonzero(p[:,3]==k);q=p[ix];n=len(ix)
    if not n:continue
    mesh=bpy.data.meshes.new('R186 根位·%02d'%k);mesh.from_pydata(q[:,:3].tolist(),[],[])
    def attr(key,kind,field,array):mesh.attributes.new(key,kind,'POINT').data.foreach_set(field,array.ravel())
    r=q[:,5];h=q[:,4];width=h*r
    attr('plant_scale','FLOAT_VECTOR','vector',np.c_[width,width*rng.uniform(.86,1.09,n),h].astype('f'))
    attr('plant_rotation','FLOAT_VECTOR','vector',np.c_[rng.uniform(-.032,.032,(n,2)),q[:,6]].astype('f'))
    attr('plant_variant','INT','value',rng.integers(0,4 if k>=20 else 3,n,dtype='i'))
    attr('r186_road','INT','value',q[:,7].astype('i'));attr('r186_record','INT','value',ix.astype('i'))
    if k>=20:attr('plant_lod_bias','FLOAT','value',rng.uniform(.95,1.185,n).astype('f'))
    mesh.update();ob=proto.copy();ob.data=mesh
    for m in list(ob.modifiers):
        if m.type=='NODES'and (m.node_group.name.startswith(('R185','R186'))):ob.modifiers.remove(m)
    for a in list(ob.keys()):
        if a.startswith(('r185','r186','r182_id')):del ob[a]
    ob.name='路侧 · '+proto.name.split('·')[1].strip()+' · %d'%n;ob['component_id']='R186/PLANT/%02d'%k
    ob['entity_id']='SYSU-SC-GROVE';ob['part_id']='VERGE-%02d'%k;ob['geometry_revision']='R186-01'
    ob['evidence']='inferred';ob['r186_count']=n;g.objects.link(ob)
    counts[cid(ob)]=[n,[m.name for m in ob.modifiers]]
 s.view_layers[0].update()
 print('grove',len(col.all_objects),len(rown),len(p),flush=True)
 write(CHECK24/'群落落位.json',dict(counts=counts,canopies=len(rown),plants=len(p),grove=len(col.all_objects)))
 write(CHECK24/'既有树形.json.gz',rown)
 save24(active24(GREEN))
run()
