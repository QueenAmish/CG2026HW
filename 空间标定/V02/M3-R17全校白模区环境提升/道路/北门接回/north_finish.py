"""Reapply the approved R15 material families on the reopened North Gate white geometry."""

import sys

import bpy
from mathutils import Vector

from north_common import ARCH, CITY, DECK, NATIVE, PAVING, R15, SELECTION, SOURCE, TAG, HERE, put, read
from north_gate17 import make_tree, stable


def field_library(scene):
    from colour import make_field
    graph,_=make_field(scene)
    # Evaluate the reviewed default swatches without keeping a link to the source scene.
    graph.animation_data_clear()
    grass=bpy.data.materials.new("松园 · 湖畔草坡")
    grass.use_nodes=True
    node=grass.node_tree.nodes.new("ShaderNodeGroup")
    node.name="R13_SHARED_SWATCH"
    node.node_tree=graph


def parents_from_archive():
    from vegetation_r151 import UpperFloor, create_trees
    chosen={row["id"].rsplit("/",1)[0] for row in read(SELECTION)["objects"] if row["group"]=="planting"}
    original=read(SOURCE.parent/"场地数据"/"树木显示位置与冠幅.json")
    candidates={"trees":[row for row in original["trees"] if row["id"] in chosen and row["xy"][1]>=660.]}
    return UpperFloor,create_trees,candidates


def outside_trees(scene,child,objects):
    UpperFloor,create_trees,plan=parents_from_archive()
    selected={"R15/CITY/GROUND/withheld_planting","R15/CITY/GROUND/registered_context",
              "R15/CITY/GROUND/city_ground",DECK}
    floor=make_tree([objects[key] for key in selected if key in objects])
    authored=UpperFloor(scene)
    authored.floor=floor
    _,failures=create_trees(scene,authored,plan)
    source=scene.collection.children.get("R15.1 · 北湖、北门及滨江实体乔木")
    if source is None:
        return {"recovered":[],"source_exclusions":failures}
    scene.view_layers[0].update()
    recovered=[]
    for obj in list(source.objects):
        child.objects.link(obj)
        obj[TAG]="planting"
        if obj.type=="EMPTY":
            x,y,z=obj.matrix_world.translation
            p=floor.ray_cast((x,y,9.),Vector((0.,0.,-1.)),10.)[0]
            recovered.append({"id":stable(obj),"world":[x,y,z],"gap_m":None if p is None else abs(p.z-z)})
    bpy.data.collections.remove(source)
    if any(row["gap_m"] is None or row["gap_m"]>.03 for row in recovered):
        raise ValueError("北门外树根颈脱离回读铺地")
    return {"recovered":recovered,"source_exclusions":failures}


def original_tunnel_lights(scene,group):
    lights=scene.collection.children["R15 · 箱涵照明与进入段"]
    for obj in lights.objects:
        if "/TUNNEL/" in stable(obj):
            obj.data.animation_data_clear()
            obj.data.energy=76. if obj.location.x<136. or obj.location.x>214. else 49.
        obj[TAG]="street"
    group.children.link(lights)
    scene.collection.children.unlink(lights)
    return len(lights.objects)


def finish(scene,group,children,objects):
    sys.path[:0]=[str(p) for p in (R15/"市政道路",R15/"北门",SOURCE.parent,R15.parent/"M3-松园湖短草R13")]
    import building_finish_r15 as masonry
    import finish_city_r15 as public
    import surface_r151 as land
    from shading_tools_r151 import masked_preserve

    road=public.apply(scene)
    architectural=masonry.apply(scene)["parts"][masonry.NORTH]
    field_library(scene)
    paint=land.paint_material("牌坊分区石铺面与花植覆盖",False)
    if NATIVE in objects:
        prior=objects[NATIVE]
        public.face_uv(prior)
        colors={"车行沥青":bpy.data.materials["R15 PBR · 沥青 · 滨江路"],
                "步行承托":bpy.data.materials["R15 PBR · 水泥铺面 · 慢行与城市步道"],
                "原软地":paint,"花岗岩校道":masonry.make_material(masonry.NORTH,"plaza_stone")}
        for slot in prior.material_slots:
            old=slot.material.name if slot.material else ""
            name=next((text for text in colors if text in old),None)
            if name is not None:
                masonry.binding(slot,colors[name])
        prior["r17_display_finish"]="R15 source ground roles and registered appearance"
    copies={}
    for key in (DECK,PAVING,CITY+"GROUND/city_ground",CITY+"GROUND/registered_context",
                CITY+"GROUND/withheld_planting",CITY+"GROUND/edge_paving"):
        obj=objects[key]
        for slot in obj.material_slots:
            current=slot.material
            if current is None:
                continue
            if current.name not in copies:
                copies[current.name]=masked_preserve(current,paint)
            masonry.binding(slot,copies[current.name])
        obj["r17_display_finish"]="R15.1 registered place mask over preserved physical stone or civic finish"
    for key,obj in objects.items():
        if "r17_display_finish" not in obj:
            obj["r17_display_finish"]="R15 original civic PBR" if key.startswith(CITY) else "R15 arch and engraved recess PBR"
        if key.startswith(ARCH):
            obj["r17_finish_reference"]="R15 north gate masonry; original glyph depressions and local pigments"
    light_count=original_tunnel_lights(scene,group)
    planting=outside_trees(scene,children["planting"],objects)
    put(HERE/"北门材质及外树来源复核.json",{"civic_archive":road,"north_gate":architectural,"tunnel_and_slow_lights":light_count,
                                         "outside_tree_geometry":planting,"arch_physical_paving_is_retained":True})
