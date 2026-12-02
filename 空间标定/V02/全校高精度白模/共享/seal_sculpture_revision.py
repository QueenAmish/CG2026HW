"""Verify the four third-batch collections and seal the display-scene sculpture revisions."""

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import tempfile
import zipfile

from package_batch import run_blender
from update_review import current_fingerprints, digest, read


HERE = Path(__file__).resolve().parent
PROGRAM = HERE.parent
PROJECT = PROGRAM.parents[2]
REVISION = PROGRAM/"批次03雕塑修订"
LEDGER = PROGRAM/"全校建筑推进台账.json"
SUMMARY = "第三批雕塑修订交接.md"
PARTS = {"000038": "000038_岭南堂", "000051": "000051_荣光堂", "000271": "000271_马文辉堂（生物博物馆）"}
RESTRICTED = {"私有取证","私有参考图","__pycache__","临时回读","测试"}


def serial(payload):
    return (json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode("utf-8")


def build_index(blender):
    ledger = read(LEDGER)
    locations=[]
    baselines={}
    for row in ledger["parts"]:
        if row.get("batch")!="03":
            continue
        suffix=row["part_id"].rsplit("-",1)[-1]
        if row["state"]!="accepted_white_model":
            raise ValueError(f"第三批基础工程状态错误 {row['part_id']}")
        baseline=PROGRAM/row["directory"]/"model.blend"
        baselines[baseline.relative_to(PROJECT).as_posix()]=digest(baseline)
        if suffix not in PARTS:
            locations.append(PROGRAM/row["directory"])
            continue
        building = REVISION/PARTS[suffix]
        result = building/"主审回读.json"
        if not result.is_file() or result.stat().st_mtime_ns < (building/"model.blend").stat().st_mtime_ns:
            run_blender(blender,HERE/"check_model.py",[building,"--skip-images","--output",result],PROGRAM)
        if read(result)["passed"] is not True or read(result)["part_id"]!=row["part_id"]:
            raise ValueError(f"雕塑修订独立校验尚未通过 {suffix}")
        row["active_model_directory"] = building.relative_to(PROGRAM).as_posix()
        row["active_asset_review"] = (REVISION/SUMMARY).relative_to(PROGRAM).as_posix()
        locations.append(building)
    if len(locations)!=4:
        raise ValueError("封存第三批雕塑修订需要四栋已确认的位置")
    released=PROGRAM.parent/"中山大学南校园_高精度白模第三批_交付包.zip"
    with zipfile.ZipFile(released) as archive:
        for name,expected in baselines.items():
            with archive.open(name) as saved:
                if hashlib.file_digest(saved,"sha256").hexdigest()!=expected:
                    raise ValueError(f"上一版已封存工程指纹不符 {name}")
    (REVISION/"第三批原工程复核.json").write_bytes(serial(baselines))
    run_blender(blender,HERE/"check_link.py",[*locations,"--output",REVISION/"四栋集合坐标复核.json"],PROGRAM)
    (REVISION/"冻结输入复核.json").write_bytes(serial(current_fingerprints(PROGRAM)))
    return serial(ledger)


def bundle(target,blender):
    if target.exists():
        raise FileExistsError(target)
    if not (REVISION/SUMMARY).is_file():
        raise ValueError("缺少本批修订报告")
    ledger=build_index(blender)
    paths=[p for p in REVISION.rglob("*") if p.is_file() and not (set(p.relative_to(REVISION).parts)&RESTRICTED)
           and not p.name.endswith((".pyc",".blend1",".tmp",".part",".pending"))]
    files={p.relative_to(PROJECT).as_posix():p for p in [*paths,HERE/"check_model.py",HERE/"check_link.py",
                                                               PROGRAM/"单栋制作与验收.md"]}
    book=LEDGER.relative_to(PROJECT).as_posix()
    fingerprints={name:digest(p) for name,p in files.items()}|{book:hashlib.sha256(ledger).hexdigest()}
    manifest="文件校验清单.sha256"
    contents="".join(f"{sha}  {name}\n" for name,sha in sorted(fingerprints.items()))
    with tempfile.NamedTemporaryFile(dir=target.parent,prefix="sculpture_revision_",suffix=".part",delete=False) as stream:
        pending=Path(stream.name)
    try:
        with zipfile.ZipFile(pending,mode="w",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as archive:
            for name,p in sorted(files.items()):
                method=zipfile.ZIP_STORED if p.suffix.lower() in {".glb",".blend",".png",".jpg",".gz"} else zipfile.ZIP_DEFLATED
                archive.write(p,name,compress_type=method)
            archive.writestr(book,ledger)
            archive.writestr(manifest,contents)
        with tempfile.TemporaryDirectory(prefix="sysu-sculpture-verify-") as temp:
            scratch=Path(temp).resolve()
            with zipfile.ZipFile(pending) as archive:
                if archive.testzip() or set(archive.namelist())!=set(fingerprints)|{manifest}:
                    raise ValueError("压缩包文件清单或 CRC 校验失败")
                if any(not (scratch/PurePosixPath(name)).resolve().is_relative_to(scratch) for name in archive.namelist()):
                    raise ValueError("压缩包包含无效路径")
                archive.extractall(scratch)
            if any(digest(scratch/PurePosixPath(name))!=sha for name,sha in fingerprints.items()):
                raise ValueError("解包后的文件指纹与源文件不一致")
            program=scratch/PROGRAM.relative_to(PROJECT)
            revision=program/REVISION.name
            buildings=[revision/name for name in PARTS.values()]
            for building in buildings:
                report=scratch/(building.name+"_read.json")
                run_blender(blender,program/"共享/check_model.py",[building,"--skip-images","--output",report],program)
                if read(report)!=read(building/"主审回读.json"):
                    raise ValueError(f"解包回读与主审口径存在差异 {building.name}")
            run_blender(blender,program/"共享/check_link.py",[*buildings,"--output",scratch/"追加校验.json"],program)
            if read(scratch/"追加校验.json")["part_count"]!=len(buildings):
                raise ValueError("解包后实际追加模型集合数量异常")
        next_book=LEDGER.with_suffix(".json.pending")
        next_book.write_bytes(ledger)
        pending.rename(target)
        next_book.replace(LEDGER)
    except BaseException:
        pending.unlink(missing_ok=True)
        raise
    print(json.dumps({"bundle":str(target),"files":len(fingerprints)+1,"byte_count":target.stat().st_size,
                      "sha256":digest(target),"reopened_revision_blends":len(PARTS)},ensure_ascii=False))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    p.add_argument("--blender",default="C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
    options=p.parse_args()
    bundle(options.output.resolve(),options.blender)
