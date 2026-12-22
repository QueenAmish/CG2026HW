"""The R16 tree data contract shared by the field planner and Blender."""

from hashlib import file_digest
import json
from pathlib import Path


HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
V02=ROOT.parent
R09=V02/"M3-核心区步行接合R09"
R151=V02/"M3-R15.1北湖北门实景修正"
R152=V02/"M3-R15.2北湖岸线与草地精修"
WORK=ROOT/"工作"
SUPPORT=WORK/"衔接支承.npz"
SUPPORT_INDEX=WORK/"衔接支承索引.json"
GRADED=WORK/"衔接地形白模.blend"
GUARD=ROOT/"道路/路网与树根避让.geojson"
SURVEY=HERE/"R16园林实景参考分区.geojson"
OLD_IN_SCENE=WORK/"旧树和标记.json"
FROZEN=R09/"冻结空间索引.json"
PLACEMENT=HERE/"乔木根位与冠幅R16.json"
CLEARANCE=HERE/"乔木净空查询R16.npz"
REVISION="R16-TREES-2026-12-12-01"
PREFIX="R16/TREES/"
ENTITY="R16-LINGNAN-LANDSCAPE"
ORIGIN=(734809.8384190148,2556389.1946327644)
LAMPS=[(57.65,433.45),(60.2,446.8)]
LAMP_RADIUS=1.8
VIEW_GUIDES={
    "B02":((106.0,365.8,13.95),(72.2,371.5,16.9),1.45),
    "B03":((119.2,459.66,10.0),(87.6,466.4,14.62),1.7),
    "B04":((137.59,441.60,12.2),(129.6,399.95,16.52),1.75),
    "B05":((110.46,317.53,15.95),(124.,387.,19.7),2.35),
    "B06":((97.0,417.0,11.25),(49.0,427.13,11.43),1.4),
    "B07":((62.2,425.1,11.2),(31.,430.,13.92),1.75),
    "B11":((126.9,343.7,15.86),(112.86,333.81,14.4),1.65),
    "B14":((267.,243.,245.),(54.,419.,11.),0.),
}


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def digest(path):
    with Path(path).open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def write(path,data):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    tmp.replace(path)
