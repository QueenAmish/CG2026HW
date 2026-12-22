from regrade28 import *
from shapely import affinity
from counter27 import Paving
def build():
 from patch27 import source
 from eastgrade27 import avoidance
 pad=source(73);pad[:,:,:2]=tolocal(pad[:,:,:2]);pts=pad[:,:,:2].mean(1)
 t=pad[(pts[:,0]>-24)&(pts[:,0]<20.5)&(pts[:,1]>-6.8)&(pts[:,1]<16)].copy()
 q=t[:,:,:2].reshape(-1,2);pred,w=fit(q);h=t[:,:,2].ravel().copy()
 h+=w*(pred-h);t[:,:,2]=h.reshape(len(t),3)
 zone,terrace,road,roadway,toe=sources()
 # Preserve the original 353 landing and its hard apron. Triangulation is taken from the same carrying surface as the grade repair.
 a,mi,iv,idx=parts(3)
 landing=sh.union_all(sh.polygons(a[(idx>46930)&(mi==17)&(abs(a[:,:,2].mean(1)-12.02)<.001),:,:2]))
 landing=landing.buffer(.0002).buffer(-.0002)
 mask=sh.union_all(sh.polygons(a[(mi==9)&(abs(a[:,:,2].mean(1)-12.58)<.001),:,:2])).buffer(.0001).buffer(-.0001)
 larger=zone.union(box(7.40,0,16.475,12.))
 path=terrace.intersection(larger).simplify(.004)
 A=np.array([.2366,2.639]);theta=math.atan2(10.6498,15.164)
 u=np.array([[math.cos(theta),math.sin(theta)],[math.sin(theta),-math.cos(theta)]])
 hall_edge=Polygon(A+np.array([[0.,-.004],[18.48,-.004],[18.48,1.25],[17.52,1.39],[4.0,1.39],[0.,1.12]])@u)
 sweep=Polygon(A+np.array([[13.54,1.17],[18.37,1.13],[18.46,2.56],[15.83,3.82]])@u).intersection(larger)

 # Keep the documented walkway separate from the shoulder; broaden the junction to the first stair.
 slip=Polygon([[-4.53,1.46],[-2.41,2.94],[-.55,3.48],[.434,3.25],[5.1,6.65],[7.15,5.34],[6.69,3.26],[4.33,1.14]])
 whole=sh.union_all([roadway,path,slip,hall_edge,sweep]).difference(mask.buffer(-.021)).difference(landing)
 # Include only the photographed open corner. Avoid all wall and tread footprints.
 footprint=sh.union_all(sh.polygons(a[(mi==18)&(a[:,:,2].min(1)<12.35),:,:2])).buffer(.001)
 whole=whole.difference(footprint)
 gmask=affinity.affine_transform(whole.buffer(.03),[axes[0,0],axes[1,0],axes[0,1],axes[1,1],*cent])
 avoidance(gmask,'353')
 walk=whole.intersection(roadway)
 section=whole.difference(roadway)
 plates=Paving(t)
 def stamp(g,index,z):
    if g.is_empty or g.area<.00004:return
    plates.sub(g,index,z)
 stamp(whole,0,.0016)
 nb=len(plates.mi);rng=np.random.default_rng(7848)
 # Follow the unaltered end course at y=0. Retain shallow side bands at the pavement return.
 courses=[-1.7148,-1.5,-1.,-.5,0.,.5,1.,1.5,1.7146]
 for j,(left,right)in enumerate(zip(courses,courses[1:])):
    for m in range(-25,10):
        x=m*.93+(.465 if j%2 and j not in [0,7]else 0)
        slab=box(x+.0037,left+.0037,x+.9263,right-.0037)
        stamp(walk.intersection(slab),2 if j in (0,7)else int(rng.choice([1,1,1,3,4])),.00601)
 # Stones in the converging approach are aligned to the actual angle of the threshold.
 theta=math.atan2(10.6498,15.164)
 aa=affinity.rotate(section,-theta,origin=(0,0),use_radians=True)
 x0,y0,x1,y1=aa.bounds
 for j,y in enumerate(np.arange(y0-.12,y1,.40)):
    for x in np.arange(x0-.72+(j%2)*.32,x1,.71):
        slab=box(x+.0038,y+.004,x+.7062,y+.396)
        if not aa.intersects(slab):continue
        s=affinity.rotate(slab,theta,origin=(0,0),use_radians=True)
        stamp(section.intersection(s),int(rng.choice([4,2,4,3,1,4])),.0059)
 topc=len(plates.mi)
 # Exposed 4.4 mm slab edges. Builders resolve projected joints at native world-coordinate precision.
 tris=np.array(plates.results)
 topo=world(tris[:,:,:2]);t3=np.dstack([topo,tris[:,:,2:]])
 pts=t3.reshape(-1,3).astype('f');v,f=np.unique(pts,axis=0,return_inverse=True)
 f=f.reshape(-1,3);plan=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])[:,2];ok=plan>8e-9
 assert sum(abs(plan[~ok]))<.00003
 upper=ok.copy();upper[:nb]=False;n0=int(np.sum(ok[:nb]));count=int(upper.sum())
 f=f[ok];mi=np.array(plates.mi,'i')[ok]
 lines=np.vstack([f[n0:][:,[0,1]],f[n0:][:,[1,2]],f[n0:][:,[2,0]]])
 _,which,n=np.unique(np.sort(lines,1),axis=0,return_index=True,return_counts=True)
 vec=lines[which[n==1]];lo,idx0=np.unique(vec,return_inverse=True);vf=v[lo].copy();vf[:,2]-=.00575;bottom=idx0.reshape(-1,2)+len(v)
 sides=np.vstack([np.c_[vec[:,1],vec[:,0],bottom[:,0]],np.c_[vec[:,1],bottom[:,0],bottom[:,1]]])
 v=np.r_[v,vf];f=np.r_[f,sides];mi=np.r_[mi,np.zeros(len(sides),'i')]
 np.savez_compressed(SR/'new28.npz',v=v,f=f.astype('i'),mi=mi.astype('i'),tops=count,base=n0)
 print('landing',landing.area,walk.area,section.area,n0,count,len(sides),flush=True)
 # Restore missing foundation beneath the south end of the porch. Use the real bottom seam of the existing slab.
 t3=a[(idx>46930)&(parts(3)[1]==17)&(np.abs(a[:,:,2].mean(1)-12.34)<.002)]
 toe=sh.union_all(sh.polygons(t3[:,:,:2])).buffer(.0001).buffer(-.0001)
 def ring(poly):
    return sh.orient_polygons(poly.simplify(.01)).exterior.coords[:-1]
 plinth=list(ring(toe.buffer(-.046,join_style='mitre')))
 assert len(plinth)==4
 n=4;v0=world(np.array(plinth));verts=np.vstack([np.c_[v0,np.full(n,z)] for z in (11.75,12.355)])
 faces=[[0,3,2,1],[4,5,6,7]]+[[i,(i+1)%4,(i+1)%4+4,i+4]for i in range(4)]
 np.savez_compressed(SR/'under28.npz',v=verts.astype('f'),f=np.asarray(faces,'i'))
 write(TALK/'入口几何.json',dict(bed=n0,slabs=count,walls=len(sides),slab_area=float(plan[upper].sum()/2),bed_area=float(plan[:nb].sum()/2),expected=whole.area,shape=sh.to_wkt(whole.simplify(.002),rounding_precision=6),porch=verts))
if __name__=='__main__':build()
