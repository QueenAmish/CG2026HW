from pathlib import Path
import json,sys,hashlib,csv,collections,re,os
D=Path(__file__).resolve().parent
R=D.parent/'M3-R18.7岭南路与北湖东岸/交付R18.9'
source=next((R/'连片分区').glob('05*.blend'))
BASE=D/'基线';OUT=D/'中轴草坪R19';QA=D/'复验';TMP=D/'工作'
for p in (BASE,OUT,QA,TMP):p.mkdir(exist_ok=True)
cut=D/'工作'/'选区.blend';local=BASE/'中轴草坪_切出原版.blend';final=OUT/'南校园_中央草坪R19.blend'
def dump(p,x):
 p=D/p
 p.write_text(json.dumps(x,ensure_ascii=False,indent=2,default=lambda v:v.tolist()),'utf8')
def read(p):return json.loads((D/p).read_text('utf-8-sig'))
def sha(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def pid(o):
 s=o.get('part_id','')
 m=re.fullmatch('SYSU-SC-DRAFT-PART-([0-9]{6})',str(s))
 return int(m[1]) if m else None
def key(o):return o.get('component_id')or o.name
def bounds(o):
 from mathutils import Vector
 pts=[o.matrix_world@Vector(p)for p in o.bound_box]
 return [f(p[i]for p in pts)for f in (min,max)for i in range(3)]
def intersects(b,a):return b[3]>=a[0]and b[4]>=a[1]and b[0]<=a[2]and b[1]<=a[3]
def contains(b,a):return a[0]<=b[0]and a[1]<=b[1]and a[2]>=b[3]and a[3]>=b[4]
def hit(b):return any(intersects(b,r)for r in regions)
def within(x,y):return any(a<=x<=c and b<=y<=d for a,b,c,d in regions)
core=(-96,-179,204,121)
inner=[3,4,5,14,43,67,80,91,96,98,115,129,139]
fringe=[7,81,89,124,135,136,288]
targets=set(inner+fringe)
# Keep a terrain apron at the outward foot of every facade crossing the selection.
regions=[core,(-19,114,57,154),(96,116,158,139),(139,32,285,184),(197,-27,222,49),(195,-98,225,-69),(86,-217,159,-168),(-103,-232,-13,-163),(-137,-117,-78,-84),(-174,-87,-86,-26),(-123,-43,-74,-9),(-100,41,-78,75)]
def openfile(p):
 import bpy
 bpy.ops.wm.open_mainfile(filepath=str(p),use_scripts=False,load_ui=False)
 bpy.context.view_layer.update()
 return bpy.context.scene
def save(p):
 import bpy
 assert D.resolve() in p.resolve().parents and not (p.exists()and p.stat().st_nlink>1)
 bpy.context.preferences.filepaths.save_version=0
 assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True,relative_remap=True)
def gc():
 import bpy
 bpy.data.orphans_purge(do_recursive=True)
 bpy.context.view_layer.update()
def note(*a):print('R19',*a,flush=True)
