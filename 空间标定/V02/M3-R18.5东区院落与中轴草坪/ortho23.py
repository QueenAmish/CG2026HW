from base23 import *
from rasterio.warp import transform
from ortho_reference import tile_bounds,ORIGIN
import requests, concurrent.futures,collections
from PIL import Image
repo=WORK/'现场核查';repo.mkdir(exist_ok=True)
def location(x,y,i,j):
 a,b,c,d=tile_bounds(19,x,y)
 xx,yy=transform('EPSG:3857','EPSG:32649',[a+(c-a)*i/256.],[d+(b-d)*j/256.])
 return [xx[0]-ORIGIN[0],yy[0]-ORIGIN[1]]
def lookup(args):
 x,y=args;p=repo/f't{x}_{y}.jpg'
 url='https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/19/%d/%d'%(y,x)
 if not p.exists():
    try:
        r=requests.get(url,timeout=12);r.raise_for_status()
        if not r.content.startswith(b'\xff\xd8'):return None
        p.write_bytes(r.content)
    except Exception as e: print(x,y,str(e)[:28],flush=True);return None
 return dict(x=x,y=y,url=url,hash=digest(p),nw=location(x,y,0,0),se=location(x,y,256,256))
if __name__=='__main__':
 pts=[(x,y)for x in (427146,427147)for y in range(227549,227552)]+[(x,y)for x in (427138,427139)for y in (227553,227554)]+[(427141,227550),(427140,227550)]
 with concurrent.futures.ThreadPoolExecutor(3)as p:rows=list(p.map(lookup,pts))
 print('downloaded',sum(bool(r)for r in rows),flush=True)
 write(WORK/'imagery.json',[q for q in rows if q])
