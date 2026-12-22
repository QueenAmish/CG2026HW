"""Prove the exact saved-mesh scope of the 161 wet-room and lobby revision."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


EXPECTED_NEW = {
    "L1-S-LOBBY-NOTICE-PANEL",
    "L1-S-LOBBY-READABLE-WAYFINDING",
    "L1-S-LOBBY-WAITING-SEATS",
    "L1-S-LOBBY-DESK-FITTINGS",
    "L1-S-LOBBY-WALL-BASE-TRIM",
}
EDITED_SOURCE = re.compile(r"^L\d{1,2}-[SN]-[WE]\d{2}-BATH-(WC|VANITY|SHOWER)$")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def require(condition,memo):
    if not condition:
        raise ValueError(memo)


def mesh_snapshot(root):
    bpy.ops.wm.open_mainfile(filepath=str(root/"model.blend"),load_ui=False)
    lookup={obj["component_id"]:obj for obj in bpy.data.collections["Campus_Model"].all_objects
            if obj.type=="MESH"}
    props=("part_id","entity_id","geometry_revision","role","level_id","evidence_state",
           "source_ids_json","feature","room_id","walk_role","authoring_group")
    out={}
    for cid,obj in lookup.items():
        key=hashlib.sha256()
        key.update(json.dumps([cid,[obj.get(p) for p in props]],
                              ensure_ascii=False,separators=(",",":")).encode("utf-8"))
        for row in obj.matrix_world:
            key.update(struct.pack("<4f",*row))
        mesh=obj.data
        for v in mesh.vertices:
            key.update(struct.pack("<3f",*v.co))
        for face in mesh.polygons:
            key.update(struct.pack("<IIB",len(face.vertices),face.material_index,int(face.use_smooth)))
            key.update(struct.pack(f"<{len(face.vertices)}I",*face.vertices))
        key.update(json.dumps([m.name for m in mesh.materials]).encode("utf-8"))
        out[cid]=key.hexdigest()
    return out,lookup


def cavity(obj,x,y,z):
    mesh=obj.data
    points=[v.co for v in mesh.vertices]
    surface=BVHTree.FromPolygons(points,[tuple(p.vertices) for p in mesh.polygons])
    cast=surface.ray_cast(Vector((x,y,z)),Vector((0,0,-1)),3.0)[0]
    if cast is None:
        raise ValueError(f"Expected a shaped inner surface at {obj.name}")
    return float(cast.z)


def main(old,new,output):
    old_mesh,_=mesh_snapshot(old)
    mesh,objects=mesh_snapshot(new)
    where=read(old/"model.json")
    revised=read(new/"model.json")
    for field in ("part_id","entity_id","geometry_revision","coordinates","source_sha256",
                  "levels","paths","site_contacts","control_points","apertures","site_access",
                  "north_shared_approach","stair_core_bounds_uv_m"):
        require(where[field]==revised[field],"Unrelated world constraint changed: "+field)
    require(sha(old/"site_readback_profiles.json")==sha(new/"site_readback_profiles.json"),
            "Representative cut/fill and site boundary profiles changed")
    expected_edit={cid for cid in old_mesh if EDITED_SOURCE.fullmatch(cid)}
    removed=old_mesh.keys()-mesh.keys()
    added=mesh.keys()-old_mesh.keys()
    edited={cid for cid in mesh.keys() & old_mesh.keys() if mesh[cid]!=old_mesh[cid]}
    require(not removed,f"Original component IDs missing: {sorted(removed)[:15]}")
    require(added==EXPECTED_NEW,f"Unexpected additions: {sorted(added^EXPECTED_NEW)}")
    require(len(expected_edit)==1800 and edited==expected_edit,
            f"Depth scope mismatch: {sorted(edited^expected_edit)[:15]}")
    unchanged=sorted(mesh.keys()-edited-added)
    scope_counts=Counter(objects[c]["role"] for c in unchanged)

    f=z=10.62
    x=.28+((55.6-.28)/14)*10
    hall=8.50
    which="L1-S-W11-BATH-"
    wc=objects[which+"WC"]
    vanity=objects[which+"VANITY"]
    shower=objects[which+"SHOWER"]
    wc_low=cavity(wc,x+.662,hall-.706,z+1.16)
    wc_rim=cavity(wc,x+.855,hall-.706,z+1.16)
    wash_low=cavity(vanity,x+.495,hall-1.351,z+1.176)
    wash_rim=cavity(vanity,x+.691,hall-1.351,z+1.176)
    drain_slot=cavity(shower,x+.796,hall-2.233+.225*1.50/9,z+1.33)
    tray_top=cavity(shower,x+1.76,hall-2.13,z+1.33)
    samples={
        "seat_to_waste_mm":(wc_rim-wc_low)*1000,
        "basin_rim_to_waste_mm":(wash_rim-wash_low)*1000,
        "shower_pan_to_open_grate_slot_mm":(tray_top-drain_slot)*1000,
    }
    require(samples["seat_to_waste_mm"]>185 and samples["basin_rim_to_waste_mm"]>95
            and samples["shower_pan_to_open_grate_slot_mm"]>12,str(samples))
    smooth={o.name:sum(poly.use_smooth for poly in o.data.polygons)
            for o in (wc,vanity,shower)}
    require(min(smooth.values())>=170,f"Curved fixture shading missing: {smooth}")
    report={"passed":True,"previous_sha256":sha(old/"model.blend"),
            "revised_sha256":sha(new/"model.blend"),
            "exact_unchanged_components":len(unchanged),
            "unchanged_roles":dict(scope_counts),"wet_fixtures_revised":len(edited),
            "new_reception_components":sorted(added),"removed_components":len(removed),
            "unchanged_control_points":len(revised["control_points"]),
            "retained_path_records":len(revised["paths"]),
            "retained_aperture_records":len(revised["apertures"]),
            "identical_site_profile_hash":sha(new/"site_readback_profiles.json"),
            "smooth_polygon_counts_in_representative_suite":smooth,
            "fixture_surface_depth_samples":samples}
    output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("old",type=Path)
    p.add_argument("new",type=Path)
    p.add_argument("--output",type=Path,required=True)
    cli=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    main(cli.old.resolve(),cli.new.resolve(),cli.output.resolve())

