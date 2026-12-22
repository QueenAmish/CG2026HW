"""Package a reviewed cohort and independently reopen all models from the extracted archive."""

import argparse
import hashlib
import json
import subprocess
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

from PIL import Image

from update_review import HERE, PROGRAM, PROJECT, current_fingerprints, digest, read


GEOMETRY_DEPENDENCIES = (
    "格兰堂高精度白模/model_mesh.py", "格兰堂高精度白模/grant_blender.py",
    "格兰堂高精度白模/sculpt_sun.py", "格兰堂白模试制/model_geometry.py",
    "M2-B3-B1/terrain_surface.py",
)
LOCAL_REFERENCE_FOLDERS = {"__pycache__", "私有取证", "私有参考图", "取证暂存", "工作_私有"}


def run_blender(exe, script, arguments, cwd):
    arguments=[exe,"--background","--factory-startup","--disable-autoexec","--threads","4","--python-exit-code","1",
               "--python",str(script),"--",*map(str,arguments)]
    result=subprocess.run(arguments,cwd=cwd,text=True,capture_output=True,encoding="utf-8",errors="replace")
    if result.returncode:
        raise RuntimeError(result.stdout+result.stderr)


def archive_files(batch, entries):
    paths=dict.fromkeys((PROGRAM/"单栋制作与验收.md",PROGRAM/"全校建筑推进台账.json"))
    for source in (HERE, batch/"分片共享", *[PROGRAM/part["directory"] for part in entries]):
        for item in source.rglob("*"):
            private = set(item.relative_to(source).parts) & LOCAL_REFERENCE_FOLDERS
            if item.is_file() and not private and not item.name.endswith((".blend1",".tmp",".pending",".pyc",".log","_快速.png")):
                paths[item]=None
    for item in batch.iterdir():
        if item.is_file():
            paths[item]=None
    for item in current_fingerprints(PROGRAM):
        paths[PROJECT/item]=None
    for tail in GEOMETRY_DEPENDENCIES:
        paths[PROGRAM.parent/tail]=None
    if batch.name in {"批次04", "批次05", "批次06"}:
        reference_modules=("000038_岭南堂/lingnan_core.py", "000038_岭南堂/blender_lingnan.py",
                           "000051_荣光堂/build_model.py")
        for module in reference_modules:
            paths[PROGRAM/"批次03"/module]=None
    if batch.name=="批次06":
        teaching_furniture=PROGRAM/"批次05/000070_中文堂"
        for filename in ("zhongwen_furniture.py","zhongwen_base.py","neutral_white_model.sl"):
            paths[teaching_furniture/filename]=None
        venue_reference=PROGRAM/"批次05/000135_梁銶琚堂"
        for filename in ("lq_common.py","build_model.py","验收中性灯.sl","空间方案.json","campus_input.json"):
            paths[venue_reference/filename]=None
    return {item.relative_to(PROJECT).as_posix():digest(item) for item in paths}


def verify_building_outputs(entries):
    for row in entries:
        folder=PROGRAM/row["directory"]
        saved=(folder/"model.blend").stat().st_mtime_ns
        report=folder/"主审回读.json"
        if report.stat().st_mtime_ns<saved:
            raise ValueError(f"主审回读早于正式模型 {row['name']}")
        required=("south","east","north","west","exterior","wall_site","section","interior")
        views=[folder/"visual"/(key+".png") for key in required]
        levels=read(folder/"model.json")["levels"]
        views.extend(folder/"visual"/f"floor_{level['id']}.png" for level in levels)
        stale=[p.name for p in views if not p.is_file() or p.stat().st_mtime_ns<saved]
        if stale:
            raise ValueError(f"验收图未跟随正式保存模型 {row['name']} {stale}")
        for view in views:
            with Image.open(view) as preview:
                preview.verify()


