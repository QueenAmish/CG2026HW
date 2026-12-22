from routes24 import *
from interface22 import trun,triindex
from scipy.spatial import cKDTree
O24=np.array([351.41969,296.03847]);basis=np.array([[.987427,-.15808],[.15808,.987427]])
def getlist():
 result=[]
 for i,s in enumerate(F):
    if not all(np.array(s['lo'][:2])<O24+[15,8])or not all(np.array(s['hi'][:2])>O24-[15,8]):continue
    if 'file'not in s:continue
    d=np.load(BASE0/s['file']);v=d['v'][d['f']].astype(float);ix=(v[:,:,:2].min(1)<O24+[15,8]).all(1)&(v[:,:,:2].max(1)>O24-[15,8]).all(1)
    if not ix.any():continue
    a=v[ix];b=d['i'][ix];print(i,s['key'],len(a),np.unique(b)[:6],flush=True);result.append((i,a,b))
 return result
if __name__=='__main__':
 items=getlist()
 print(F[0].keys())
 print('top',read(WD24/'routes.json.gz')[160]['x'][-4:])
 q=np.array([[-.4,v]for v in np.arange(-4,3,.2)])@basis+O24
 for i,t,m in items:
    tops=trun(triindex(t),q);print(i,tops.round(3))
