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
 g=t.Ground([[285,169],[477,319]])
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

if __name__=="__main__":site()
