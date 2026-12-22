"""R12 uses the signed R11 package as its only geometry parent."""
import sys, json, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
R11=ROOT.parent/"M3-松园湖白模复核R11"
R10=ROOT.parent/"M3-松园湖精修R10"
BASE=R11/"松园湖_建筑与场地复核R11.blend"
PIN="5e0dcf37e5111f809549be6382dc8a084b479544c30c968790c48c679b48fa54"
FINAL=ROOT/"松园湖_实景深化R12.blend"
sys.path[:0]=[str(ROOT/p) for p in ("临湖","植被","路面")]+[str(R11),str(ROOT)]
def read(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def write(path,obj):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=1,default=lambda v:v.item()),encoding="utf8")
def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
