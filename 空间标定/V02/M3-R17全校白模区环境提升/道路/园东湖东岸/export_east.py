"""Publish and check the small, geometry-and-shader-only shore collection."""

from pathlib import Path
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from east_common import HERE, PBR, TARGET_GROUP, read, sha, write
from east_lake17 import review


LIB=HERE/"园东湖岸缘独立增量库.blend"


def pack(scene):
    root=scene.collection.children[TARGET_GROUP]
    check=review(scene)
    if not check["passed"] or sha(PBR)!=read(HERE/"园东湖材质独立重开.json")["sha256"]:
        raise ValueError("园东湖独立增量需要同一份已验材料库")
    bpy.data.libraries.write(str(LIB),{root},fake_user=True,compress=True)
    print("East group size",LIB.stat().st_size,sha(LIB),flush=True)


def test(scene):
    with bpy.data.libraries.load(str(LIB),link=False) as (available,target):
        if set(available.collections)!={TARGET_GROUP}:
            raise ValueError("园东湖独立小库含无关场景集合")
        target.collections=[TARGET_GROUP]
    obj=target.collections[0]
    scene.collection.children.link(obj)
    scene.view_layers[0].update()
    actual=review(scene)
    reference=read(HERE/"园东湖材质独立重开.json")
    same=all(r["stance_world_sha256"]==reference["pieces"][key]["stance_world_sha256"] for key,r in actual["pieces"].items())
    linked=sum(len(lib.users_id) for lib in bpy.data.libraries)
    result={"passed":actual["passed"] and same and linked==0,"collection":TARGET_GROUP,"objects":len(obj.all_objects),
            "direct_external_linked_datablocks":linked,"same_active_placement_and_geometry":same,"sha256":sha(LIB),
            "size_bytes":LIB.stat().st_size,"source_verified_review_library":sha(PBR)}
    write(HERE/"园东湖独立增量库追加回读.json",result)
    print(result,flush=True)
    if not result["passed"]:
        raise ValueError("园东湖增量库在真实接收面的独立追加回读失败")


if __name__=="__main__":
    {"pack":pack,"verify":test}[sys.argv[-1]](bpy.context.scene)
