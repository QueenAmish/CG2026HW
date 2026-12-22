"""Identify the signed road, roadside, or legacy surface at regional check-image pixels."""

from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from peek_roads import context,hide_archived_preview
from road_detail_data import HERE,WHITE,cid,read,write

SAMPLES={
    "园东路机道边缘":[(415,344),(493,357),(573,388),(620,365),(641,332),(705,346),
                        (409,381),(255,357),(469,303),(772,382),(613,500),(490,419)],
    "岭南路东段人眼":[(296,426),(398,400),(440,406),(593,407),(343,328),(193,348),(182,271)],
}


def main():
    bpy.ops.wm.open_mainfile(filepath=str(WHITE),use_scripts=False,load_ui=False)
    scene=bpy.context.scene
    context(scene,["YD-L","LN-E"])
    scene.view_layers[0].update()
    deps=bpy.context.evaluated_depsgraph_get()
    poses=read(HERE/"静态核图"/"白模"/"站位.json")["images"]
    zones={}
    for name,pixels in SAMPLES.items():
        pose=poses[name]
        loc=Vector(pose["eye"])
        rot=(Vector(pose["aim"])-loc).to_track_quat("-Z","Y")
        local=[]
        for x,y in pixels:
            ray=Vector(((x/870-.5)*36/pose["lens_mm"],(.5-y/570)*36/pose["lens_mm"]*570/870,-1.))
            hit,at,n,face,obj,_=scene.ray_cast(deps,loc,(rot@ray).normalized(),distance=300)
            if not hit:
                continue
            mesh=obj.evaluated_get(deps)
            slot=mesh.material_slots[mesh.data.polygons[face].material_index].material
            local.append({"pixel":[x,y],"object":cid(obj),"name":obj.name,"world":[round(p,4) for p in at],
                          "normal":[round(u,3) for u in n],"material":slot.name if slot else "",
                          "face":face,"role":obj.get("environment_role")})
        zones[name]=local
    old=hide_archived_preview(scene)
    scene.view_layers[0].update()
    deps=bpy.context.evaluated_depsgraph_get()
    for name,records in zones.items():
        pose=poses[name]
        loc=Vector(pose["eye"])
        rot=(Vector(pose["aim"])-loc).to_track_quat("-Z","Y")
        for point in records:
            x,y=point["pixel"]
            ray=Vector(((x/870-.5)*36/pose["lens_mm"],(.5-y/570)*36/pose["lens_mm"]*570/870,-1.))
            hit,at,n,face,obj,_=scene.ray_cast(deps,loc,(rot@ray).normalized(),distance=300)
            point["effective_hit"]={
                "object":cid(obj),"face":face,"world":[round(p,4) for p in at],
                "material":obj.material_slots[obj.data.polygons[face].material_index].material.name
            } if hit and face>=0 and obj.type=="MESH" and len(obj.material_slots) else None
    write(HERE/"原站位路缘像素回读.json",{"archived_preview_excluded":old,"comparison":zones})
    print("ROAD_PIXELS",[(k,[(a["pixel"],a["object"],a["material"]) for a in v]) for k,v in zones.items()],flush=True)


if __name__=="__main__":
    main()
