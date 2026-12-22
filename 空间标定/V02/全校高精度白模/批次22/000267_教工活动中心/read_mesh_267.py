"""Read saved 610 and its neighbor in shared campus coordinates."""
import hashlib,json
from pathlib import Path
import sys
import bpy

def read_geometry(obj,filter_highest=False):
    obj.data.calc_loop_triangles()
    coords=[tuple(obj.matrix_world@v.co) for v in obj.data.vertices]
    top=max(v[2] for v in coords)
    triangles=[[coords[i] for i in tri.vertices] for tri in obj.data.loop_triangles
               if not filter_highest or all(abs(coords[i][2]-top)<.002 for i in tri.vertices)]
    return triangles

def model_snapshot(folder, own):
    model=folder/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(model),load_ui=False)
    collection=bpy.data.collections["Campus_Model"]
    meshes=[o for o in collection.all_objects if o.type=="MESH"]
    areas={}
    for o in meshes:
        role=o.get("role")
        identity=o.get("component_id","")
        if role=="site" or identity=="610-deck-1" or not own and role in {"floor","floor_slab","base_slab","base","ground"}:
            tri=read_geometry(o,role!="site")
            if tri:
                areas[identity]={"role":role,"label":o.get("model_level"),"triangles":tri}
    solid=[o for o in meshes if o.get("role") in {"wall","floor","foundation","stair","canopy"} and not o.get("room_id")]
    with model.open("rb") as f:
        sha=hashlib.file_digest(f,"sha256").hexdigest()
    return {"sha256":sha,"areas":areas,"structure_mesh_count":len(solid)}

if __name__=="__main__":
    home,neighbor,result=map(Path,sys.argv[sys.argv.index("--")+1:])
    record={"610":model_snapshot(home,True),"609":model_snapshot(neighbor,False)}
    result.write_text(json.dumps(record,separators=(",",":")),encoding="utf8")
