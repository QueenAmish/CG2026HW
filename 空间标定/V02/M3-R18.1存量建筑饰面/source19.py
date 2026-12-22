from scope19 import *
import requests,io,hashlib,concurrent.futures as cf,time
from PIL import Image
CAT=read(D/'textures.json')
KEYS={'facade':'concrete_tile_facade','granite':'granite_tile','trowel':'granular_concrete','deck':'concrete_floor_worn_001','linen':'denim_fabric_03','varnish':'wood_table_001','plaster':'grey_plaster','tile':'grey_roof_tiles','render':'white_stucco_02','softstone':'concrete_wall_001','clay':'red_brick_03','strips':'brick_wall_11','glaze':'clay_plaster','ceramic':'white_plaster_02','gum':'smooth_concrete_floor','aggregate':'clean_asphalt'}
DIR=DATA/'scans';DIR.mkdir(exist_ok=True)
def fetch(u):
 for j in range(3):
    try:
        r=requests.get(u,headers={'User-Agent':'SYSU-student-render-lab/1.0'},timeout=17);r.raise_for_status();return r
    except Exception:
        if j==2:raise
        time.sleep(.8)
def obtain(k):
 s=KEYS[k];p=DIR/(k+'.json')
 if p.exists():return read(p)
 d=CAT[s]
 prev=E/'扫描'/(s+'.json')
 if prev.exists():
    rec=read(prev)
    for w in rec['maps'].values():
        shutil.copyfile(prev.parent/w['file'],DIR/w['file'])
 else:
    a=fetch('https://api.polyhaven.com/files/'+s).json()
    rec=dict(slug=s,page='https://polyhaven.com/a/'+s,authors=d['authors'],license='https://polyhaven.com/license',size_mm=d['dimensions'],maps={})
    for t in ('Diffuse','Rough','Displacement','nor_gl'):
        if t not in a:continue
        fmt=a[t]['2k'if (k in ('tile','deck','facade','varnish','granite')and t in ('Diffuse','nor_gl'))else'1k']['jpg']
        out=DIR/(s+'-'+t+'.jpg')
        b=fetch(fmt['url']).content
        assert hashlib.md5(b).hexdigest()==fmt['md5']
        out.write_bytes(b)
        data=np.asarray(Image.open(io.BytesIO(b)).convert('RGB'),dtype='f')/255
        if t=='Diffuse':data=np.where(data<.04045,data/12.92,((data+.055)/1.055)**2.4)
        rec['maps'][t]=dict(file=out.name,url=fmt['url'],sha256=digest(out),mean=data.mean((0,1),dtype=float).round(6))
 print(k,list(rec['maps']),flush=True)
 write(p,rec);return rec
if __name__=='__main__':
 with cf.ThreadPoolExecutor(4)as pool:
    rows=dict(zip(KEYS,pool.map(obtain,KEYS)))
 write(QA19/'扫描清单R181.json',rows)
