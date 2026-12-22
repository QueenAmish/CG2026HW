"""Independent geometric delta against the frozen d466 library and actual underside tests."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
from inspect536 import *
def target(d):
    name='eaves.bearings';v,f=d[name];tree=index([d[name]])
    slates=index([d['cover.lower.north'],d['cover.lower.south']])
    xy0=[-24.42,-22.,-19.14,-16.24,-13.41,-10.54,-7.68,-4.76,4.76,7.68,10.54,13.41,16.24,19.14,22.,24.42]
    low=[];outside=[];full=[];panel={}
    for s in (-1.,1.):
        for xv in xy0:
            x=xv+math.copysign(1.322,xv)
            for offset in [-.041,0.,.041]:
                for y in np.linspace(8.242,9.402,17):
                    bearing=tree.ray_cast((x+offset,s*y,23.26),(0.,0.,-1.),1.84)[0]
                    tier=slates.ray_cast((x+offset,s*y,21.28),(0.,0.,1.),1.81)[0]
                    top=slates.ray_cast((x+offset,s*y,23.476),(0.,0.,-1.),1.87)[0]
                    assert not any(z is None for z in (tier,top))
                    if bearing is None:continue
                    low.append(bearing.z-tier.z)
                    outside.append(bearing.z-top.z)
                    if bearing.z>top.z+.00008:full.append([x+offset,s*y,float(bearing.z-top.z)])
        for sign in [-1.,1.]:
            key=('N'if s>0 else'S')+('E'if sign>0 else'W')
            count=0;total=0
            for x in np.linspace(26.386,27.819,15):
                for h in np.linspace(30.658,30.717,6):
                    hit=tree.ray_cast((sign*x,s*10.028,h),(0.,-s,0.),.312)[0]
                    count+=int(hit is not None);total+=1
            panel[key]=dict(covered=count,samples=total)
    return dict(lower_support_probes=len(low),support_to_bed_mm=interval([1000*t for t in low]),
           lower_protrusions=len(full),peak_above_sheathing_m=max(outside),ceiling_closure=panel,
           sample_protrusions=full[:5])
def check():
    old=PATH/'私有取证'/'d466原版'
    if not old.exists() and PATH.name=='檐口实修':old=PATH.parent/'d466原版'
    assert digest(old/'scene.blend')=='d466186625df17b157af7c210e32e44b612ede6062edf040e72395ca7b29bb15'
    original,ow=read_all(old/'model.blend')
    assert ow['sha256']=='3044086616002e3a9de1017cddfc13538a7af476353292118f11098fea048ef9'
    final,fw=read_all('model.blend')
    assert set(original)==set(final)
    different=[];copyhash=hashlib.sha256()
    for key in sorted(original):
        if not all(np.array_equal(x,y)for x,y in zip(original[key],final[key])):
            different.append(key);continue
        copyhash.update(key.encode('utf8'))
        for a in final[key]:copyhash.update(a.tobytes())
    assert different==['eaves.bearings'],different
    controls={name:digest(name)for name in ['contacts_R172.json','contacts_R172_east.json','contacts_R172_west.json',
              '建筑与入口外廓.geojson','地下层墙芯裁地.geojson','宣传片机位与对焦.json','杆件接点索引.json']}
    assert all(digest(old/f)==h for f,h in controls.items())
    prev=target(original);current=target(final)
    del original,final
    lib,s=read_all('scene.blend');assert fw['mesh_digest']==s['mesh_digest']
    doc=dict(first=ow['sha256'],first_library=digest(old/'scene.blend'),final=fw['sha256'],final_library=s['sha256'],
        changed_components=different,unchanged_components=len(lib)-len(different),identical_world_vertex_and_triangle_sha256=copyhash.hexdigest(),
        controls_unchanged=controls,before=prev,after=current,
        note='在 V01 坐标变换后按构件 ID 比对顶点数组和三角面索引。接触复验以保存网格相向射线检查下檐托条与屋底、外罩，四端收口以侧向射线复查。')
    report('檐口实修与变更指纹.json',doc)
    print('changed',different,'before',prev,'after',current,flush=True)
    assert current['lower_protrusions']==0 and max(abs(s)for s in current['support_to_bed_mm'])<.1
    assert all(p['covered']==p['samples'] for p in current['ceiling_closure'].values())
if __name__=='__main__':check()
