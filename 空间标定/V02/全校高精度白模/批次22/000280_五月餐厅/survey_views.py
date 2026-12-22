
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from pyproj import Transformer
import json, math, gzip

here = Path(__file__).parent
pr = here/'private'
project = here.resolve().parents[4]
data_path = project/'空间标定/V02/全校高精度白模/批次22/000280_五月餐厅/campus_input.json'
c = json.loads(data_path.read_text(encoding='utf-8'))
origin = c['coordinates']['origin_v01']
unproject = Transformer.from_crs(32649, 4326, always_xy=True).transform
poly = c['frozen_plan']['coordinates'][0]
font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 20)
small = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 15)

def w2p(x,y,z):
    lon, lat=unproject(x+origin['easting_m'],y+origin['northing_m'])
    return (lon+180)/360*2**z*256, (1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*2**z*256

def plot(tag,zoom,ext,box,scale,show=True):
    xb,yb,xe,ye=box
    out=Image.new('RGB',(round((xe-xb)*scale),round((ye-yb)*scale)),(71,72,74))
    for i in range(int(xb//256),int(xe//256)+1):
        for j in range(int(yb//256),int(ye//256)+1):
            p=pr/f'{tag}-{zoom}-{i}-{j}.{ext}'
            if not p.exists(): continue
            im=Image.open(p).convert('RGB').resize((256*scale,256*scale),Image.Resampling.LANCZOS)
            out.paste(im,(round((i*256-xb)*scale),round((j*256-yb)*scale)))
    out.save(pr/f'{tag}-{zoom}-ortho.png')
    if not show: return
    d=ImageDraw.Draw(out,'RGBA')
    def to_img(x,y):
        xx,yy=w2p(x,y,zoom)
        return (xx-xb)*scale,(yy-yb)*scale
    def ring(seq,col):
        d.line([to_img(*p) for p in seq],fill=col,width=3,joint='curve')
    colors={'000062': '#9BE2FF','000279': '#9BE2FF','000031':'#ffffff','000073':'#ffffff'}
    for a in c['nearby_buildings']:
        for r in a['shape']['coordinates']: ring(r,colors[a['part_id'][-6:]])
    for a in c['nearby_roads']:
        ring(a['geometry_local']['coordinates'],'#FDD076')
    ring(poly,'#ff4153')
    for i,p in enumerate(poly[:-1]):
        x,y=to_img(*p)
        d.ellipse((x-5,y-5,x+5,y+5),fill='#FF4153')
        d.text((x+6,y+3),chr(65+i),font=font,fill='white',stroke_width=2,stroke_fill='#18202a')
    for x,y,s,col in ((677,2,'109 冻结轮廓','#9BE2FF'),(659,-32,'校道','#FDD076'),(695,-36,'107 / 000280','#ff4153')):
        xx,yy=to_img(x,y)
        d.text((xx,yy),s,font=font,fill=col,stroke_width=2,stroke_fill='#171c23')
    d.rectangle((10,10,350,61),fill=(12,21,36,218))
    d.text((20,16),f'V01 冻结轮廓 / {tag} z{zoom} / 北向上',font=small,fill='white')
    d.text((20,36),'屋影和墙线存在视差。内部核读。',font=small,fill='white')
    out.save(pr/f'{tag}-{zoom}-overlay.png')

for tag,zoom,scale in [('google',21,2),('esri',19,4)]:
    pa=w2p(652,24,zoom); pb=w2p(732,-61,zoom)
    plot(tag,zoom,'jpg',(pa[0],pa[1],pb[0],pb[1]),scale)

m=Image.open(pr/'sysu_exam_map-1.png').convert('RGB')
m.thumbnail((1350,1350),Image.Resampling.LANCZOS)
m.save(pr/'sysu_exam_map-overview.png')
a,h=poly[0],poly[7]
ux,uy=((h[i]-a[i])/math.dist(a,h) for i in (0,1))
def local(p):
    dx,dy=(p[i]-a[i] for i in (0,1))
    return ux*dx+uy*dy,-uy*dx+ux*dy
def world(p):
    x,y=p
    return a[0]+ux*x-uy*y,a[1]+uy*x+ux*y
with gzip.open(data_path.parent/'terrain_input.json.gz','rt',encoding='utf-8') as f:
    terr=json.load(f)
def height(p):
    px,py=p
    for face in terr['faces']:
        for i in range(1,len(face)-1):
            (x1,y1,z1),(x2,y2,z2),(x3,y3,z3)=(terr['vertices'][j] for j in [face[0],face[i],face[i+1]])
            det=(y2-y3)*(x1-x3)+(x3-x2)*(y1-y3)
            if abs(det)<1e-9: continue
            p1=((y2-y3)*(px-x3)+(x3-x2)*(py-y3))/det
            p2=((y3-y1)*(px-x3)+(x1-x3)*(py-y3))/det
            p3=1-p1-p2
            if min(p1,p2,p3)>=-1e-8:
                return z1*p1+z2*p2+z3*p3
    return None
for i,p in enumerate(poly[:-1]):
    print(chr(65+i),tuple(round(x,4) for x in p),tuple(round(x,4) for x in local(p)),round(math.dist(p,poly[i+1]),3),round(height(p),3))
print('origin/angle',a,math.degrees(math.atan2(uy,ux)))
for p in [(-6,-5),(-9,-5),(-6,-12),(3,-16),(13,-16),(22,-16),(39,-25),(47,-5),(19,0),(19,1.5),(26,-9.5)]:
    print(p,tuple(round(x,4) for x in world(p)),round(height(world(p)),3))

