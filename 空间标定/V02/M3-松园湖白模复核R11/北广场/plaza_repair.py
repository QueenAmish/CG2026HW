"""Restore the evidenced north forecourt surface and append the authentic R09 369 exterior."""

import json
import math
from pathlib import Path

import bpy
import numpy as np

try:
    from inspect_plaza import HERE, R09, SITE_ID, GYM_ID, append_gym, digest, ground, hit, read, triangles, tree, vertices
except ModuleNotFoundError:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from inspect_plaza import HERE, R09, SITE_ID, GYM_ID, append_gym, digest, ground, hit, read, triangles, tree, vertices


REVISION = "R11-NORTH-PLAZA-01"
CONTEXT_ID = "R11/PLAZA/R09-GYM369-NORTH-GROUND"
PAVING = "松园 · 松涛园广场大板"
MEADOW = "松园 · 湖畔草坡"
PAVED_CODES = {7, 8, 14, 15}
SOIL_CODES = {0, 10, 13, 19, 31, 42, 46, 52, 71, 99, 120, 130}
EPS = 1.e-8


def cross(a,b):
    return a[0]*b[1]-a[1]*b[0]


def area(v):
    if len(v)<3:
        return 0.
    return abs(sum(cross(a,b) for a,b in zip(v,[*v[1:],v[0]],strict=True)))*.5


def prune(nodes):
    out=[]
    for p in nodes:
        if not out or np.linalg.norm(p[:2]-out[-1][:2]) > EPS:
            out.append(p)
    if len(out)>1 and np.linalg.norm(out[0][:2]-out[-1][:2]) < EPS:
        out.pop()
    return out if area(out)>1.e-7 else []


def split_halfspace(poly, a, b):
    left,right=[],[]
    direction=b-a
    vals=[cross(direction,p[:2]-a) for p in poly]
    for i,p in enumerate(poly):
        j=(i+1)%len(poly); q=poly[j]
        f,g=vals[i],vals[j]
        if abs(f)<=EPS:
            left.append(p);right.append(p)
        elif f>0.:
            left.append(p)
        else:
            right.append(p)
        if (f>EPS and g<-EPS) or (f<-EPS and g>EPS):
            cut=p+(q-p)*(f/(f-g))
            left.append(cut);right.append(cut)
    return prune(left),prune(right)


def partition(poly, clip):
    inside=poly
    outside=[]
    for a,b in zip(clip,np.roll(clip,-1,axis=0),strict=True):
        if not inside:
            break
        inside,remainder=split_halfspace(inside,a,b)
        if remainder:
            outside.append(remainder)
    return inside,outside


def filter_masks(data):
    result={}
    for kind, cells in data["accepted_mask_triangles"].items():
        values=np.asarray(cells,dtype=np.float64)
        result[kind]=(values,values.min(axis=1),values.max(axis=1))
    return result


def candidates(mask, points):
    cells,lo,hi=mask
    a,b=points[:,:2].min(0),points[:,:2].max(0)
    return cells[np.all((lo <= b+EPS)&(hi >= a-EPS),axis=1)]


def contact_grade(ground_obj, co, tri, scene, plan):
    # The 359 / 369 stair bases already share the surveyed display terrain here.
    cast=tree(co,tri)
    metadata=read(R09/"装配记录/000277.json")
    support=[]
    for sample in metadata["site_contacts"]:
        if sample["id"] not in {"southwest","southeast","south_approach","east_shoe"}:
            continue
        x,y,z=sample["xyz"]
        found=hit(cast,(x,y))
        support.append({"id":"369/"+sample["id"],"xy_m":[x,y],"model_expected_z_m":z,
                        "current_r10_ground_z_m":None if found is None else found[0],
                        "delta_m":None if found is None else found[0]-z})
    landing=next((o for o in scene.objects if o.get("component_id")=="north-fan-steps" and o.get("part_id","").endswith("000278")),None)
    if landing is None:
        raise ValueError("无法找到松涛园北广场的保存踏步。")
    q=vertices(landing)
    lower=q[:,2].min()
    step_top=np.unique(np.round(q[:,2],5))
    foot=hit(cast,(402.0,374.30))
    support.append({"id":"359/north_stair_foot","xy_m":[402.,374.30],"model_plinth_lowest_z_m":float(lower),
                    "current_r10_ground_z_m":None if foot is None else foot[0],"step_levels_m":step_top.tolist()})
    return support


