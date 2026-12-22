"""Rebuild in a fresh temp directory without copying any original model outputs."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
BATCH = HERE.parents[1]
BUILDINGS = {"133": "000019_南校园建筑 019", "134": "000028_南校园建筑 028"}
DEPENDENCIES = (HERE.name, "批八构件基准", "131-132宿舍", "124-125宿舍", "既验独卫参考")
INPUTS = ("campus_input.json", "terrain_input.json.gz", "evidence.json", "design.json", "build.py")
BLENDER = Path("C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def run_logged(command):
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode:
        output = result.stdout.decode("utf-8", errors="replace")
        raise RuntimeError(output)


def rebuild(blender, selected, output):
    command = [str(blender), "-b", "--factory-startup", "--disable-autoexec", "-t", "2",
               "--python-exit-code", "1", "--python"]
    results = []
    with tempfile.TemporaryDirectory(prefix="sysu-b11-133-134-") as temp:
        independent = Path(temp)
        support = independent / "分片共享"
        for name in DEPENDENCIES:
            dst = support / name
            dst.mkdir(parents=True)
            for source in (HERE.parent / name).glob("*.py"):
                shutil.copyfile(source, dst / source.name)
        own = support / HERE.name
        common = independent / "check_model.py"
        shutil.copyfile(BATCH.parent / "共享" / common.name, common)
        for number in selected:
            started = time.perf_counter()
            final = BATCH / BUILDINGS[number]
            working = independent / BUILDINGS[number]
            working.mkdir()
            for filename in INPUTS:
                shutil.copyfile(final / filename, working / filename)
            run_logged([sys.executable, "-B", "-X", "utf8", str(own / "prepare_north_site.py"), str(working)])
            run_logged([*command, str(working / "build.py")])
            geometric = working / "general.json"
            report = working / "lift.json"
            run_logged([*command, str(common), "--", str(working), "--skip-images", "--output", str(geometric)])
            run_logged([*command, str(own / "verify_north.py"), "--", str(working), "--output", str(report)])
            original = read(final / "模型保存回读.json")
            original["required_views_verified"] = None
            if original != read(geometric):
                raise ValueError(f"{number} 复建的公用保存版回读不一致")
            old = read(final / "加梯及构造保存网格回读.json")
            new = read(report)
            if {k: v for k, v in old.items() if k != "blend_sha256"} != {
                    k: v for k, v in new.items() if k != "blend_sha256"}:
                raise ValueError(f"{number} 复建的保存网格、井道或专用测点不一致")
            hashes = {filename: sha(working / filename) for filename in ("model.json", "site_display.json.gz")}
            if any(fingerprint != sha(final / filename) for filename, fingerprint in hashes.items()):
                raise ValueError(f"{number} 复建清单或显示地形与原交付不一致")
            result = {"building_number": number, "seconds": round(time.perf_counter() - started, 3),
                      "manifest_and_terrain_sha256": hashes,
                      "rebuilt_saved_world_mesh_sha256": new["saved_world_mesh_sha256"],
                      "saved_mesh_geometry_and_checks_match": True}
            results.append(result)
            print(number, result["seconds"], result["rebuilt_saved_world_mesh_sha256"], flush=True)
    output.write_text(json.dumps({"passed": True, "buildings": results}, ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", type=Path, default=BLENDER)
    parser.add_argument("--only", choices=tuple(BUILDINGS))
    parser.add_argument("--output", type=Path, default=HERE / "独立目录复建结果.json")
    args = parser.parse_args()
    rebuild(args.blender, [args.only] if args.only else list(BUILDINGS), args.output)
