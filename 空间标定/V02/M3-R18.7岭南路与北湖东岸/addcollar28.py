import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from sites28 import *
from meshattach28 import storepart
def plant(s):
 by={str(cid(o)):o for o in s.objects}
 assert not any(q.startswith('R189/FRINGE/')for q in by)
 col=bpy.data.collections.new('广寒宫网球场 · 沿边绿化')
 bpy.data.collections['R18_Grove'].children.link(col)
 p=np.load(SR/'collar28.npz')['p'];rng=np.random.default_rng(24501);records=[]
 for k in sorted(set(p[:,3].astype(int))):
    i=np.flatnonzero(p[:,3]==k);q=p[i];n=len(q)
    proto=by['R182/PLANT/%02d'%k]
    me=bpy.data.meshes.new('网球场沿边 · %02d'%k);me.from_pydata(q[:,:3].tolist(),[],[])
    def attr(a,b,c,x):me.attributes.new(a,b,'POINT').data.foreach_set(c,x.ravel())
    w=q[:,4]*q[:,5]
    attr('plant_scale','FLOAT_VECTOR','vector',np.c_[w,w*rng.uniform(.84,1.06,n),q[:,4]].astype('f'))
    attr('plant_variant','INT','value',rng.integers(0,4 if k>=20 else 3,n,dtype='i'))
    attr('plant_rotation','FLOAT_VECTOR','vector',np.c_[rng.uniform(-.025,.025,(n,2)),q[:,6]].astype('f'))
    attr('r189_plant_id','INT','value',i.astype('i'))
    if k>=20:attr('plant_lod_bias','FLOAT','value',rng.uniform(-2.5,3.3,n).astype('f'))
    me.update();o=proto.copy();o.data=me
    for mod in list(o.modifiers):
        if mod.type=='NODES' and ('R182 · 植丛'not in mod.node_group.name and mod!=o.modifiers[-1]):o.modifiers.remove(mod)
    for key in list(o.keys()):
        if key.startswith(('r185','r186','r187','r188','r189')):del o[key]
    assert len(o.modifiers)==1
    o.name='沿场绿荫 · %02d'%k;o['component_id']='R189/FRINGE/%02d'%k;o['part_id']='SYSU-SC-COURT-FRINGE-%02d'%k;o['entity_id']='SYSU-SC-GHG'
    o['evidence']='inferred';o['source']='AIR24-173 / 19-227556';o['geometry_revision']='R189-T-3';col.objects.link(o)
    records.append(dict(key=str(cid(o)),n=n))
 return dict(registry=records,count=len(p),grove=len(bpy.data.collections['R18_Grove'].all_objects))
if __name__=='__main__':write(TALK/'沿边定植.json',storepart('岭南林下.blend',plant))
