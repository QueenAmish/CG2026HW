"""各栋独立白模补件的统一挂接与重开验收。"""

from importlib import import_module
import json

import bpy

from fabric17 import controls, signature


RECEIPT = "r17_white_piece_receipt"
BUILDERS = {"000004": "supplement004", "000114": "supplement114", "000129": "supplement129"}


def empty(code):
    return {"passed": True, "code": code, "collection": None, "components": [], "added": 0}


def exterior_for(module):
    exterior = bpy.data.collections.get(module.PARENT)
    if exterior is None or exterior.library is not None:
        raise ValueError(f"白模补件须在本地室外集合作业 {module.PARENT}")
    return exterior


def originals(exterior, supplement):
    patch = {ob.as_pointer() for ob in supplement.all_objects} if supplement else set()
    return [ob for ob in exterior.all_objects if ob.type == "MESH" and ob.as_pointer() not in patch]


def mesh_verification(code, exterior, group):
    if code == "000004":
        from supplement004 import review_points
        meshes, points = review_points(exterior, group)
        verified = len(meshes) == 2 and len(points) == 12 and all(
            row["overlap_m"] is not None and row["overlap_m"] >= .012 for row in points
        ) and all(row["closed"] and row["glass_minimum_clearance_m"] > .03 and
                  row["minimum_distance_from_central_axis_m"] >= 1.01 for row in meshes)
    elif code == "000114":
        from supplement114 import review_points
        meshes, points = review_points(exterior, group)
        verified = (len(meshes) == 1 and len(points) == 164 and meshes[0]["closed"] and meshes[0]["volume_m3"] > 0
                    and any(row["original_eave_gap"] for row in points)
                    and all(row["sealed"] and row["deck_overlap_z_m"] is not None and
                            row["deck_overlap_z_m"] > .15 for row in points))
    elif code == "000129":
        from 复核怀士堂北门 import mesh_rows, read_contacts
        meshes, points = mesh_rows(group), read_contacts(exterior, group)
        verified = len(meshes) == 7 and len(points) == 41 and all(
            row["overlap_m"] >= .006 and row.get("front_projection_m", .1) >= .015 for row in points
        ) and all(row["closed"] and row["volume_m3"] > 0 for row in meshes)
    else:
        raise ValueError(f"未登记独立核验 {code}")
    return {"verified": verified, "meshes": meshes, "contacts": points}


def apply_white(scene, code):
    """将已独立复验的补件加入衍生库原室外集合。"""
    if code not in controls():
        raise ValueError(f"{code} 不在 R09 建筑库范围内")
    if code not in BUILDERS:
        return empty(code)
    module = import_module(BUILDERS[code])
    exterior = exterior_for(module)
    group = exterior.children.get(module.GROUP)
    if group and RECEIPT in group:
        return review_white(scene, code)
    before = signature(originals(exterior, group))[0]
    group = module.apply(scene)
    after = signature(originals(exterior, group))[0]
    geometry = mesh_verification(code, exterior, group)
    result = {
        "code": code,
        "passed": geometry["verified"] and before == after,
        "collection": group.name,
        "components": sorted(ob["component_id"] for ob in group.objects),
        "added": len(group.objects),
        "geometry_before": before,
        "geometry_after": after,
        "supplement_geometry": signature(list(group.objects))[0],
        **geometry,
    }
    group[RECEIPT] = json.dumps(result, ensure_ascii=False)
    return result


def review_white(scene, code):
    """检查保存版中原网格指纹、可撤回集合和实物接点。"""
    if code not in controls():
        raise ValueError(f"{code} 不在 R09 建筑库范围内")
    if code not in BUILDERS:
        return empty(code)
    module = import_module(BUILDERS[code])
    exterior = exterior_for(module)
    group = exterior.children.get(module.GROUP)
    if group is None or RECEIPT not in group:
        return {"passed": False, "code": code, "collection": None, "reason": "缺少已登记的白模补件"}
    previous = json.loads(group[RECEIPT])
    original = signature(originals(exterior, group))[0]
    supplement = signature(list(group.objects))[0]
    output = {**previous, **mesh_verification(code, exterior, group), "geometry_reopened": original,
              "supplement_reopened": supplement}
    output["passed"] = (previous["passed"] and output["verified"] and original == previous["geometry_before"]
                        and supplement == previous["supplement_geometry"])
    return output
