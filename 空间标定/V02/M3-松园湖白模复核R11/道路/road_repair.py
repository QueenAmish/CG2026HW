"""Join the verified road and apron patches directly into the R10 terrain mesh."""

import gzip
from hashlib import sha256
import json
from pathlib import Path

import numpy as np


HERE=Path(__file__).resolve().parent
DATA=HERE/"道路裁切数据.json.gz"
ROUNDING=100000.
GROUND="R10/SITE/GROUND"


def _get(data,attribute,length,kind):
    out=np.empty(length,dtype=kind)
    data.foreach_get(attribute,out)
    return out


def _coords(mesh):
    return _get(mesh.vertices,"co",3*len(mesh.vertices),np.float32).reshape(-1,3)


def _faces(mesh):
    if len(mesh.loops)!=len(mesh.polygons)*3:
        raise ValueError("R11 道路载体必须是原连续三角面。")
    return _get(mesh.loops,"vertex_index",len(mesh.loops),np.int32).reshape(-1,3)


def _face_signature(xyz,faces):
    checker=sha256(np.asarray(xyz[:,:2],dtype="<f4").tobytes())
    checker.update(np.asarray(faces,dtype="<i4").tobytes())
    return checker.hexdigest()


def _material_for(code_slots,code_by_face,mat_by_face):
    remap={}
    for road_code,source_code in code_slots.items():
        indices=np.unique(mat_by_face[code_by_face==source_code])
        if len(indices)!=1:
            raise ValueError(f"R11 路面在保存材质槽中无唯一来源 {source_code}：{indices.tolist()}")
        remap[int(road_code)]=int(indices[0])
    return remap


def _replace_mesh(ground,plan):
    import bpy

    old=ground.data
    if not np.allclose(np.asarray(ground.matrix_world),np.eye(4),atol=1.e-9,rtol=0):
        raise ValueError("R11 路面载体必须是 V01 米制世界坐标。")
    original=_coords(old)
    original_faces=_faces(old)
    if _face_signature(original,original_faces)!=plan["ground_triangle_signature"]:
        raise ValueError("R11 道路裁切必须先施于 R10 974ec07c 地表，再施广场或邻接变更。")
    code=_get(old.attributes["source_surface_code"].data,"value",len(original_faces),np.int32)
    mat=_get(old.polygons,"material_index",len(original_faces),np.int32)
    smooth=_get(old.polygons,"use_smooth",len(original_faces),np.bool_)
    remap=_material_for(plan["source_base_material_code"],code,mat)
    tracks={layer.name:_get(layer.uv,"vector",len(old.loops)*2,np.float32).reshape(-1,3,2)
            for layer in old.uv_layers}

    vertices=original.tolist()
    out_faces=original_faces.tolist()
    out_code=code.tolist()
    out_mat=mat.tolist()
    out_smooth=smooth.tolist()
    region=[0]*len(original_faces)
    uv_output={name:uv.tolist() for name,uv in tracks.items()}
    index={}
    tiny=0
    for face_number,fragments in plan["faces"]:
        tri=original[original_faces[face_number]].astype(float)
        insert=[]
        for section_no,raw_basis in fragments:
            basis=np.asarray(raw_basis)
            weights=np.column_stack([1.-basis.sum(axis=1),basis])
            position=weights@tri
            indices=[]
            for bary,p in zip(weights,position,strict=True):
                anchor=int(np.argmax(bary))
                if abs(bary[anchor]-1.)<2.e-7:
                    indices.append(int(original_faces[face_number,anchor]))
                    continue
                pinned=np.round(p*ROUNDING).astype(int)
                key=tuple(pinned)
                if key not in index:
                    index[key]=len(vertices)
                    vertices.append(p.tolist())
                indices.append(index[key])
            if len(set(indices))<3:
                tiny+=1
                continue
            uv={name:(weights@value[face_number]).tolist() for name,value in tracks.items()}
            if section_no<0:
                insert.append((indices,int(code[face_number]),int(mat[face_number]),0,uv))
            else:
                new=int(plan["patches"][section_no]["code"])
                insert.append((indices,new,remap[new],section_no+1,uv))
        if not insert:
            raise ValueError(f"道路裁切没有保留原三角面 {face_number}。")
        first,material_id,slot,section,uv=insert[0]
        out_faces[face_number]=first
        out_code[face_number]=material_id
        out_mat[face_number]=slot
        region[face_number]=section
        for name,value in uv.items():
            uv_output[name][face_number]=value
        for points,material_id,slot,section,uv in insert[1:]:
            out_faces.append(points)
            out_code.append(material_id)
            out_mat.append(slot)
            out_smooth.append(smooth[face_number])
            region.append(section)
            for name,value in uv.items():
                uv_output[name].append(value)

    data=bpy.data.meshes.new("松园湖片区 · R11 道路与原连续地表")
    seen=set()
    keep=[]
    for i,face in enumerate(out_faces):
        key=tuple(sorted(face))
        if key in seen:
            tiny+=1
            continue
        seen.add(key)
        keep.append(i)
    if len(keep)!=len(out_faces):
        out_faces=[out_faces[i] for i in keep]
        out_code=[out_code[i] for i in keep]
        out_mat=[out_mat[i] for i in keep]
        out_smooth=[out_smooth[i] for i in keep]
        region=[region[i] for i in keep]
        uv_output={name:[rows[i] for i in keep] for name,rows in uv_output.items()}
    data.from_pydata(vertices,[],out_faces)
    data.update()
    if data.validate(verbose=True):
        raise ValueError("R11 道路裁切包含无效三角面。")
    for material in old.materials:
        data.materials.append(material)
    data.polygons.foreach_set("material_index",np.asarray(out_mat,dtype=np.int32))
    data.polygons.foreach_set("use_smooth",np.asarray(out_smooth,dtype=np.bool_))
    surface=data.attributes.new("source_surface_code","INT","FACE")
    surface.data.foreach_set("value",np.asarray(out_code,dtype=np.int32))
    routes=data.attributes.new("r11_road_patch_index","INT","FACE")
    routes.data.foreach_set("value",np.asarray(region,dtype=np.int32))
    for name,coords in uv_output.items():
        layer=data.uv_layers.new(name=name)
        layer.uv.foreach_set("vector",np.asarray(coords,dtype=np.float32).ravel())
    if old.uv_layers.active and old.uv_layers.active.name in data.uv_layers:
        data.uv_layers.active=data.uv_layers[old.uv_layers.active.name]
    for old_name in old.keys():
        data[old_name]=old[old_name]
    data.update()

    verts=_coords(data)
    if not np.array_equal(verts[:len(original)],original):
        raise ValueError("R11 道路修复移动了原地表三维坐标。")
    result={"original_vertices":len(original),"after_vertices":len(verts),"original_triangles":len(original_faces),
            "after_triangles":len(out_faces),"modified_original_faces":len(plan["faces"]),
            "total_created_faces":len(out_faces)-len(original_faces),"new_road_top_triangles":sum(i>0 for i in region),
            "rounding_slivers_dropped":tiny,"original_vertex_changes":0,"original_uv_layers":list(tracks),
            "cut_m3":0.0,"fill_m3":0.0}
    return data,verts,np.asarray(out_faces,dtype=int),np.asarray(region,dtype=int),result