def build_ground_mesh(obj, co, tri, prior_codes, mask):
    slots=[m.name for m in obj.data.materials]
    target_indices={"paving":slots.index(PAVING),"lawn":slots.index(MEADOW)}
    keep=obj.data
    if len(keep.polygons) != len(tri):
        raise ValueError("R11 需在连续三角面上裁分北广场。")
    old_material=np.empty(len(tri),dtype=np.int32)
    old_smooth=np.empty(len(tri),dtype=bool)
    keep.polygons.foreach_get("material_index",old_material)
    keep.polygons.foreach_get("use_smooth",old_smooth)

    points=co.tolist()
    keys={tuple(np.round(p,6)):i for i,p in enumerate(co)}
    primary=tri.tolist(); extra=[]
    code1=prior_codes.tolist(); code2=[]
    mat1=old_material.tolist(); mat2=[]
    origin1=list(range(len(tri))); origin2=[]
    changed_area={"paving":0.,"lawn":0.}
    tagged={"paving":[],"lawn":[]}
    originals=[]
    a0,a1=np.array((369.68,355.7)),np.array((472.1,406.0))
    candidates_faces=co[tri,:2]
    relevant=np.all((candidates_faces.max(1)>=a0)&(candidates_faces.min(1)<=a1),axis=1)

    def vertex_index(p):
        key=tuple(np.round(p,6))
        existing=keys.get(key)
        if existing is None:
            existing=len(points)
            keys[key]=existing
            points.append(list(p))
        return existing

    for i in np.flatnonzero(relevant):
        code=int(prior_codes[i])
        kind="paving" if code in SOIL_CODES else "lawn" if code in PAVED_CODES else None
        if kind is None:
            continue
        patch=co[tri[i]]
        near=candidates(mask[kind],patch)
        if not len(near):
            continue
        pending=[list(patch)]
        changed=[]
        for piece in near:
            remain=[]
            for small in pending:
                inside,outside=partition(small,piece)
                if inside:
                    changed.append(inside)
                    remain.extend(outside)
                else:
                    remain.append(small)
            pending=remain
            if not pending:
                break
        if not changed or sum(map(area,changed))<.0005:
            continue
        changed_area[kind]+=sum(map(area,changed))
        finish_value=14 if kind=="paving" else 10
        recorded=[(poly,code,old_material[i],False) for poly in pending]
        recorded.extend((poly,finish_value,target_indices[kind],True) for poly in changed)
        output=[]
        for poly,label,material,new_patch in recorded:
            ids=[vertex_index(p) for p in poly]
            for j in range(1,len(ids)-1):
                row=(ids[0],ids[j],ids[j+1])
                if len(set(row))==3 and area([points[ix] for ix in row])>1.e-7:
                    output.append((row,label,material,new_patch))
        if not output:
            raise ValueError(f"广场界线丢失 R10 原面 {i}")
        originals.append(int(i))
        for j,(row,label,material,new_patch) in enumerate(output):
            if j==0:
                primary[i]=row;code1[i]=label;mat1[i]=material
                if new_patch:
                    tagged[kind].append(int(i))
            else:
                if new_patch:
                    tagged[kind].append(len(primary)+len(extra))
                extra.append(row);code2.append(label);mat2.append(material);origin2.append(int(i))

    reshaped=bpy.data.meshes.new("R11 北广场 · 连续米制三角面")
    reshaped.from_pydata(points,[],[*primary,*extra])
    reshaped.update()
    if reshaped.validate(verbose=False):
        raise ValueError("北广场新面验证发现退化面或重复面。")
    for mat in keep.materials:
        reshaped.materials.append(mat)
    reshaped.polygons.foreach_set("material_index",np.asarray([*mat1,*mat2],dtype=np.int32))
    src_index=np.asarray([*origin1,*origin2],dtype=np.int32)
    reshaped.polygons.foreach_set("use_smooth",np.ascontiguousarray(old_smooth[src_index]))
    for old in keep.attributes:
        if old.domain!="FACE" or old.name.startswith(".") or old.name in {"source_surface_code","material_index","sharp_face"}:
            continue
        typ={"INT":np.int32,"FLOAT":np.float32,"BOOLEAN":bool}.get(old.data_type)
        if typ is None:
            continue
        v=np.empty(len(tri),dtype=typ)
        old.data.foreach_get("value",v)
        new=reshaped.attributes.new(old.name,old.data_type,"FACE")
        new.data.foreach_set("value",np.ascontiguousarray(v[src_index]))
    codes=reshaped.attributes.new("source_surface_code","INT","FACE")
    codes.data.foreach_set("value",np.asarray([*code1,*code2],dtype=np.int32))
    project(reshaped,np.asarray(points))
    reshaped.update()
    obj.data=reshaped
    details={"original_ground_faces":len(tri),"result_ground_faces":len(reshaped.polygons),"original_vertex_count":len(co),
             "added_vertices":len(points)-len(co),"reclassified_original_faces":len(originals),
             "restored_paving_area_m2":changed_area["paving"],"confirmed_lawn_area_corrected_m2":changed_area["lawn"],
             "ground_z_changes":0,"changed_old_face_ids":originals,"paving_face_count":len(tagged["paving"]),"lawn_face_count":len(tagged["lawn"])}
    return details,tagged


