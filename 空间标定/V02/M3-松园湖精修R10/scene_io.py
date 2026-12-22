"""Paths and source identity for the self-contained Songyuan Lake scene."""
from hashlib import file_digest
import gzip
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / "M3-核心区步行接合R09"
ORIGINAL = SOURCE / "中山大学南校园_全校园环境R09.blend"
WORK = ROOT / "取证暂存"
BASE = WORK / "建筑与铺石原件.blend"
DATA = ROOT / "场地"
if not BASE.is_file() and (DATA / BASE.name).is_file():
    BASE = DATA / BASE.name
PILOT = WORK / "复拟"
SCENE = ROOT / "松园湖_实景样板R10.blend"
PREVIEW = ROOT / "预览"


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8-sig") as source:
        return json.load(source)


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")


def digest(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


CONFIG = read(ROOT / "场地配置.json")
