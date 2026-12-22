"""Immutable L02 station and the receiving landscape and teaching building."""

import json
import gzip
from hashlib import file_digest
from pathlib import Path

HERE=Path(__file__).resolve().parent
R17=HERE.parents[1]
V02=R17.parent
WORK=HERE/"工作"
LAND=R17/"工作/精修/联合景观.blend"
BUILDING=R17/"实景精修/装配/实网格/000291.blend"
NEIGHBOR=R17/"实景精修/装配/实网格/000051.blend"
REGISTRY=R17/"实景精修/装配/构件定位/000291.json.gz"
EINDEX=R17/"工作/环境构件索引.json.gz"
POSE=R17/"工作/精修/站位初样/L02_廊下校色.json"
BANK=R17/"预审/一教坡面与压边.json.gz"
AS_IS=WORK/"一教 L02 原实景选件.blend"
TRI=WORK/"一教 L02 实际三角及索引.npz"
META=WORK/"一教 L02 实际三角索引.json"
PIX=HERE/"L02原站位像素射线.json"
SKETCH=HERE/"L02接边诊断与取舍.json"
ASSET=HERE/"一教西门收口独立增量.blend"
FINAL=HERE/"一教西门收口保存复核.blend"
RESULT=HERE/"一教西门收口独立复验.json"
APRON=HERE/"一教西阶外侧平坪拟合.json"
ROI=(115.,237.,151.,288.)
IDENTITY="R171/000291/L02"
GROUP="R17.1 · 一教 L02 西阶承托接边"


def read(file):
    b=file.read_bytes()
    return json.loads(gzip.decompress(b) if file.suffix==".gz" else b)


def write(file,data):
    file.parent.mkdir(exist_ok=True,parents=True)
    file.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")


def sha(file):
    with file.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def cid(obj):
    return obj.get("component_id") or obj.get("feature_id") or obj.get("stable_id") or obj.name
