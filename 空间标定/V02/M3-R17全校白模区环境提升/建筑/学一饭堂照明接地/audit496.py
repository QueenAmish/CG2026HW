"""Read the virtual fixture plan against 496's signed and packed source meshes."""

import json
from pathlib import Path
import sys

import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import mount496 as mounts


def open_scene(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    return bpy.context.scene


def audit(path):
    scene=open_scene(path)
    mode,pieces,units,contacts=mounts.plan(scene)
    status,_=mounts.vertex_plan(pieces,units)
    old=next(u for u in units if u.uid=="L1-29")
    point=mounts.xyz(*old.old_center,old.old_bottom-.005)
    deps=bpy.context.evaluated_depsgraph_get()
    original_hit=mounts.ray(scene,deps,mounts.index_by_object(pieces),point,-mounts.UP,2.)
    print(mode,"units",len(units),"original-boxes",len(status),"old-stair-lamp",original_hit,
          "mount-errors",json.dumps([r for r in contacts if not r["passed"]]),flush=True)
    return {"mode":mode,"source_sha256":mounts.sha(path),"contacts":contacts,
            "old_stair_lamp":{"local_m":mounts.rounded(mounts.local(point)),"hit":original_hit[0],
                             "clearance_m":round(point.z-original_hit[1].z,6)},
            "units":[{"uid":u.uid,"room":u.room,"housing":u.fixture_type,"design_local_m":[*u.center,u.underside],
                      "body_top_m":u.body_top,"previous_local_m":[*u.old_center,u.old_bottom] if u.old_center else None,
                      "size_m":u.size,"factual_state":u.evidence} for u in units]}


if __name__=="__main__":
    result={key:audit(path) for key,path in (("editable",mounts.SOURCE),("packed",mounts.PACKED))}
    result["passed"]=all(r["passed"] for key in ("editable","packed") for r in result[key]["contacts"])
    (HERE/"罩体与承托原位回读.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
