from plan193 import *
# Read the actual glass solids in each context mesh. Add trim only where a pane already exists.
def plan():
 out={}
 for i in [80,81,89,115,124]:
    j=next(k for k,q in enumerate(meta)if q['pid']==i)
    q=np.load(cache/f'ground{j}.npz');tri=q['v'].astype(float);m=q['m']
    footprint=sh.geometry.shape(ids[i]['shape'])
    windows=[]
    for k,n in enumerate(meta[j]['slots']):
        if '退暗窗区'not in n:continue
        f=tri[m==k];assert len(f)%12==0
        for group in f.reshape(-1,36,3):
            p=group.mean(0);z0=group[:,2].min();z1=group[:,2].max()
            x,e=np.linalg.eigh(np.cov(group[:,:2].T))
            u=group[:,:2]-p[:2];a=e[:,0];b=e[:,1];w,h=np.ptp(u@b),z1-z0;depth=np.ptp(u@a)
            if depth>.045 or w<.4 or w>4.8 or not .5<h<3.4:raise ValueError((i,p,w,h,depth))
            d1=sh.Point(p[:2]+a*.58);d2=sh.Point(p[:2]-a*.58)
            if footprint.distance(d1)<footprint.distance(d2):a=-a
            if footprint.distance(d1)==footprint.distance(d2)and np.dot(p[:2]-np.array(footprint.centroid.coords[0]),a)<0:a=-a
            windows.append(dict(centre=p,axis=a,width=w,height=h,skin=depth))
    out[i]=windows;print(i,len(windows))
 dump(cache/'panes.json',out)
if __name__=='__main__':plan()
