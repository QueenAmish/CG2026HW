"""V01 coordinates and signed inputs for the R17.1 road detail pass."""

from hashlib import file_digest
import gzip
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
R17=HERE.parents[1]
V02=R17.parent
WORK=HERE/"工作"
SOURCE=R17/"实景精修/装配/南校园地表与景观.blend"
FROZEN=V02/"M3-核心区步行接合R09/冻结空间索引.json"
EINDEX=R17/"工作/环境构件索引.json.gz"
FOOTING=R17/"实景精修/公共设施/现场落位.json"
SCOUT=WORK/"校道取样框与候选.json"
TERRAIN=WORK/"实际场地三角与材料.npz"
SIGNATURE=WORK/"实际场地三角索引.json"
SMALL=WORK/"四路真实选件.blend"
DETAIL=HERE/"校道局部增量.blend"
WHITE=HERE/"校道近景白模复核.blend"
FINISH=HERE/"校道近景材质复核.blend"
GROUP="R17.1 · 四路与支口实景细部"
RECEIPT=HERE/"校道增量校验索引.json"
PLAN=HERE/"校道路缘实网拟合.json"
AVOID=HERE/"校道硬边与局部退让.geojson"
BASELINE="a81723d233c0c89d1470896c1d70e195664db3df131736f5d52bd5a995fae4b2"


def read(path):
    data=path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix==".gz" else data)


def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")


def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def cid(obj):
    return obj.get("component_id") or obj.get("feature_id") or obj.get("stable_id") or obj.name
