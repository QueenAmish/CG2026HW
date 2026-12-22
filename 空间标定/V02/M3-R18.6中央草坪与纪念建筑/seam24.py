from junction24 import *
def build():
 v,a,raw,curves=source()
 t=raw[part(raw)>.000006]
 ctr=t[:,:,:2].mean(1);near=np.linalg.norm(ctr-O24,axis=1)<6.3
 top=sh.polygons(t[:,:,:2]);patch=sh.union_all(top[near])
 print('patch',patch.bounds,patch.area,near.sum(),flush=True)
 # Remove every old wearing course fragment on the selected carrier triangles.
 uv=v[:,:,:2].mean(1).astype(float)
 drop=sh.contains_xy(patch.buffer(.00015),*uv.T)
 print('drop',int(sum(drop)),np.unique(a[drop,2]))
 clips=[];labels=[]
 rng=np.random.default_rng(24382);serial=int(a[:,1].max())+1
 E=curves[350][5];L=curves[350][4]
 n=E[::-1]*[-1,1]
 edge=(O24-L)@n
 seam=-1.676
 for j in (350,414):
    _,_,_,_,pt,d=curves[j]
    w=d[::-1]*[-1,1]
    s,b,first=(.97,.5,8) if j==350 else (.71,.355,17)
    centre=int(((O24-pt)@d)/s)
    u,vv0=np.meshgrid(np.arange(centre-22,centre+22),np.arange(-27,27))
    u=u.ravel();vv0=vv0.ravel()
    x=pt+d[None,:]*((u+.5+.5*(vv0%2))*s)[:,None]+w[None,:]*((vv0+.5)*b)[:,None]
    p=polygons_rect(x,np.tile(d,(len(u),1)),np.tile(w,(len(u),1)),np.full(len(u),s*.5-.0035),np.full(len(u),b*.5-.0035))
    ymid=seam+(.004 if j==350 else -.004)
    half=Polygon([O24+d1*E+n*(ymid-edge+d2*(1 if j==350 else -1))for d1,d2 in [(-18,0),(18,0),(18,18),(-18,18)]])
    cut=sh.intersection(p,half);cut=cut[sh.area(cut)>.00002]
    meta=np.c_[first+rng.integers(0,4,len(cut)),np.arange(len(cut))+serial,np.full(len(cut),j)]
    new,ma=splitpack(cut,t[near],meta)
    serial+=len(cut);new[:,:,2]+=.00215
    clips.append(new);labels.append(ma)
 new=np.concatenate(clips);ma=np.concatenate(labels)
 before=part(v[drop]).sum();after=part(new).sum()
 print('old and new',before,after,patch.area,'minmax z',new[:,:,2].min(),new[:,:,2].max(),flush=True)
 assert after>patch.area*.94 and after<=patch.area
 v=np.concatenate([v[~drop],new.astype('f')]);a=np.concatenate([a[~drop],ma])
 vv,ix=np.unique(np.round(v.reshape(-1,3),5),axis=0,return_inverse=True);tris=ix.reshape(-1,3)
 n=np.cross(vv[tris[:,1]]-vv[tris[:,0]],vv[tris[:,2]]-vv[tris[:,0]])[:,2]
 tris[n<0]=tris[n<0,::-1];ok=abs(n)>1.e-6;tris=tris[ok];a=a[ok]
 edges=tris[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)
 edges2=np.sort(edges,axis=1);ix0=edges2[:,0]*np.int64(len(vv))+edges2[:,1];uu,first,counts=np.unique(ix0,return_index=True,return_counts=True)
 own=first[counts==1];aa,bb=edges[own].T
 down=np.array(vv);down[:,2]-=.00365
 lo,idx=np.unique(np.r_[aa,bb],return_inverse=True);A,B=np.split(len(vv)+idx,2)
 vs=np.r_[vv,down[lo]];ff=np.vstack((tris,np.c_[bb,aa,A],np.c_[bb,A,B]))
 tag=a[:,0];mi=np.r_[tag,np.full(len(aa)*2,21)]
 unit=np.r_[a[:,1],np.full(len(aa)*2,-1)]
 report=dict(original=18714,area=float(patch.area),old=float(before),new=float(after),tops=len(tris),walls=2*len(aa),flags=len(np.unique(a[:,1])),ids=['way/301016548','way/1075559584'],location=O24.tolist(),basis='same carrier, main coursing and perpendicular cut, .008 m cross joint · inferred')
 write(CHECK24/'松园路交口.json',report);np.savez_compressed(WD24/'junction.npz',v=vs,f=ff.astype('i'),mat=np.unique(mi,return_inverse=True)[1].astype('i'),unit=unit.astype('i'))
 print(report,flush=True)
if __name__=='__main__':build()
