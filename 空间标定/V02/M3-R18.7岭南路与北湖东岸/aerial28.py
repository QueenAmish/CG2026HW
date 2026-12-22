"""Query a minimal co-registered set of public World Imagery tiles for workstation-only inspection."""
from sites28 import *
import pyproj,requests
from concurrent.futures import ThreadPoolExecutor
base=read(next(V.parent.glob('V01/*_V01.json')))['origin']
project=pyproj.Transformer.from_crs(32649,3857,always_xy=True)
def tiles(p,z=19):
 x,y=project.transform(p[:,0]+base['easting_m'],p[:,1]+base['northing_m'])
 return np.c_[x,-y]*2**z/40075016.68557849+2**(z-1)
def get(t):
 x,y,z=map(int,t)
 url=f'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'
 p=REF/f'取证_{z}_{y}_{x}.jpg'
 try:
    if not p.exists():
        r=requests.get(url,timeout=10)
        if r.status_code==200 and r.content[:3]==b'\xff\xd8\xff':p.write_bytes(r.content)
        else:print('unavailable',r.status_code,p.name);return
    print(p.name,p.stat().st_size)
    return dict(file=p.name,source=url,scope='local_only',sha=digest(p),x=x,y=y,zoom=z)
 except Exception as err:print(type(err).__name__)
def run():
 out=[]
 for label,roi in [('英东南',[[449,-290],[541,-231]]),('春晖园',[[411,248],[489,302]])]:
    xy=tiles(np.array(roi));print(label,xy)
    X,Y=np.floor(xy.min(0)).astype(int);xx,yy=np.floor(xy.max(0)).astype(int)
    jobs=[(x,y,19)for y in range(Y,yy+1)for x in range(X,xx+1)]
    with ThreadPoolExecutor(3)as ex:out.extend([t for t in ex.map(get,jobs)if t])
 write(TALK/'影像图幅.json',out)
if __name__=='__main__':run()
