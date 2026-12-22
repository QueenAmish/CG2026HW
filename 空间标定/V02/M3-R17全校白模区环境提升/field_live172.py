"""Physically compare the real saved building slabs to every active tree root and B1/B2.
No inferred crown centres are accepted as measured trees.
"""
from focus172 import *
import sys
sys.argv.append('current')
from floor_after171 import probe,set_mode,components,SPACE,AFTER,Ground,Walk
from shapely.geometry import Point,Polygon,shape,mapping
import shapely as sh
from collections import Counter,defaultdict
set_mode(False)
REF=DEV/'乔冠与场地过渡'
INDEX_2=DEV/'实际建筑与母地形.json'
COORD=DEV/'树脚与实楼交叠.json'
SURFACE='c4b94579b9784eac37472f2b892675225e6c5847e12c434da4463656b55af8cd'
MASS_FILE=DEV/'体量与公共面接合/198体量保存网格.json'
MESH=read(MASS_FILE)
def saved_tops(entry):
    xyz=np.asarray(entry['vertices_world'],float);idx=np.asarray(entry['triangles'],'i')
    p=xyz[idx];z=p[:,:,2]
    top=(abs(z-z.max())<.001).all(1)
    pol=sh.polygons(p[top,:,:2]);valid=sh.area(pol)>.00002
    assert np.any(valid),(entry['part_id'],z.max(),len(pol))
    return sh.union_all(pol[valid],grid_size=.0002)
def verify():
    info=read(REF/'现行实例树位.json')
    assert MESH['source_sha256']==info['environment_sha256']==probe.INDEXED['parent']==SURFACE
    tr=np.load(REF/'现行实例树位.npz')
    plants=tr['plants'].astype('d')
    ids=tr['id'].tolist();types=tr['form'].tolist()
    stems=plants[:,:2]
    existing={q['part_id'][-6:]:q for q in read(INDEX)['detailed']}
    thick={q['part_id'][-6:]:q for q in MESH['objects']}
    public_locked=read(SCOPE2)
    cover=read(TAGS/'全校部件XY.json')['features']
    all_shapes={q['properties']['part_id'][-6:]:shape(q['geometry']) for q in cover}
    masses={};hits=[];allslabs={}
    for b,g in sorted(all_shapes.items()):
        if b in thick:
            item=thick[b];sw=saved_tops(item)
            lower=min(p[2]for p in item['vertices_world'])
            mode='original_body'
            levels=[(lower,sw,max(p[2]for p in item['vertices_world']))]
        elif b in existing:
            meta,v,act,fix,kinds,n,z,flat,prints=components(b)
            hor=flat&(kinds=='slab')&(abs(n[:,2])>.002)
            shelves=[]
            for h,extent in sorted(prints.items()):
                if extent<8:continue
                chosen=hor&(np.abs(z-h)<.046)
                if not chosen.any():continue
                a=sh.union_all(sh.polygons(v[chosen,:,:2]),grid_size=.001)
                if a.area>8:
                    shelves.append((float(h),a))
            assert shelves,b
            levels=[(h,pg,h)for h,pg in shelves]
            above=sorted(shelves,key=lambda q:-q[1].area)
            large=above[0][1].area
            sw=sh.union_all([l for h,l in above if l.area>.35*large and not (b=='000282'and h<10.)],grid_size=.002)
            mode='actual_slab_projection'
            allslabs[b]=[dict(z=round(h,4),area=round(a.area,3))for h,a in shelves]
        else:raise ValueError(b)
        sw=sh.make_valid(sw)
        lo,le,hi,he=sh.union_all([x[1]for x in levels]).bounds
        ix=np.flatnonzero((stems[:,0]>=lo-.15)&(stems[:,1]>=le-.15)&(stems[:,0]<=hi+.15)&(stems[:,1]<=he+.15))
        for j in ix:
            x,y,base,r,h,dx,dy=plants[j]
            inside=[]
            pt=Point(x,y)
            for floor,layer,ceil in levels:
                if floor>base+h-.04 or ceil<base+.08:continue
                if layer.contains(pt):inside.append([round(ceil,4),round(layer.boundary.distance(pt),4)])
            if inside:
                hits.append(dict(tree=ids[j],form=types[j],point=plants[j],code=b,first_plane=inside[0],
                   affected_z_count=len(inside),priority='verified_vertical_overlap',probe='actual_saved_slab_or_closed_body'))
        masses[b]=dict(shape=mapping(sw),origin=mode,approx_area=float(sw.area),reference_area=float(g.area))
    assert len(masses)==296
    surface_record=read(VER/'连续环境重开.json')
    assert surface_record['sha256']==SURFACE
    write(INDEX_2,dict(mass_sha=digest(MASS_FILE),ground_sha=SURFACE,slabs=allslabs,scope=digest(SCOPE2),buildings=masses))
    write(COORD,dict(source_sha=SURFACE,preexisting=len(ids),actual_slabs=digest(INDEX_2),count=len(hits),
       affected=Counter(v['code']for v in hits),offending=hits,notes='按原树脚和设计树高判断与实体楼板的竖向交叠。保留原位记录；只在显示版本中排除确有重叠的推定树。'))
    print('covered',len(masses),len(existing),len(thick),'encounters',len(hits),Counter(t['form']for t in hits))
    print('parts',dict(Counter(t['code']for t in hits)))
    print('west',[(r['tree'],r['first_plane'])for r in hits if r['code']=='000102'])
if __name__=='__main__':verify()
