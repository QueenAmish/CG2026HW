"""Read the two accepted R09 display variants and verify their actual approach support."""

import gzip
import json
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np


HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from inspect_inputs_r16 import R09,registered,read,digest
from read_contacts_r16 import world_data


SOURCE=R09/"中山大学南校园_全校园环境R09.blend"
PIN="ee5da2e3c856a352941a8fb85f146f6985798cca50dc60814dff9df57b327338"
LIBRARY=HERE/"R09既验场地显示替件.blend"
VARIANTS={"000010":("site/world_display_surface/paving","R16 prior 010 paving"),
          "000011":("site-ground","R16 prior 011 terrain")}


def active_ident(o):
    return o.get("component_id",o.name)


def tree(o):
    v,f,_,_=world_data(o)
    return BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)


def z(tree,x,y):
    q=tree.ray_cast((x,y,25),(0,0,-1),25)[0]
    return float(q.z) if q is not None else None


def contact_points(o):
    v,f,_,area=world_data(o)
    val=v[f[(area>1.e-6)]]
    for i,tri in enumerate(val):
        # Sample the actual horizontal tread / landing polygons, never their bounding box.
        xy=tri[:,:2]
        for u,a in ((1/3,1/3),(.15,.15),(.70,.15),(.15,.70)):
            out=(1-u-a)*xy[0]+u*xy[1]+a*xy[2]
            yield tuple(float(p) for p in out)


def compare(entries,variant,accepted):
    first,second=tree(accepted),tree(variant)
    data={}
    for name,obj in entries.items():
        rows=[]
        for xy in sorted(set(contact_points(obj))):
            a,b=z(first,*xy),z(second,*xy)
            rows.append({"xy":xy,"archive_site_z":a,"prior_display_z":b,
                         "change_m":b-a if a is not None and b is not None else None})
        data[name]={"samples":len(rows),"above_underlay_both":sum(r["change_m"] is not None for r in rows),
                    "removed_support_hits":sum(r["archive_site_z"] is not None and r["prior_display_z"] is None for r in rows),
                    "max_grade_change_m":max((abs(r["change_m"]) for r in rows if r["change_m"] is not None),default=None),
                    "measurement_rows":rows}
    return data


def main():
    assert digest(SOURCE)==PIN
    bpy.ops.wm.read_factory_settings(use_empty=True)
    info=read(R09/"R09场景装配索引.json")["local_exterior_overrides"]
    subjects=registered()
    scene=bpy.context.scene
    layer=bpy.data.collections.new("R16 · 既验路基与入口铺板显示替件")
    scene.collection.children.link(layer)
    refs=read(HERE/"取证暂存/原件构件盘点.json")
    evidence={}
    for unit,(reference,name) in VARIANTS.items():
        title=info[unit]["name"]
        with bpy.data.libraries.load(str(SOURCE),link=False) as (incoming,dest):
            if title not in incoming.collections:
                raise KeyError(title)
            dest.collections=[title]
        stored=dest.collections[0]
        scene.collection.children.link(stored)
        raw=next((o for o in stored.all_objects if active_ident(o)==reference),None)
        if raw is None and unit=="000010":
            with gzip.open(R09/"R08场地装配.json.gz","rt",encoding="utf8") as archive:
                old=next(r for r in json.load(archive)["site_actions"] if r["part"]==unit and r["component"]==reference)
            if old["action"]!="remove":
                raise RuntimeError("The omitted 010 paving was not documented as removed")
            evidence[unit]={"saved_display_collection":title,"source_scene_sha256":PIN,"source_component":reference,
                            "archived_display_action":"hide_the_original_thin_paving_in_R16",
                            "R08_record":old,"rationale":"real R09 continuous surface remains the receiver"}
            for o in list(stored.objects):
                bpy.data.objects.remove(o,do_unlink=True)
            bpy.data.collections.remove(stored)
            continue
        if raw is None:
            raise KeyError(f"{reference} is not present in {title}")
        pick=raw.copy()
        pick.name=name
        layer.objects.link(pick)
        bpy.context.view_layer.update()
        pick.matrix_world=raw.matrix_world.copy()
        target_ids=[reference]
        if unit=="000011":
            target_ids.extend(("entry-east-steps","entry-west-steps"))
        catalog={r["component_id"]:r["name"] for r in refs[unit]}
        original=subjects[unit][1]
        with bpy.data.libraries.load(str(original),link=False) as (incoming,dest):
            dest.objects=[catalog[cid] for cid in target_ids]
        authored={active_ident(o):o for o in dest.objects}
        studio=bpy.data.collections.new("temporary accepted donor")
        scene.collection.children.link(studio)
        for o in authored.values():
            studio.objects.link(o)
        bpy.context.view_layer.update()
        data=compare({k:o for k,o in authored.items() if k!=reference},pick,authored[reference])
        v,f,idx,area=world_data(pick)
        file=f"{unit}_R09显示替件三角.npz"
        use=abs(area)>1.e-8
        np.savez_compressed(HERE/file,vertices=v,faces=f[use],original_polygon_index=idx[use])
        evidence[unit]={"saved_display_collection":title,"source_scene_sha256":PIN,"source_component":reference,
                        "new_library_object":name,"npz":file,"polygon_count":len(pick.data.polygons),
                        "same_world_transform_as_authored":all(a==b for au,aq in zip(pick.matrix_world,authored[reference].matrix_world)
                                                            for a,b in zip(au,aq)),
                        "entry_support_compare":data}
        for o in list(studio.objects):
            bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.collections.remove(studio)
        for o in list(stored.objects):
            bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.collections.remove(stored)
        print(unit,"prior display supports",{k:{x:y for x,y in v.items() if x!="measurement_rows"}
                                            for k,v in data.items()},flush=True)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(LIBRARY),compress=True,relative_remap=False)
    (HERE/"R09既验场地显示替件回读.json").write_text(json.dumps({"library_sha256":digest(LIBRARY),"parts":evidence},
                                                          ensure_ascii=False,indent=2),encoding="utf8")


if __name__=="__main__":
    main()
