"""Fixed paths and compact data helpers for the R17 North Gate recovery."""

import gzip
from hashlib import file_digest
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
R17 = HERE.parents[1]
V02 = R17.parent
R09 = V02 / "M3-核心区步行接合R09"
R15 = V02 / "M3-园北路北门滨江衔接R15"
R162 = V02 / "M3-R16.2连片景观精修"
# Approved public geometry is unchanged in the R16.2 catalogue. Use the R15.1 material archive
# to avoid pulling scene-valued R16.2 weather drivers and their whole scene dependencies.
SOURCE = V02 / "M3-R15.1北湖北门实景修正" / "北湖和北门_实景绿化与铺装修订R15.1.blend"
SOURCE_SHA = "88d7b2bc5d510277119c15954d2991a32fa436dabf6fa046db16be29f08b5d3e"
GATE_WHITE = R15 / "北门" / "北门广场与牌坊_R15白模.blend"
GATE_WHITE_SHA = "6b942ded74d55ba795cfd97eebaab60faf46bccfc83d9ee80933d1d906a9cf04"
TARGET_WHITE = R17 / "预审" / "接合地表白模.blend"
TARGET_PBR = R17 / "道路" / "接合路网材质.blend"
TARGET_WHITE_SHA = "58153f8c3516bcdc3d2aadb20e09cccf7c676c9bfa2159469345eba553030881"
TARGET_PBR_SHA = "b2256de58dc2d28a06a0f5f681720b0882bcacfa6f36c5c300dba535e2f5ca04"
WHITE_LIB = HERE / "R17北门滨江白模.blend"
PBR_LIB = HERE / "R17北门滨江材质.blend"
WHITE_REVIEW = HERE / "白模独立重开复核.json"
PBR_REVIEW = HERE / "材质独立重开复核.json"
WORK = HERE / "工作"
RAW = WORK / "北门选入原件.blend"
RAW_MESH = WORK / "北门参与裁接的实际保存三角.npz"
RAW_NOTE = WORK / "选入原件保存读数.json"
CLIPPED = WORK / "北门裁接网格.npz"
CLIP_NOTE = HERE / "北门共边装配与剖面控制.json"
SELECTION = HERE / "北门源对象与接界方案.json"
ROOT_COLLECTION = "R17 · 北门牌坊及滨江接回"
TAG = "r17_north_gate_recovery"
CITY = "R15/CITY/"
ARCH = "CAMPUS/R07/NORTH/PAIFANG/"
DECK = "R15/NORTH/PLAZA-BEARING-DECK"
PAVING = "R15/NORTH/R07-PAVING-UNITS"
APPROACH = "R15/ROAD/GATE-TONGUE-STONES"
NATIVE = "R15/ROAD/NATIVE-GROUND"
CAMPUS_Y_MIN = 630.0


def read(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def put(path, datum):
    packed = json.dumps(datum, ensure_ascii=False, allow_nan=False,
                        indent=None if path.suffix==".gz" else 2, sort_keys=True)+"\n"
    if path.suffix==".gz":
        path.write_bytes(gzip.compress(packed.encode("utf8"), compresslevel=6, mtime=0))
    else:
        path.write_text(packed, encoding="utf8")


def fingerprint(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def local_relative(path):
    return path.relative_to(V02).as_posix()
