"""Signed base and known-period field evidence for the R17 outdoor sports work."""

import gzip
from hashlib import file_digest
import json
from pathlib import Path


HERE=Path(__file__).resolve().parent
R17=HERE.parents[1]
V02=R17.parent
WORK=HERE/"工作"
LAND=R17/"装配"/"校园连续地表.blend"
SIGNED=R17/"实景精修"/"复核"/"现有地面材料审计.json"
FROZEN=V02/"M3-核心区步行接合R09"/"冻结空间索引.json"
TAGS=V02/"M3-全校园环境集成"/"全校园空间要素.json"
ORIGINAL_SLOT="全校 · 运动场"
DUMP=WORK/"实际运动场底图三角.npz"
INDEX=WORK/"实际运动场底图库索引.json"
SMALL=WORK/"全校运动场地原签名选件.blend"
PLAN=HERE/"逐场地几何与证据.json"
MODS=WORK/"运动场地拟合数据.json"
WHITE=HERE/"R17运动场地白模复核.blend"
PBR=HERE/"R17运动场地材质复核.blend"
PATCH=HERE/"运动场地设施与标线独立库.blend"
GROUP="R17 · 实景运动场地设施与标线"


def read(path):
    src=path.read_bytes()
    return json.loads(gzip.decompress(src) if path.suffix==".gz" else src)


def put(path,value):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(value,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf8")


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()
