from ground24 import *
def dat(i):return np.load(WD24/('pre%d.npz'%i))['t'].astype(float)
def land():return solid(np.concatenate([dat(i)for i in (47,48,49,50)]))
if __name__=='__main__':
 for i in (37,38,40):
    t=dat(i);w=local(t);g=np.stack([w[:,:,0],t[:,:,2],w[:,:,1]],2)
    # sample sections
    g=solid(g[(abs(g[:,:,0].mean(1)-7.15)<2)&(g[:,:,2].mean(1)<.35)])
    idx=triindex(g)
    for z in (23.03,26.245,31.433):
        x=np.linspace(6.03,8.27,150);y=np.linspace(z-.6,z+.6,80)
        ar=trun(idx,np.array(np.meshgrid(x,y)).reshape(2,-1).T);print('panel',i,z,[(float(a),int(n))for a,n in Counter(ar.round(4)).most_common(6)])
 idx=triindex(land())
 for p in [S,P]:
    print('point',p);pts=np.array([loc(x,dy,p)for dy in [-14,-9,-5,0,5,9,14] for x in [-9,-5,0,5,9]])
    print(trun(idx,pts).round(3).reshape(-1,5))
 import matplotlib.pyplot as plt
 from matplotlib.collections import PolyCollection
 fig,aa=plt.subplots(1,3,figsize=(11,6));rng=[(-24,24,-28,28),(-24,24,55,111),(-40,40,-118,123)]
 for ax,r in zip(aa,rng):
    for i in [47,50,48,49,*range(11),59,60,65,*range(42,47),52,53,54,64]:
        t=dat(i);ab=pt(t);ax.add_collection(PolyCollection(ab,facecolors='#afd094'if i in [47,50] else '#634527' if i in [*range(42,47),52,53,54,64] else '#989898' if i in [48,49] else '#efc390',edgecolors='none',antialiaseds=False))
    for p in [S,P]:
        xx,yy=pt(p);ax.scatter([xx],[yy],c='red',s=12)
    ax.set_aspect('equal');ax.axis(r);ax.grid(alpha=.22)
 fig.tight_layout();plt.savefig(WD24/'surface.png',dpi=94)
 print('dist',[(float(y),round(float(z),3)) for y,z in zip(range(-100,131,10),trun(idx,np.array([loc(0,y)for y in range(-100,131,10)])))])
