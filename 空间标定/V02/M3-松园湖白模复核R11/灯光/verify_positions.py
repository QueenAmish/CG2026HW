"""Reopen the saved lighting scenario and verify each source against its fixture."""

import json
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np


sys.path.insert(0,str(Path(__file__).resolve().parent))
from inspect_lighting import digest, xyz
from lighting_control import POLE_PREFIX, _fixture_faces
from verify_lighting import HERE, SCENE, OUTPUT


def visible_terrain(scene):
    here=[o for o in scene.objects if o.type=="MESH" and not o.hide_render
          and "source_surface_code" in o.data.attributes]
    if not here:
        raise ValueError("杆灯承托检查缺少可见地表。")
    points=[]
    tris=[]
    for base in here:
        base.data.calc_loop_triangles()
        tris.extend(tuple(len(points)+i for i in f.vertices) for f in base.data.loop_triangles)
        points.extend(xyz(base).tolist())
    return BVHTree.FromPolygons(points,tris,all_triangles=True),[o.get("component_id",o.name) for o in here]


def main():
    previous=json.loads(OUTPUT.read_text(encoding="utf-8"))
    if digest(SCENE)!=previous["verified_scene_sha256"]:
        raise ValueError("保存件与时段复验回执指纹不同。")
    bpy.ops.wm.open_mainfile(filepath=str(SCENE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    plan=previous["light_control"]
    supported,ground=visible_terrain(scene)
    found={o.get("component_id",o.name):o for o in scene.objects if o.type=="MESH"}
    lenses={item:row["id"] for row in plan["mesh_lenses"] for item in row["fixtures"] if row["zone"] in {"wall","pole"}}
    records=[]
    for r in plan["light_sources"]:
        if "fixture" not in r:
            continue
        body=found[r["fixture"]]
        lamp=scene.objects[r["id"]]
        slot=next(i for i,s in enumerate(body.material_slots) if s.material and s.material.name==lenses[r["fixture"]])
        placements=np.array([list(p) for p in _fixture_faces(body,slot)])
        position=np.array(lamp.matrix_world.translation)
        nearest=placements[np.argmin(np.linalg.norm(placements-position,axis=1))]
        contact=float(np.linalg.norm(nearest-position))
        delta=float(np.linalg.norm(position-r["source_xyz"]))
        if contact>.10 or delta>.01:
            raise ValueError(f"实际光源偏离灯罩或装配坐标 {lamp.name}")
        row={"id":r["component_id"],"fixture_id":r["fixture"],"saved_source_xyz_m":position.tolist(),
             "saved_fixture_xyz_m":nearest.tolist(),"lens_offset_m":contact,"position_error_m":delta}
        if r["fixture"].startswith(POLE_PREFIX):
            vertices=xyz(body)
            foot_z=float(vertices[:,2].min())
            foot=vertices[vertices[:,2]<=foot_z+.018,:2].mean(axis=0)
            hit,_,_,_=supported.ray_cast((float(foot[0]),float(foot[1]),65.),(0.,0.,-1.),80.)
            if hit is None or abs(foot_z-hit.z)>.03:
                raise ValueError(f"原杆灯杆脚脱离地表 {r['fixture']}")
            row["existing_pole_foot"]={"xy_m":foot.tolist(),"foot_z_m":foot_z,"display_ground_z_m":float(hit.z),
                                        "embed_m":float(hit.z-foot_z)}
        records.append(row)
    report={"fixture_sources":records,"readback_count":len(records),"support_component_ids":ground,
            "scene_sha256":previous["verified_scene_sha256"]}
    (HERE/"灯位回读.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("R11 LIGHT FIXTURE WITNESSES",len(records),max(r["lens_offset_m"] for r in records),flush=True)


if __name__=="__main__":
    main()
