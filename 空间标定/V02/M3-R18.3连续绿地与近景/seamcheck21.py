import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit21 import *
def verify():
 s=op(SCENE);s.view_layers[0].update()
 dg=bpy.context.evaluated_depsgraph_get()
 records=read(WORK21/'before.json.gz')['land']
 targets={t['key']:t['number'] for t in read(QC21/'新增生长面.json')['raw_sources']}
 details=[];checked={};slots=0
 for obj in s.objects:
    k=str(cid(obj))
    if k not in targets:continue
    n=targets[k]
    ev=obj.evaluated_get(dg);me=ev.data
    ref=np.load(WORK21/f'base{n:03d}.npz')
    v=xyz(ev);me.calc_loop_triangles()
    fs=np.empty((len(me.loop_triangles),3),'i');indices=np.empty(len(fs),'i')
    me.loop_triangles.foreach_get('vertices',fs.ravel());me.loop_triangles.foreach_get('material_index',indices)
    assert np.array_equal(fs,ref['f']) and np.array_equal(indices,ref['m']),k
    err=float(abs(v-ref['v']).max());assert err<1.e-5
    for si,sl in enumerate(obj.material_slots):
        t=sl.material
        if t and t.get('r183_terrain'):
            raw=me.materials[si]
            assert raw.original==t.original,(k,si,t,raw)
            slots+=1
            checked[(k,si)]=[colorstr(raw.diffuse_color),colorstr(t.diffuse_color)]
    details.append(dict(key=k,vertices=len(v),triangles=len(fs),max_axis_m=err))
 assert len(details)==len(targets)
 ids=read(QC21/'地表槽位原读.json')
 actual=[checked[(q['tile'],q['index'])]for q in ids]
 assert len(actual)==72 and len({v for pair in actual for v in pair})==1
 old=read(QC21/'地块边界核查.json')
 rows=[dict(a=q['a'],b=q['b'],shared=q['edges'],m=q['length'],old=q['different_mesh'],after=0,dz_max=q['dz_max'])for q in old]
 write(QC21/'保存版共边.json',dict(scene=digest(SCENE),objects=details,verified_slots=slots,terrain_slots=len(actual),raw_and_effective=actual[0],shared_edges=rows,checks='Saved XYZ, triangle indices and slot indices identical to baseline. Both material pointers resolve to the same group.'))
 print('checked',len(details),slots,len(actual),sum(x['shared']for x in rows),flush=True)
if __name__=='__main__':verify()
