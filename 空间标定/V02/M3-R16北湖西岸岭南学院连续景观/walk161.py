"""Regrade the north plaza strip and build the stair support in the local display layer."""
from project_r16 import *
import numpy as np
from survey_r16 import Mesh
from fit_terrain16 import smooth
from shapely.geometry import Point,shape,LineString
import shapely as sh
import math

D=ROOT/"西廊近景R16.1"
OUT=D/"复核";SOURCE=D/"参数";VIS=D/"预览"
def prepare():
    for folder in (D,OUT,SOURCE,VIS):folder.mkdir(exist_ok=True,parents=True)

from grade_field161 import profile

def run():
    prepare()
    with np.load(WORK/"西缘支承.npz") as d:old={k:d[k] for k in d.files}
    rec=old.copy();layers={};summary={}
    for k in ("a10","a12"):
        tri=old[k]
        pts,order=np.unique(tri.reshape(-1,3),axis=0,return_inverse=True)
        z=profile(pts)
        dz=z-pts[:,2]
        moved=abs(dz)>.000001
        layers[k]=np.column_stack((pts[moved],dz[moved]))
        q=rec[k]=tri.copy();q[:,:,2]+=dz[order.reshape(-1,3)]
        area=np.abs(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])[:,2])*.5
        dh=(q[:,:,2]-tri[:,:,2]).mean(1)
        summary[k]={"changed":int(moved.sum()),"cut":area@np.maximum(0,-dh),"fill":area@np.maximum(0,dh),"dz":[dz.min(),dz.max()]}
    before=np.concatenate([old[k] for k in ("a10","a12")]);after=np.concatenate([rec[k] for k in ("a10","a12")])
    delta=abs(before[:,:,2]-after[:,:,2]).max(1)
    changed=delta>.0000001
    patch=Mesh(before[changed]);new=after[changed]
    with np.load(REVIEW/"西缘修订网格.npz") as d:
        for key in ("stone","edge","brick","granite","service"):
            v=d[key].copy();u=v.mean(1)
            pi,fi,z=patch.matches(u[:,:2]);ok=abs(z-u[pi,2])<.00025
            a=pi[ok];b=fi[ok]
            n=np.cross(new[b,1]-new[b,0],new[b,2]-new[b,0])
            diff=new[b,None,0,2]-np.sum((v[a,:,:2]-new[b,None,0,:2])*n[:,None,:2],axis=2)/n[:,None,2]-v[a,:,2]
            offset=np.zeros((len(v),3));offset[a]=diff
            layers[key]=offset
            summary[key]={"moved_triangles":int(len(a)),"max_change":float(abs(offset).max())}
    np.savez_compressed(SOURCE/"东廊地表与各板顶高差.npz",**layers)
    # Actual visible current cut, outside its limit no navigable road or building is added.
    terrain=shape(read(R09/"冻结空间索引.json")["terrain_clip_local_xy"])
    g=Mesh(np.concatenate([rec[k] for k in ("a10","a12","a03","a04","a13","a14","a08","a11")]))
    x=np.arange(29.,77.81,.24)
    y=476.615419+(x+46.912308)*(500.019446-476.615419)/(77.897272+46.912308)
    pos=np.column_stack([x,y-.19])
    levels,_=g.sample(pos)
    valid=sh.contains_xy(terrain,*pos.T)&np.isfinite(levels)
    layers=[]
    for yy in (414.,417.,422.,430.,434.,438.,442.,446.,462.9):
        xx=np.arange(41.75,58.,.14) if yy<460 else np.arange(50.34,56.,.1)
        q=np.column_stack((xx,xx*0+yy));p0=Mesh(before).sample(q)[0];p1=Mesh(after).sample(q)[0]
        keep=np.isfinite(p0+p1)
        layers.append([yy,xx[keep],p0[keep],p1[keep]])
    write(SOURCE/"控制断面与裁边.json",{"prior":digest(WORK/"西缘支承.npz"),"cost":summary,"sections":layers,
            "actual_edge_xyz":np.column_stack((pos[valid],levels[valid])),"outside_new_world_m2":0})
    print(summary,flush=True)
    print("edge",valid.sum(),len(valid))
    print("control",g.sample(np.array([[46.557,426.846],[51.856,425.806],[54.176,463.083]]))[0])
if __name__=="__main__":run()
