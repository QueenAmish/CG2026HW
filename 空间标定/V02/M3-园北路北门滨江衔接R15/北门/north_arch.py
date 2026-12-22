"""Carry the R07 stone geometry forward with the documented 2016 inscriptions."""

import json
from pathlib import Path
import sys

import bpy
from mathutils.geometry import tessellate_polygon
import numpy as np


HERE=Path(__file__).resolve().parent
V02=HERE.parents[1]
R07=V02/"M3-北门广场精修R07"
R09=V02/"M3-核心区步行接合R09"
sys.path[:0]=[str(R07),str(R09/"共用")]
bytecode_state=sys.dont_write_bytecode
try:
    sys.dont_write_bytecode=True
    import stone_arch
    from stone_arch import Arch, Draft, KEY, font_cutter
finally:
    sys.dont_write_bytecode=bytecode_state


PART="SYSU-SC-R15-PART-NORTH-GATE"
ENTITY="SYSU-SC-R15-LANDMARK-NORTH-GATE"
REVISION="SYSU-SC-R15-NORTH-ARCH-D01"


def cfg():
    return json.loads((R07/"北门参数.json").read_text(encoding="utf-8-sig"))


def vector_triangles(polygons):
    original_vertices=[v for loop in polygons for v in loop]
    return [tuple(original_vertices[v] if isinstance(v,int) else v for v in triangle)
            for triangle in tessellate_polygon(polygons)]


class SavedArch(Arch):
    def add(self,code,label,draft,smooth=False):
        obj=super().add(code,label,draft,smooth)
        obj["part_id"]=PART
        obj["entity_id"]=ENTITY
        obj["source_geometry_revision"]=obj["geometry_revision"]
        obj["geometry_revision"]=REVISION
        obj["evidence_state"]="photo_estimated"
        return obj

    def lettering(self,v,side,body):
        outer=1 if v>0 else -1
        slab=Draft()
        visible_face=v+outer*.465
        slab.block(0.,visible_face-outer*.150,6.494,8.244,5.70,.300,3,.014)
        plate=self.add(side+"/inscription",f"北门牌坊 · {side}重刊凹刻题额",slab)
        date="中華民國二十四年二月一日" if outer>0 else "中華民國二十四年春"
        author="鄒魯敬書"
        layouts=[(body[::-1],0.,7.36,4.36,.695 if outer>0 else .587),
                 ("\n".join(date),-2.46*outer,7.32,.106,1.30 if outer>0 else 1.185),
                 ("\n".join(author),2.46*outer,7.25,.129,.69)]
        vertices=[]
        polygons=[]
        for text,x,z,w,h in layouts:
            p,_,f=font_cutter(self,text,outer,visible_face+outer*.010,z,w,h)
            delta=np.asarray(self.world((x,0,0)))-np.asarray(self.world((0,0,0)))
            polygons.extend(tuple(len(vertices)+i for i in indices) for indices in f)
            vertices.extend(tuple(np.asarray(q)+delta) for q in p)
        cavity=bpy.data.meshes.new(side+"题额凹字刀形")
        cavity.from_pydata(vertices,[],polygons)
        tool=bpy.data.objects.new(cavity.name,cavity)
        self.group.objects.link(tool)
        modifier=plate.modifiers.new("正反题刻凿深","BOOLEAN")
        modifier.operation="DIFFERENCE"
        modifier.solver="EXACT"
        modifier.object=tool
        bpy.context.view_layer.update()
        graph=bpy.context.evaluated_depsgraph_get()
        mesh=bpy.data.meshes.new_from_object(plate.evaluated_get(graph),depsgraph=graph)
        if len(mesh.polygons)<160:
            raise RuntimeError("Re-cut title did not yield a sufficiently detailed engraved mesh")
        plate.modifiers.clear()
        before=plate.data
        plate.data=mesh
        bpy.data.meshes.remove(before)
        bpy.data.objects.remove(tool,do_unlink=True)
        bpy.data.meshes.remove(cavity)
        plate["reading_order"]=body
        plate["inscribed_date"]=date
        plate["inscribed_author"]=author
        plate["evidence_state"]="photo_estimated"
        plate["source_ids_json"]='["NORTH-2016-RECUT","NORTH-FRONT-LOCAL","NORTH-2026-COMMONS"]'
        plate["phrase_state"]="documented"
        plate["glyph_stroke_form"]="estimated from regular script; photographic plaque dimensions pinned"
        plate["role"]="inscription"


def append_arch(scene,group):
    rule=cfg()
    arch=SavedArch(group,rule)
    native=stone_arch.tessellate_polygon
    try:
        stone_arch.tessellate_polygon=vector_triangles
        arch.build()
    finally:
        stone_arch.tessellate_polygon=native
    return {"source_prefix":KEY,"revision":REVISION,"objects":len(arch.record),
            "source_location_xy_m":rule["photo_constrained_gate_center_xy_m"],
            "seat_target_z_m":rule["arch_footing_display_z_m"],
            "title_phrases":[rule["front_inscription_reading_order"],rule["rear_inscription_reading_order"]]}