def _cover_updates(scene,vertices,faces,codes,region):
    from mathutils.bvhtree import BVHTree

    surface=BVHTree.FromPolygons(vertices.tolist(),faces.tolist(),all_triangles=True)
    corridor=vertices[faces[region>0],:2]
    a,b=corridor.min(axis=(0,1)),corridor.max(axis=(0,1))
    edits=[]
    for obj in scene.objects:
        identity=obj.get("component_id","")
        if obj.type!="MESH" or not identity.startswith("R10.COVER."):
            continue
        mesh=obj.data
        points=_coords(mesh)
        keep=_get(mesh.attributes["gc_keep"].data,"value",len(points),bool)
        source=_get(mesh.attributes["gc_surface_code"].data,"value",len(points),np.int32)
        indices=_get(mesh.attributes["gc_saved_face"].data,"value",len(points),np.int32)
        near=np.flatnonzero(np.all(points[:,:2]>=a,axis=1)&np.all(points[:,:2]<=b,axis=1))
        suppressed=0
        for i in near:
            x,y=map(float,points[i,:2])
            hit,_,face,_=surface.ray_cast((x,y,65.),(0.,0.,-1.),85.)
            if hit is None:
                continue
            if region[face]:
                suppressed+=int(keep[i])
                keep[i]=False
                source[i]=codes[face]
                indices[i]=face
        if suppressed:
            edits.append((obj,keep,source,indices,{"id":identity,"hidden_roots_inside_new_pavement":suppressed}))
    return edits


def apply(scene):
    """Apply to the loaded R10 scene copy and return a JSON-serializable receipt."""
    import bpy

    ground=next((obj for obj in scene.objects if obj.get("component_id")==GROUND),None)
    if not ground:
        raise ValueError("缺少 R10 地表。")
    if "r11_road_receipt" in scene:
        return json.loads(scene["r11_road_receipt"])
    with gzip.open(DATA,"rt",encoding="utf-8") as stream:
        plan=json.load(stream)
    previous=ground.data
    mesh,vertices,faces,mask,geometry=_replace_mesh(ground,plan)
    codes=_get(mesh.attributes["source_surface_code"].data,"value",len(faces),np.int32)
    grass=_cover_updates(scene,vertices,faces,codes,mask)

    ground.data=mesh
    ground["road_geometry_revision"]=plan["revision"]
    for obj,keep,source,indices,_ in grass:
        attrs=obj.data.attributes
        attrs["gc_keep"].data.foreach_set("value",keep)
        attrs["gc_surface_code"].data.foreach_set("value",source)
        attrs["gc_saved_face"].data.foreach_set("value",indices)
        obj.data.update()
    bpy.context.view_layer.update()
    if not previous.users:
        bpy.data.meshes.remove(previous)
    result={"revision":plan["revision"],"baseline_scene_sha256":plan["source_scene_sha256"],
            "ground_component_id":GROUND,"mesh":geometry,"patches":plan["patches"],
            "affected_existing_tree_settings":plan["protected_trees"],"covered_grass_roots":[r[-1] for r in grass]}
    scene["r11_road_receipt"]=json.dumps(result,ensure_ascii=False,allow_nan=False)
    return result
