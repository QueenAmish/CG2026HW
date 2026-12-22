from grass21 import *
import shapely as sh
from shapely.geometry import shape,Point
from scipy.spatial import cKDTree
z=read(WORK21/'before.json.gz')
def green(t):
 if t is None:return False
 return '土草过渡'in t['name']or '园土草'in t['name'] or '季润裸地'in t['name'] or '湿岸绵延'in t['name']
def inside(k):return k.startswith('CAMPUS/TERRAIN/')and(k.endswith('/0')or'/0/R17-LAKE'in k)
def area(t):return abs(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2])*.5
def diagnose():
 result=[];resolved=[];mismatch=[];field=[];edges=[]
 for r in z['land']:
    if not inside(r['key']):continue
    q=np.load(WORK21/('base%03d.npz'%r['number']));t=q['v'][q['f']];idx=q['m']
    for i,slot,m in r['ids']:
        if not green(m) or i>=len(r['actual']):continue
        raw=r['actual'][i];src=t[idx==i]
        if not len(src):continue
        sel=area(src)
        rec=dict(tile=r['key'],index=i,link=slot,model=m['name'],effective=m['diff'],mesh=raw['diff'],m2=float(sel.sum()),total=len(sel),library=r['local'])
        result.append(rec)
        if rec['effective']!=rec['mesh']:mismatch.append(rec)
        sel=np.where(sel>.0001)[0]
        field.extend(src[sel].mean(1));resolved.extend(area(src[sel]))
        # Audit exact shared grass edges on either side of the V01 250 m ground tiles.
        vv=src[sel]
        vec=vv[:,[1,2,0],:2]-vv[:,:,:2];v=vv[:,[1,2,0]]
        ok=((abs(v[:,:,:2]-np.round(v[:,:,:2]/250.)*250.)<.001)&(abs(vec)<.0001)).any(2)
        for a,b in zip(vv[ok],v[ok]):
            if np.linalg.norm(a[:2]-b[:2])<.002:continue
            edges.append([*a,*b,r['number'],i])
 a=np.array(edges)
 np.savez_compressed(WORK21/'joined.npz',edges=a,mid=np.array(field),area=np.array(resolved))
 print('terrain',len(set(q['tile']for q in result)),len(result),sum(r['m2']for r in result),'mismatch',len(set(q['tile']for q in mismatch)),len(mismatch),sum(r['m2']for r in mismatch),len(edges))
 print('edge sample',edges[:1])
 write(QC21/'地表槽位原读.json',result)
if __name__=='__main__':diagnose()
