"""Read actual contact cuts at rail, lamp and equipment ends. No generator imports."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
from inspect536 import *

def contact64(mesh,ring):
    # Double-precision point-to-triangle distances after removal of the indexed
    # member itself. Compare both interior normal projections and all three edges.
    vv,ff=mesh;tri=vv[ff]
    good=((tri.max(1)>=ring.min(0)-.016)&(tri.min(1)<=ring.max(0)+.016)).all(1)
    tri=tri[good];assert len(tri)
    a,b,c=tri[:,0],tri[:,1],tri[:,2]
    n=np.cross(b-a,c-a);den=(n*n).sum(1)
    assert np.all(den>1e-26)
    q=ring[:,None,:]
    inside=np.ones((len(ring),len(tri)),bool)
    dist=np.full(inside.shape,np.inf)
    for x,y in [(a,b),(b,c),(c,a)]:
        edge=y-x;u=q-x
        inside&=(np.cross(edge,u)*n).sum(-1)>=-den*1.e-9
        t=np.clip((u*edge).sum(-1)/(edge*edge).sum(-1),0.,1.)
        dist=np.minimum(dist,np.linalg.norm(u-t[:,:,None]*edge,axis=-1))
    projected=np.abs(((q-a)*n).sum(-1))/np.sqrt(den)
    return np.where(inside,projected,dist).min(1)

def circle(points,plan=False):
    xy=points-points.mean(0)
    if plan:xy=xy[:,:2]
    else:
        u,s,v=np.linalg.svd(xy,full_matrices=False);xy=xy@v[:2].T
    rhs=(xy*xy).sum(1)
    a,b,c=np.linalg.lstsq(np.column_stack((2*xy,np.ones(len(xy)))),rhs,rcond=None)[0]
    rs=np.linalg.norm(xy-[a,b],axis=1)
    return dict(radius_m=float(rs.mean()),fit_max_m=float(np.max(np.abs(rs-rs.mean()))))

def audit():
    d,stamp=read_all('model.blend')
    reg=read('杆件接点索引.json')
    conn=read('保存版构件接合.json')
    assert conn['white_sha256']==stamp['sha256']==digest('model.blend')
    results=[];arches=[];flags=[];edge_cache={};kinds=Counter()
    for entry in reg:
        name=entry['component'];v,f=d[name];r=entry['ring'];n=entry['sections'];first=entry['first'];last=entry['stop']
        if name not in edge_cache:
            sides=np.vstack((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]))
            edge_cache[name]=set(map(tuple,np.sort(sides,axis=1).tolist()))
        # Actual bridge edges between successive rings, not just point proximity.
        through=[(j,j+r)in edge_cache[name]for j in range(first,first+(n-1)*r)]
        if not all(through):flags.append([name,first,'disconnected section rings'])
        for port in entry['ports']:
            target=port['target']
            if target==name:
                other=f[((f<first)|(f>=last)).all(1)]
                assert len(other)
                mesh=(v,other)
            else:mesh=d[target]
            tree=index([mesh])
            ring=v[port['first']:port['first']+r]
            bvhgaps=[float(tree.find_nearest(q)[3])for q in ring]
            gaps=contact64(mesh,ring)
            # A clipped end must meet its receiver across the whole perimeter.
            U,S,V=np.linalg.svd(ring-ring.mean(0),full_matrices=False)
            flatness=float(np.max(abs((ring-ring.mean(0))@V[2])))
            row=dict(source=name,receiver=target,kind=entry['detail'],start_vertex=port['first'],vertices=r,
                     face_mean_world=world(ring.mean(0)).round(6).tolist(),face_mean_local=ring.mean(0).round(6).tolist(),
                     normal_abs_in_local=np.abs(V[2]).round(6).tolist(),max_mismatch_mm=round(1000*max(gaps),5),
                     bvh_mm=round(1000*max(bvhgaps),5),plane_flatness_mm=round(1000*flatness,5))
            results.append(row);kinds[entry['detail']]+=1
            if max(gaps)>.00035 or max(bvhgaps)>.00035 or flatness>.0001:flags.append(row)
        if entry['curve']:
            pts=v[first:first+n*r].reshape(n,r,3).mean(1)
            diff=np.diff(pts,axis=0);directions=diff/np.linalg.norm(diff,axis=1,keepdims=True)
            angle=np.degrees(np.arccos(np.clip((directions[:-1]*directions[1:]).sum(1),-1.,1.)))
            args=entry['curve'];part=[]
            if 'turns'in args:
                for turn in args['turns']:
                    p=pts[turn['first']:turn['last']+1]
                    part.append(dict(**circle(p,True),rise_m=float(p[-1,2]-p[0,2]),steps=len(p)-1))
            elif 'plan_radius'in args:
                p=pts[args['first']:args['last']+1]
                part.append(dict(**circle(p,True),rise_m=float(p[-1,2]-p[0,2]),steps=len(p)-1))
            else:
                for arc in args['arcs']:
                    p=pts[arc['start']:arc['stop']+1];part.append(dict(**circle(p),steps=len(p)-1))
            row=dict(source=name,kind=entry['detail'],profile_count=n,edges_checked=len(through),
                     max_direction_change_deg=round(float(angle.max()),4),fitted_curves=part)
            if angle.max()>7.0 or max(piece['fit_max_m']for piece in part)>.00005:flags.append(row)
            arches.append(row)
    results.sort(key=lambda a:-a['max_mismatch_mm'])
    out=dict(model_sha256=stamp['sha256'],index_sha256=digest('杆件接点索引.json'),total_members=len(reg),
         ends_checked=len(results),end_vertices=sum(v['vertices']for v in results),
         peak_end_error_mm=max(v['max_mismatch_mm']for v in results),peak_bvh_mm=max(v['bvh_mm']for v in results),
         peak_flatness_mm=max(v['plane_flatness_mm']for v in results),
         kinds=dict(kinds),curved_members=arches,ends=results,alerts=flags,
         scope='重开成品白模。每个索引端面取整周顶点，对承接面最近距离逐点测量，排除待测杆自身全部三角形。曲管和南侧双分梯返弯逐截面验共享边、实测中心线偏角和拟合半径。限制只针对列明的接头，未做结构强度验算。')
    report('细杆接头实测.json',out)
    print('members',len(reg),'ends',len(results),'curves',len(arches),'peak mm',out['peak_end_error_mm'],'flags',len(flags),flags[:4],flush=True)
    assert not flags
if __name__=='__main__':audit()
