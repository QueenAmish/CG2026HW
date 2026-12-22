from pathlib import Path
import sys,bpy,math,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from survey192 import *
def measure():
 bpy.ops.wm.read_factory_settings(use_empty=True)
 with bpy.data.libraries.load(str(target),link=False)as(src,dst):
    dst.objects=[n for n in src.objects if (n.startswith('冠形 ')or n.startswith('东道 · 古榕形 '))and not any(u in n for u in ('次级枝','梢叶','枝上'))]
 table=read(proof/'树干与次枝对应.json');traces=[]
 for o in dst.objects:
    if not o or not o.get('r192_connected'):continue
    j=next(j for j,r in table.items()if r['main']==key(o));a=np.load(buf/f'collar{j}.npz')
    ox=np.array(table[j]['base']);v=xyz(o)
    expected=np.load(buf/f'seated{j}.npy') if int(j)<100 else a['v']
    assert np.max(abs(v-expected))<.00002
    t=BVHTree.FromPolygons(v.tolist(),a['f'].tolist(),all_triangles=True)
    short=0;long=0;radius=[];miss=[]
    for d in range(34):
        angle=math.tau*d/34;vec=Vector((math.cos(angle),math.sin(angle),0.))
        for dh in [-.026,.041,.48]:
            def radius_at(R):
                x=t.ray_cast(Vector(ox)+vec*R+Vector((0,0,dh)),-vec,R)
                return None if x[0] is None else R-x[3]
            r0=radius_at(1.60);r1=radius_at(3.65)
            if r0 is not None:short+=1
            if r1 is not None:
                long+=1;radius.append(r1)
            else:miss.append([d,dh])
    traces.append(dict(id=j,near=short,far=long,missing=miss,largest_m=max(radius),inner_m=min(radius)))
    del t
 dump(proof/'根脚环测.json',traces)
 note('tested',len(traces),sum(len(q['missing'])for q in traces),max(q['largest_m']for q in traces))
if __name__=='__main__':measure()
