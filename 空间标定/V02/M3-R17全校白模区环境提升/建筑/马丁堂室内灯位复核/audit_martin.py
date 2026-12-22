"""Inspect the signed packed Martin Hall geometry before mounting or illuminating."""

from hashlib import file_digest
import json
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from martin_mounts import PACKED, INDEX, PRIMARY, OPTIONAL, STAIR, component_index, tubes, tube_support, stair_support, simple


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def export(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8")


def main():
    bpy.ops.wm.open_mainfile(filepath=str(PACKED),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    scene.view_layers[0].update()
    mode,spans = component_index(scene,INDEX)
    all_fixtures = {key:tubes(span) for key,span in spans.items() if key.endswith("fluorescent_and_fitting.screen")}
    required = {}
    for room in (*PRIMARY,*OPTIONAL):
        if room in STAIR:
            required[room] = {"wall_mount":stair_support(scene,spans,room)}
            continue
        key = f"interior.{room}.fluorescent_and_fitting."
        fixtures = all_fixtures[key+"screen"]
        required[room] = {"rows":[{"tubes":[{"center_uvz_m":simple(r["center"]),"outside_dim_m":simple(r["bounds"][1]-r["bounds"][0])} for r in pair],
                                    "checks":tube_support(scene,pair,spans[key+"stone"])} for pair in fixtures]}
    data = {"passed":True,"mode":mode,"signed_cache_sha256":digest(PACKED),"packed_index_sha256":digest(INDEX),
            "native_fixture_objects":len(all_fixtures),"native_paired_rows":sum(len(r) for r in all_fixtures.values()),
            "actual_required_zone_supports":required,
            "notes":"Counts belong to saved modeled assets; they do not estimate site lamp circuit counts."}
    export(HERE/"已存双管与西梯实际安装面.json",data)
    print("Martin shape sources",len(all_fixtures),data["native_paired_rows"],len(required),flush=True)


if __name__=="__main__":
    main()
