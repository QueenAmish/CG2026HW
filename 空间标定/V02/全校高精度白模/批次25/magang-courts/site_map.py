"""Save a read-only spatial subset of audited R17 ground, to sample from Blender."""
import json,sys,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from shapely.geometry import shape,Polygon,box
import shapely as sh
R=Path(__file__).resolve().parents[3]/'M3-R17全校白模区环境提升'
work=Path(__file__).resolve().parent
sys.path.insert(0,str(R));sys.argv+=['current']
import floor_after171 as t
def read(d):return json.loads(d.read_text(encoding='utf8'))
def site():
 t.set_mode(False)
 g=t.Ground([[302,180],[451,286]])
 keys=t.probe.INDEXED['objects']
 roads=np.array(['支路' in keys[i]['slots'][j]for i,j in zip(g.obj,g.mat)])
 np.savez_compressed(work/'context.npz',tri=g.xyz.astype('f'),road=roads,face=g.face,obj=g.obj)
 m=read(R/'全图推进/体量与公共面接合/198体量保存网格.json')
 ids=[53,54,55,56,57,58,87,112,82,100,46]
 n={str(int(v['part_id'][-3:])):v for v in m['objects']if int(v['part_id'][-3:])in ids}
 print(n.keys())
 geo=read(R/'实景精修/台账/全校部件XY.json')['features']
 cut={str(int(x['properties']['part_id'][-3:])):x['geometry']for x in geo if int(x['properties']['part_id'][-3:])in ids+[278,290]}
 out={'source_sha256':m['source_sha256'],'display_indices':{int(k):keys[k] for k in set(g.obj)},'massing':n,'footprints':cut}
 (work/'context.json').write_text(json.dumps(out,ensure_ascii=False),encoding='utf8')
 def pt(x,y):return ((x-302)*10,(286-y)*10)
 viz=Image.new('RGB',(1490,1060),'#eff0ed')
 draw=ImageDraw.Draw(viz)
 font=ImageFont.truetype('arialbd.ttf',16)
 for i in np.argsort(roads):
  p=g.xyz[i]
  if roads[i]:c='#bfd6e5'
  else:
   z=float(p[:,2].mean())
   c=(max(90,min(235,int(232-(18-z)*8))),max(110,min(237,int(240-(18-z)*5))),min(222,199))
  draw.polygon([pt(*xy[:2])for xy in p],fill=c)
 for i,fc in cut.items():
  geom=shape(fc);clr='#b35229' if 53<=int(i)<=58 else '#475055'
  draw.line([pt(*xy[:2])for xy in geom.exterior.coords],fill=clr,width=3)
  draw.text(pt(*geom.centroid.coords[0]),i,fill=clr,font=font,anchor='mm')
  for q in geom.exterior.coords[:-1]:draw.text(pt(*q),f'{g.sample([q])[0][0]:.2f}',font=font,fill='#313a35',anchor='mm',stroke_fill='white',stroke_width=1)
  p0,p1,p2,p3=geom.exterior.coords[:4]
  if not 53<=int(i)<=58:continue
  print(i)
  o=np.array(geom.centroid.coords[0]);a=np.subtract(p2,p1);a=a/np.linalg.norm(a);b=np.array([-a[1],a[0]])
  for y in [10,8,6,0,-6,-8,-10]:
   q=[o+x*a+y*b for x in [-11,-8,-4,0,4,8,11]]
   h,ind=g.sample(q);print(y,' '.join(f'{z:.2f}'+('*'if roads[k]else '')for z,k in zip(h,ind)))
 for v in range(310,450,10):draw.text(pt(v,283),str(v),font=font,fill='#424b44')
 for v in range(190,280,10):draw.text(pt(304,v),str(v),font=font,fill='#424b44')
 viz.save(work/'V01复核.png')
if __name__=='__main__':site()
