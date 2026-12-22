"""Create a portable reviewed scene archive, check every entry and extract the model for Blender."""
import hashlib
import shutil
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

from site152 import ASSETS, BASE, BASE_SHA, CHECK, DATA, OUT, PREVIEW, ROOT, V02, WORK, digest, read, write

DEST=V02/"中山大学南校园_R15.2_北湖岸线与草地景观精修.zip"
BUNDLE="M3-R15.2北湖岸线与草地精修"
MANIFEST=ROOT/"文件指纹.json"


def prepare():
    saved=read(CHECK/"保存场景几何复验.json")
    visuals=read(CHECK/"实景与草地边界复验.json")
    assert saved["scene_sha256"]==digest(OUT) and saved["passed"] and visuals["renders"]["verified_pairs"]
    assert visuals["renders"]["scene_sha256"]==saved["scene_sha256"]==read(CHECK/"片区白模实体验收.json")["scene_sha256"]
    assert read(CHECK/"修剪草叶与草底颜色联动复验.json")["source"]==saved["scene_sha256"]
    for folder,pin,required in ((PREVIEW/"成品",saved["scene_sha256"],{"F01","F02","F03","F04","F05","N04","N01"}),
                                (PREVIEW/"同照明原版",BASE_SHA,{"F02","F03","F05","N04"})):
        receipt=read(folder/"出图相机与指纹.json")
        assert receipt["model"]==pin and set(receipt["views"])==required
        assert all(digest(folder/r["filename"])==r["sha256"] for r in receipt["views"].values())
    assert digest(BASE)==BASE_SHA
    files=[OUT,ROOT/"evidence.json",*sorted(ROOT.glob("*.md"))]
    files+=sorted(f for f in ROOT.glob("*.py") if f.name not in {"diagnose152.py","audit_shaders152.py"})
    for folder in (DATA,ASSETS,CHECK):
        files.extend(sorted(f for f in folder.iterdir() if f.is_file() and f.name!="压缩包验收.json"))
    for dirname in ("成品","同照明原版","白模修前","白模候审","白模修后"):
        files.extend(sorted(f for f in (PREVIEW/dirname).iterdir() if f.suffix.lower() in (".png",".json")))
    files.extend(sorted(f for f in PREVIEW.iterdir() if f.is_file() and f.suffix.lower() in (".jpg",".png")))
    files.extend([WORK/"基线湖区三角及源属性.npz",WORK/"contact_旧草.npz",WORK/"beds_旧草.npz"])
    assert all(f.is_file() for f in files)
    entries={f.relative_to(ROOT).as_posix():f for f in files}
    manifest={"scene_sha256":saved["scene_sha256"],"parent_R15_1_sha256":BASE_SHA,
              "files":{name:{"bytes":f.stat().st_size,"sha256":digest(f)} for name,f in entries.items()}}
    write(MANIFEST,manifest)
    entries[MANIFEST.name]=MANIFEST
    stage=DEST.with_suffix(".building")
    with ZipFile(stage,"w",allowZip64=True) as z:
        for name,file in sorted(entries.items()):
            compress=ZIP_STORED if file.suffix.lower() in (".blend",".npz",".jpg",".png") else ZIP_DEFLATED
            z.write(file,BUNDLE+"/"+name,compress_type=compress,compresslevel=4 if compress==ZIP_DEFLATED else None)
    extracted=WORK/"归档独立重开.blend"
    with ZipFile(stage) as z:
        assert len(z.infolist())==len(entries)
        for name,file in entries.items():
            member=z.getinfo(BUNDLE+"/"+name)
            expected=digest(MANIFEST) if name==MANIFEST.name else manifest["files"][name]["sha256"]
            with z.open(member) as src:
                assert hashlib.file_digest(src,"sha256").hexdigest()==expected,name
            assert member.file_size==file.stat().st_size
        with z.open(BUNDLE+"/"+OUT.name) as src,extracted.open("wb") as target:
            shutil.copyfileobj(src,target,8*1024*1024)
    assert digest(extracted)==saved["scene_sha256"]
    stage.replace(DEST)
    result={"archive":str(DEST),"size":DEST.stat().st_size,"sha256":digest(DEST),
            "verified_entries":len(entries),"extracted_blend_sha256":digest(extracted),"original_sha256":digest(BASE)}
    write(CHECK/"压缩包验收.json",result)
    print("ZIP VERIFIED",result,flush=True)


if __name__=="__main__":
    prepare()
