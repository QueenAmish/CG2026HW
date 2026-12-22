from top20 import *
from garden20 import reserve
def main():
 plants=np.load(QC/'根脚定版.npz');v=plants['xyz'];scale=plants['scale'];types=plants['kind']
 st=read(QC/'校道设施落位.json');W=reserve();body=W.buffer(.0);sh.prepare(body)
 a=v[:,1]<635
 collision=sh.contains_xy(body,v[a,0],v[a,1])
 n=types>=20;rows=sh.points(v[n,:2])
 lake=sh.distance(rows,WATER)
 nearest=cKDTree(trees()[:,:2]).query(v[n,:2])[0]
 blocked=sh.distance(rows,BLOCKS)
 grass=sh.union_all([shape(x['geometry_local'])for x in GIS['open_areas']if x['kind']=='grass'])
 intrusive=np.sum(sh.contains_xy(BOUND,*v[n,:2].T)&sh.contains_xy(grass,*v[n,:2].T))
 gates=read(V02/'M3-R15.1北湖北门实景修正/场地数据/北湖北门地表与冠群.geojson')['features']
 axis=shape(gates[17]['geometry']).intersection(box(128,681,226,733))
 plantfoot=sh.union_all([shape(t['geometry'])for t in read(QC/'北门树岛.geojson')['features']])
 eq=axis.intersection(plantfoot).area
 core=SQUARE.buffer(-3.0)
 check=[j['id']for j in st if j['kind'] in ('bench','bin','rack')and core.intersects(sh.MultiPoint(j['probe_xy']).convex_hull)]
 paver=[]
 for file in sorted((TMP/'saved').glob('*.npz')):
    if not file.name.startswith(('paths_','caps_','square_')) or file.name=='caps_0003.npz':continue
    a=np.load(file)['t']
    low,hi=a[:,:,:2].min((0,1)),a[:,:,:2].max((0,1))
    ids=np.where(((v[:,:2]>=low)&(v[:,:2]<=hi)).all(1))[0]
    if not len(ids):continue
    obs=sh.STRtree(sh.polygons(a[:,:,:2]))
    hit=np.unique(obs.query(sh.points(v[ids,:2]),predicate='covered_by')[0])
    paver.extend(ids[hit].tolist())
 table=dict(footway_roots=int(sum(collision)),inside_declared_lawn=int(intrusive),minimum_tree_to_building_m=blocked.min(),minimum_tree_to_water_m=lake.min(),minimum_tree_spacing_to_earlier_m=nearest.min(),axis_overlap_m2=eq,square_core_obstructions=check,added_paver_roots=sorted(set(paver)),explicitly_checked='新根位的水平投影，不包含枝叶越界或旧物。')
 write(QC/'通行与根位.json',table)
 print(str(table)[:464])
if __name__=='__main__':main()
