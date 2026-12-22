"""West field. Replace the coarse running silhouette while respecting the actual campus surfaces."""
from base18 import *
from shapely.geometry import shape
import shapely as sh
from join_audit172 import au
from scipy.spatial import cKDTree
def main():
 q=read(ROOT/'道路/运动场地/逐场地几何与证据.json')
 ref=shape(q['zones'][2]['geometry']);old=shape(q['zones'][3]['geometry']);stad=shape(q['zones'][0]['geometry'])
 # Use the existing south/north axis, tangent-continuous bends. All dimensions display only.
 x=np.array(ref.minimum_rotated_rectangle.exterior.coords[:-1])
 centre=x.mean(0);uv=np.roll(x,-1,0)-x;side=uv[np.argmax(np.linalg.norm(uv,axis=1))];side/=np.linalg.norm(side)
 if side[1]<0:side*=-1
 normal=side[::-1]*[1,-1]
 axis=sh.LineString([centre-44.03*side,centre+44.03*side])
 def rim(extra):return axis.buffer(29.467+extra,quad_segs=224)
 band=rim(7.38).difference(rim(-.18));cover=rim(10.92);assert stad.covers(cover)
 d=np.load(D/'272.npz');v,f=d['vertices'],d['faces'];b=sh.polygons(v[f,:2]);b=sh.union_all(b[sh.area(b)>.01])
 trees=sh.points([x['point'][:2]for x in read(LAB/'植物实位.json.gz')['roots'].values()])
 clear=sh.distance(cover,trees)
 assert cover.intersection(b).area<.00001 and clear.min()>.5
 masks=[]
 for lane in range(7):
    r=lane*1.14
    masks.append(rim(r+.028).difference(rim(r-.028)))
 # Finish common transverse bar and short split lines in the direction of the home straight.
 def bar(s,t1,t2,w):
    return sh.LineString([centre+s*side+normal*t1,centre+s*side+normal*t2]).buffer(w/2,cap_style=2)
 marks=sh.union_all(masks+[bar(a,29.467,36.307,.054)for a in (39.6,-39.6)]+[bar(a,-36.307,-29.467,.05)for a in (39.6,-39.6)])
 groups=[(0,marks),(1,cover.difference(rim(7.63))),(5,rim(7.63).difference(rim(7.5))),(6,rim(7.5).difference(rim(7.38)))]
 for j in range(12):
    clip=sh.Polygon([centre+t*side+n*normal for t,n in [(-75+12.5*j,-36),(-62.5+12.5*j,-36),(-62.5+12.5*j,36),(-75+12.5*j,36)]])
    groups.append((7+j%2,rim(-.18).intersection(clip)))
 for lane in range(6):
    groups.append((2+lane%2,rim((lane+1)*1.14).difference(rim(lane*1.14)).difference(marks)))
 groups.append((4,band.difference(rim(6.84).difference(rim(0))).difference(marks)))
 xyz=[];refid=[];layers=[]
 for i in [133,136,143,144,146]:
    a=read(LAB/'受检场景.json')['fields'][i]
    data=np.load(LAB/a['file']);p=data['tri'].astype(float);poly=sh.polygons(p[:,:,:2])
    j=np.where(sh.intersects(cover,poly)&(sh.area(poly)>1.e-7))[0]
    xyz.extend(p[j]);refid.extend([i]*len(j))
 field=au.TriangleField(np.array(xyz),np.array(refid))
 tri=field.tri;poly=field.polygons
 rows=[];labels=[];tiles=[]
 for g,area in groups:
    cut=sh.intersection(poly,area)
    parts,ix=sh.get_parts(sh.make_valid(cut),return_index=True);keep=(sh.get_type_id(parts)==3)&(sh.area(parts)>1.e-7)
    fs,ji=sh.get_parts(sh.constrained_delaunay_triangles(parts[keep]),return_index=True)
    idx=ix[keep][ji];x=sh.get_coordinates(fs).reshape(-1,4,2)[:,:3]
    z=tri[idx,0,2,None]+np.sum((x-tri[idx,0,None,:2])*field.slopes[idx,None],2)
    a=np.dstack((x,z));n=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])[:,2]
    a[n<0]=a[n<0,::-1]
    hit,where=field.hit(x.mean(1));take=(abs(n)>1.e-7)&(abs(z.mean(1)-hit)<1.e-5)
    rows.extend(a[take]);labels.extend([g]*sum(take));tiles.extend(field.values[idx[take]])
 a=np.array(rows);labels=np.array(labels)
 calc=sh.area(sh.polygons(a[:,:,:2]));print('area',calc.sum(),cover.area,flush=True)
 assert abs(calc.sum()-cover.area)<.12
 test=sh.STRtree(sh.polygons(a[labels==0,:,:2]))
 measures=[]
 for j in range(7):
    path=rim(j*1.14).exterior
    xy=sh.line_interpolate_point(path,np.arange(0,path.length,.10))
    hits=len(np.unique(test.query(xy,predicate='covered_by')[0]))
    # Samples exactly at an explicit tile edge may be on a float32 crack, resolve by 0.1 mm.
    distances=sh.distance(xy,test.geometries[test.nearest(xy)])
    measures.append([j,len(xy),hits,round(float(distances.max()),6)])
 print('linework',measures,flush=True)
 assert max(k[-1]for k in measures)<.001
 np.savez_compressed(D/'west.npz',tri=a,tag=labels,index=tiles)
 write(CHECK/'西大球场.json',dict(centre=centre,control=side,display_lane=1.14,apron_setback=7.38,semantic='inferred',replaced='overprint, original road and sport surfaces retained',supports=collections.Counter(map(int,tiles)),field_area_m2=cover.area,area_m2_per_type=np.bincount(labels,weights=calc),line_checks=measures,building_272_clearance=cover.distance(b),minimum_existing_root_distance=clear.min(),elevation_added_m=.008,grass_added_m=.0018,source='R17 西球场原址拟合、同址管理学院相册与 R17.2 原始承托，真实道数与分道宽度待核'))
if __name__=='__main__':main()
