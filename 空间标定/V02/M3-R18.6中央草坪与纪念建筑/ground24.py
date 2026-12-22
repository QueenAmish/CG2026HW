from axis24 import *
from basis23 import *
from ortho23 import location
S=np.array([53.63302785,-1.35117353]);P=np.array([66.86174555,80.35397017])
north=(P-S)/np.linalg.norm(P-S);axes=np.array([[north[1],-north[0]],north])
def loc(u,v=0,cen=S):return np.asarray([u,v])@axes+cen
def pt(a,cen=S):return (np.asarray(a)[...,:2]-cen)@axes.T
if __name__=='__main__':
 print('ortho',location(427138,227552,234,136),location(427139,227551,34,98),flush=True)
 pts=np.array([loc(x,dy,p)for p in [P,S] for dy in [-16,-9,-5,0,5,9,16] for x in [-9,-5,0,5,9]])
 for i,r in enumerate(old):
    if 'file'not in r:continue
    t,m=raw(i)
    # approximate broad phase
    if t[:,:,0].min()>90 or t[:,:,0].max()<28 or t[:,:,1].min()>102 or t[:,:,1].max()<-27:continue
    z=trun(triindex(solid(t)),pts)
    if max(z)<0:continue
    print('SURF',i,r['key'],r['file'],(z>-10).sum(), np.round(z[z>0].min(),3),np.round(z.max(),3),flush=True)
    if (z>0).sum()>14:print(np.round(z,2).reshape(-1,5),flush=True)
 print('list',[(r['n'],r['lo'][:2])for r in read(WD24/'objects.json') if any(abs(pt(r['lo'],p)[0])<7 and abs(pt(r['lo'],p)[1])<12 for p in [P,S])][:10])
 print('hall')
 for i in range(3):
    d=np.load(WORK/('hallold-R17_Out_000129_%03d.npz'%i));v=d['v'];a=local(v)
    n=(abs(a[:,0]-7.15)<1.1)&(abs(a[:,1])<.2)&(abs(v[:,2]-26.245)<.54)
    print(i,Counter(a[n,1].round(4)).most_common(16))
