"""Pair the lower triangles with the *actual* exposed dry surface by clipping in XY.
No whole-building translation, grading or road carving. Allow no extensions into the neighbour."""
from rim172 import *
import itertools
from shapely.geometry import Polygon,MultiPolygon
from shapely.geometry.polygon import orient
SKIRT=PLAN/'000117_原位承接.npz'
META=VER/'七处场地复核与接合.json'
def pred(field,idx,p):
    return field.tri[idx,0,2]+(p-field.tri[idx,0,:2])@field.slopes[idx]
def pieces(g):
    if g.geom_type=='Polygon':
        if g.area>1e-7:yield g
    elif g.geom_type in ('MultiPolygon','GeometryCollection'):
        for c in g.geoms:yield from pieces(c)
def trimmed(pts,g,threshold=.001):
    out=[]
    for j in range(len(pts)):
        i=j-1
        if (g[i]-threshold)*(g[j]-threshold)<0:
            out.append(pts[i]+(pts[j]-pts[i])*((threshold-g[i])/(g[j]-g[i])))
        if g[j]>=threshold:out.append(pts[j])
    return np.asarray(out)
def build117(row):
    k='000117'
    base,g,seg=au.mass_rim(row)
    allfoot=read(DEV/'实际建筑与母地形.json')['buildings']
    other=shape(allfoot['000074']['shape'])
    field=au.PublicField()
    land=field.near(g.buffer(.2).bounds)
    pairs=land.index.query(base.polygons,predicate='intersects').T
    vlist=[];vmap={};faces={};ghost=set();pp=[];rr=[]
    def add(verts):
        out=[]
        for row in verts:
            key=tuple(np.asarray(row,'f').tolist())
            if key not in vmap:vmap[key]=len(vlist);vlist.append(key)
            out.append(vmap[key])
        return out
    def polygon(q):
        q=list(dict.fromkeys(q))
        if len(q)<3:return
        key=tuple(sorted(q))
        if key in faces:
            del faces[key];ghost.add(key)
        elif key not in ghost:faces[key]=q
    for bi,ti in pairs:
        if land.values[ti,-1]!=au.SOFT:continue
        m=base.polygons[bi].intersection(land.polygons[ti])
        for g0 in pieces(m):
            p=np.array(orient(g0,sign=1.).exterior.coords)[:-1,:2]
            gap=pred(base,bi,p)-pred(land,ti,p)
            if np.max(gap)<.010:continue
            p=trimmed(p,gap)
            if len(p)<3 or Polygon(p).area<1e-6:continue
            upper=pred(base,bi,p)
            lower=pred(land,ti,p)
            mid=p.mean(0)
            z,idx=land.hit(mid[None,:])
            if z[0]>pred(land,ti,mid)+.001:continue
            assert Polygon(p).intersection(other).area<1e-6
            # Native z values stay unchanged. The contact solid has 6 mm hidden bearing.
            top=add(np.c_[p,upper]);bottom=add(np.c_[p,lower-.006])
            polygon(top);polygon(bottom[::-1])
            for i in range(len(top)):polygon([bottom[i-1],bottom[i],top[i],top[i-1]])
            pp.append(Polygon(p))
            centre=Polygon(p).centroid
            dt=float(pred(base,bi,np.asarray(centre.coords)[0])-pred(land,ti,np.asarray(centre.coords)[0]))
            rr.append(dict(polygon=pp[-1].area,volume=pp[-1].area*dt,centre=list(centre.coords[0]),delta=dt,
                       source_tile=int(land.values[ti,0]),source_face=int(land.values[ti,3]),high=float((upper-lower).max())))
    verts=np.asarray(vlist,'f')
    # Fan triangulation is valid for intersections of convex triangles with affine half-spaces.
    tri=[]
    for face in faces.values():
        for j in range(1,len(face)-1):tri.append([face[0],face[j],face[j+1]])
    v=verts[np.asarray(tri,'i')].astype('d')
    a=np.linalg.norm(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]),axis=-1)
    tri=np.asarray(tri,'i')[a>.0000004]
    area=sh.union_all(pp).area
    assert area>0 and sh.union_all(pp).difference(g).area<.0001 and max(r['high']for r in rr)<1.35
    np.savez_compressed(SKIRT,v=verts,f=tri)
    return dict(part_id=row['part_id'],name='接地填隙显示体',role='unmeasured_terrain_contact_preview',
              source='R17.1 现行地表三角面与 117 底面交集。限定干地正间隙，基础构造未知。',
              source_guard='000074',neighbour_intersection_m2=sh.union_all(pp).intersection(other).area,
              xy_area_m2=area,weight_m3=sum(r['volume']for r in rr),largest_gap_m=max(r['high']for r in rr),
              full_floor_m2=g.area,vertices=len(verts),triangles=len(tri),faces=rr,sha=digest(SKIRT),applied_z_shift_m=0.)
def main():
    a=read(TOES);r=read(RISKS);models={row['part_id'][-6:]:row for row in read(MASS)['objects']}
    actual=build117(models['000117'])
    reserve=au.PublicField();base,g,seg=au.mass_rim(models['000265'])
    ng=reserve.near(g.buffer(.5).bounds)
    idx=ng.index.query(g,predicate='intersects')
    surf=sh.union_all(ng.polygons[idx[ng.values[idx,-1]==au.HARD]])
    edges=[(v['osm_id'],round(shape(v['geometry_local']).distance(g),6))for v in read(R09/'冻结空间索引.json')['roads']if shape(v['geometry_local']).distance(g)<4.]
    road=dict(physical_intersection_m2=g.intersection(surf).area,source_centrelines=edges,
               conclusion='索引的加宽缓冲与角点相交。保存实面交集小于 0.00002 平方米，记录为外侧共边精度差。未移动墙身或校道。')
    assert road['physical_intersection_m2']<.00002 and min(q[1]for q in edges)>.45
    reviews={}
    for k,o in a['checks'].items():
        items=[ii for y in o['sections']for ii in y['evidence']]
        d=[abs(i['z'][2]-i['z'][4])for i in items if i['z'][2]!=None and i['z'][4]!=None]
        iz=[abs(i['p'][2]-i['z'][4])for i in items if i['z'][4]!=None]
        state='按干地实面补承托'if k.endswith('117')else '校道实体边精查'if k.endswith('265')else '两侧三厘米实面复采'
        if items and not k.endswith('117'):assert max(iz)<.03 and len(iz)==len(items)
        reviews[k]=dict(state=state,tested=len(items),missed=o['unknown_both'],max_sides=max(d,default=0),max_outside=max(iz,default=0))
    doc=dict(terrain_sha=a['source_sha'],initial=r['review_totals'],outline_checked=reviews,cross_section=digest(TOES),
             contact=actual,road265=road,scope='部件号非校方楼号。核查保存显示几何与公共地表，未改测绘值。')
    write(META,doc);print('117',len(actual['faces']),actual['xy_area_m2'],actual['weight_m3'],actual['largest_gap_m'])
    print('265',road)
if __name__=='__main__':main()
