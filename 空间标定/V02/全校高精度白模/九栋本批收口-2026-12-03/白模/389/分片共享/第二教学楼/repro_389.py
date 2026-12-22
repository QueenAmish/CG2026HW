"""Repeat the building generation in a directory with no original Blender project."""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def run(command):
    subprocess.run([str(arg) for arg in command],check=True)


def isolated(blender,root,check=None):
    shared=Path(__file__).resolve().parent
    check=check or shared.parents[2]/"共享"/"check_model.py"
    base=[blender,"-b","-t","2","--python-exit-code","8","-P"]
    with tempfile.TemporaryDirectory(prefix="sysu-389-isolated-") as tmp:
        work=Path(tmp)
        folders=work/"Batch13"
        geom=folders/"分片共享"/"第二教学楼"
        folder=folders/"000289"
        folder.mkdir(parents=True)
        geom.mkdir(parents=True)
        for source in shared.iterdir():
            if source.suffix in {".py",".sl"}:
                shutil.copyfile(source,geom/source.name)
        for name in ("build.py","evidence.json","campus_input.json","terrain_input.json.gz"):
            shutil.copyfile(root/name,folder/name)
        shutil.copyfile(check,work/"check_model.py")
        run([sys.executable,geom/"site_389.py",folder])
        run([*base,folder/"build.py"])
        run([*base,work/"check_model.py","--",folder,"--skip-images","--output",work/"validation.json"])
        run([*base,geom/"review_mesh_389.py","--",folder])
        probe=json.loads((folder/"室内与中庭专项自检.json").read_text(encoding="utf-8"))
        original=json.loads((root/"室内与中庭专项自检.json").read_text(encoding="utf-8"))
        model=digest(folder/"model.json")
        site=digest(folder/"site_display.json.gz")
        assert model==digest(root/"model.json"),"isolated manifest differs"
        assert site==digest(root/"site_display.json.gz"),"isolated site differs"
        smoke=json.loads((work/"validation.json").read_text(encoding="utf-8"))
        for key in set(probe)-{"saved_sha256","baseline_mesh"}:
            assert original[key]==probe[key],key
        report={"passed":True,"cloned_inputs":["campus_input.json","terrain_input.json.gz","evidence.json"],
                "manifest_sha256":model,"site_sha256":site,"published_blend_sha256":digest(root/"model.blend"),
                "isolated_blend_sha256":digest(folder/"model.blend"),"reopened_contract":smoke,
                "physical_seats":probe["seat_pan_count_total"],"courtyard_stations":len(probe["court_void_stations"])}
    (root/"隔离复建结果.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("blender",type=Path)
    parser.add_argument("root",type=Path)
    parser.add_argument("--check",type=Path)
    args=parser.parse_args()
    isolated(args.blender,args.root.resolve(),args.check)

