"""Blend the R09 apron valleys into 586 and harmonise the other three external site boundaries."""
from pathlib import Path
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter,map_coordinates
from project_r16 import *
from survey_r16 import Mesh
from boundary_scan16 import perimeter
import numpy as np
import shapely as sh
from shapely.geometry import shape,Polygon

def smooth(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)

def nearest(tri,step=.065):
    # Sample the whole source including the corners of the slender building-owned band.
    seg=perimeter(tri)
    xy=seg[:,:2];delta=seg[:,2:4]
    mesh=Mesh(tri)
    z,i=mesh.sample(xy-.001*delta)
    pts=np.column_stack((xy,z))[np.isfinite(z)]
    pts=np.vstack([pts,tri.reshape(-1,3)])
    point,index=np.unique(pts[:,:2].round(5),axis=0,return_index=True)
    tree=cKDTree(point)
    def get(q):
        dist,idx=tree.query(q)
        return dist,pts[index[idx],2]
    return get

class Grade:
    def __init__(self,t):
        self.old=t
        self.protected=shape(read(BUILD/"室内地表保护域.geojson")["features"][1]["geometry"])
        self.edge=nearest(t["a09"])
        self.north=cKDTree(np.array([r["new_xy_m"] for r in read(REVIEW/"R16场地装配记录.json")["handoff_probe_groups"]]))
        beds=np.concatenate([t[k] for k in ("a12","a13","a14")])
        valid=(beds[:,:,0].min(1)<114.)&(beds[:,:,1].min(1)<503.)&(beds[:,:,0].max(1)>52)&(beds[:,:,1].max(1)>433.)
        self.mesh=Mesh(beds[valid])
        self.control=np.concatenate([t[k][t[k+"_walk"]==1] for k in ("a13","a14")])
        self.walk=cKDTree(self.control.reshape(-1,3)[:,:2])
        self.step=.17
        xx,yy=np.meshgrid(np.arange(53.,114.,self.step),np.arange(433.,503.,self.step))
        xy=np.column_stack([xx.ravel(),yy.ravel()])
        z,_=self.mesh.sample(xy)
        distance,wall=self.edge(xy)
        z=np.where(np.isfinite(z),z,wall)
        protect=self.lock(xy)
        fixed=(distance<.31)|(distance>10.)|(protect<.015)
        # Start the collar close to the surveyed building display and relax it between
        # the lower landing, the west service lane and the adjoining R09 surface.
        fade=smooth((10.-distance)/8.)*protect
        fade=np.where(distance<.19,1.,fade)
        estimate=z+(wall-z)*fade
        fixed|=sh.contains_xy(self.protected,*xy.T)
        a=estimate.reshape(xx.shape)
        seed=a.copy()
        mix=np.where(fixed,0.,np.minimum(.9975,fade*6.0)).reshape(a.shape)
        for i in range(165):
            neighbours=gaussian_filter(a,sigma=1.72 if i<40 else 1.04,mode="nearest")
            a=seed+mix*(neighbours-seed)
        self.grid=a
        self.other={}
        for k in ("a08","a10","a11"):
            self.other[k]=nearest(t[k])

    def lock(self,xy):
        a=(xy-[96.12,465.22])@np.array([[.97558,.21966],[-.21966,.97558]])
        u,v=a.T
        east=smooth((np.maximum(abs(v+.4)-4.55,np.maximum(-u+.23,u-8.1)))/2.8)
        west=smooth((np.maximum(abs(v+2.05)-1.92,np.maximum(u+24.35,-u-29.85)))/2.9)
        guard=np.minimum(east,west)
        guard*=smooth((self.walk.query(xy)[0]-.19)/2.32)
        guard*=smooth((xy[:,0]-62.6)/3.)
        guard*=smooth((self.north.query(xy)[0]-.93)/5.1)
        return guard

    def eval(self,p,k):
        xy=p[:,:2];z=p[:,2].copy()
        dd,wall=self.edge(xy)
        ext=~sh.contains_xy(self.protected.buffer(-.19),*xy.T)
        use=(dd<10.5)&ext
        q=xy[use]
        if len(q):
            d=dd[use];fine=wall[use]
            off=(q-[53.,433.])/self.step
            value=map_coordinates(self.grid,[off[:,1],off[:,0]],order=1,mode="nearest")
            # Pin every actual contact and hold the approved threshold and shoulder elevations.
            value=z[use]+(value-z[use])*smooth((10.35-d)/1.35)*smooth(self.lock(q)*3.)
            fit=1.-smooth((d-.115)/.44)
            cap=sh.contains_xy(self.protected,*q.T)
            z[use]=value+(fine-value)*fit
            z[use]=np.where(cap,np.minimum(z[use],8.295),z[use])
        if k=="a12":
            for name,target in self.other.items():
                d,new=target(xy)
                # Match the side that is actually visible. Leave indoor subgrade intact.
                ok=(d<1.7)&(abs(new-z)<.72)&(dd>8.9)
                z[ok]+=(new[ok]-z[ok])*(1.-smooth((d[ok]-.11)/1.59))
        if k in ("a12","a10","a08"):
            # Common chainage for the west footway, the FS apron edge and the planting strips.
            s=(xy[:,1]-426.2375)*.9784+(xy[:,0]-52.5211)*.2067
            u=(xy[:,0]-52.5211)*.9784-(xy[:,1]-426.2375)*.2067
            f=smooth((4.48-abs(u))/2.85)*smooth((s+18)/4.)*smooth((20.-s)/5.)
            target=np.interp(s,[-18.,-15.,-13.,-11.,-8.,-4.,0.,5.,10.,14.,17.,20.],
               [10.63,10.69,10.7,10.63,10.37,9.829,9.258,8.51,7.76,7.22,6.91,6.78])-.010*u
            z+=f*(target-z)
            finish=np.interp(s,[58.,62.,64.,67.,69.,72.,74.],[6.86,6.852,6.82,6.553,6.315,6.04,5.91])
            z+=smooth((4.7-abs(u))/2.94)*smooth((s-57.)/4.)*smooth((74.-s)/3.)*(finish-z)
        return z

