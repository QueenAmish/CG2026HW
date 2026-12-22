"""Signed N14 scene, building control frame, and delivery paths."""

import gzip
from hashlib import file_digest
import json
from pathlib import Path
from math import atan2,cos,sin

HERE=Path(__file__).resolve().parent
R17=HERE.parents[1]
V02=R17.parent
WORK=HERE/"工作"
SITE=R17/"实景精修/装配/南校园地表与景观.blend"
BUILDING=R17/"实景精修/装配/实网格/000289.blend"
REGISTRY=R17/"实景精修/装配/构件定位/000289.json.gz"
EINDEX=R17/"工作/环境构件索引.json.gz"
N14=R17/"工作/精修/站位初样/N14_实景初检.json"
PIXELS=R17/"实景精修/复核/N14人眼像素核对.json"
FILE=WORK/"二教西入口实际选件.blend"
TRI=WORK/"二教西入口三角网.npz"
INDEX=WORK/"二教西入口实际网格索引.json"
PLAN=HERE/"二教入口接好拟合.json"
WHITE=HERE/"二教入口接好白模复核.blend"
FINAL=HERE/"二教入口实景复核.blend"
ASSET=HERE/"二教西入口独立增量库.blend"
RECEIPT=HERE/"二教入口接合校验索引.json"
GROUP="R17.1 · 二教西入口局部承托与砖边"
PORTAL=(167.38,425.)
BEARING=atan2(-8.878,50.491)
LONG=(cos(BEARING),sin(BEARING))
SIDE=(-sin(BEARING),cos(BEARING))
ROI=(150.,433.,223.,479.)
SITE_SHA256="a81723d233c0c89d1470896c1d70e195664db3df131736f5d52bd5a995fae4b2"
BUILDING_SHA256="24ef5b059f06862c9d0b647b4bcb97e1ab55b07b5ac8155d5bf5c8180180d554"


def uv(x,y):
    dx,dy=x-PORTAL[0],y-PORTAL[1]
    return dx*LONG[0]+dy*LONG[1],dx*SIDE[0]+dy*SIDE[1]


def xy(u,v):
    return PORTAL[0]+u*LONG[0]+v*SIDE[0],PORTAL[1]+u*LONG[1]+v*SIDE[1]


def read(path):
    b=path.read_bytes()
    return json.loads(gzip.decompress(b) if path.suffix==".gz" else b)


def write(path,data):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf8")


def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def cid(obj):
    return obj.get("component_id") or obj.get("feature_id") or obj.get("stable_id") or obj.name
