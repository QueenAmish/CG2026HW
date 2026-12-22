"""Signed 609 restaurant shore sources and V01 frontage frame."""

import gzip
from hashlib import file_digest
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
R17=HERE.parents[1]
V02=R17.parent
WORK=HERE/"工作"
LAND=R17/"工作/精修/联合景观.blend"
ASSEMBLY=R17/"工作/精修/根土和花境.blend"
BUILDING=R17/"实景精修/装配/实网格/000218.blend"
LOOKUP=R17/"实景精修/装配/构件定位/000218.json.gz"
AUDIT=R17/"建筑/康乐园餐厅实景核准/签名外观与湖脚回读.json"
EINDEX=R17/"工作/环境构件索引.json.gz"
POSE=R17/"工作/精修/站位初样/W08_二次接边.json"
TREES=R17/"园林/西区餐厅林缘/609临湖两处阔叶冠定位.json"
PLANTS=R17/"园林/西区餐厅林缘/餐厅林缘种植定位.json"
FROZEN=V02/"M3-核心区步行接合R09/冻结空间索引.json"
PRIMARY=WORK/"609原湖脚地表选件.blend"
GARDEN=WORK/"609带林缘原地表选件.blend"
DATA=WORK/"609原湖脚实面.npz"
TABLE=WORK/"609原湖脚实面索引.json"
DIAG=HERE/"609湖脚真实断面诊断.json"
PLAN=HERE/"609湖脚局部裁接控制.json"
MASK=HERE/"609岸体变更与草皮避让.geojson"
RECEIPT=HERE/"609湖脚保存重开复核.json"
GROUND_ID="CAMPUS/TERRAIN/-2/-2/0"
PATCH_ID="R171/609/WESTLAKE/FRONTAGE-WATER"
GROUP="R17.1 · 609康乐园餐厅实景湖脚"
ROI=(-549.,-433.,-420.,-305.)
ORIGIN=(-450.9128579800017,-421.42935415543616)
ALONG=(.9218371786621296,.387577367807055)
LAKE=(-.387577367807055,.9218371786621296)
OLD_SHA="9b0938ad72c2a17e7d8c4759c51797bfb64080ed09583250b3bf1f98d1196251"
NEW_SHA="d527e5fc7c6ad5badf0b9425bb38038511dc48e1270eb381981570f778431174"
BUILDING_SHA="373ef41bb5ee107f469c379c0fb8936d439cc3c5c5217abe5a07e07625d6f205"


def read(file):
    raw=file.read_bytes()
    return json.loads(gzip.decompress(raw) if file.suffix==".gz" else raw)


def write(file,value):
    file.parent.mkdir(parents=True,exist_ok=True)
    file.write_text(json.dumps(value,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf8")


def sha(file):
    with file.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def cid(obj):
    return obj.get("component_id") or obj.get("feature_id") or obj.get("stable_id") or obj.name


def xy(u,v):
    return ORIGIN[0]+ALONG[0]*u+LAKE[0]*v,ORIGIN[1]+ALONG[1]*u+LAKE[1]*v


def uv(x,y):
    a,b=x-ORIGIN[0],y-ORIGIN[1]
    return a*ALONG[0]+b*ALONG[1],a*LAKE[0]+b*LAKE[1]
