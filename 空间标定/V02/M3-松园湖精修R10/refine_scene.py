"""Assemble the site-specific follow-up corrections and the documented display-only context."""
import math
from pathlib import Path
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

from scene_io import DATA, ROOT, read
from site_materials import pbr, node, blend, connect

sys.path[:0]=[str(ROOT/"乔木/深化"), str(ROOT/"园林/场地修正"), str(ROOT/"建筑/深化")]
import tree_refit
import site_refit
import fine_finishes


def add_background(scene,ground):
    """Use real tree meshes beyond the working frame solely to continue distant sight lines."""
    collection=bpy.data.collections.new("07 · 远景林缘（推定，可关闭）")
    scene.collection.children.link(collection)
    seeds=read(DATA/"取景缓冲林带.json")
    source=read(ROOT/"乔木/placement.json")["plants"]
    prototypes=[p for p in source if p["form"] in {"fig","camphor","open","tiered","smooth"}
                and p["height_m"] > 8.5 and not p["feature"]]
    rng=random.Random(41286)
    used=[]
    for candidate in seeds:
        x,y=candidate["xy"]
        if candidate["CHM_reference"] is None and y<414 and rng.random()<.35:
            continue
        hit,point,normal,polygon=ground.ray_cast(Vector((x,y,65)),Vector((0,0,-1)),distance=140.)
        if not hit or normal.z<.74:
            continue
        code=ground.data.attributes["source_surface_code"].data[polygon].value
        if code not in (0,10,13,19,31,42,46,52,71,99,120,130,142):
            continue
        template=rng.choice(prototypes)
        original=scene.objects[template["id"]]
        identity=f"R10-BUFFER-{len(used)+1:03d}"
        holder=bpy.data.objects.new(identity,None)
        holder["part_id"]="R10-BUFFER"
        holder["component_id"]=identity
        holder["entity_id"]=identity
        holder["status"]="inferred_horizon_only"
        holder["source_reference"]=candidate["CHM_reference"] or "inferred stand"
        holder["source_form"]=template["id"]
        holder.location=point
        holder.rotation_euler.z=rng.uniform(0.,math.tau)
        scale=min(1.27,max(.72,candidate["crown_height_target"]/template["height_m"]))
        holder.scale=(scale*rng.uniform(.9,1.1),scale*rng.uniform(.9,1.1),scale)
        holder.empty_display_size=.20
        collection.objects.link(holder)
        for i,old in enumerate(original.children,1):
            obj=old.copy()
            obj.name=f"{identity} · 枝叶 {i}"
            obj.parent=holder
            obj["component_id"]=f"{identity}-{i}"
            obj["entity_id"]=identity
            obj["part_id"]="R10-BUFFER"
            obj["status"]="inferred_horizon_only"
            collection.objects.link(obj)
        used.append({"id":identity,"xyz_m":list(point),"form":template["id"],"source":holder["source_reference"]})
    return used


def printed_plate(image_path):
    """The gallery uses pictures made with this scene, never any external photograph."""
    material,tree,shader=pbr("同舟轩 · 摄影展 "+image_path.stem,"EBE3CD",.56)
    material["provenance"]="R10 site render · interpretive exhibition"
    image=bpy.data.images.load(str(image_path),check_existing=True)
    image.pack()
    image.filepath_raw="//场地/展陈/"+image_path.name
    tex=node(tree,"ShaderNodeTexImage","样板区渲染印样",(-410,140))
    tex.image=image
    tex.extension="CLIP"
    uv=node(tree,"ShaderNodeUVMap","展面局部坐标",(-665,110))
    uv.uv_map="R10 Exhibition"
    connect(tree,tex.inputs["Vector"],uv.outputs[0])
    mat=blend(tree,tex.outputs["Alpha"],(.83,.81,.74,1.),tex.outputs[0],(-70,130))
    connect(tree,shader.inputs["Base Color"],mat)
    return material


def exhibits(objects):
    paths=sorted((DATA/"展陈").glob("*.png"))
    if not paths:
        return []
    materials=[printed_plate(path) for path in paths]
    mounts={"gallery-frame-insets":0,"gallery-display-1-sample":6,"gallery-display-2-sample":7}
    record=[]
    for obj in objects:
        key=obj.get("component_id")
        if key not in mounts:
            continue
        obj.data=obj.data.copy()
        mesh=obj.data
        uv=mesh.uv_layers.new(name="R10 Exhibition",do_init=False)
        for material in materials:
            mesh.materials.append(material)
        for poly in mesh.polygons:
            normal=(obj.matrix_world.to_3x3().inverted().transposed()@poly.normal).normalized()
            if abs(normal.z)>.22 or poly.area<.16:
                continue
            right=Vector((0.,0.,1.)).cross(normal).normalized()
            points=[obj.matrix_world@mesh.vertices[i].co for i in poly.vertices]
            x=np.asarray([p.dot(right) for p in points])
            y=np.asarray([p.z for p in points])
            if min(np.ptp(x),np.ptp(y))<.35:
                continue
            number=mounts[key]+(poly.index//6 if key=="gallery-frame-insets" else 0)
            poly.material_index=1+(number%len(materials))
            u=(x-x.mean())/(.91*np.ptp(x))+.5
            v=(y-y.mean())/(.91*np.ptp(x)/1.6)+.5
            for i,uu,vv in zip(poly.loop_indices,u,v,strict=True):
                uv.data[i].uv=(uu,vv)
            record.append({"component":key,"face":poly.index,"source":paths[number%len(paths)].name})
        obj["exhibition_status"]="inferred_prints_of_this_reconstruction"
    if len(record)<16:
        raise ValueError(f"同舟轩展板可见面不足 {len(record)}")
    return record


def refine(scene,grouped):
    receipt={}
    receipt["building_revision"]=fine_finishes.refine(grouped)
    receipt["moved_plants"]=tree_refit.refine(scene)
    ground=tree_refit.saved_ground(scene)
    receipt["local_grades"]=site_refit.refit(ground,scene)
    receipt["buffer_trees"]=add_background(scene,ground)
    receipt["gallery_prints"]=exhibits(grouped["000274"])
    return receipt
