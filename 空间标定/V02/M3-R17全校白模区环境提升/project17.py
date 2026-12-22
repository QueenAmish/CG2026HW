"""R17. All work is in this version's output tree. GIS and signed scenes are immutable."""
from pathlib import Path
from hashlib import file_digest
import json,sys,gzip
ROOT=Path(__file__).resolve().parent
V02=ROOT.parent
R09=V02/"M3-核心区步行接合R09"
R08=V02/"M3.1-全校园地形验收"
R16=V02/"M3-R16.2连片景观精修"
HIGH=V02/"全校高精度白模"
SCOPE=ROOT/'台账'
QA=ROOT/'复核';WORK=ROOT/'工作';PRE=ROOT/'预审';VIS=ROOT/'预览'
BASE=R09/'中山大学南校园_全校园环境R09.blend'
BASE_SHA='ee5da2e3c856a352941a8fb85f146f6985798cca50dc60814dff9df57b327338'
FINE=R16/'北湖至松园湖_连片景观R16.2.blend'
FINE_SHA='bf59b00cd6ad430a111b0ae0a7e1ab3e55459ae48899485031714e96248624e0'
TIN=R09/'接地网格/精修后连续地表.npz'
LEDGER=HIGH/'全校建筑推进台账.json';INDEX=R09/'建筑装配清单.json'
SITE=WORK/'R09环境原件抽取.blend'
OUT=ROOT/"中山大学南校园_全图白模区R17.blend"
BLENDER=Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
sys.path[:0]=[str(p) for p in (ROOT,ROOT/'道路',ROOT/'园林',ROOT/'建筑')]
def digest(p):
    with Path(p).open("rb") as f:return file_digest(f,"sha256").hexdigest()
def read(p):
    p=Path(p)
    return json.loads(gzip.decompress(p.read_bytes()).decode('utf-8-sig') if p.suffix=='.gz' else p.read_text('utf-8-sig'))
def write(p,obj):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    text=json.dumps(obj,indent=2 if p.suffix!='.gz' else None,ensure_ascii=False,allow_nan=False,default=lambda v:v.tolist() if hasattr(v,'tolist')else str(v))+'\n'
    if p.suffix=='.gz':p.write_bytes(gzip.compress(text.encode('utf8'),compresslevel=6,mtime=0))
    else:p.write_text(text,'utf8')
def code(o):return str(o.get("part_id",""))[-6:]
def cid(o):return o.get("component_id") or o.get("feature_id") or o.name