def bundle(batch_id, target, blender):
    data=read(PROGRAM/"全校建筑推进台账.json")
    entries=[row for row in data["parts"] if row.get("batch")==batch_id]
    # Keep the originally accepted batch reproducible when a regional display
    # revision uses the same frozen footprint with a corrected identity.
    for original in data["parts"]:
        for revision in original.get("regional_variants", []):
            if revision.get("batch") != batch_id:
                continue
            root = (PROGRAM/("批次"+batch_id)).resolve()
            directory = (PROGRAM/revision["directory"]).resolve()
            if (directory.parent != root or revision["part_id"] != original["part_id"]
                    or read(directory/"model.json")["part_id"] != original["part_id"]
                    or any(r["part_id"] == original["part_id"] for r in entries)):
                raise ValueError("片区替代方案的路径或部件归属不一致")
            entries.append(revision)
    if not entries or any(row["state"]!="accepted_white_model" for row in entries):
        raise ValueError("只能打包已逐栋通过独立验收的一批")
    verify_building_outputs(entries)
    batch=PROGRAM/("批次"+batch_id)
    files=archive_files(batch,entries)
    intro="# 打开南校园白模批次 "+batch_id+"\n\n"
    for row in entries:
        local=(PROGRAM/row["directory"]).relative_to(PROJECT).as_posix()
        title=read(PROGRAM/row["directory"]/"model.json").get("display_name",row["name"])
        intro+=f"- [{title} Blender 工程]({local}/model.blend) · [取证]({local}/资料与建模依据.md)\n"
    reports = sorted(batch.glob("*白模验收与交接.md"))
    if len(reports)==1:
        intro+=f"\n[本批验收与交接]({reports[0].relative_to(PROJECT).as_posix()})\n"
    intro+="\n解压后可直接打开单栋工程。在校园工程中按原世界坐标追加 `Campus_Model`。\n"
    intro+="\n源建筑与道路地图含 © OpenStreetMap contributors，参考 [OpenStreetMap 许可说明](https://www.openstreetmap.org/copyright)。\n"
    ready=intro.encode("utf-8")
    begin="打开南校园白模.md"
    manifest="文件校验清单.sha256"
    indexed=files|{begin:hashlib.sha256(ready).hexdigest()}
    listing="".join(f"{sha}  {name}\n" for name,sha in sorted(indexed.items())).encode("utf-8")
    if target.exists():
        raise FileExistsError(target)
    with tempfile.NamedTemporaryFile(dir=target.parent,prefix="sysu_batch_",suffix=".part",delete=False) as file:
        pending=Path(file.name)
    try:
        with zipfile.ZipFile(pending,"w",zipfile.ZIP_DEFLATED,compresslevel=5) as archive:
            for key,sha in sorted(files.items()):
                src=(PROJECT/PurePosixPath(key)).resolve()
                if not src.is_relative_to(PROJECT) or digest(src)!=sha:
                    raise ValueError(f"打包时文件变化 {key}")
                compressed={".blend",".gz",".png",".jpg",".jpeg",".zip"}
                archive.write(src,key,compress_type=zipfile.ZIP_STORED if src.suffix.lower() in compressed else zipfile.ZIP_DEFLATED)
            archive.writestr(begin,ready)
            archive.writestr(manifest,listing)
        tmp=Path(tempfile.gettempdir()).resolve()
        with tempfile.TemporaryDirectory(dir=tmp,prefix="sysu-white-bundle-") as folder:
            extracted=Path(folder).resolve()
            if extracted.parent!=tmp:
                raise ValueError("临时解包目录超出预期")
            with zipfile.ZipFile(pending) as archive:
                if set(archive.namelist())!=set(indexed)|{manifest} or archive.testzip():
                    raise ValueError("交付包清单或 CRC 失败")
                archive.extractall(extracted)
            for name,sha in indexed.items():
                if digest(extracted/PurePosixPath(name))!=sha:
                    raise ValueError(f"解包哈希不符 {name}")
            program=extracted/PROGRAM.relative_to(PROJECT)
            registrar=program/"共享"
            dirs=[]
            for row in entries:
                building=program/row["directory"]
                report_path=extracted/(building.name+"_解包回读.json")
                run_blender(blender,registrar/"check_model.py",[building,"--output",report_path],program)
                if read(report_path)!=read(building/"主审回读.json"):
                    raise ValueError(f"解包后的模型回读与主审结果不一致 {row['name']}")
                dirs.append(building)
            link_report=extracted/"解包合并复核.json"
            run_blender(blender,registrar/"check_link.py",[*dirs,"--output",link_report],program)
            if read(link_report)["part_count"]!=len(entries):
                raise ValueError("解包后合并数量不符合计划")
        pending.rename(target)
    except BaseException:
        pending.unlink(missing_ok=True)
        raise
    print(json.dumps({"bundle":str(target),"files":len(indexed)+1,"bytes":target.stat().st_size,"sha256":digest(target),
                      "independently_reopened_files":len(entries)},ensure_ascii=False))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("batch")
    p.add_argument("output",type=Path)
    p.add_argument("--blender",default="C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
    a=p.parse_args()
    bundle(a.batch,a.output.resolve(),a.blender)
