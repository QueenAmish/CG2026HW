"""Workspace inputs for the new connected campus area."""

from hashlib import file_digest
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
V02 = ROOT.parent
R15 = V02 / "M3-园北路北门滨江衔接R15"
R14 = V02 / "M3-松园湖样板R14"
R12 = V02 / "M3-松园湖实景深化R12"
R09 = V02 / "M3-核心区步行接合R09"
BASE = R15 / "松园湖至北门滨江_接续精修R15.blend"
TIN = R09 / "接地网格/精修后连续地表.npz"
BASE_SHA = "3af7d105313ea2c261ca7ad50e7f70301dd70c687377f0475a578cb163327b34"
TIN_SHA = "b75ac5f2eddf4fdac272c6c26a1246b0a078b1888505ad7710f02336755aa0d3"
ORIGIN = (734809.8384190148, 2556389.1946327644)
SCOPE = [(-45,381),(-47,481),(60,502),(103,514),(133,501),(158,464),
         (158,373),(145,332),(88,337),(33,337),(-12,354)]
WHITE = ROOT / "北湖西侧岭南学院_连续白模R16.blend"
FINAL = ROOT / "北湖西侧岭南学院_环境精修R16.blend"
ROADS = ROOT / "道路"
BUILD = ROOT / "建筑"
REVIEW = ROOT / "复核"
WORK = ROOT / "工作"
PREVIEW = ROOT / "预览"

sys.path[:0] = [str(p) for p in (ROOT, ROADS, BUILD)]


def digest(path):
    with Path(path).open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write(path, data):
    p = Path(path)
    p.parent.mkdir(exist_ok=True, parents=True)
    temp = p.with_suffix(p.suffix + ".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False,
                               default=lambda item: item.tolist()) + "\n", encoding="utf-8")
    temp.replace(p)
