"""Paths and source identities for the West Gate entry review."""

from hashlib import file_digest
import gzip
import json
from pathlib import Path


HERE=Path(__file__).resolve().parent
R17=HERE.parents[1]
V02=R17.parent
WORK=HERE/"工作"
BASE=R17/"装配"/"校园连续地表.blend"
SIGNED=R17/"复核"/"连续环境重开.json"
SCREEN=R17/"复核"/"门阶公共地表首轮汇总.json"
MODELS=V02/"全校高精度白模"/"批次23"
PARTS={"000102":"中大科技园一期","000113":"中大科技园二期"}
TILES={"CAMPUS/TERRAIN/-3/-2/0":"E-03 N-02 · 接地与绿地",
       "CAMPUS/TERRAIN/-3/-2/1":"E-03 N-02 · 地面道路与广场",
       "CAMPUS/TERRAIN/-4/-2/0":"E-04 N-02 · 接地与绿地"}
TARGET="CAMPUS/TERRAIN/-3/-2/0"
REGION=(-755.,-483.,-568.,-402.)
PICKS={"000102":["L1-metro-independent-down-flight","site-east-entry-steps-and-landing","site-metro-external-risers"],
       "000113":["SITE-INFERRED-GARAGE-RAMPS","SITE-ENTRANCES-RAMPS-AND-STAIRS"]}
RAW=WORK/"西门原签名小范围.blend"
NPZ=WORK/"西门保存件定位三角.npz"
INDEX=WORK/"西门实际读取清单.json"
PLAN=HERE/"西门入户显示方案.json"
CLIPS=WORK/"西门显示裁接.npz"
WHITE=HERE/"R17西门局部接地白模.blend"


def read(path):
    src=path.read_bytes()
    return json.loads(gzip.decompress(src) if path.suffix==".gz" else src)


def write(path,datum):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(datum,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf8")


def sha(path):
    with path.open("rb") as src:
        return file_digest(src,"sha256").hexdigest()


def archive(part):
    return MODELS/(part+"_"+PARTS[part])
