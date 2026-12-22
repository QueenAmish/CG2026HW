"""Audit source cylinders at component level. A contact only at a duplicated end
centre is not a closed bend. No reconstruction is inferred from the object name alone."""
from phase171 import *
import numpy as np,json,math,hashlib,gzip
import scipy.sparse as sp
from scipy.spatial import cKDTree
from collections import defaultdict,Counter
from functools import lru_cache
import csv,time
RAD=TEMP/'线性构件接点'
PROBE=VER/'细杆与接头'
PROBE.mkdir(exist_ok=True)
def pull_input(code):
    root=RAD/code;ref=read(root/'manifest.json')
    f=root/'mesh.npz';assert digest(f)==ref['data']
    with np.load(f)as buf:data={k:x for k,x in buf.items()}
    return ref,data
def detect(tag,rec,data):
    pts=data['xyz'].astype('d');order=data['corners'];counts=data['count']
    run=np.r_[0,counts.cumsum()]
    dest=np.roll(order,-1);dest[run[1:]-1]=order[run[:-1]]
    conn=sp.coo_matrix((np.ones(len(order),'b'),(order,dest)),shape=(len(pts),)*2)
    sets,cls=sp.csgraph.connected_components(conn,directed=False)
    n=np.bincount(cls,minlength=sets)
    of=cls[order[run[:-1]]]
    byface=np.bincount(of,minlength=sets)
    comp=np.repeat(np.arange(len(rec['items'])),[r['nvert'] for r in rec['items']])
    largest=np.zeros(sets,dtype='i');np.maximum.at(largest,of,counts)
    # A closed two-ring cylinder has two caps with N samples and N longitudinal quad strips.
    # Also recognise triangulated fans when their outer rings were retained in the source.
    eligible=(n>=12)&(n%2==0)&(n<=192)&(byface>=n//2+2)
    index=np.argsort(cls,kind='stable');start=np.r_[0,n.cumsum()];fc=np.argsort(of,kind='stable');fstart=np.r_[0,byface.cumsum()]
    items=[]
    for nv in np.unique(n[eligible]):
        ids=np.flatnonzero(eligible&(n==nv));h=int(nv//2)
        vr=index[start[ids,None]+np.arange(nv)]
        rings=pts[vr].reshape(-1,2,h,3)
        ctr=rings.mean(axis=2)
        lengths=np.linalg.norm(ctr[:,1]-ctr[:,0],axis=1)
        axis=(ctr[:,1]-ctr[:,0])/np.maximum(lengths[:,None],1.e-12)
        radial=rings-ctr[:,:,None,:];radius=np.linalg.norm(radial,axis=-1)
        signed=(radial*axis[:,None,None,:]).sum(-1)
        rad=radius.mean(-1);rbar=rad.mean(1)
        rr=np.max(abs(radius-rad[:,:,None]),axis=(1,2))
        zz=np.max(abs(signed),axis=(1,2))
        side=np.linalg.norm(np.roll(radial,-1,axis=2)-radial,axis=-1)
        delta=np.max(abs(side-2*rad[:,:,None]*math.sin(math.pi/h)),axis=(1,2))
        ok=(rbar>.001)&(rbar<=.149)&(lengths>.001)&(lengths<55.)&(rr<.000135)&(zz<.00016)&(delta<.00015)
        for j in np.flatnonzero(ok):
            ci=ids[j]
            verts=vr[j];face_ix=fc[fstart[ci]:fstart[ci+1]]
            group=int(comp[verts[0]])
            assert np.all(comp[verts]==group)
            pivot=rec['items'][group]
            mats,weights=np.unique(data['mat'][face_ix],return_counts=True)
            slot=int(mats[weights.argmax()])
            items.append(dict(id=int(ci),v=verts.tolist(),f=face_ix.tolist(),c=ctr[j].tolist(),r=rad[j].tolist(),
                 n=h,group=group,material=slot,single=len(mats)==1,component=pivot['component'],owner=pivot['object_index'],kind=pivot['category'],
                 closed=bool(byface[ci]==h+2 and largest[ci]==h),length=float(lengths[j])))
    src=dict(hash=rec['hash'],source=rec['source'],sets=sets,raw=len(rec['items']),rods=items)
    return src
def evaluate(d):
    rods=d['rods']
    if not rods:return []
    pts=np.asarray([r['c']for r in rods]);ends=pts.reshape(-1,3)
    tree=cKDTree(ends)
    n=len(ends);idx=np.arange(n)
    rads=np.asarray([r['r']for r in rods]).ravel()
    a=ends-ends[idx^1];axis=a/np.maximum(1.e-11,np.linalg.norm(a,axis=1))[:,None]
    near=tree.query_pairs(.00125,output_type='ndarray')
    joints=[]
    for i,j in near:
        if i//2==j//2:continue
        a=rods[i//2];b=rods[j//2]
        # Permit shared centres only for the same original component or directly adjacent rail parts.
        inside=a['owner']==b['owner']and a['group']==b['group']
        category='audio' if 'audio'in(a['kind'],b['kind'])else 'rail'if 'rail'in(a['kind'],b['kind']) else'equipment'
        if not inside and category=='equipment':continue
        ang=math.degrees(math.acos(np.clip(-np.dot(axis[i],axis[j]),-1.,1.)))
        gap=np.linalg.norm(ends[i]-ends[j]);r=rads[i];s=rads[j]
        quality='different_joint'
        if ang>153:quality='socket_or_parallel'
        elif min(a['length'],b['length'])<.96*min(r,s):quality='short_seat'
        elif ang<2.:
            quality='butt' if abs(r-s)<.02*max(r,s)else 'collar'
        elif min(r,s)/max(r,s)>.967 and inside and abs(r-s)<.00047 and gap<.00034 and a['material']==b['material']and a['single']and b['single']:
            quality='unresolved_mitre'
        elif not inside:quality='adjacent_owners'
        elif min(r,s)/max(r,s)>.25:quality='unresolved_T'
        joints.append(dict(i=int(i),j=int(j),category=category,score=quality,angle=ang,pt=ends[i].tolist(),gap=gap,r=float(r),s=float(s),
            id=a['component'],second=b['component'],fold=float(np.sin(math.radians(ang*.5))*(r+s))))
    return joints
def survey(tag,force=False):
    mark=RAD/tag/'survey.json.gz'
    if mark.exists() and not force and mark.stat().st_mtime>= (RAD/tag/'manifest.json').stat().st_mtime and read(RAD/tag/'manifest.json')['hash']==read(mark)['hash']:
        return read(mark)
    rec,data=pull_input(tag);out=detect(tag,rec,data);out['joins']=evaluate(out)
    write(mark,out)
    return out
def main():
    reps=[];warnings=[];t=time.time()
    for p in sorted(RAD.glob('*/manifest.json')):
        k=p.parent.name;res=survey(k,force='force'in sys.argv)
        cats=Counter(j['score']for j in res['joins']);kind=Counter(r['kind']for r in res['rods'])
        n=Counter(j['category']for j in res['joins']if j['score']=='unresolved_mitre')
        n2=Counter(j['category']for j in res['joins']if j['score']=='unresolved_T')
        rep=dict(code=k,found=len(res['rods']),linear_parts=res['sets'],groups=res['raw'],corner=cats['unresolved_mitre'],branch=cats['unresolved_T'],others=cats['adjacent_owners'],
            rail=n['rail'],mic=n['audio'],fitting=n['equipment'],separate=n2['audio'],signed_source=res['hash'])
        reps.append(rep)
        for j in res['joins']:
            if not j['score'].startswith('unresolved_'):continue
            warnings.append(dict(code=k,**j))
        if rep['corner']:print(k,rep['found'],rep['corner'],rep['branch'],n,flush=True)
    write(PROBE/'分段杆件识别.json',dict(records=reps,total=len(reps),algorithm='全网格连通片与两圈圆柱截面识别，近接件按半径、轴向和材质分项筛查。候选数不等于实际缺陷数。未识别的曲管、方管与复合节点需另查。'))
    write(PROBE/'折弯候选点位.json.gz',warnings)
    with (PROBE/'逐栋细杆筛查.csv').open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(reps[0]));w.writeheader();w.writerows(reps)
    print('total',len(reps),{k:sum(x[k] for x in reps)for k in ('found','corner','branch','rail','mic','fitting','separate')},round(time.time()-t,2))
if __name__=='__main__':main()
