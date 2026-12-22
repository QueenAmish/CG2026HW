"""Extract actual original boundary edges of the two shore meshes at the diagnosed seam."""

from collections import defaultdict
import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_west_step171 import HERE,Reader,append_scene,coords

AX=((-461.,-407.2,11.45),(-455.8,-401.,13.25))
RING="R171/609/WESTLAKE/FRONTAGE-WATER/CONTINUOUS-SHOULDER"
FIELD="E-02 N-02 · 接地与绿地"
WATER="R171/609/WESTLAKE/FRONTAGE-WATER"


def visible_id(obj):
    return obj.get("component_id") or obj.name


def overlaps(points):
    lo,hi=AX
    return all(min(p[k] for p in points)<=hi[k] and max(p[k] for p in points)>=lo[k] for k in range(3))


def harvest(obj):
    data=obj.data
    transform=obj.matrix_world
    verts=[transform @ v.co for v in data.vertices]
    pts=[tuple(round(x,5) for x in v) for v in verts]
    used=defaultdict(list)
    found={}
    for f in data.polygons:
        ordered=[pts[i] for i in f.vertices]
        if not overlaps(ordered):
            continue
        slot=obj.material_slots[f.material_index].material
        material=slot.name if slot else None
        n=(transform.inverted_safe().to_3x3().transposed() @ f.normal).normalized()
        xyz=[coords(verts[i]) for i in f.vertices]
        found[f.index]={"slot":f.material_index,"material":material,"world_vertices":xyz,"normal":coords(n)}
        for a,b in zip(ordered,ordered[1:]+ordered[:1],strict=True):
            if a!=b:
                used[tuple(sorted((a,b)))].append(f.index)
    alone=[{"xyz":list(k),"face":p[0],"material":found[p[0]]["material"],"normal":found[p[0]]["normal"]}
           for k,p in used.items() if len(p)==1 and overlaps(k)]
    return {"name":obj.name,"key":visible_id(obj),"candidate_faces":found,"boundary_edges":alone}


def main():
    scene,selected=append_scene(figsize=False)
    capture={visible_id(o):harvest(o) for o in selected if o.type=="MESH" and visible_id(o) in {FIELD,RING,WATER}}
    reader=Reader(scene)
    from mathutils import Vector
    sunny=[]
    for x in (-459.1,-458.9,-458.7,-458.5,-458.3,-458.1,-457.9,-457.7,-457.5):
        for y in (-404.8,-404.5,-404.2,-403.9,-403.6,-403.3,-403.,-402.7):
            hits=reader.trace(Vector((x,y,14.)),Vector((0.,0.,-1.)),2,3.5)
            sunny.append({"xy":[x,y],"hits":hits})
    (HERE/"破口两侧现存边线与局部网格.json").write_text(json.dumps({"meshes":capture,"upright_sections":sunny},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("west seam meshes",[(k,len(v["candidate_faces"]),len(v["boundary_edges"])) for k,v in capture.items()],flush=True)


if __name__=="__main__":main()
