"""One explicit 3D-to-photo registration. Other archival view matches are directional only."""
from project162 import *
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from walk162 import entrance
from math import pi
def match():
    q=entrance()
    e=q[0,:2]-q[20,:2];e/=np.linalg.norm(e)
    W=np.array([[e[0],e[1],0.],[-e[1],e[0],0.],[0.,0.,1.]])
    start=q[20]*[1,1,0]
    # Image was examined with a uniformly scaled 660 × 440 view. No stretch, no keystoning.
    control=[
       ('canopy top S',[5.18,-5.1,12.19],[137,303]),('canopy top N',[5.18,5.1,12.19],[401,277]),
       ('canopy face S',[5.18,-5.1,11.45],[133,336]),('canopy face N',[5.18,5.1,11.45],[402,320]),
       ('pier S top',[4.4,-4.62,11.43],[156,336]),('pier N top',[4.4,4.62,11.43],[390,322]),
       ('porch upper landing S',[1.78,-4.09,8.42],[158,416]),
       ('porch upper landing N',[1.78,4.09,8.42],[388,419]),
       ('coat of arms',[.0876,-.0108,25.102],[320,134]),
       ('arch soffit',[.26,0.,27.36],[320,78]),
       ('col south',[.452,-4.15,25.59],[265,130]),('col north',[.452,4.15,25.59],[376,104]),
       ('col middle N',[.452,8.92,25.59],[438,91]),('col outer N',[.452,13.6,25.59],[504,79]),
       ('upper landing door',[.0,0,8.42],[306,418])]
    q3=np.array([r[1] for r in control]);xy=np.array([r[2] for r in control])
    def basis(par):
        yaw,pitch,roll=par[3:6]
        f=np.array([-np.cos(yaw)*np.cos(pitch),np.sin(yaw)*np.cos(pitch),np.sin(pitch)])
        h=np.array([np.sin(yaw),np.cos(yaw),0])
        return np.stack([h,np.cross(h,f),-f],axis=1)@Rotation.from_rotvec([0.,0.,roll]).as_matrix()
    def project(par):
        loc=(q3-par[:3])@basis(par)
        return loc[:,:2]/(-loc[:,2:])*[par[6],-par[6]]+np.array([330.,220.])
    def deviation(par):return (project(par)-xy).ravel()
    sol=least_squares(deviation,[21.,10.,8.2,-.389,.34,.0,460.],loss="soft_l1",f_scale=4.,
        bounds=([13.,-2.,6.6,-1.,.1,-.101,210.],[51.,29.,11.1,.1,.72,.101,1200.]))
    p=sol.x
    pp=project(p)
    print("586",p,"rms",float(np.sqrt(np.mean(np.sum((pp-xy)**2,axis=1)))),"project",np.round(pp).astype('i').tolist())
    matrix=np.eye(4);matrix[:3,:3]=W.T@basis(p);matrix[:3,3]=p[:3]@W+start
    path=R16/'材质/工作/011_学院东面.png'
    val={"name":"J01_伍沾德堂东面像控复拍","reference":path.name,"sha":digest(path),
        "size":[660,440],"matrix":matrix,"lens":float(36*p[6]/660),
        "status":"photo_estimated; no surveyed camera or height",
        "residual_px_at_660":float(np.sqrt(np.mean(np.sum((pp-xy)**2,axis=1)))),
        "points":[dict(anchor=nm,world=np.array(site)@W+start,pixel=src,projected=pred,error_px=float(np.linalg.norm(pred-src))) for (nm,site,src),pred in zip(control,pp)]}
    write(DATA/"伍沾德堂东门重投影.json",val)
    print(matrix[:3,3],val["lens"])
if __name__=="__main__":match()
