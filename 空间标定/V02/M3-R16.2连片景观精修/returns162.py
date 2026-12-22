"""Find real internal side leaks. Do not treat the lower tunnel, walls, water or clip as road defects."""
from project162 import *
import numpy as np,shapely as sh
from scipy.spatial import cKDTree
sys.path.insert(0,str(R16/"道路"))
from survey_r16 import Mesh
def restore(a):
    f=np.load(DATA/"北湖接缘控制.npz")
    xyz=a.reshape(-1,3)
    r,i=cKDTree(f["xyz"]).query(xyz)
    ok=r<.000075
    xyz[ok,2]+=f['dz'][i[ok]]
    return a
def run():
    with np.load(WORK/"场地.npz") as f:
        sel=[0,2,3,4,14,17,26,27,28,29,30,35,39,40,41]
        a=[f["m%03d"%i].astype(float) for i in sel];a[12]=restore(a[12])
    tri=np.vstack(a)
    owners=np.concatenate([np.repeat(k,len(t)) for k,t in zip(sel,a)])
    normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    keep=np.abs(normals[:,2])>np.linalg.norm(normals[:,:2],axis=1)*.8
    tri=tri[keep];owners=owners[keep];normals=normals[keep]
    flipped=normals[:,2]<0
    tri[flipped]=tri[flipped][:,[0,2,1]];normals[flipped]*=-1
    pts,ix=np.unique(np.round(tri.reshape(-1,3),5),axis=0,return_inverse=True)
    vi=ix.reshape(-1,3)
    e=np.stack([vi,np.roll(vi,-1,axis=1)],axis=2).reshape(-1,2)
    _,ids,n=np.unique(np.sort(e,axis=1),axis=0,return_index=True,return_counts=True)
    half=ids[n==1];s=tri.reshape(-1,3)[half];t=tri[:,[1,2,0]].reshape(-1,3)[half]
    vec=t[:,:2]-s[:,:2];l=np.linalg.norm(vec,axis=1)
    count=np.where(l>.009,np.ceil(l/.134),0).astype(int)
    j=np.repeat(np.arange(len(l)),count);step=np.arange(len(j))-np.repeat(np.cumsum(count)-count,count)
    A=s[j]+(t-s)[j]*(step/count[j])[:,None];B=s[j]+(t-s)[j]*((step+1)/count[j])[:,None]
    mid=(A+B)/2;normal=(vec[j]/l[j,None])[:,::-1]*[1,-1]
    mesh=Mesh(tri)
    h,i=mesh.sample(mid[:,:2]+.0012*normal)
    hin,u=mesh.sample(mid[:,:2]-.0012*normal)
    own=(half[j]//3)
    ok=(i>=0)&(u>=0)&(i!=own)&(abs(hin-mid[:,2])<.007)
    def plane(x):
        return tri[i,0,2]-np.sum((x[:,:2]-tri[i,0,:2])*normals[i,:2],axis=1)/normals[i,2]
    diff=mid[:,2]-plane(mid)
    above=ok&(diff>.0006)
    # Only vertical closure between adjoining ground owners. Exclude grade separations.
    use=above&(diff<.165)&(abs(B[:,2]-A[:,2])<.12)
    delta=np.clip(np.maximum.reduce((diff,A[:,2]-plane(A),B[:,2]-plane(B)))+.003,.004,.19)
    a=A.copy();b=B.copy();a[:,2]-=delta;b[:,2]-=delta
    geom=np.stack([A,a,b,B],axis=1)[use].astype(np.float32)
    labels=owners[own][use]
    np.savez_compressed(DATA/"南北两段地表收边.npz",quad=geom,owner=labels)
    report={"halfedges":int(len(half)),"two_sided":int(ok.sum()),"vertical_quads":len(geom),
          "length_m":float(np.linalg.norm(geom[:,0,:2]-geom[:,3,:2],axis=1).sum()),
          "gap_p50_p95_max_m":np.percentile(diff[use],[50,95,100]) if use.any() else [],
          "by_owner":{str(k):int(sum(labels==k)) for k in np.unique(labels)},
          "separate_levels_or_sides":int(sum(above&~use)),
          "largest_review":[[int(owners[own[r]]),int(owners[i[r]]),mid[r].tolist(),diff[r]] for r in np.where(above&~use)[0][:32]]}
    write(CHECK/"南北地表接边.json",report)
    print({k:v for k,v in report.items() if k!='largest_review'})
if __name__=='__main__':run()
