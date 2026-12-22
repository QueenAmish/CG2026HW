from sites28 import *
from top20 import GIS
import shapely as sh
from shapely.geometry import shape,Polygon,box,LineString,Point
from scipy.spatial import cKDTree
from interface22 import triindex,trun
from functools import lru_cache
court=shape(next(r['geometry_local']for r in GIS['open_areas']if r['osm_id']=='way/658734217'))
a,b0,o,d=np.asarray(court.exterior.coords)[:4]
E=b0-o;E/=np.linalg.norm(E);N=np.array([-E[1],E[0]]);frame=np.stack([E,N])
def cartesian(p):return np.array(p)@frame+o
def indoor(p):return (np.array(p)-o)@frame.T
info=read(SR/'ballpark.json')
def raw(j):
 t=np.load(SR/info[j]['fname'])['t'].astype(float)
 t[:,:,:2]=indoor(t[:,:,:2]);return t
t=np.vstack([raw(j)for j,k in enumerate(info)if k['k'].startswith('CAMPUS/TERRAIN/') and k['k'].endswith('/3')])
data=triindex(t)
def h(p):return trun(data,np.array(p))
tiles=sh.union_all(sh.polygons(t[:,:,:2])).buffer(.0001).buffer(-.0001).intersection(Polygon(indoor(np.array(court.exterior.coords))))
allpieces=read(TEMP/'base.json.gz')['points']
positions=np.array([pt for item in allpieces if item['role']=='tree_point_instances'for pt in item['v']])
trunks=indoor(positions[:,:2])
rigs=np.vstack([raw(i)for i in [26,27,28,29]]).reshape(-1,3)
mark=raw(25).reshape(-1,3)
if __name__=='__main__':
 print('real',tiles.area,sh.to_wkt(tiles.simplify(.023),rounding_precision=2)[:465])
 print('gear',rigs.min(0),rigs.max(0),'lines',mark.min(0),mark.max(0))
 print('inside',np.round(trunks[sh.contains_xy(tiles,*trunks.T)],2)[:12])
 print('court',indoor(np.array(court.exterior.coords)).round(2))
