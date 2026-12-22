from pathlib import Path
import sys,hashlib,json
ROOT=Path(__file__).resolve().parent
PRIOR=ROOT.parent/"M3-松园湖实景深化R12"
R11=ROOT.parent/"M3-松园湖白模复核R11"
sys.path[:0]=[str(PRIOR),str(PRIOR/"植被"),str(ROOT)]
SOURCE=PRIOR/"松园湖_实景深化R12.blend"
FINAL=ROOT/"松园湖_短草与林下R13.blend"
PIN="74ad04c194d4d168bfb390a3757480ac6633e43d317de87e248c2989f96e4e8a"
SOIL={0,10,13,19,31,42,46,52,71,99,120,130,142}
def load(path):return json.loads(path.read_text(encoding="utf-8-sig"))
def save(path,value):path.write_text(json.dumps(value,ensure_ascii=False,allow_nan=False,indent=1,default=lambda o:o.item()),encoding="utf8")
def digest(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