def project(mesh, points):
    angle=math.radians(-9.82671);c,s=math.cos(angle),math.sin(angle)
    uvs=(points[:,:2]-[258.,347.])@np.asarray(((c,-s),(s,c)))
    ref=np.empty(len(mesh.loops),dtype=np.int32)
    mesh.loops.foreach_get("vertex_index",ref)
    layer=mesh.uv_layers.new(name="R10 场地米制", do_init=False)
    layer.uv.foreach_set("vector",np.ascontiguousarray(uvs[ref].ravel(),dtype=np.float32))


def context_strip(parent, data, finish):
    doc=data["retained_r09_support"]
    source=HERE/doc["asset"]
    if digest(source)!=doc["asset_sha256"]:
        raise ValueError("369 外围北侧场地条带指纹与预审不符。")
    with np.load(source) as f:
        xyz,faces=f["vertices"],f["faces"]
    mesh=bpy.data.meshes.new("R11 · 369 馆北侧 R09 接地")
    mesh.from_pydata(xyz.tolist(),[],faces[:,:3].tolist())
    mesh.update()
    mats=[m.name for m in finish]
    for m in finish:
        mesh.materials.append(m)
    indexes={"paving":mats.index(PAVING),"lawn":mats.index(MEADOW),"lane":mats.index("松园 · 回转道灰石"),
             "walk":mats.index("松园 · 园路小料石")}
    styles={1:"walk",2:"lane",7:"paving",8:"paving",9:"lane",15:"paving"}
    mesh.polygons.foreach_set("material_index",[indexes[styles.get(c,"lawn")] for c in faces[:,3]])
    mesh.polygons.foreach_set("use_smooth",np.ones(len(faces),dtype=bool))
    mesh.attributes.new("source_surface_code","INT","FACE").data.foreach_set("value",np.ascontiguousarray(faces[:,3]))
    project(mesh,xyz)
    mesh.update()
    obj=bpy.data.objects.new(mesh.name,mesh)
    parent.objects.link(obj)
    obj["component_id"]=CONTEXT_ID
    obj["part_id"]=GYM_ID
    obj["geometry_revision"]=REVISION
    obj["source_sha256"]=doc["source_r09_sha256"]
    return obj


def point_tree_reservations(scene, co, tri, codes, tags):
    roots=[]
    resolved=tree(co,tri)
    paving=set(tags["paving"])
    for obj in scene.objects:
        cid=obj.get("id",obj.get("entity_id",obj.get("component_id","")))
        if obj.type!="EMPTY" or not str(cid).startswith(("R10-T-","R10-U-","R10-BUFFER")):
            continue
        x,y,z=obj.matrix_world.translation
        if not (370.3<=x<=472.3 and 355.9<=y<=406.):
            continue
        sampled=hit(resolved,(x,y))
        if sampled is not None:
            code=int(codes[sampled[1]])
            if code in PAVED_CODES or code in {2,9,201,204}:
                roots.append({"id":cid,"xyz_m":[x,y,z],"surface_code":code,"new_paving":sampled[1] in paving})
    return roots


def apply(scene):
    """Apply to the current R10/R11 copy, after road topology edits, with no disk writes."""
    if scene.get("r11_north_plaza_revision")==REVISION:
        return json.loads(scene["r11_north_plaza_receipt"])
    data=read(HERE/"广场边线.json")
    obj,co,tri,codes=ground(scene)
    if not np.allclose(np.asarray(obj.matrix_world),np.eye(4)):
        raise ValueError("北广场需要 V01 米制地表矩阵。")
    footing=contact_grade(obj,co,tri,scene,data)
    arrangement, tags=build_ground_mesh(obj,co,tri,codes,filter_masks(data))
    group=bpy.data.collections.new("R11 · 北广场与369邻接")
    scene.collection.children.link(group)
    exterior, record, outgoing=append_gym(scene)
    group.children.link(exterior)
    strip=context_strip(group,data,list(obj.data.materials))
    bpy.context.view_layer.update()
    _, modified, f, cp=ground(scene)
    roots=point_tree_reservations(scene,modified,f,cp,tags)
    audit={"revision":REVISION,"plaza_ids":data["hard_ids"],"plaza_bounds_xy_m":data["plaza_bounds_xy_m"],
           "reference_gym":{"part_id":record["part_id"],"official_campus_building":369,"collection":exterior.name,
                            "source_r09_asset_sha256":record["asset_sha256"],"exterior_meshes":sum(o.type=="MESH" for o in exterior.all_objects if o),
                            "excluded_duplicate_support_geometry":outgoing,"support_context_mesh":strip["component_id"],
                            "support_context_bounds_xy_m":data["working_context_outside_R10_xy_m"]},
           "geometry":arrangement,"entrance_footings":footing,"road_interface":data["road_interface"],
           "trees_to_coordinate_on_hard_area":roots}
    scene["r11_north_plaza_revision"]=REVISION
    # The compact scenario receipt is saved in the host. Full face IDs are returned to its manifest.
    summary=json.loads(json.dumps(audit,ensure_ascii=False,allow_nan=False))
    scene["r11_north_plaza_receipt"]=json.dumps(summary,ensure_ascii=False,allow_nan=False)
    return summary
