import axis24
from top20 import *
from axis24 import *
if __name__=='__main__':
 out=[]
 for k,n,h,q,w in routes():
    line=LineString(q)
    for sub in ROUTES[k]['paths']:
        a=np.array(sub['stations'])
        if len(a)>1 and cKDTree(a[:,1:3]).query(q[:1])[0][0]<.01:break
    z=a[cKDTree(a[:,1:3]).query(q)[1]]
    if len(out)==0:print('first',list(ROUTES[k].keys()),z[0],z[-1])
    out.append(dict(key=k,name=n,kind=h,w=w,L=line.length,z=z,x=q))
    if n or line.length>240:print(len(out)-1,k[-4:],n,h,int(line.length),round(w,1),q[0].round(0),q[-1].round(0))
 write(WD24/'routes.json.gz',out)
 d=canopy_safe();print('field',[(i,d[i].shape)for i in d.files]);print('bounds',BOUND.bounds)
 for f in ['protected','addedhard','athletics']:
    g=sh.from_wkb((WORK/(f+'.wkb')).read_bytes());print(f,g.bounds)
 print('T',len(out))
