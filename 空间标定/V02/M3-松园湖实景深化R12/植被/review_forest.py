"""Independently reopen and ray-check the R12 vegetation save."""

from collections import Counter
from hashlib import file_digest, sha256
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Euler,Vector
import numpy as np

HERE = Path(__file__).resolve().parent
R11 = HERE.parents[1] / "M3-松园湖白模复核R11"
BASE = R11 / "松园湖_建筑与场地复核R11.blend"
SAVE = HERE / "取证暂存" / "R12植被独立回读.blend"
sys.path.insert(0,str(HERE))
import forest_detail as plants
from site_support import Site, is_hard, component, bvh, world_vertices, triangles


def digest(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def digest_scene_references(scene):
    values = []
    for o in scene.objects:
        if o.type=="MESH" and (is_hard(o) or component(o).startswith(("R11/SITE/","R10/LAKE/"))):
            raw = sha256(world_vertices(o).tobytes())
            raw.update(triangles(o).tobytes())
            values.append((component(o),raw.hexdigest()))
    return dict(values)


def plant_parts(scene):
    return {component(o):o for o in scene.objects if component(o).startswith(plants.PREFIX)}


def group_collection(obj):
    group = obj.modifiers[0].node_group
    return next(n.inputs["Collection"].default_value for n in group.nodes if n.type=="COLLECTION_INFO")


def data_values(mesh,key,channel,dtype,components=1):
    arr = np.empty(len(mesh.vertices)*components,dtype=dtype)
    mesh.attributes[key].data.foreach_get(channel,arr)
    return arr if components==1 else arr.reshape(-1,components)


def seal(mesh):
    count = Counter(tuple(sorted(key)) for p in mesh.polygons for key in p.edge_keys)
    unclosed = sum(v!=2 for v in count.values())
    assert not unclosed, (mesh.name, unclosed)
    return len(mesh.polygons)


def low_layers(site,parts,checked):
    checksum = Counter()
    minimums, maximums = [],[]
    for cid,o in parts.items():
        if "r12_instance_count" not in o:
            continue
        points = world_vertices(o)
        m = o.data
        attr_z = data_values(m,"r12_support_z","value",np.float32)
        attr_r = data_values(m,"r12_protection_radius","value",np.float32)
        attr_code = data_values(m,"r12_support_code","value",np.int32)
        variants = data_values(m,"shoot_variant","value",np.int32)
        scale = data_values(m,"shoot_scale","vector",np.float32,3)
        used = group_collection(o)
        prototypes = sorted(used.objects, key=lambda p:p.get("r12_mesh_variant",0))
        if used.name not in checked:
            checked[used.name] = sum(seal(p.data) for p in prototypes)
        plant_len=[max(math.hypot(v.co.x,v.co.y) for v in q.data.vertices) for q in prototypes]
        assert int(o["r12_instance_count"])==len(points) and max(variants)<len(prototypes)
        court = bool(o["r12_court_bed_support"])
        for i,(x,y,z) in enumerate(points):
            r=float(attr_r[i])
            row=site.footing(x,y,r,court)
            assert row is not None, (cid,i,tuple(points[i]),r)
            assert row[2] == attr_code[i]
            maximums.append(abs(row[0]-float(attr_z[i])))
            minimums.append(row[0]-z)
            assert r > plant_len[variants[i]]*max(scale[i,:2])
            if site.lake.below(x,y) and row[0]<8.682:
                raise AssertionError(f"林下根落到可见水中 {cid} {i}")
        checksum[o["plant_form"]] += len(points)
    return {
        "instance_counts":dict(checksum),
        "stems_read":sum(checksum.values()),
        "hard_and_lake_clearance_probe_points":sum(checksum.values())*13,
        "max_root_reference_z_error_m":max(maximums),
        "root_burial_offset_span_m":[min(minimums),max(minimums)],
        "footing_failures":0,
    }


def high_layers(site,parts,checked):
    observed = []
    for cid,o in parts.items():
        if o.type!="EMPTY":
            continue
        x,y,z = o.matrix_world.translation
        radius = float(o["r12_feet_radius_m"])
        floor = site.footing(x,y,radius)
        assert floor is not None, (cid,x,y,radius)
        assert abs(floor[0]-z)<.01
        stem = parts[cid+".WOOD"]
        v, face = world_vertices(stem), triangles(stem)
        assert seal(stem.data)>0
        wood = bvh(v,face)
        toe, _, _, _ = wood.ray_cast((x,y,z-1),(0,0,1),1.0)
        assert toe is not None and toe.z<z-.06
        leaf = parts[cid+".CROWN"]
        collection = group_collection(leaf)
        rows = sorted(collection.objects,key=lambda q:q.get("r12_mesh_variant",0))
        if collection.name not in checked:
            checked[collection.name] = sum(seal(p.data) for p in rows)
        family = [np.asarray([tuple(q.co) for q in variant.data.vertices],dtype=np.float32)
                  for variant in rows]
        pts = world_vertices(leaf)
        indices = data_values(leaf.data,"shoot_variant","value",np.int32)
        scale = data_values(leaf.data,"shoot_scale","vector",np.float32,3)
        angles = data_values(leaf.data,"shoot_angles","vector",np.float32,3)
        hi, lo = v.max(0), v.min(0)
        obstruction_samples = 0
        for i,(point,index) in enumerate(zip(pts,indices,strict=True)):
            orient = np.asarray(Euler(tuple(angles[i]),"XYZ").to_matrix())
            actual = (family[index]*scale[i])@orient.T+point
            high, low = actual.max(0), actual.min(0)
            hi,lo = np.maximum(hi,high),np.minimum(lo,low)
            # Read actual leaf extrema independently of the placement's projected reach.
            picks = set(actual.argmax(axis=0))|set(actual.argmin(axis=0))
            for pix in picks:
                a,b,c = map(float,actual[pix])
                assert not site.building(a,b,c), (cid,i,actual[pix])
                under = site.ground_at(a,b)
                if under and c-under[0]<2.25:
                    assert site.soft_point(a,b) is not None, (cid,i,actual[pix],under[2])
                obstruction_samples += 1
        observed.append({"id":cid,"root_world_xyz_m":[x,y,z],"root_reach_m":radius,
                         "root_embed_m":float(z-toe.z), "root_surface_error_m":abs(z-floor[0]),
                         "crown_actual_box_world":[lo.tolist(),hi.tolist()],
                         "real_height_from_saved_z_m":float(hi[2]-z),
                         "crown_shoots":len(pts),"actual_leaf_extreme_check_count":obstruction_samples})
    assert observed
    return observed


def receipts():
    if digest(BASE) != plants.BASELINE_SHA:
        raise ValueError("R11 母版散列有变化，请保留原件再复验。")
    if Path(bpy.data.filepath).resolve()!=BASE.resolve():
        bpy.ops.wm.open_mainfile(filepath=str(BASE))
    before = digest_scene_references(bpy.context.scene)
    original = plants.original_roots(bpy.context.scene)
    old_hashes = {cid:list(o.location) for cid,o in original.items()}
    receipt = plants.apply(bpy.context.scene)
    assert receipt==plants.apply(bpy.context.scene)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(SAVE),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(SAVE))
    scene=bpy.context.scene
    after = digest_scene_references(scene)
    assert before==after
    old = plants.original_roots(scene)
    assert {cid:list(o.location) for cid,o in old.items()} == old_hashes
    active_nodes = plant_parts(scene)
    assert len({o["component_id"] for o in active_nodes.values()}) == len(active_nodes)
    assert "r12_plants_receipt" in scene
    assert plants.BASELINE_SHA==digest(BASE)
    site=Site(scene)
    checked={}
    low = low_layers(site,active_nodes,checked)
    high = high_layers(site,active_nodes,checked)
    assert low["max_root_reference_z_error_m"] < .01
    assert low["instance_counts"] == receipt["instances_by_kind"]
    result={
        "status":"passed","baseline_sha256":plants.BASELINE_SHA,"save_sha256":digest(SAVE),
        "module_hashes":{k:digest(HERE/k) for k in ("forest_detail.py","site_support.py","plants_geometry.py","planting_areas.json","evidence.json")},
        "protected_mesh_count_fingerprints_equal":len(before),
        "original_tree_anchor_xy_z_fingerprints_equal":len(old_hashes),
        "original_hidden_in_favor_of_replacement_count":sum(bool(q.get("replaced")) for q in receipt["trees"]),
        "protected_geometry_sha256":sha256(json.dumps(before,sort_keys=True).encode("utf-8")).hexdigest(),
        "forest_apply_receipt":receipt, "lower_plant_clearance":low, "independent_tree_contacts":high,
        "closed_prototype_faces_read":checked,
    }
    path=HERE/"R12植被保存网格复验.json"
    path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:result[k] for k in ("status","protected_mesh_count_fingerprints_equal",
                     "original_tree_anchor_xy_z_fingerprints_equal","lower_plant_clearance")},ensure_ascii=False),flush=True)
    print("actual leaf extrema:",sum(o["actual_leaf_extreme_check_count"] for o in high),flush=True)


if __name__=="__main__":
    receipts()
