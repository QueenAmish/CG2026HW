"""本地取证的同点叠图。临时航片不进入交付包。"""
import json,io,hashlib,math,sys,zipfile
from pathlib import Path
from urllib.request import urlopen
import pyproj
from PIL import Image,ImageDraw,ImageFont
from shapely.geometry import shape
from concurrent.futures import ThreadPoolExecutor
r=Path('../../../M3-R17全校白模区环境提升')
f=json.loads((r/'实景精修/台账/全校部件XY.json').read_text(encoding='utf8'))['features']
T=pyproj.Transformer.from_crs(32649,3857,always_xy=True)
z=int(sys.argv[1]);srv=sys.argv[2]
def pixel(x,y):
    X,Y=T.transform(734809.8384190148+x,2556389.1946327644+y)
    return (X/20037508.342789+1)*2**(z+7),(1-Y/20037508.342789)*2**(z+7)
left,top=[int(v//256) for v in pixel(300,282)]
right,bottom=[int(v//256+1)for v in pixel(461,178)]
canvas=Image.new('RGB',((right-left)*256,(bottom-top)*256))
record={}
work=Path('private')
work.mkdir(exist_ok=True)
def tile(item):
    x,y=item
    url=f'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}' if srv=='esri' else f'https://mt1.google.com/vt/lyrs=s&x={x}&y={y}&z={z}'
    p=work/f'{srv}_{z}_{y}_{x}.jpg'
    try:
        if not p.is_file():
            ds=urlopen(url,timeout=12).read()
            test=Image.open(io.BytesIO(ds));test.load()
            p.write_bytes(ds)
        record[p.name]=[url,hashlib.sha256(p.read_bytes()).hexdigest()]
        canvas.paste(Image.open(p),((x-left)*256,(y-top)*256))
    except Exception as ex:print(item,ex)
with ThreadPoolExecutor(max_workers=2)as worker:list(worker.map(tile,[(x,y)for x in range(left,right)for y in range(top,bottom)]))
Path(f'{srv}{z}.json').write_text(json.dumps(record,ensure_ascii=False,indent=1,sort_keys=True),encoding='utf8')
canvas.save(work/f'{srv}{z}.jpg',quality=94)
scale={19:2,20:1,21:1}[z]
canvas=canvas.resize(tuple(x*scale for x in canvas.size),Image.Resampling.BICUBIC)
def pt(x,y):
    X,Y=pixel(x,y)
    return (X-left*256)*scale,(Y-top*256)*scale
draw=ImageDraw.Draw(canvas)
font=ImageFont.truetype('arialbd.ttf',18)
for a in f:
    g=shape(a['geometry']);b=a['properties']['part_id'][-3:]
    if not (260<g.centroid.x<540 and 100<g.centroid.y<360):continue
    c='#ffe200' if 53<=int(b)<=58 else '#41dfff'
    for p in (g.geoms if hasattr(g,'geoms')else [g]):draw.line([pt(*xy)for xy in p.exterior.coords],c,width=2)
    draw.text(pt(*g.centroid.coords[0]),b,c,font,stroke_width=2,stroke_fill='black',anchor='mm')
canvas.save(work/f'{srv}{z}_fit.jpg',quality=96)
print(canvas.size)
