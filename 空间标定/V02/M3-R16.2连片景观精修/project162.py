from pathlib import Path
from hashlib import file_digest
import json,sys
ROOT=Path(__file__).resolve().parent
V02=ROOT.parent
R16=V02/"M3-R16北湖西岸岭南学院连续景观"
R152=V02/"M3-R15.2北湖岸线与草地精修"
R151=V02/"M3-R15.1北湖北门实景修正"
R15=V02/"M3-园北路北门滨江衔接R15"
R14=V02/"M3-松园湖样板R14"
R12=V02/"M3-松园湖实景深化R12"
R10=V02/"M3-松园湖精修R10"
BASE=R16/"北湖西侧岭南学院_西廊近景R16.1.blend"
BASE_HASH="4419c40c2df93408218d68a4ac0f6535a46a595bc8b27342f6d7983e532c9006"
OUT=ROOT/"北湖至松园湖_连片景观R16.2.blend"
WORK=ROOT/"工作"
VIS=ROOT/"预览"
CHECK=ROOT/"复核"
DATA=ROOT/"参数"
for f in (WORK,VIS,CHECK,DATA):f.mkdir(exist_ok=True,parents=True)
sys.path[:0]=[str(p) for p in (ROOT,R16,R152,R151,R10/"乔木",R12/"植被",R14/"植被",ROOT/"随包工具")]
def read(p):return json.loads(Path(p).read_text(encoding="utf-8-sig"))
def write(p,d):
    Path(p).write_text(json.dumps(d,indent=2,ensure_ascii=False,allow_nan=False,default=lambda a:a.tolist())+"\n",encoding="utf-8")
def digest(p):
    with Path(p).open("rb") as f:return file_digest(f,"sha256").hexdigest()
def key(o):return o.get("component_id") or o.name
