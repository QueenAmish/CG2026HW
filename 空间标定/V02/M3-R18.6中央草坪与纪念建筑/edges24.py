from routes24 import *
from rasterio.warp import transform
import zipfile,rasterio
SRC=ROOT24.parents[2]/'资料'
file=next(SRC.glob('*OSM*gz'))
zipdata=next(SRC.glob('*补充数据.zip'))
origin=np.array([734809.8384190148,2556389.1946327644])
def shapeosm():
 d=read(file)
 pts=[(q['id'],q['lon'],q['lat'])for q in d['elements']if q['type']=='node']
 xy=np.array(transform('EPSG:4326','EPSG:32649',*np.array(pts)[:,1:].T)).T-origin
 nodes={p[0]:pt for p,pt in zip(pts,xy)}
 for q in d['elements']:
    if q['type']!='way'or not q.get('tags') or not all(k in nodes for k in q['nodes']):continue
    p=[nodes[k]for k in q['nodes']]
    yield q,LineString(p)
if __name__=='__main__':
 from collections import Counter
 count=Counter()
 for q,p in shapeosm():
    if BOUND.covers(p):continue
    t=q['tags'];count.update([next((u for u in ['building','highway','landuse','leisure','natural','amenity']if u in t),'other')])
 print(count)
 with zipfile.ZipFile(zipdata)as z:
    for name in z.namelist():
        if not name.endswith('.tif'):continue
        with rasterio.MemoryFile(z.read(name))as m,m.open()as img:
            print(name,img.shape,img.crs,img.bounds,img.nodata,'valid',np.sum(img.read_masks(1)>0))
