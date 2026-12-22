"""Surface-only controls on stairs and entrances. Avoid classifying closed tread bottoms as visible."""
from project17 import *
from contact_grid17 import Mesh
from shapely.geometry import shape
import numpy as np,shapely as sh,re
def choose(q):
    name=q['id'].lower()
    if q['hidden']or any(k in name for k in ('handle','handrail','roof','downpipe','equipment','cable','table','stand','cabinet','newel','furniture','chair','ladder','window_frame','-trim','stairwell-wall')):return False
    if (q['role'] in ('stair','ramp','stair_structure','threshold','foundation_step','site_path','platform','porch','landing','steps','stair_landing','stairs','access','walkway','apron','pavement','paving') or
       (q['role']in ('floor','site','site_detail','floor_finish','tread_nosing','approach','stair_stringer','floor_edge','foundation','stair_riser') and
           re.search('stair|step|landing|ramp|site[_./-]?([a-z_]+[-./_])?approach|porch|threshold|apron|entr|门|台阶|楼梯|坡道|过门',name))):return True
    return False
def build():
    outlines={w['part_id'][-6:]:shape(w['shape'])for w in read(R09/'冻结空间索引.json')['mass_outlines']}
    exterior=read(WORK/'外观构件索引.json.gz')
    areas=[];samples=[];points=[];parts=[];inside=[]
    lam=np.array([[1/3,1/3,1/3],[.8,.1,.1],[.1,.8,.1],[.1,.1,.8],[.47,.47,.06],[.06,.47,.47],[.47,.06,.47]])
    for b,objects in sorted(exterior.items()):
        anchor=outlines[b];sh.prepare(anchor)
        cluster=[]
        with np.load(WORK/'场地与脚点'/(b+'.npz'))as p:
            for k in p.files:
                desc=objects[int(k)]
                if not choose(desc):continue
                tr=p[k].astype('d')
                n=np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0])
                ok=(abs(n[:,2])>.0007)&(np.linalg.norm(n[:,:2],axis=1)<abs(n[:,2])*.89)
                idx=np.flatnonzero(ok)
                if not len(idx):continue
                surf=tr[ok]
                top=Mesh(surf)
                pos=np.einsum('ij,kjl->kil',lam,surf).reshape(-1,3)
                h,ids=top.sample(pos[:,:2])
                keep=(ids>=0)&(abs(h-pos[:,2])<.00014)
                roof=sh.contains_xy(anchor,pos[:,0],pos[:,1])
                if roof.sum()==len(roof)and not re.search('ext|entr|front|door|external|stair.ground|入口',desc['id'].lower()):continue
                if keep.sum()==0:continue
                cluster.append((desc,k,idx,n,pos,keep,roof))
        for o,key,idx,n,pos,mask,inner in cluster:
            j=len(parts);a=np.repeat(abs(n[idx,2])/(2*len(lam)),len(lam))[mask]
            pts=pos[mask];area=a.sum()
            if area<.033:continue
            parts.append(dict(b=b,i=key,id=o['id'],role=o['role'],projection=float(area),controls=len(pts)))
            points.append(pts);areas.extend(a.tolist());samples.extend([j]*len(pts));inside.extend(inner[mask])
    write(WORK/'门阶筛查对象.json',parts)
    np.savez_compressed(WORK/'门阶筛查位置.npz',xyz=np.concatenate(points),area=np.array(areas),owner=np.array(samples,'i'),inside=np.array(inside,bool))
    print(len(parts),len(areas),len(set(q['b']for q in parts)))
if __name__=='__main__':build()
