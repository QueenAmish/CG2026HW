"""Local V01 metre coordinates and immutable source for the R15.2 display scene."""
from hashlib import file_digest
from pathlib import Path
import json
import sys

ROOT=Path(__file__).resolve().parent
V02=ROOT.parent
R151=V02/"M3-R15.1北湖北门实景修正"
R15=V02/"M3-园北路北门滨江衔接R15"
R13=V02/"M3-松园湖短草R13"
R12=V02/"M3-松园湖实景深化R12"
R10=V02/"M3-松园湖精修R10"
R09=V02/"M3-核心区步行接合R09"
BASE=R151/"北湖和北门_实景绿化与铺装修订R15.1.blend"
BASE_SHA="88d7b2bc5d510277119c15954d2991a32fa436dabf6fa046db16be29f08b5d3e"
OUT=ROOT/"北湖岸线与草地_R15.2.blend"
DATA=ROOT/"场地数据"
CHECK=ROOT/"复核"
WORK=ROOT/"工作"
PREVIEW=ROOT/"预览"
ASSETS=ROOT/"材质"
ORIGIN=(734809.8384190148,2556389.1946327644)
EXTENT=(-69.,420.,412.,754.)
LAKE="R15/CONTEXT/NORTH-LAKE"
CTX="R15/CONTEXT/GROUND"
ROAD="R15/ROAD/NATIVE-GROUND"
HALL="local-frozen-land-display-contact-and-entry-transition"
OLD_GRASS=("R15/GREEN/TURF/CONTACT","R151/LANDSCAPE/TURF/BEDS")
DISPLAY_Z=2.5348899364471436
SOURCE="SYSU-BUS-NORTH-GATE / way/291549766 / R15.1 saved meshes"


def put(path):
    if str(path) not in sys.path:
        sys.path.insert(0,str(path))


def digest(path):
    with Path(path).open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write(path,data):
    path=Path(path)
    interim=path.with_suffix(path.suffix+".writing")
    interim.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False,
                                      default=lambda x:x.tolist())+"\n",encoding="utf8")
    interim.replace(path)
