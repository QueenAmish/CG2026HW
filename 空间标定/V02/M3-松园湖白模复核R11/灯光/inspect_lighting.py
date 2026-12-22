"""Read the locked scene's optical sources and the original fixture meshes."""

from collections import Counter, defaultdict
from hashlib import file_digest
import json
from pathlib import Path

import bpy
import numpy as np


HERE=Path(__file__).resolve().parent
R11=HERE.parent
R10=R11.parent/"M3-松园湖精修R10"
BASE=R10/"松园湖_实景样板R10.blend"
SHA="974ec07cb1ea08c6929f386b9a2b139435dee206d21b3864cfefe44de50339c7"


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def open_base():
    if digest(BASE)!=SHA:
        raise ValueError("R11 灯光盘点依赖锁定的 R10 母件。")
    bpy.ops.wm.open_mainfile(filepath=str(BASE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.frame_set(1)
    return scene


def xyz(obj):
    coords=np.empty(3*len(obj.data.vertices),dtype=np.float32)
    obj.data.vertices.foreach_get("co",coords)
    transform=np.asarray(obj.matrix_world)
    return coords.reshape((-1,3)) @ transform[:3,:3].T + transform[:3,3]


def emits(material):
    out=[]
    if not material or not material.use_nodes:
        return out
    for n in material.node_tree.nodes:
        s=n.inputs.get("Emission Strength") if n.type=="BSDF_PRINCIPLED" else n.inputs.get("Strength") if n.type=="EMISSION" else None
        if s:
            value=float(s.default_value)
            if value>0.000001 or s.is_linked or n.type=="EMISSION":
                out.append({"node":n.name,"type":n.type,"socket":s.name,"value":value,"linked":s.is_linked})
    return out


def main():
    scene=open_base()
    lights=[]
    appearances=defaultdict(list)
    fixtures=[]
    extra=[]
    for ob in scene.objects:
        key=ob.get("component_id",ob.name)
        part=ob.get("part_id","")[-6:]
        if ob.type=="LIGHT":
            lights.append({"name":ob.name,"component":key,"source_component":ob.get("source_component"),
                           "type":ob.data.type,"energy":ob.data.energy,"xyz":list(ob.matrix_world.translation),
                           "data_users":ob.data.users})
        if ob.type!="MESH":
            continue
        slots=[s.material.name if s.material else None for s in ob.material_slots]
        for s in ob.material_slots:
            if s.material and emits(s.material):
                appearances[s.material.name].append({"object":ob.name,"component":key,"part":part})
        if (part=="000274" and any(t in key.lower() for t in ("lantern","lamp","salon-light","gallery-light")) or
            key.startswith("R10.GARDEN.songtao.south.lamp.")):
            p=xyz(ob)
            obj_record={"name":ob.name,"id":key,"part":part,"materials":slots,
                        "min_xyz":p.min(axis=0).tolist(),"max_xyz":p.max(axis=0).tolist(),
                        "mesh_users":ob.data.users,"world_matrix":[list(row) for row in ob.matrix_world]}
            lenses=[]
            for j,s in enumerate(ob.material_slots):
                material=s.material
                if material and not any(x in material.name.lower() for x in ("metal","暗框","铁","holder","mount")):
                    selected=[np.mean(p[list(f.vertices)],axis=0).tolist() for f in ob.data.polygons if f.material_index==j]
                    lenses.append({"slot":j,"name":material.name,"faces":len(selected),"face_centers":selected})
            obj_record["lens_candidates"]=lenses
            fixtures.append(obj_record)
        if (part=="000278" and any(t in key.lower() for t in ("light","lamp","illumination","ceiling")) or
            part=="000287" and any(t in key.lower() for t in ("light","lamp"))):
            extra.append({"name":ob.name,"id":key,"part":part,"room":ob.get("room_id",""),
                          "level":ob.get("level_id",""),"materials":slots})

    all_emissive={k:{"sockets":emits(bpy.data.materials[k]),"objects":owners} for k,owners in appearances.items()}
    payload={"sha256":SHA,"lights":lights,"emissive_materials":all_emissive,"fixtures":fixtures,"other_lenses":extra,
             "world_nodes":[[n.name,n.type] for n in scene.world.node_tree.nodes],
             "frame_range":[scene.frame_start,scene.frame_end]}
    (HERE/"初始照明库存.json").write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("LAMP INVENTORY",len(lights),Counter(l["type"] for l in lights),len(fixtures),len(all_emissive),len(extra),flush=True)


if __name__=="__main__":
    main()
