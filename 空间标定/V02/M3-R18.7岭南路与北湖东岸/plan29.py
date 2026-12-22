from proof29 import *
from patch27 import triangles
from shapely.ops import nearest_points
from shapely import affinity
from scipy.spatial import cKDTree
from counter27 import Paving
import random
a=np.array([444.038,293.09]);b=np.array([445.427,292.076])
u=(b-a)/np.linalg.norm(b-a);n=u[::-1]*[-1.,1.]
def bedzone():
 t,m,iv,idx=data(7)
 sel=(m==17)&((idx<46000)|(idx>=112138))
 oldpoly=sh.polygons(t[sel,:,:2])
 region=box(428.,275.67,447.,305.5)
 pieces=sh.intersection(oldpoly[sh.intersects(oldpoly,region)],region)
 walked=sh.union_all(pieces).buffer(.00015,join_style='mitre').buffer(-.00015,join_style='mitre')
 walkway=area(415);geom=area(7,(17,))
 # Surveyed outer lip of west core landing.
 floor=sh.union_all(sh.polygons(t[(idx>=46574)&(idx<=46585)&(m==17),:,:2])).buffer(0)
 drop=[];added=[];owners=[]
 for j in np.flatnonzero(sel):
    p=Polygon(t[j,:,:2])
    if p.intersection(region).area<.00000005:continue
    frag=triangles(p.difference(region),t[j])
    owners.extend([len(drop)]*len(frag));added.extend(frag);drop.append(j)
 assert len(set(idx[drop]))==len(drop)
 np.savez_compressed(IN/'cut.npz',polys=idx[drop],drop=t[drop],v=np.asarray(added).reshape(-1,3,3),owners=owners)
 real=polys(401,(6,));real=sh.union_all(real[sh.intersects(real,box(415,292,449,317))]).buffer(.0001).buffer(-.0001)
 # Filleted tangent into the approach on the other side. Keep a full metre beyond the last point inside the existing apron.
 track=np.array([[442.,304.],[441.05,307.42],[437.5,308.21],[435.44,311.57]])
 t0=np.linspace(0.,1.,55)[:,None]
 route=(1-t0)**3*track[0]+3*(1-t0)**2*t0*track[1]+3*(1-t0)*t0*t0*track[2]+t0**3*track[3]
 assert real.contains(Point(route[-1]))
 centre=np.vstack([np.asarray(read(hall353/'model.json')['paths'][0]['points'][:8])[:,:2][::-1],route[1:]])
 bow=LineString(centre).buffer(.90,cap_style='flat')
 merge=Polygon([a-u*.18-n*.03,b+u*.21-n*.03,b+u*.52+1.41*n,[445.55,295.49],[443.16,295.35],[442.36,294.02],a-u*.18-n*.03])
 # The short stair projects outside the mass. Remove it and both existing road surfaces from the branch.
 union=sh.union_all([walked,bow,merge]).buffer(.31,quad_segs=6).buffer(-.31,quad_segs=6)
 surface=union.difference(walkway).difference(area(420)).difference(real).difference(floor.buffer(.0002))
 # Radiused bell-mouth transitions, leaving the original road substrate entirely in place.
 both=sh.union_all([walkway,union,real])
 fillet=both.buffer(.53,quad_segs=12).buffer(-.53,quad_segs=12).difference(both).intersection(union.buffer(.57))
 surface=surface.union(fillet).difference(floor.buffer(.0002)).difference(area(420)).buffer(0)
 surface=sh.union_all([p for p in sh.get_parts(surface)if p.area>.055])
 assert not sh.contains_xy(surface,422.94,287.84)
 assert surface.intersection(walkway).area<.0001 and surface.intersection(real).area<.0001
 return dict(near=surface,old=walked,public=walkway,front=real,foot=floor,centre=centre)
def set_up():
 ref=bedzone();area0=ref['near']
 sub=ref['front'];route=LineString(ref['centre'])
 obs=area(7,(9,10,18))
 for tag,obj in ref.items():
    if tag!='centre':print(tag,round(obj.area,3),np.round(obj.bounds,1),flush=True)
 print('overlap',area0.intersection(obs).area,area0.intersection(ref['public']).area,ref['old'].intersection(ref['public']).area)
 print('edge on mark',sh.to_wkt(area0.intersection(box(442,291,448,295)).simplify(.028),rounding_precision=3)[:280])
 print('route grade',route.length)
 return ref
