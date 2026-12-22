from plan22 import *
from interface22 import triindex,trun
from scipy.spatial import cKDTree
def plan():
 src=np.load(WD/'140.npz');q=np.load(WD/'140ground.npz');whole=np.load(WD/'140full.npz')
 v=whole['v'];f=whole['f'];m=whole['mi']
 terrain=triindex(planar(surface(262)));site=triindex(planar(q['SITE.SURFACE']))
 pier=cKDTree(v[np.unique(f[m==7])]);rows=[]
 platforms=np.vstack([q[k]for k in q.files if k!='SITE.SURFACE'])
 # Require matching surfaces in the final visible shell as well as in the source building.
 source=planar(platforms)
 check=planar(v[f][np.isin(m,[3,4,8,15,17,18])])
 check=check[np.max(check[:,:,2],axis=1)<=15.814]
 check=check[np.min(check[:,:,2],axis=1)>14.20]
 portal=triindex(source);gate=triindex(check)
 for key in src.files:
    for i,b in enumerate(src[key].reshape(-1,32,3)):
        step=b[[16,17,21,20]].astype(float)
        assert np.max(pier.query(step)[0])<.00005
        A,B,C,D=step[:,:2]
        # Clockwise ordering from the original box, preserve the entire horizontal bearing.
        t=np.linspace(0.,1.,13)[:,None]
        if key.startswith('A.W.20.') and i==1:
            # Western stair crosses the shoe. Resolve both sides of the 88.3 mm riser within 0.6 mm.
            l,h=2/12.,3/12.
            for _ in range(27):
                mid=(l+h)*.5;point=D+(C-D)*mid+.045*(A-D)
                if trun(gate,point[None])[0]>15.58:l=mid
                else:h=mid
            t[2,0]=l-.0006;t[3,0]=h+.00012
        rear=A+(B-A)*t;front=D+(C-D)*t
        margin=front-(front-rear)*.045
        foot=trun(terrain,front);ref=trun(site,front)
        assert np.max(abs(foot-ref))<.001
        stage=trun(portal,margin);saved=trun(gate,margin)
        seen=(abs(saved-stage)<.005)&(stage>foot)
        top=np.where(seen,saved,foot)
        outside=front+.063*(front-rear)
        anchor=trun(terrain,outside)
        assert min(foot)>13 and max(top)<15.82
        # Lower the skirt into the support joint. Short portal shims meet the existing 15.8 m slab.
        contact=np.minimum(15.788,top-.016)
        bottom=np.minimum(contact,np.r_[contact[1:],contact[-1]])
        bottom=np.minimum(bottom,np.r_[contact[0],contact[:-1]])
        if np.ptp(top)>.070:
            assert key.startswith('A.W.20.')
            bottom=contact
        obs=dict(stations=t[:,0].tolist(),id=key+'.GROUND.%02d'%i,top=15.82,anchor=A.tolist(),frame=step.tolist(),floor=top.tolist(),soil=foot.tolist(),platform=int(seen.sum()),grade=bottom.tolist(),delta=(15.82-top).tolist(),support=margin.tolist(),exterior=anchor.tolist(),pid='SYSU-SC-DRAFT-PART-000140')
        rows.append(obs)
 print(len(rows),'platform',[(r['id'],r['platform'])for r in rows if r['platform']],flush=True)
 write(NOTES/'415柱脚位置.json',rows)
if __name__=='__main__':plan()
