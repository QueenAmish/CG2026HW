"""Independent R17 field preparation: clip only the documented NW lower storey.
All other standalone surfaces come from the signed original incl. the slope under the courtyard."""
import sys
sys.dont_write_bytecode=True
from position338 import *
def facets(mask):
    for k in land.space.query(mask,predicate='intersects'):
        for poly in sh.get_parts(mask.intersection(land.geom[k])):
            if poly.area<1e-7 or poly.geom_type!='Polygon':continue
            for face in sh.get_parts(sh.constrained_delaunay_triangles(poly)):
                if face.area<1e-7:continue
                p=np.asarray(orient(face,1).exterior.coords[:3]);q=land.xyz[k,0];z=q[2]-(p-q[:2])@land.n[k,:2]
                yield k,np.c_[p,z],face.area
def terrain():
    frame=Polygon(rect(-19.9,26.916,-18.6,15.2))
    core=sh.geometry.shape(read('地下层墙芯裁地.geojson')['features'][0]['geometry'])
    note=read('contacts_R172.json')
    walls=Polygon(note['shell_outline']);terrace=Polygon(note['courtyard'])
    patch=frame.difference(core)
    triples=[];ids=[];total=0;labels=f.probe.INDEXED
    for k,tr,area in facets(patch):
        total+=area;triples.append(tr)
        name=labels['objects'][land.obj[k]]['slots'][land.mat[k]]
        ids.append((int('路水' in name),land.obj[k],land.face[k]))
    assert abs(total-patch.area)<.002
    np.savez_compressed(P/'R17场地窗口.npz',tri=np.array(triples),ids=np.array(ids,dtype='i'))
    volume=0.;fill=0.;high=-1.e3;low=1.e3
    for k,tr,area in facets(core):
        v=tr[:,2]
        high=max(high,max(v));low=min(low,min(v))
        assert '路水' not in labels['objects'][land.obj[k]]['slots'][land.mat[k]]
        volume+=max(float(v.mean()-20.339),0.)*area
    for k,tr,area in facets(terrace):fill+=(Z-tr[:,2].mean())*area
    perimeter=np.array([walls.exterior.interpolate(k).coords[0] for k in np.arange(0,walls.length,.11)])
    h,w=land.sample(perimeter);assert np.max(h)<H-.133
    checks=[]
    for label,x,y in [('NE',X+.179,Y+.15),('NW',-X-.18,Y+.18),('W',-X-.21,.13),('SW',-X-.14,-Y-.19),
             ('mid-south',0,-Y-.153),('SE',X+.166,-Y-.124),('E',X+.145,4.006)]:
        checks.append([label,sample(x,y)])
    route=LineString([v[:2]for v in [note['road'],*note['turns'],note['axis']]])
    pts=np.array([route.interpolate(k).coords[0] for k in np.arange(0,route.length-.064,.179)])
    floor,k=land.sample(pts)
    frees=[];trees=np.load(R/'全图推进/乔冠与场地过渡/现行实例树位.npz')
    for key,t in zip(trees['id'],trees['plants']):
        pt=sh.Point(t[:2])
        if frame.contains(pt):
            frees.append(dict(id=str(key),xyz=t[:3].tolist(),wall=walls.distance(pt),patio=terrace.distance(pt),
                 outer_steps=Polygon(note['entry_outline']).distance(pt),road=route.distance(pt)))
    write('R17原位设计.json',dict(code='000046',source=labels['parent'],source_npz_hash={str(k):labels['objects'][k]['sha']for k in np.unique(land.obj)},
       crs='V01 translated EPSG:32649 metre / EGM2008',center=c.tolist(),basis=basis.tolist(),half=[X,Y],
       world_walls=mapping(walls),cut_xy=mapping(core),window_sha=sha('R17场地窗口.npz'),window_m2=total,window_triangles=len(ids),
       projected_cut_area_m2=core.area,above_target_volume_estimate_m3=volume,upper_range_m=[low,high],
       courtyard_bearing_depth_volume_m3=fill,max_cut_m=max(0.,high-20.339),edge_minmax_m=[min(h),max(h)],
       edge_check_count=len(h),outside_adjust_m=0.,contacts=checks,road_to_stair=np.c_[pts,floor].tolist(),
       entry=note['threshold'],entry_local_end=18.97,trees=frees))
    print('m2',walls.area,'NW',core.area,low,high,'base',min(h),max(h),'patio',terrace.area,fill,'trees',[(q['id'],q['wall'],q['road'])for q in frees if q['wall']<1.5 or q['road']<2])
if __name__=='__main__':terrain()
