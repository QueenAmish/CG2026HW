"""Second visual pass at the FS round hall. Keep the stair, lane and room levels fixed."""
from project_r16 import *
import numpy as np
from survey_r16 import Mesh
from fit_terrain16 import smooth
from shapely.geometry import shape
import shapely as sh

def grade(q):
    x,y,z=q.T
    # The plaza rises to the monumental steps on the west side. Ease the approach
    # to the north round hall over the frontage, keeping the lower side lane clear.
    s=x-43.;r=y-446.75
    mix=smooth((x-38.)/3.8)*smooth((55.25-x)/3.25)*smooth((y-437.)/6.)*smooth((460.-y)/6.1)
    high=8.755-.185*s-.136*r
    high=np.minimum(8.84,high)
    return z+(high-z)*mix

def run():
    with np.load(WORK/"整坡支承.npz") as data: base={k:data[k] for k in data}
    revised=base.copy();update={};summary={}
    guard=sh.union_all([shape(f['geometry']) for f in read(BUILD/"室内地表保护域.geojson")["features"] if f['properties']['slab_m']<8.])
    for k in ("a10","a12"):
        p,ix=np.unique(base[k].reshape(-1,3),axis=0,return_inverse=True)
        z=grade(p)
        inside=sh.contains_xy(guard.buffer(.013),p[:,0],p[:,1])
        z[inside]=np.where(z[inside]>p[inside,2],np.maximum(p[inside,2],np.minimum(z[inside],7.676)),z[inside])
        d=z-p[:,2]
        select=abs(d)>.00001
        update[k]=np.column_stack((p[select],d[select]))
        v=revised[k]=base[k].copy()
        v[:,:,2]+=d[ix.reshape(-1,3)]
        ar=abs(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])[:,2])*.5
        dz=(v[:,:,2]-base[k][:,:,2]).mean(1)
        summary[k]={"changed_m2":ar[abs(dz)>.003].sum(),"raise_m3":ar@np.maximum(0.,dz),"lower_m3":ar@np.maximum(0.,-dz)}
    choices=[s["token"] for s in read(WORK/"衔接支承索引.json")["surfaces"]
             if not s["k"].startswith(("R16/ROAD/PAVING/","R152/SHORE/","R16/ENTRY038/","R15/CONTEXT/NORTH-LAKE"))]
    old=np.vstack([base[k] for k in choices]);new=np.vstack([revised[k] for k in choices])
    changed=np.any(abs(old[:,:,2]-new[:,:,2])>1.e-7,axis=1)
    old=old[changed];new=new[changed]
    layer=Mesh(old)
    issue=read(REVIEW/"初查铺装顶面.json")["surfaces"]
    removal={}
    with np.load(ROADS/"完整场地与通廊.npz") as p,np.load(REVIEW/'路面逐片改高.npz') as delta:
        for k in ("edge","granite","brick","stone","service"):
            v=p[k+"_xyz"].astype(np.float32)
            keep=abs(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])[:,2])>2.e-8
            v=v[keep].astype(float);v[:,:,2]+=delta[k]
            c=v.mean(1)
            pi,fi,z=layer.matches(c[:,:2]);mask=abs(z-c[pi,2])<.001
            i=pi[mask];j=fi[mask]
            n=np.cross(new[j,1]-new[j,0],new[j,2]-new[j,0])
            result=new[j,None,0,2]-np.sum((v[i,:,:2]-new[j,None,0,:2])*n[:,None,:2],axis=-1)/n[:,None,2]
            v[i,:,2]=result
            drop=[e["id"] for e in issue["R16/WALK/"+k.upper()]["outlier_examples"]]
            removal[k]=drop
            take=np.ones(len(v),bool);take[drop]=False
            update[k]=v[take];update[k+"_ids"]=p[k+"_ids"][keep][take]
            N=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
            h=(c[:,0]>38)&(c[:,0]<55)&(c[:,1]>437)&(c[:,1]<460)
            summary[k]={"removed":len(drop),"above_60pct_m2_in_apron":float(.5*abs(N[h&(np.linalg.norm(N[:,:2],axis=1)>.60*abs(N[:,2])),2]).sum())}
    write(REVIEW/"丰盛堂台阶北侧与圆厅过渡.json",{"surface":summary,"removed_cut_fragments":removal})
    print(summary)
    np.savez_compressed(WORK/"西缘支承.npz",**revised)
    np.savez_compressed(REVIEW/"西缘修订网格.npz",**update)
if __name__=="__main__":run()
