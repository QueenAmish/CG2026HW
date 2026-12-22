from pathlib import Path
import sys,os,shutil,collections,math,json,re,numpy as np,csv
HOME=Path(__file__).resolve().parent
BASE=HOME.parent/'M3-R18校园实景合版'
sys.path.insert(0,str(BASE))
from base18 import *
OLD=DST
OUT19=HOME/'交付'
DATA=HOME/'工作'
QA19=OUT19/'复核'
VIEW=OUT19/'检查图'
AT=OUT19/'装配/纹理与法线.blend'
MASS='装配/原位体量与屋面.blend'
CAMPUS=OUT19/'南校园_存量建筑饰面R18.1.blend'
CODES=read(CHECK/'预审.json')['active_parts']
MARK=read(TAGS/'建筑索引R172.json')
NAMES={r[0]:r[1]for r in MARK}
SOURCE={r['部件尾号']:r for r in csv.DictReader((ROOT/'建筑/逐栋材质与维护.tsv').open(encoding='utf-8-sig'),delimiter='\t')}
FOOT={f['properties']['part_id'][-6:]:np.array(f['geometry']['coordinates'][0])for f in read(TAGS/'全校部件XY.json')['features']}
BFILES=sorted(f for f in FILES if '实网格' in f or '新增入图库' in f)
assert len(BFILES)==116
def save19(p):
 import bpy
 assert p.resolve().is_relative_to(HOME)
 bpy.context.preferences.filepaths.save_version=0
 assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True,relative_remap=False)
def comp(c):return c if len(c)==6 else c.zfill(6)
def xyz(o):
 a=np.empty((len(o.data.vertices),3),'f');o.data.vertices.foreach_get('co',a.ravel())
 return a@np.array(o.matrix_world)[:3,:3].T+np.array(o.matrix_world)[:3,3]
def colorstr(rgb):return ''.join('%02x'%int(round(min(1.,max(0.,x))**(1/2.2)*255))for x in rgb[:3])
def colarr(s):return tuple((v/255)**2.2 for v in bytes.fromhex(s.lstrip('#')))+(1.,)
def file_for(k):return next(f for f in BFILES if Path(f).stem==k)
def baseframe(k):
 v=FOOT[k];edges=np.diff(v[:,:2],axis=0);a=max(edges,key=lambda e:np.linalg.norm(e))
 ang=(float(np.arctan2(a[1],a[0]))+math.pi*.25)%(math.pi*.5)-math.pi*.25
 return v.mean(0),ang
