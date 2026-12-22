"""Test the actual archive without using a linked library or editing the unpacked files."""
from pathlib import Path
import sys,bpy,zipfile,shutil,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from archive161 import W,F,OUT,ZIP,ROOT,WORK,NAME,read,write,digest

def check(src,temp,reference):
    assert digest(temp)==digest(src)
    bpy.ops.wm.open_mainfile(filepath=str(temp),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.frame_set(1);bpy.context.view_layer.update()
    assert not bpy.data.libraries and scene.unit_settings.scale_length==1.
    missing=[i.name for i in bpy.data.images if i.type=="IMAGE" and i.source=="FILE" and not i.packed_file]
    assert not missing,missing
    idx={o.get("component_id","-"):o for o in scene.objects}
    assert scene.camera.name.startswith("B12_")
    assert len(idx["R161/RETURN/SIDE-FACING"].data.polygons)==reference["edge_projection"]["vertical_quads"]
    assert "R161/RETURN/FS-C" in idx
    assert (scene.get("超泉 · 水柱演示")==False and scene.get("超泉 · 显示静水")==True)
    for k in ("000010","000011","000037","000038"):
        assert sum(o.get("part_id","").endswith(k) and o.type=="MESH" for o in scene.objects)>=reference["buildings"]["integrated"]["buildings"][k]["count"]
    if src==F:
        actual=read(OUT/"林缘装配.json")
        assert scene["r16_white_sha256"]==reference["white_sha256"]
        assert len(scene.objects)==actual["object_count"]
        assert len([o for o in scene.objects if o.get("role")=="tree_root" and o.get("component_id","").startswith("R16/TREES/")])==105
        assert len([o for o in scene.objects if o.get("r161_forks",0)>0])==99
        assert len([o for o in scene.objects if o.type=="CAMERA" and o.get("component_id","").startswith("R16/INTERIOR-CAMERA/")])==8
    return {"file":src.name,"sha256":digest(src),"edition":scene["edition"],"camera":scene.camera.name,
            "objects":len(scene.objects),"libraries":len(bpy.data.libraries),"external_missing_images":missing,
            "packed":sum(bool(i.packed_file) for i in bpy.data.images)}
def run():
    receipt_file=WORK/"西廊包核查.json"
    if receipt_file.exists():
        receipt=read(receipt_file)
    else:
        with ZipFile(ZIP) as z:
            receipt={"zip":ZIP.name,"sha256":digest(ZIP),"bytes":ZIP.stat().st_size,"verified_files":len(z.infolist())}
            manifest=read(OUT.parent/"文件指纹.json")
            from hashlib import file_digest
            for filename,item in manifest["files"].items():
                with z.open(NAME+filename) as handle:
                    assert file_digest(handle,"sha256").hexdigest()==item["sha256"]
    assert digest(ZIP)==receipt["sha256"]
    ref=read(OUT/"整区成品重开.json");receipt["reopened"]=[]
    with zipfile.ZipFile(ZIP) as z:
        for file in [W,F]:
            with tempfile.TemporaryDirectory(dir=WORK,prefix="R161_unzip_") as d:
                p=Path(d)/file.name
                with z.open(NAME+file.name) as a,p.open("wb") as b:shutil.copyfileobj(a,b,2**20)
                info=check(file,p,ref)
                receipt["reopened"].append(info);print(info,flush=True)
                bpy.ops.wm.read_factory_settings(use_empty=True)
    receipt["passed"]=True
    write(ROOT/"西廊近景R16.1/交付压缩包复核.json",receipt)
if __name__=="__main__":run()
