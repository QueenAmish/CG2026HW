from axis24 import *
def update():
 src=WD24/'vegetation.npz';backup=WD24/'vegetation-pass1.npz'
 if not backup.exists():shutil.copyfile(src,backup)
 d=np.load(backup);p=d['p'];tests=d['test']
 old=WD24/'supports-pass1.npz'
 if not old.exists():shutil.copyfile(WD24/'supports.npz',old)
 q=np.load(old);a=q['delta'];keep=a<=.003
 assert sum(~keep)==6
 write(CHECK24/'复测撤回.json',dict(unused=p[~keep].tolist(),delta=a[~keep].tolist(),from_points=len(p),reason='R18.3 参考面与总图最终可见地表有微差或为旧面。未复用这些落点。'))
 test=tests[keep];p=p[keep]
 np.savez_compressed(src,p=p,test=test)
 from collections import Counter
 j=read(CHECK24/'路侧群落.json');typ=Counter(p[:,3].astype(int).tolist());areas=Counter(p[:,7].astype(int).tolist())
 j.update(count=len(p),branches=sum(t for k,t in typ.items()if k>=20),route_count=len(areas),rows={str(k):v for k,v in areas.items()},types={str(k):v for k,v in typ.items()},contact_samples=len(p)*9,min_margin=float(min(test[:,9])),closest_canopy_root=float(min(test[p[:,3]>=20,9])))
 write(CHECK24/'路侧群落.json',j)
 print(j['branches'],len(p),len(typ))
def guide():
 import math
 from scipy.interpolate import PchipInterpolator
 src=WD24/'tour.json'
 back=WD24/'tour-pass1.json'
 if not back.exists():shutil.copyfile(src,back)
 q=read(back);a=np.array(q[7]['pts'])
 # Preserve the existing ground. Guide a person through the clear space surveyed on the 353 building mesh.
 f=PchipInterpolator([311,318,325,330,333,337,341,346,354,361],[0.,-.065,-.408,-.854,-.991,-.905,-.645,-.316,-.06,0.])
 original=a.copy();records=[]
 for i in range(311,362):
    vec=original[i+1,:2]-original[i-1,:2]
    shift=f(i)
    a[i,:2]+=shift*np.array([-vec[1],vec[0]])/np.linalg.norm(vec)
    records.append([i,float(shift),a[i,:2].tolist()])
 for i,sec in read(WD24/'spring.json'):
    if not 311<=i<=361:continue
    dist=min([abs((k-40)*.1-f(i)) for k,h in enumerate(sec)if h>.082]+[12.])
    if dist<.32:print('narrow',i,dist)
 q[7]['pts']=a.round(5).tolist()
 write(CHECK24/'春晖转角.json',dict(offsets=records,shift_max=float(max(abs(float(x[1]))for x in records)),observations=read(CHECK24/'实地表复核.json')['obstructions'],status='inferred · 校道与外廊之间的实际通行带，只移动巡览视点'))
 write(src,q)
if __name__=='__main__':update();guide()
