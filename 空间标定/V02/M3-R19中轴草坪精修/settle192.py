import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from survey192 import *
def finalize():
 s=openfile(target)
 by={key(o):o for o in s.objects}
 records={}
 for j,r in read(proof/'树干与次枝对应.json').items():
    if int(j)>=100:continue
    o=by[r['main']];m=o.data
    old=xyz(o);a=np.load(buf/f'seated{j}.npy')
    assert a.shape==old.shape
    delta=np.linalg.norm(a-old,axis=1)
    assert delta.max()<.245 and np.max(delta[old[:,2]<r['base'][2]+.64])<1.e-5
    m.vertices.foreach_set('co',a.ravel());m.update()
    records[j]=[len(a),int((delta>.001).sum()),float(delta.max())]
    o['r192_transition']='tapered collar, preserved foot points'
 name='逸仙路东西景观道 · 石板 015'
 m=s.objects[name].data
 a=np.empty(len(m.polygons),'i');b=a.copy()
 m.polygons.foreach_get('material_index',a)
 m.attributes['r192_course'].data.foreach_get('value',b)
 c=np.load(buf/'lanesouth.npy')
 ii=(b<0)&(c>=0);a[ii]=c[ii]+len(m.materials)-9;b[ii]=c[ii]
 m.polygons.foreach_set('material_index',a);m.attributes['r192_course'].data.foreach_set('value',b);m.update()
 records['transition']={'extra_faces':int(ii.sum()),'estimated':True}
 for mat in bpy.data.materials:
    if not mat.name.startswith('东道 · '):continue
    for q in mat.node_tree.nodes:
        if q.type=='TEX_BRICK':
            q.inputs['Mortar Size'].default_value=.00265 if '暖褐'in mat.name else .00325
        if q.label=='砂眼':q.inputs['Strength'].default_value=.445
        if q.label=='饰面变化':pass
 dump(proof/'根颈平顺.json',records)
 save(target);note('settled',sha(target),target.stat().st_size)
if __name__=='__main__':finalize()
