"""Read the six signed 705 lift shafts and the inside faces of their actual door meshes."""

from hashlib import file_digest
import gzip
import json
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LIB=ROOT/"实景精修/装配/实网格/000113.blend"
INDEX=ROOT/"实景精修/装配/构件定位/000113.json.gz"
FRAME=ROOT.parent/"全校高精度白模/批次23/000113_中大科技园二期/骨架尺度与坐标.json"
data=json.loads(FRAME.read_text(encoding="utf-8"))
O=Vector((*data["world_origin_sw"],0.))
U=Vector((*data["east_u_dir"],0.))
V=Vector((*data["north_v_dir"],0.))
UP=Vector((0.,0.,1.))

# Register stable reference points from this building's original six lift-core axes.
SHAFTS=((69.03,71.52,14.22,16.40,1),(69.03,71.52,16.60,19.25,1),
        (75.13,77.72,12.71,14.54,-1),(75.13,77.72,14.78,16.78,-1),
        (75.13,77.72,17.02,19.23,-1),(4.76,7.04,7.02,9.91,1))


def xyz(u,v,z):
    return O+u*U+v*V+z*UP


def uvz(q):
    d=q-O
    return [round(d.dot(U),6),round(d.dot(V),6),round(q.z,6)]


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def main():
    bpy.ops.wm.open_mainfile(filepath=str(LIB),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    with gzip.open(INDEX,"rt",encoding="utf-8") as f:
        meta=json.load(f)
    names={"B2-STRUCTURAL-SLAB",*(prefix+tail for prefix in ("B2","B1","L01") for tail in
                               ("-LIFT-FIXTURES","-CONCRETE-LIFT-SHAFTS","-LIFT-GUIDES-CAR-SILLS"))}
    bvhs={}
    for parts in meta["parts"].values():
        for row in parts:
            q=dict(zip(meta["columns"],row,strict=True))
            k=q["component_id"]
            if k not in names:
                continue
            ob=scene.objects[q["mesh"]]
            s,f=q["vertex_start"],q["face_start"]
            verts=[ob.matrix_world@v.co for v in ob.data.vertices[s:s+q["vertex_count"]]]
            faces=[tuple(v-s for v in p.vertices) for p in ob.data.polygons[f:f+q["face_count"]]]
            bvhs[k]=BVHTree.FromPolygons(verts,faces)
    records=[]
    for i,(a,b,c,d,sign) in enumerate(SHAFTS,1):
        uc,vc=(a+b)/2.,(c+d)/2.
        front=b if sign==1 else a
        back=a if sign==1 else b
        geometry=[]
        for floor,z in (("B2",7.32),("B1",10.72),("L01",14.10)):
            wall=bvhs[floor+"-CONCRETE-LIFT-SHAFTS"]
            leaves=bvhs[floor+"-LIFT-FIXTURES"]
            probe_height=z+1.12
            low=wall.ray_cast(xyz(uc,c+.30,probe_height),-V,.45)[0]
            high=wall.ray_cast(xyz(uc,d-.30,probe_height),V,.45)[0]
            closed=wall.ray_cast(xyz(back+sign*.32,vc+.22,probe_height),-sign*U,.52)[0]
            doors=[leaves.ray_cast(xyz(front-sign*.35,vc+v,elev),sign*U,.66)[0]
                   for v in (-.31,.27) for elev in (z+.42,z+1.72)]
            if not (low and high and closed and all(p is not None for p in doors)):
                raise ValueError(f"A live shaft {i} {floor} no longer matches the reference door and concrete walls")
            geometry.append({"floor":floor,"lower_side_inner":uvz(low),"upper_side_inner":uvz(high),
                             "back_wall_inner":uvz(closed),"door_leaf_inner_samples":[uvz(q) for q in doors]})
        low=bvhs["B2-STRUCTURAL-SLAB"].ray_cast(xyz(uc,vc,6.87),UP,.43)[0]
        top=bvhs["B2-STRUCTURAL-SLAB"].ray_cast(xyz(uc,vc,7.39),-UP,.18)[0]
        assert low is not None and top is not None
        records.append({"shaft":i,"direction_sign":sign,"nominal_opening_uv":[a,c,b,d],"doorplanes_and_wall_probes":geometry,
                        "B2_bottom_z":round(low.z,6),"B2_floor_z":round(top.z,6)})
        print(i,[g["door_leaf_inner_samples"][0][0] for g in geometry],round(top.z,5),flush=True)
    (HERE/"六个原电梯井与门内边.json").write_text(json.dumps({"source_sha256":sha(LIB),"shafts":records},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":main()
