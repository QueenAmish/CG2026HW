"""Pin the scene inputs for the north campus connection."""

from hashlib import file_digest
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
V02 = ROOT.parent
WORKSPACE = V02.parent.parent
R14 = V02 / "M3-松园湖样板R14"
R12 = V02 / "M3-松园湖实景深化R12"
R09 = V02 / "M3-核心区步行接合R09"
R07 = V02 / "M3-北门广场精修R07"
CITY = ROOT / "市政道路"
ROADS = ROOT / "道路"
GATE = ROOT / "北门"
GARDEN = ROOT / "植被"
WORK = ROOT / "工作"
REVIEW = ROOT / "复核"
PREVIEW = ROOT / "预览"

BASE = R14 / "松园湖_道路与植被样板R14.blend"
BASE_SHA = "c439cf36bfda48da5f68baac1b4799f7df0e447c0f82a79e9a021a6ac182ed83"
TIN = R09 / "精修后连续地表.npz"
TIN_SHA = "1c369ef684d7e99e4b8ced6d04f39b2b7e5909d0afd755af35879bf36a6da2b7"
ORIGIN = (734809.8384190148, 2556389.1946327644)
WHITE = ROOT / "园北路与北门滨江_连续白模R15.blend"
FINAL = ROOT / "松园湖至北门滨江_接续精修R15.blend"

sys.path[:0] = [str(p) for p in (ROOT, CITY, ROADS, GATE, GARDEN)]


def digest(path):
    with Path(path).open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False,
                              default=lambda item: item.tolist()) + "\n", encoding="utf-8")
    tmp.replace(path)