def check(data,after):
    sec=np.load(REVIEW/"外缘两侧与远端原始断面.npz")
    inside=shape(read(BUILD/"室内地表保护域.geojson")["features"][1]["geometry"])
    other=Mesh(np.vstack([after[k] for k in ("a12","a13","a14")]))
    detail={}
    for k in ("a08","a09","a10","a11","a13","a14"):
        pts=sec[k];xy=pts[:,:2];n=pts[:,2:4]
        own=Mesh(after[k]);a,_=own.sample(xy-.016*n)
        b,_=(other if k not in ("a13","a14") else Mesh(after["a12"])).sample(xy+.016*n)
        valid=np.isfinite(a)&np.isfinite(b)
        if k=="a09":valid&=~sh.contains_xy(inside.buffer(.126),*(xy+.018*n).T)
        pos=pts[valid];dif=abs(a[valid]-b[valid])
        prev=abs(pos[:,5]-pos[:,6])
        worst=np.argmax(dif)
        detail[k]={"count":len(pos),"before_max":float(prev.max()),"before_over_03":int((prev>.03).sum()),
                 "after_p95":float(np.percentile(dif,95)),"after_max":float(max(dif)),"over_03":int((dif>.03).sum()),
                 "at":pos[worst,:2],"z1_z2":[a[valid][worst],b[valid][worst]]}
        print(k,len(pos),"before",round(prev.max(),3),"after",np.round([*np.percentile(dif,[50,95,99]),dif.max()],3),
              int((dif>.03).sum()),pos[worst,:2],round(a[valid][worst],3),round(b[valid][worst],3))
    return detail

