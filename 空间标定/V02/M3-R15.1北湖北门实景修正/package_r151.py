"""Archive the verified scene, derived working data, and visual review materials."""
import hashlib
import shutil
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

from project_r151 import ART, BASE, BASE_SHA, CHECK, OUT, PREVIEW, ROOT, V02, WORK, digest, read, write


ZIP=V02/"中山大学南校园_R15.1_北湖与北门实景修订.zip"
BUNDLE="R15.1北湖北门实景修正"
MANIFEST=ROOT/"R15.1文件指纹.json"


def inventory():
    sources=[ROOT/"R15.1实景复核报告.md",OUT]
    sources+=sorted(ROOT.glob("*.py"))
    sources+=sorted(ART.glob("*"))
    sources+=sorted(p for p in CHECK.glob("*.json") if p.name!="压缩包验收.json")+sorted(CHECK.glob("*.csv"))
    sources+=sorted(PREVIEW.glob("*.jpg"))+sorted(PREVIEW.glob("*.png"))
    for folder in (PREVIEW/"修订后",PREVIEW/"修订前补拍"):
        sources+=sorted(folder.glob("*.png"))+list(folder.glob("出图指纹与相机.json"))
    sources+=[WORK/"R15真实表面三角组.npz",WORK/"R15真实表面索引.json",WORK/"显示地表索引.npz"]
    assert all(p.is_file() for p in sources)
    return {p.relative_to(ROOT).as_posix():p for p in sources}


def package():
    baseline=read(CHECK/"R15.1保存场景复核.json")
    deliverable=read(CHECK/"R15.1交付摘要.json")
    assert baseline["passed"] and deliverable["saved_scene_sha256"]==baseline["scene_sha256"]==digest(OUT)
    assert digest(BASE)==BASE_SHA
    properties=inventory()
    files={key:{"sha256":digest(p),"size":p.stat().st_size} for key,p in properties.items()}
    write(MANIFEST,{"baseline":BASE_SHA,"scene":baseline["scene_sha256"],
                    "archive_root":BUNDLE,"files":files})
    stage=ZIP.with_suffix(".writing")
    with ZipFile(stage,"w",compression=ZIP_DEFLATED,compresslevel=4,allowZip64=True) as target:
        for k,f in sorted({**properties,MANIFEST.name:MANIFEST}.items()):
            method=ZIP_STORED if f.suffix.lower() in (".blend",".npz",".png",".jpg") else ZIP_DEFLATED
            target.write(f,arcname=f"{BUNDLE}/{k}",compress_type=method)
    with ZipFile(stage) as archive:
        assert len(archive.infolist())==len(files)+1
        for key,row in files.items():
            name=f"{BUNDLE}/{key}"
            info=archive.getinfo(name)
            with archive.open(info) as payload:
                checksum=hashlib.file_digest(payload,"sha256").hexdigest()
            assert info.file_size==row["size"] and checksum==row["sha256"],key
        scene_copy=WORK/"ZIP解包复核.blend"
        with archive.open(f"{BUNDLE}/{OUT.name}") as payload, scene_copy.open("wb") as destination:
            shutil.copyfileobj(payload,destination,8*1024*1024)
        assert digest(scene_copy)==baseline["scene_sha256"]
    stage.replace(ZIP)
    record={"archive":str(ZIP),"sha256":digest(ZIP),"bytes":ZIP.stat().st_size,
            "entries_sha256_verified":len(files),"scene_extraction_sha256":digest(scene_copy),
            "scene_copy":str(scene_copy),"original_r15_sha256":digest(BASE)}
    write(CHECK/"压缩包验收.json",record)
    print(record)


if __name__=="__main__":
    package()
