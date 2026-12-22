"""Frozen source paths and the E07 shoreline reference."""

import gzip
from hashlib import file_digest
import json
from pathlib import Path


HERE=Path(__file__).resolve().parent
R17=HERE.parents[1]
V02=R17.parent
WORK=HERE/"工作"
LAND=R17/"装配"/"校园连续地表.blend"
SIGNED=R17/"复核"/"连续环境重开.json"
E07=R17/"预览"/"片区站位"/"E07_初检.json"
POSES=R17/"预审"/"接合后白模近查"/"east_lake_hill"/"回读.json"
R03=V02/"M3-园东湖岸实景03"
R03_GEOMETRY=V02/"M3-全校园环境集成"/"园东湖R03保存版提取.json.gz"
WATER_Z=16.060470581054688
REGION=(444.,-152.,626.,-14.)
SOURCE=WORK/"园东湖E07实际地表小范围.blend"
DATA=WORK/"园东湖地表实网格三角.npz"
INDEX=WORK/"园东湖地表实际原件.json"
DIAGNOSE=HERE/"E07原帧射线与材料诊断.json"
TARGET_GROUP="R17 · 园东湖东南岸局部接合"
PLAN=HERE/"园东湖岸线接合方案.json"
CLIP=WORK/"园东湖局部接合数据.npz"
WHITE=HERE/"R17园东湖岸接合白模.blend"
PBR=HERE/"R17园东湖岸接合材质.blend"


def read(path):
    src=path.read_bytes()
    return json.loads(gzip.decompress(src) if path.suffix==".gz" else src)


def write(path,data):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf8")


def sha(path):
    with path.open("rb") as source:
        return file_digest(source,"sha256").hexdigest()


def view():
    return read(POSES)["images"]["E07"]


def covers(lo,hi,scope=REGION):
    a,b,x,y=scope
    return lo[0]<x and hi[0]>a and lo[1]<y and hi[1]>b
