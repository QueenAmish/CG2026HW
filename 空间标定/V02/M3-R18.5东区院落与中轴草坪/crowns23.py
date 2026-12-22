from stage23 import *
from ortho23 import location,repo
from scipy.ndimage import uniform_filter,gaussian_filter
from PIL import Image
from interface22 import trun,triindex
def adopted():
    manifest=read(WORK/'imagery-all.json')
    rng=np.random.default_rng(185889)
    samples=[];score=[];veg=[];keys=[]
    for n,t in enumerate(manifest):
        x,y=t['x'],t['y']
        f=repo/f't{x}_{y}.jpg'
        assert digest(f)==t['hash']
        rgb=np.asarray(Image.open(f).convert('RGB'),dtype=float);r,g,b=rgb.transpose(2,0,1)
        mean=(r+g+b)/3.
        # Sample a neighbourhood rather than individual pixels. Green chroma, nested luminance
        # variation and a dark canopy interior are evidence of a patch, not an individual trunk.
        tex=np.sqrt(np.maximum(0.,uniform_filter(mean**2,7)-uniform_filter(mean,7)**2))
        luminance=np.clip((142.-g)/57.,0.,1.);chroma=np.clip((2*g-r-b-4.)/20.,0.,1.)
        strong=chroma*np.clip((g-r+1.)/6.,0.,1.)*np.clip((g-b+7.)/7.,0.,1.)
        weight=strong*(.43+.57*luminance)*(.48+.52*np.clip((tex-3.)/12.,0.,1.))
        A=np.array(location(x,y,0,0));B=np.array(location(x,y,256,0))-A;C=np.array(location(x,y,0,256))-A
        u,v=np.meshgrid(np.arange(4,256,8),np.arange(4,256,8))
        points=A+B*(u.reshape(-1,1)+.5)/256+C*(v.reshape(-1,1)+.5)/256
        samples.extend(points);score.extend(gaussian_filter(weight,5.4)[v,u].ravel());veg.extend(gaussian_filter(strong,5.4)[v,u].ravel());keys.extend([n]*len(points))
    vertices=np.array(samples);weight=np.array(score);veg=np.array(veg)
    locations=cKDTree(vertices)
    data=np.load(WORK/'fullgreen.npz')
    plants=data['spawn'].copy()
    a=np.load(WORK21/'grow.npz');t=a['v'][a['f']];t=t[(t[:,:,0].max(1)>-145)&(t[:,:,1].min(1)<335)&(t[:,:,1].max(1)>-180)]
    tri=triindex(np.concatenate([t,np.load(WORK/'addbeds.npz')['t']]).astype(float))
    old=cKDTree(np.array([u[:2]for u in read(WD/'trunk.json.gz')]))
    tree=np.flatnonzero(plants[:,3]>=20);points=plants[tree,:2].copy()
    mask=geo('protected').buffer(.54).union(BLOCKS.buffer(3.01)).union(geo('addedhard').buffer(.88))
    sh.prepare(mask);chosen=[];keep=np.ones(len(plants),bool)
    def quality(p):
        d,i=locations.query(p,k=6);weights=1./(d+.63)**2;weights[d>3.9]=0
        w=np.maximum(1e-9,weights.sum(1))
        return np.sum(weight[i]*weights,axis=1)/w,np.sum(veg[i]*weights,axis=1)/w,d[:,0],i[:,0]
    initial,q0,dist,which=quality(points)
    for j,k in enumerate(tree):
        row=plants[k];p=points[j].copy()
        q=initial[j];s0=q0[j]
        variant='under_canopy' if q>=.337 else 'uncertain';n=which[j]
        area=int(row[7])
        if area==1:variant='oblique_reference'
        elif dist[j]>2.3:variant='outside_photo'
        elif q<.327:
            theta=np.arange(132)*2.399963;radius=4.9*np.sqrt((np.arange(len(theta))+.5)/len(theta))
            cand=p+np.c_[np.cos(theta),np.sin(theta)]*radius[:,None]
            valid=~sh.contains_xy(mask,cand[:,0],cand[:,1])
            valid&=(old.query(cand)[0]>4.08)
            D=np.linalg.norm(cand[:,None]-points[None],axis=2);D[:,j]=999
            valid&=(D.min(1)>4.3)
            a0,a1,d1,jj=quality(cand)
            valid&=(a0>max(.325,q+.13))&(a1>.535)&(d1<2.2)
            rank=np.where(valid,a0-.038*radius,-2.)
            for l in np.argsort(-rank):
                if rank[l]<-.3:break
                target=cand[l]
                # Do not jump across paths or switch sides of a building.
                if mask.intersects(LineString([p,target])):continue
                tests=target+np.array([[0,0],[.37,0],[0,.37],[-.37,0],[0,-.37]])
                z=trun(tri,tests)
                if np.min(z)<0 or np.ptp(z)>.092:continue
                points[j]=target;row[:2]=target;row[2]=z[0];variant='moved_to_crown_band';break
            if variant=='uncertain'and q<.12 and s0<.21:
                # Only withhold the new guess where a clear gap is visible.
                keep[k]=False;variant='keep_open';points[j]=[-9999-j,-9999]
        q1,s1,_,ix=quality(row[None,:2])
        if keep[k] and variant not in ('outside_photo','oblique_reference'):
            # Wider crowns in the dense imagery patches, smaller and discontinuous at the edge.
            ratio=float(np.clip(.74+.58*q1[0],.81,1.17))
            row[5]*=min(ratio,max(.72,(Point(row[:2]).distance(BLOCKS)-.53)/3.3))
            row[4]*=np.clip(.946+.14*q1[0],.91,1.07)
        chosen.append(dict(index=int(k),group=area,base=p.tolist(),candidate=row[:3].tolist(),status=variant,old_weight=float(q),new_weight=float(q1[0]),source=None if variant=='outside_photo' else manifest[keys[ix[0]]]['url'],confidence='inferred'))
    # Select comparison controls for the lawn boundary from the registered aerial.
    arc=tolocal(geo('plaza'))
    refs=[]
    for i,j in [(107,58),(123,64),(140,68),(154,70),(170,69),(184,66),(194,63)]:
        pt=local(location(427138,227554,i,j))
        refs.append([i,j,*pt,float(Point(pt).distance(arc.exterior))])
    summary=Counter(t['status']for t in chosen)
    print(summary, np.round(np.array(refs)[:,-1],3),flush=True)
    np.savez_compressed(WORK/'registered.npz',spawn=plants[keep])
    write(QA/'树位与影像.json',dict(overview=dict(summary),halls=refs,placements=chosen,tiles=manifest,datestamp='影像拍摄年月不可核实。树冠斑块和位置关系只作估计，未把冠心当作实测树干。',max_distance_m=4.9))
    print('final',len(plants[keep]),Counter(int(r[7])for r in plants[keep]if r[3]>=20),flush=True)
if __name__=='__main__':adopted()
