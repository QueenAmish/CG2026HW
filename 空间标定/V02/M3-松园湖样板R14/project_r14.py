"""Paths and frozen inputs for the Songyuan Lake review scene."""
from hashlib import file_digest
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
V02 = ROOT.parent
R13 = V02 / "M3-松园湖短草R13"
R12 = V02 / "M3-松园湖实景深化R12"
R11 = V02 / "M3-松园湖白模复核R11"
R09 = V02 / "M3-核心区步行接合R09"
R13_HASH = "2abf0ebdbe6fce027e45db9270f8a99ea5692c21681264b1fb7ea78a80dca538"
BASE = R13 / "松园湖_短草与林下R13.blend"
FINAL = ROOT / "松园湖_道路与植被样板R14.blend"
WORK = ROOT / "工作"
REPORTS = ROOT / "复核"
PREVIEW = ROOT / "预览"
sys.path[:0] = [str(path) for path in (ROOT, ROOT/"道路", ROOT/"植被", ROOT/"原问题复核",
                                        R12, R12/"植被", R12/"临湖", R11/"道路复核", R11/"铺石")]


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False,
                              default=lambda value: value.tolist())+"\n", encoding="utf-8")
    tmp.replace(path)


def digest(path):
    with Path(path).open("rb") as source:
        return file_digest(source,"sha256").hexdigest()
