"""Fixed workspace paths for the bounded R17 Songyuan Lake restoration."""

import gzip
from hashlib import file_digest
import json
from pathlib import Path


HERE=Path(__file__).resolve().parent
R17=HERE.parents[1]
V02=R17.parent
R09=V02/"M3-核心区步行接合R09"
R10=V02/"M3-松园湖精修R10"
R11=V02/"M3-松园湖白模复核R11"
R12=V02/"M3-松园湖实景深化R12"
R14=V02/"M3-松园湖样板R14"
R162=V02/"M3-R16.2连片景观精修"
WORK=HERE/"工作"
WHITE_BASE=R17/"预审"/"北湖接合白模.blend"
R2_BASE=R17/"园林"/"北湖标志群落"/"北湖标志群落_园林环境R2.blend"
R3_BASE=R17/"园林"/"北湖标志群落"/"北湖标志群落_园林环境R3.blend"
R09_BASE=R17/"工作"/"R09环境原件抽取.blend"
R11_SCENE=R11/"松园湖_建筑与场地复核R11.blend"
R12_SCENE=R12/"松园湖_实景深化R12.blend"
R14_SCENE=R14/"松园湖_道路与植被样板R14.blend"
R162_ADD=R162/"北湖岸坡与两区收边_白模补件.blend"
CATALOGUE=HERE/"旧版松园湖与R17候选件.json"
WHITE_LIB=HERE/"R17松园湖接回白模.blend"
PBR_LIB=HERE/"R17松园湖接回材质.blend"
COLLECTION="R17 · 松园湖及松涛园广场接回"
PARTS={"000287":"386 善思堂","000274":"同舟轩·校友之家","000278":"359 松涛园","000277":"369 新体育馆"}
WATER_Z=8.63832
# Bounds used for discovery. Final polygons are recovered from actual donors and references.
BOUNDS=(176.,316.,477.,434.)
LAKE=(231.,320.,330.,404.)
PLAZA=(365.,351.,474.,410.)


def read(path):
    content=path.read_bytes()
    return json.loads(gzip.decompress(content) if path.suffix==".gz" else content)


def write(path,content):
    path.parent.mkdir(exist_ok=True,parents=True)
    data=(json.dumps(content,indent=None if path.suffix==".gz" else 2,ensure_ascii=False,allow_nan=False)+"\n").encode("utf-8")
    path.write_bytes(gzip.compress(data,compresslevel=6,mtime=0) if path.suffix==".gz" else data)


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def overlaps(lo,hi,rect=BOUNDS):
    x,y,u,v=rect
    return lo[0]<u and hi[0]>x and lo[1]<v and hi[1]>y
