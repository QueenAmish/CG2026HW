"""Verify saved roadway classification, connected feet and protected earlier geometry."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from read_r13 import COPY, PIN, SOURCE, HERE, WORK, get, log_key, open_baseline, sha, tris, visible, world_xyz, write
from road_r14 import CODE, ZONE, apply, faces, recipe


OUT=WORK/"R14道路独立复件.blend"
REPORT=HERE/"保存道路连通复验.json"
ASPHALT="R12 · 沥青 · 细粒密配"
SOIL={0,5,10,13,19,31,42,46,52,71,99,120,130,142}
JOINTS=(
    ("西夹道南段车行","asphalt",[(368.9,396.75),(369.8,408.9),(371.0,418.7)]),
    ("西T支路及主路过渡","asphalt",[(352.1,453.65),(363.8,452.87),(372.1,452.15),(373.2,463.3)]),
    ("西夹道草侧人行","hard",[(363.37,397.6),(363.72,407.3),(364.42,414.7),(364.58,417.5)]),
    ("馆东浅硬步带与原坡道","hard",[(474.71,444.6),(474.78,446.38),(474.88,448.75),(475.02,451.25)]),
    ("东球场横道至球场侧承托","hard",[(469.9,395.72),(476.65,395.72),(480.65,395.72),(484.79,395.65)]),
    ("东球场横道南缘步带","hard",[(472.56,389.06),(472.53,390.37),(472.33,391.16)]),
    ("松园路与东北支路老接点","hard",[(274.77,308.383),(285.42646,306.58910),(305.65,319.11),(317.78,326.60)]),
    ("松园路与南步道老接点","hard",[(341.68,297.602),(351.41969,296.03847),(354.22,288.46),(356.12,283.34)]),
)


def load(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.frame_set(1)
    return scene


def entities(scene):
    return {log_key(o):o for o in scene.objects if visible(o)}


def code_data(obj):
    return get(obj.data.attributes[CODE].data,"value",len(obj.data.polygons),np.int32)


def mesh_token(obj):
    p=world_xyz(obj)
    f,_,m=tris(obj)
    slots=[s.material.name if s.material else "" for s in obj.material_slots]
    h=sha256(p.astype("<f4").tobytes()+f.astype("<i4").tobytes()+m.astype("<i4").tobytes()+json.dumps(slots).encode())
    return h.hexdigest()


def protect(scene):
    wanted={
        r["id"] for r in json.loads((WORK/"道路保存网格索引.json").read_text(encoding="utf-8"))["road_protection"]
    }
    return {k:mesh_token(o) for k,o in entities(scene).items() if k in wanted}


class Roadbed:
    def __init__(self,scene):
        pp=[]
        ff=[]
        self.codes=[]
        self.materials=[]
        self.zones=[]
        offset=0
        for o in entities(scene).values():
            if CODE not in o.data.attributes:
                continue
            xyz=world_xyz(o)
            f=faces(o.data)
            code=code_data(o)
            l=[s.material.name if s.material else "" for s in o.material_slots]
            materials=np.array(l)[get(o.data.polygons,"material_index",len(f),np.int32)]
            z=o.data.attributes.get(ZONE)
            zones=get(z.data,"value",len(f),np.int32) if z else np.zeros(len(f),dtype=np.int32)
            pp.extend(xyz.tolist())
            ff.extend((f+offset).tolist())
            offset+=len(xyz)
            self.codes.extend(code.tolist())
            self.materials.extend(materials.tolist())
            self.zones.extend(zones.tolist())
        self.mesh=BVHTree.FromPolygons(pp,ff,all_triangles=True)
        self.ramp=[]
        for o in entities(scene).values():
            if log_key(o) in {"369-east-flush-ramp"}:
                t,_,_=tris(o)
                self.ramp.append(BVHTree.FromPolygons(world_xyz(o).tolist(),t.tolist(),all_triangles=True))

    def at(self,xy):
        x,y=xy
        for dx,dy in ((0.,0.),(.00008,0.),(-.00008,0.),(0.,.00008),(0.,-.00008)):
            pos=(float(x)+dx,float(y)+dy,54.)
            p,_,f,_=self.mesh.ray_cast(pos,(0.,0.,-1.),81.)
            if p is not None:
                support=float(p.z)
                hard_overlay=False
                for tree in self.ramp:
                    q,_,_,_=tree.ray_cast(pos,(0.,0.,-1.),81.)
                    hard_overlay|=bool(q is not None and support-.008<=q.z<=support+1.10)
                return support,self.codes[f],self.materials[f],self.zones[f],hard_overlay
        return None,-1,"",0,False


def old_fabric(before_scene,model):
    routes={}
    current=entities(before_scene)
    for desc in model["ground"]:
        o=current[desc["id"]]
        f=faces(o.data)
        keep=np.ones(len(f),dtype=bool)
        keep[np.array([int(i) for i in desc["faces"]])]=False
        raw=world_xyz(o)
        codes=code_data(o)
        mats=get(o.data.polygons,"material_index",len(f),np.int32)
        names=[s.material.name if s.material else "" for s in o.material_slots]
        routes[desc["id"]]={"world":raw,"keep":keep,"faces":f[keep],"codes":codes[keep],"mat_index":mats[keep],"mat_names":names}
    return routes


def exact_footprints(scene,frozen):
    keep={}
    current=entities(scene)
    for key,r in frozen.items():
        o=current[key]
        p=world_xyz(o)
        f=faces(o.data)
        n=len(r["keep"])
        masks=r["keep"]
        names=[s.material.name if s.material else "" for s in o.material_slots]
        checked=(
            np.array_equal(p[:len(r["world"])],r["world"]),
            np.array_equal(f[:n][masks],r["faces"]),
            np.array_equal(code_data(o)[:n][masks],r["codes"]),
            np.array_equal(get(o.data.polygons,"material_index",len(f),np.int32)[:n][masks],r["mat_index"]),
            names[:len(r["mat_names"])]==r["mat_names"],
        )
        if not all(checked):
            raise ValueError(f"R14 原顶点或证据域外原面出现漂移 {key} {checked}")
        keep[key]={"identical_original_vertices":len(r["world"]),"identical_non_target_triangles":int(masks.sum())}
    return keep


def scene_mesh(scene,model,before,after):
    by_name={r["index"]:r for r in model["repair_zones"]}
    summary={k:{"id":v["id"],"samples":0,"old_codes":Counter(),"max_height_difference_m":0.} for k,v in by_name.items()}
    for obj in entities(scene).values():
        attr=obj.data.attributes.get(ZONE)
        if attr is None:
            continue
        f=faces(obj.data)
        labels=get(attr.data,"value",len(f),np.int32)
        xyz=world_xyz(obj)
        source_codes=code_data(obj)
        indexes=get(obj.data.polygons,"material_index",len(f),np.int32)
        for i in np.flatnonzero(labels):
            zone=int(labels[i])
            rule=by_name[zone]
            material=obj.material_slots[indexes[i]].material
            if source_codes[i]!=rule["destination_code"] or material is None or material.name!=rule["destination_material"]:
                raise ValueError(f"局部裁面的面层和编号没有写入保存件 {rule['id']} {i}")
            point=xyz[f[i]].mean(axis=0)
            a=before.at(point[:2])
            b=after.at(point[:2])
            if a[0] is None or b[0] is None or abs(a[0]-b[0])>.010:
                raise ValueError(f"改变了实际连续承托 {rule['id']} {point.tolist()} {a} {b}")
            if b[1] in SOIL or b[2]!=rule["destination_material"]:
                # A very short float32 sliver can cast into the next seam on its
                # centroid. A larger misplaced surface is never accepted.
                tri=xyz[f[i],:2]
                cross=np.linalg.det(tri[1:]-tri[0])
                if abs(cross)>5.e-6:
                    raise ValueError(f"保存路面的第一击面层不符 {rule['id']} {point.tolist()} {b}")
                continue
            item=summary[zone]
            item["samples"]+=1
            item["old_codes"][str(a[1])]+=1
            item["max_height_difference_m"]=max(item["max_height_difference_m"],abs(a[0]-b[0]))
    if any(r["samples"]<6 for r in summary.values()):
        raise ValueError("新增面层缺少独立回读样点。")
    return list(summary.values())


def traverse(points,pitch=.18):
    vertices=np.array(points,dtype=float)
    samples=[]
    for a,b in zip(vertices[:-1],vertices[1:],strict=True):
        n=int(np.ceil(np.linalg.norm(b-a)/pitch))
        samples.extend(np.linspace(a,b,n,endpoint=False).tolist())
    return samples+[vertices[-1].tolist()]


def route_summary(model,before,after):
    e=model["photo_width_station_readback"]["E1"]
    axis=[np.asarray(s["edge_world_xy_m"]).mean(axis=0).tolist() for s in e]
    axis[0][1]+=.28
    axis[-1][1]-=.52
    routes=[*JOINTS,("东夹道连续车行至裁边","asphalt",axis)]
    out=[]
    for name,kind,pts in routes:
        rows=[]
        for xy in traverse(pts):
            left=before.at(xy)
            right=after.at(xy)
            if kind=="asphalt":
                test=lambda r:r[2]==ASPHALT
            else:
                test=lambda r:(r[1] not in SOIL and r[0] is not None) or r[-1]
            rows.append({"xyz_m":[*xy,right[0]],"initial_code":left[1],"saved_code":right[1],
                         "initial_continuous":test(left),"saved_continuous":test(right),
                         "base_height_delta_m":None if left[0] is None or right[0] is None else abs(left[0]-right[0]),
                         "saved_overlay_ramp":right[-1]})
        holes=[r for r in rows if not r["saved_continuous"]]
        out.append({"name":name,"target":kind,"path_controls":pts,"points":len(rows),
                    "new_hits":len(rows)-len(holes),"old_hits":sum(r["initial_continuous"] for r in rows),
                    "reopen_gaps":holes,"samples":rows})
    return out


def old_turf(scene,after,plan):
    boxes=[np.asarray(r["raw_photo_domain"]["coordinates"][0]) for r in plan["repair_zones"]]
    result=[]
    for key,o in entities(scene).items():
        if not key.startswith("R13/TURF/"):
            continue
        roots=world_xyz(o)
        near=np.zeros(len(roots),dtype=bool)
        for pp in boxes:
            near|=(roots[:,:2]>=pp.min(axis=0)).all(axis=1)&(roots[:,:2]<=pp.max(axis=0)).all(axis=1)
        offending=[]
        for i in np.flatnonzero(near):
            row=after.at(roots[i,:2])
            if row[3] and row[0] is not None and abs(roots[i,2]-row[0])<.06:
                offending.append(int(i))
        if offending:
            result.append({"id":key,"old_root_locations_in_new_hard_ground":len(offending),
                           "examples_xy_m":roots[offending[:12],:2].tolist()})
    return result


def main():
    model=recipe()
    s=open_baseline()
    before=Roadbed(s)
    intact=protect(s)
    fabric=old_fabric(s,model)
    if "--build" in sys.argv:
        r=apply(s)
        if r!=apply(s):
            raise ValueError("道路重入回执有差别。")
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT),relative_remap=False,compress=True)
    s=load(OUT)
    after=Roadbed(s)
    if intact!=protect(s):
        raise ValueError("旧铺石、交通标线及台阶等实体发生改变。")
    direct=scene_mesh(s,model,before,after)
    supports=exact_footprints(s,fabric)
    paths=route_summary(model,before,after)
    turf=old_turf(s,after,model)
    if sha(SOURCE)!=PIN or sha(COPY)!=PIN:
        raise ValueError("只读源文件校验值变化。")
    data={"source_sha256":PIN,"saved_sha256":sha(OUT),"protected_existing_fingerprints":intact,"outside_patches":supports,
          "new_material_readback":direct,"longitudinal_and_contact_probes":paths,"old_R13_turf_to_coordinate":turf}
    write(REPORT,data)
    print("R14 READBACK",[(r["id"],r["samples"],r["max_height_difference_m"]) for r in direct],flush=True)
    print("R14 ROUTES",[(r["name"],r["old_hits"],r["new_hits"],r["points"],[g["xyz_m"] for g in r["reopen_gaps"][:3]]) for r in paths],flush=True)
    print("R14 R13 TURF INPUT",[(r["id"],r["old_root_locations_in_new_hard_ground"]) for r in turf],flush=True)


if __name__=="__main__":
    main()
