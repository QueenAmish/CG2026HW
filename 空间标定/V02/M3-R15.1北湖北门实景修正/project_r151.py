"""Frozen inputs and output paths for the R15 landscape correction."""

from hashlib import file_digest
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
V02=ROOT.parent
R15=V02/"M3-园北路北门滨江衔接R15"
R12=V02/"M3-松园湖实景深化R12"
R09=V02/"M3-核心区步行接合R09"
BASE=R15/"松园湖至北门滨江_接续精修R15.blend"
BASE_SHA="3af7d105313ea2c261ca7ad50e7f70301dd70c687377f0475a578cb163327b34"
OUT=ROOT/"北湖和北门_实景绿化与铺装修订R15.1.blend"
WORK=ROOT/"工作"
CHECK=ROOT/"复核"
PREVIEW=ROOT/"预览"
ART=ROOT/"场地数据"
EXTENT=(-69.,420.,412.,754.)
ORIGIN=(734809.8384190148,2556389.1946327644)
HALL="local-frozen-land-display-contact-and-entry-transition"
PLAZA="R15/NORTH/PLAZA-BEARING-DECK"
LAKE="R15/CONTEXT/NORTH-LAKE"


def put_path(p):
    q=str(p)
    if q not in sys.path:
        sys.path.insert(0,q)


def digest(path):
    with Path(path).open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write(path,record):
    target=Path(path)
    target.parent.mkdir(exist_ok=True,parents=True)
    tmp=target.with_suffix(target.suffix+".tmp")
    tmp.write_text(json.dumps(record,indent=2,ensure_ascii=False,allow_nan=False,
                              default=lambda a:a.tolist())+"\n",encoding="utf-8")
    tmp.replace(target)