def level_data(shape0):
 t,m,iv,idx=data(401)
 p=sh.polygons(t[:,:,:2]);ok=sh.intersects(p,shape0);carrier=t[ok].copy()
 bed=Paving(carrier)
 # Make a dense trimmed top layer over the small landing only. Preserve all other terrain planes.
 focus=box(441.95,290.89,446.89,295.86)
 bed.sub(shape0.difference(focus),0,.0019)
 pocket=shape0.intersection(focus)
 for px in np.arange(441.95,446.89,.19):
    for py in np.arange(290.89,295.86,.21):
        block=box(px,py,min(px+.19,446.89),min(py+.21,295.86)).intersection(pocket)
        if block.area<.0000005:continue
        bed.sub(block,0,.0019)
 t=np.array(bed.results);p=t.reshape(-1,3);xy=p[:,:2]
 s=(xy-a)@u;v=(xy-a)@n;H=p[:,2]
 w=np.clip(np.minimum.reduce([v+.41,1.95-v,s+.65,2.34-s])/.44,0.,1.)
 lift=np.maximum(11.226-.116*np.maximum(0,v)-H,0.)*w*w*(3-2*w)
 lift*=np.clip(1.-np.maximum(0,-v)*4.,0.,1.)
 lift*=np.clip(1.-np.maximum(0,v-.66)/.92,0.,1.)
 H+=lift
 print('grade peak lift',lift.max(),flush=True)
 return t
def write_mesh(t,mi,fn,wall):
 pts=t.reshape(-1,3).astype('f');v,f=np.unique(pts,axis=0,return_inverse=True);f=f.reshape(-1,3).astype('i')
 a=v[f].astype(float);ar=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])[:,2]
 keep=ar>1.e-8;assert abs(ar[~keep]).sum()<.0001
 mi=np.array(mi,'i')[keep];f=f[keep];top=len(f)
 all_edges=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
 keys=np.sort(all_edges,1);un,first,nrows=np.unique(keys,axis=0,return_index=True,return_counts=True)
 pair=all_edges[first[nrows==1]]
 if wall:
    verts,inv=np.unique(pair,return_inverse=True);v2=v[verts].copy();v2[:,2]-=.0051
    if fn=='base':
        z0=z(401,v2[:,:2]);ok=z0>1;v2[ok,2]=np.minimum(z0[ok]-.018,v2[ok,2])
    lower=inv.reshape(-1,2)+len(v)
    sides=np.vstack([np.c_[pair[:,1],pair[:,0],lower[:,0]],np.c_[pair[:,1],lower[:,0],lower[:,1]]])
    v=np.r_[v,v2];f=np.r_[f,sides].astype('i');mi=np.r_[mi,np.zeros(len(sides),'i')]
 np.savez_compressed(IN/('paving-'+fn+'.npz'),v=v,f=f,mi=mi,top=top)
 return dict(top=top,total=len(f),area=float(ar[keep].sum()*.5),min_z=float(v[:,2].min()),max_z=float(v[:,2].max()))
def plates():
 f=set_up();geom=f['near']
 bed=level_data(geom);basement=write_mesh(bed,np.zeros(len(bed),'i'),'base',True)
 surface=Paving(bed);rs=random.Random(579641)
 # 180 mm edge band outside the staggered 600 x 360 courses.
 perimeter=geom.boundary.difference(f['public'].buffer(.025)).difference(f['front'].buffer(.025)).difference(f['foot'].buffer(.04))
 edge=perimeter.buffer(.158,cap_style='flat',quad_segs=5).intersection(geom)
 inside=geom.difference(edge.buffer(.005));axis=np.array([.864133,.503272]);axis/=np.linalg.norm(axis);perp=axis[::-1]*[-1,1];B=np.array([axis,perp]);P=np.array([436.,296.])
 def course(outline,y0,y1,x0,x1,k):
    if x1-x0<.05:return
    tile=Polygon(np.array([[x0,y0],[x1,y0],[x1,y1],[x0,y1]])@B+P)
    if outline.intersects(tile):surface.sub(outline.intersection(tile),k,.0042)
 bounds=(sh.get_coordinates(geom)-P)@B.T
 x,y=bounds.min(0);X,Y=bounds.max(0)
 for i,v in enumerate(np.arange(y-.047,Y,.36)):
    for s in np.arange(x-.67+(i%2)*.30,X,.60):course(inside,v+.003,v+.357,s+.003,s+.597,rs.choice([1,1,1,3,4,4,5]))
 for i,v in enumerate(np.arange(y-.10,Y,.722)):
    for s in np.arange(x-.21,X,.726):course(edge,v+.0026,v+.7194,s+.0026,s+.7234,2)
 finish=write_mesh(np.asarray(surface.results),surface.mi,'flags',True)
 assert abs(basement['area']-geom.area)<.002
 report=dict(old_area=f['old'].area,overlap_before=f['old'].intersection(f['public']).area,overlap_after=geom.intersection(f['public']).area,old_end_to_stone=Point(442,304).distance(f['front']),base=basement,flags=finish,shape=sh.to_wkt(geom,rounding_precision=6),center=f['centre'],recorded_stations=8,link_assessment='inferred')
 write(OUT/'walk.json',report)
 mask=geom.union(f['foot']).buffer(.112)
 pf=sh.get_coordinates(sh.get_parts(sh.constrained_delaunay_triangles(mask))).reshape(-1,4,2)[:,:3,:2]
 pv,pi=np.unique(pf.reshape(-1,2).astype('f'),axis=0,return_inverse=True)
 np.savez_compressed(IN/'clear.npz',v=np.c_[pv,np.full(len(pv),-4.)].astype('f'),f=pi.reshape(-1,3)[:,::-1].astype('i'))
 print('terrace',basement,finish,flush=True)
if __name__=='__main__':plates()
