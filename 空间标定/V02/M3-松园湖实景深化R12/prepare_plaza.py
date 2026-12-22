"""Constrained gradient minimization on the R11 TIN. No new ground elevations are measurements."""
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.spatial import cKDTree
from scipy.sparse.linalg import spsolve
from scipy.sparse.csgraph import connected_components
from site_io import ROOT,write


def optimize():
    dat=np.load(ROOT/"工作/保存地表.npz")
    V,F,c=dat['v'],dat['t'],dat['code']
    x,y,z=V.T
    # Protect the north step toe and branch plaza. Conserve every face and XY.
    north=374.15-.0124*(x-402)**2-.042*(x-402)
    allowed=(x>370.9)&(x<441.8)&(y>363.25)&(y<390.28)
    allowed&=(y>north+.48)| (x<382.06)|(x>422.1)
    allowed&=(y>np.maximum(361.,365.10-np.abs(x-402.)*.225))
    keep=np.isin(c,[14,15,201])
    allowed[F[~keep].ravel()]=False
    # Do not let the support below the north step lip or the gym stair change, even on a crossing face.
    pt=V[F,:2]
    yy=pt[:,:,1]
    xx=pt[:,:,0]
    edge=374.15-.0124*(xx-402.)**2-.042*(xx-402.)
    across=((xx.max(1)>=382.56)&(xx.min(1)<=421.47)&((yy-edge).min(1)<=.165))|(yy.max(1)>=390.71)
    allowed[F[across].ravel()]=False
    # Collapse tiny twin positions to one Z displacement. Never merge the actual vertices.
    pairs=cKDTree(V[:,:2]).query_pairs(.0009,output_type="ndarray")
    n,cl=connected_components(sparse.coo_matrix((np.ones(len(pairs)),pairs.T),shape=(len(x),len(x))),directed=False)
    enabled=np.ones(n,dtype=bool);enabled[cl[~allowed]]=False
    free=np.where(enabled)[0];index=np.full(n,-1,int);index[free]=np.arange(len(free))
    ix=index[cl];m=len(free)
    cover=keep & (allowed[F].any(1))
    q=pt[:,1:]-pt[:,:1]
    det=q[:,0,0]*q[:,1,1]-q[:,0,1]*q[:,1,0]
    good=cover & (abs(det)>1.e-5)
    sel=F[good]
    G=np.linalg.inv(q[good])@np.array([[-1.,1.,0.],[-1.,0.,1.]])
    a=abs(det[good])/2
    r=G@z[sel][:,:,None]
    r=r[:,:,0]
    co=np.broadcast_to(ix[sel][:,None,:],G.shape)
    ro=np.broadcast_to(np.arange(len(sel)*2).reshape(-1,2,1),G.shape)
    ids=co>=0
    A=sparse.coo_matrix((G[ids],(ro[ids],co[ids])),shape=(2*len(sel),m)).tocsr()
    mass=np.zeros(m)
    arms=ix[sel].ravel(); live=arms>=0
    np.add.at(mass,arms[live],np.repeat(a/3,3)[live])
    # Minimize high slope energy, curvature at pavement joints and earthmoving under a fixed net volume.
    B=sparse.diags(np.repeat(a,2))
    lap=A.T@B@A
    g0=A.T@B@r.ravel()
    base=sparse.diags(.009*mass+1e-5)
    bend=sparse.diags(.44/np.maximum(.3,mass))
    weights=np.ones(len(sel))
    u=np.zeros(m)
    for j in range(24):
        rise=np.linalg.norm(r+(A@u).reshape(-1,2),axis=1)
        weights=1+6.5*np.maximum(0.,rise-.158)/np.maximum(.03,rise)
        gram=A.T@sparse.diags(np.repeat(weights*a,2))
        system=(gram@A+base+lap.T@bend@lap).tocsc()
        rhs= -gram@r.ravel()-lap.T@bend@g0
        b=spsolve(system,np.column_stack((rhs,mass)))
        trial=b[:,0]-b[:,1]*np.dot(mass,b[:,0])/np.dot(mass,b[:,1])
        u=u*.58+trial*.42
    dz=np.zeros_like(z)
    dz[ix>=0]=u[ix[ix>=0]]
    updated=z+dz
    reg=np.flatnonzero(np.abs(dz)>.0000001)
    print("active",len(reg),"dose",dz.min(),dz.max(),"m3",mass@u,"worst",rise.max())
    label="松涛园北阶前至新体育馆南阶之间，R12 独立显示坡"
    result={"scope":label,"state":"inferred_display","changed_vertices":len(reg),"affected_cells":len(sel),
            "xy_change_m":0.,"min_dz":min(dz),"max_dz":max(dz),"net_displacement_m3":mass@u}
    for name,field in [("before",z),("after",updated)]:
        slope=np.linalg.norm((G@field[sel][:,:,None])[:,:,0],axis=1)
        rec={f"gt_{limit}_m2":float(a[slope>limit/100].sum()) for limit in (20,25,30,35,40)}
        rec.update({"peak_fraction":float(max(slope)),"area_m2":float(a.sum())})
        print(name,rec)
        result[name]=rec
    if np.max(abs(dz))>1.2:raise ValueError("单点调幅过大")
    np.savez_compressed(ROOT/"复核/北前场约束.npz",ids=reg,source=V[reg],offsets=dz[reg],faces=sel)
    write(ROOT/"复核/北前场约束.json",result)

if __name__=="__main__":optimize()
