from sites28 import *
from shapely.geometry import LineString,Point,Polygon,box
import shapely as sh
from patch27 import source
from interface22 import trun,triindex
from scipy.spatial import cKDTree
d=SR/'R17_Out_000278_000.npz'
shell=np.load(d);t=shell['t'].astype(float);mi=shell['mi'];mid=t.mean(1)
def edge(token):
 sel=(np.abs(t[:,:,2]-token).max(1)<.003)
 return sh.union_all(sh.polygons(t[sel,:,:2])).buffer(.0002,join_style='mitre').buffer(-.0002,join_style='mitre')
def info():
 for j in np.unique(mi):
    q=t[(mi==j)&(mid[:,1]<326)&(mid[:,0]>372)]
    if not len(q):continue
    pos=q.reshape(-1,3);lo=pos.min(0);hi=pos.max(0)
    if lo[2]>13.65:continue
    print(j,shell['slots'][j][-21:],len(q),lo.round(2),hi.round(2))
    z,n=np.unique(pos[:,2].round(3),return_counts=True);print('   ',[(round(float(a),3),int(b))for a,b in zip(z,n)if b>8][:8])
 mesh=source(73);idx=triindex(mesh)
 for h in [10.2,11.05,13.07,13.15,13.20,13.45,12.77,12.92]:
    g=edge(h)
    if g.is_empty:continue
    print(h,g.area,g.bounds)
if __name__=='__main__':info()