def run():
    with np.load(WORK/"衔接支承.npz") as src:data={k:src[k] for k in src.files}
    adj=Grade(data)
    after=data.copy();change={};quantities={}
    for k in ("a12","a13","a14","a10","a08"):
        t=data[k]
        pts,ix=np.unique(t.reshape(-1,3),axis=0,return_inverse=True)
        y=adj.eval(pts,k)
        if k in ("a13","a14"):
            fixed=cKDTree(t[data[k+"_walk"]==1].reshape(-1,3))
            mask=fixed.query(pts)[0]<.0001
            y[mask]=pts[mask,2]
        new=t.copy();new[:,:,2]=y[ix.reshape(-1,3)]
        change[k]=np.column_stack((pts,y))
        after[k]=new
        area=abs(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2])/2
        dz=(new[:,:,2]-t[:,:,2]).mean(1)
        quantities[k]={"area_changed_m2":float(area[abs(dz)>.003].sum()),"fill_m3":float(area@np.maximum(dz,0)),
            "cut_m3":float(area@np.maximum(-dz,0)),"max_vertex_move_m":float(abs(pts[:,2]-y).max())}
    # Reconcile nonconforming T junctions where a long edge meets a shorter outer triangle.
    # The correction is distributed over the adjacent TIN vertices, without moving the archived owner.
    controls=np.load(REVIEW/"外缘两侧与远端原始断面.npz")
    native=after["a12"]
    for k in ("a08","a10","a11"):
        sample=controls[k]
        left=sample[:,:2]-.016*sample[:,2:4]
        right=sample[:,:2]+.016*sample[:,2:4]
        own,_=Mesh(after[k]).sample(left)
        field,idx=Mesh(native).sample(right)
        delta=own-field
        active=(np.abs(delta)>.019)&np.isfinite(delta)
        if not np.any(active):continue
        nodes=change["a12"]
        correction=np.zeros(len(nodes))
        for point,dz in zip(right[active],delta[active]):
            d=np.linalg.norm(nodes[:,:2]-point,axis=1)
            v=dz*.61*np.exp(-np.square(d/.45))
            correction=np.where(abs(v)>abs(correction),v,correction)
        nodes[:,3]+=correction
        positions=cKDTree(nodes[:,:3]).query(data["a12"].reshape(-1,3))[1]
        native[:,:,2]=nodes[positions,3].reshape(-1,3)
    # The original R09 solid units have signed world XYZ controls under both kerbs.
    # Preserve their carrier triangles, even when an adjoining site would pull them up.
    archive=np.load(ROADS/"道路首轮实体R16.npz")
    old=Mesh(data["a12"])
    for subset in read(ROADS/"道路实体装配与控制.json")["objects"]["original_closed_paving"]:
        visits=archive[subset["prefix"]+"_check"]
        _,face,_=old.matches(visits[:,1:3])
        after["a12"][face]=data["a12"][face]
        table=change["a12"]
        ids=cKDTree(table[:,:3]).query(data["a12"][face].reshape(-1,3))[1]
        table[ids,3]=table[ids,2]
    index=cKDTree(table[:,:3]).query(data["a12"].reshape(-1,3))[1]
    after["a12"][:,:,2]=table[index,3].reshape(-1,3)
    # Across the north-east edge of the library panel the existing paver undersides
    # leave 34–42 mm on the south side. Raise only this supporting lip and keep the stone fixed.
    table=change["a08"]
    shift=.029*np.exp(-np.sum(((table[:,:2]-[99.308,394.95])/[.53,1.39])**2,axis=1))
    table[:,3]+=shift
    lookup=cKDTree(table[:,:3]).query(data["a08"].reshape(-1,3))[1]
    after["a08"][:,:,2]=table[lookup,3].reshape(-1,3)
    # A cut made at equal height can share XYZ indices with an outside face.
    # Preserve the under-slab triangles by face identity even after a new grade diverges.
    rooms=sh.union_all([shape(f["geometry"]) for f in read(BUILD/"室内地表保护域.geojson")["features"]])
    q=data["a12"].mean(1)
    below=sh.contains_xy(rooms,q[:,0],q[:,1])
    after["a12"][below]=data["a12"][below]
    for k in quantities:
        t=data[k];area=abs(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2])/2
        dz=(after[k][:,:,2]-t[:,:,2]).mean(1)
        quantities[k].update(fill_m3=float(area@np.maximum(dz,0)),cut_m3=float(area@np.maximum(-dz,0)),
            area_changed_m2=float(area[abs(dz)>.003].sum()),
            max_vertex_move_m=float(abs(after[k][:,:,2]-t[:,:,2]).max()))
    print(quantities)
    report=check(data,after)
    np.savez_compressed(REVIEW/"外缘调坡节点.npz",**change)
    np.savez_compressed(WORK/"整坡支承.npz",**after)
    # Recover the supporting triangle with the panel centroid. At a shared border a ray
    # at just one endpoint could otherwise hit the indoor floor cut or an adjacent patch.
    choices=[s["token"] for s in read(WORK/"衔接支承索引.json")["surfaces"]
             if not s["k"].startswith(("R16/ROAD/PAVING/","R152/SHORE/","R16/ENTRY038/","R15/CONTEXT/NORTH-LAKE"))]
    old=np.vstack([data[k] for k in choices]);updated=np.vstack([after[k] for k in choices])
    mesh=Mesh(old)
    stone={}
    with np.load(ROADS/"完整场地与通廊.npz") as archive:
        for k in ("stone","brick","granite","service","edge"):
            tri=archive[k+"_xyz"].astype(float)
            centre=tri.mean(1)
            pi,fi,z=mesh.matches(centre[:,:2])
            good=abs(z-centre[pi,2])<.0005
            pi=pi[good];fi=fi[good]
            offset=updated[fi]-old[fi]
            P=old[fi];a=P[:,1]-P[:,0];b=P[:,2]-P[:,0]
            det=np.cross(a,b)[:,2]
            u=tri[pi,:,:2]-P[:,None,0,:2]
            wa=(u[:,:,0]*b[:,None,1]-u[:,:,1]*b[:,None,0])/det[:,None]
            wb=(u[:,:,1]*a[:,None,0]-u[:,:,0]*a[:,None,1])/det[:,None]
            shift=(1-wa-wb)*offset[:,None,0,2]+wa*offset[:,None,1,2]+wb*offset[:,None,2,2]
            delta=np.zeros((len(tri),3),np.float32)
            delta[pi]=shift
            area=np.abs(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])[:,2])
            stone[k]=delta[area>2.e-8]
    np.savez_compressed(REVIEW/"路面逐片改高.npz",**stone)
    write(REVIEW/"四栋外缘调坡计划.json",{"method":"owning surfaces and entrance/route controlled collar, 17cm display grid","quantity":quantities,"tests":report})
if __name__=="__main__":run()
