"""Reversible R17 Songyuan Lake integration using the receiving scene's world meshes."""

from collections import Counter
import json
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from song_common import COLLECTION, HERE, PBR_LIB, WATER_Z, WHITE_LIB, WORK, read, sha


CLIP=WORK/"松园湖就地拼合数据.npz"
PLAN=HERE/"松园湖接合方案.json"
CLIP_COLLECTION="R17 · 松园湖就地拼合的场地显示"
HOSTS="r17_song_host_visibility"
SOURCE_ID="r17_song_display_parent"
DETAIL="r17_song_source"
PLINTH="R10.GARDEN.pavilion.plinth"
TERRACE="R10.GARDEN.pavilion.terrace.body"
PIERS="R12.386.lake.rear-open-piers-and-brick-crossbeam"
LANDING="R162/SONGYUAN/SHORE/LANDING"
BED="R10/LAKE/BED"
TREAD="R10.GARDEN.shore.north.retaining_tread"
RECEIVERS={"CAMPUS/TERRAIN/0/1/0","CAMPUS/TERRAIN/1/1/0"}
MARK="r17_song_connected_surface_override"


def cid(obj):
    return obj.get("component_id") or obj.get("feature_id") or obj.get("stable_id") or obj.name


def take(seq,attr,shape,dtype):
    values=np.empty(shape,dtype=dtype)
    seq.foreach_get(attr,values.ravel())
    return values


def world(obj):
    local=take(obj.data.vertices,"co",(len(obj.data.vertices),3),"f4").astype(float)
    transform=np.asarray(obj.matrix_world,dtype=float)
    return local@transform[:3,:3].T+transform[:3,3]


def loops(mesh):
    mesh.calc_loop_triangles()
    return take(mesh.loop_triangles,"vertices",(len(mesh.loop_triangles),3),"i4")


def canonical(triangle,scale=1.e5):
    q=np.rint(np.asarray(triangle)*scale).astype("i8")
    return np.take_along_axis(q,np.lexsort((q[:,:,2],q[:,:,1],q[:,:,0]),axis=1)[:,:,None],axis=1)


def roles(phase):
    existing={1:"R12 · 广场板面 · 浅灰细花岗岩",2:"松园 · 湖畔草坡",4:"松园 · 岸边水洗石"}
    color={1:(.53,.52,.48),2:(.12,.19,.07),4:(.44,.43,.39)}
    result={}
    for role,name in existing.items():
        former=bpy.data.materials.get(name) if phase=="pbr" else None
        if former and former.use_nodes:
            result[role]=former
        else:
            mat=bpy.data.materials.new(f"R17 松园湖 · 接合槽 {role}")
            mat.diffuse_color=(*color[role],1.)
            mat.roughness=.81
            result[role]=mat
    return result


def copy_layers(source,target,parents,kept_indices,matcher,owners,bary):
    n=len(source.polygons)
    known={"INT":"i4","FLOAT":"f4","BOOLEAN":"?"}
    for attr in source.attributes:
        if attr.domain!="FACE" or attr.data_type not in known or attr.name.startswith(".") or attr.name=="material_index":
            continue
        values=take(attr.data,"value",n,known[attr.data_type])
        new=target.attributes.new(attr.name,attr.data_type,"FACE")
        new.data.foreach_set("value",values[parents])
    smooth=take(source.polygons,"use_smooth",n,"?")
    target.polygons.foreach_set("use_smooth",smooth[parents])
    for layer in source.uv_layers:
        old=take(layer.uv,"vector",(n,3,2),"f4")
        cut_parents=old[matcher[owners]]
        coordinates=np.concatenate([old[kept_indices],bary@cut_parents],axis=0)
        uv=target.uv_layers.new(name=layer.name,do_init=False)
        uv.uv.foreach_set("vector",coordinates.astype("f4").ravel())


def rewrite_surface(obj,plan,data,new_materials,collection):
    original=obj.data
    source_world=world(obj)
    tri=loops(original)
    if len(tri)!=len(original.polygons):
        raise ValueError(f"接合只读瓦片的原多边形类型变化 {cid(obj)}")
    order=take(original.loop_triangles,"polygon_index",len(tri),"i4")
    if not np.array_equal(order,np.arange(len(tri))):
        raise ValueError(f"瓦片的原三角顺序无法对应 {cid(obj)}")
    prefix=plan["clip_token"]
    originals=canonical(source_world[tri])
    match={r.tobytes():i for i,r in enumerate(originals)}
    keys=data[prefix+"_keys"]
    mapped=np.array([match.get(r.tobytes(),-1) for r in keys])
    if (mapped<0).any() or len(set(mapped))!=len(mapped):
        raise ValueError(f"{cid(obj)} 有 {int((mapped<0).sum())} 个接合内三角偏离已验几何")
    classes=data[prefix+"_roles"]
    parents=data[prefix+"_parent"]
    bary=data[prefix+"_barycentric"]
    verts=data[prefix+"_faces"].reshape(-1,3)
    matrix=np.asarray(obj.matrix_world,dtype=float)
    local=(verts-matrix[:3,3])@np.linalg.inv(matrix[:3,:3]).T
    tail,remap=np.unique(np.round(local,6),axis=0,return_inverse=True)
    take_vertex=take(original.vertices,"co",(len(original.vertices),3),"f4")
    reused={tuple(v):i for i,v in enumerate(np.round(take_vertex.astype(float),6))}
    code=[];new=[]
    for v in tail:
        key=tuple(v)
        hit=reused.get(key)
        if hit is None:
            hit=len(take_vertex)+len(new)
            new.append(v)
        code.append(hit)
    new_faces=np.asarray(code,dtype="i4")[remap].reshape(-1,3)
    keep=np.ones(len(tri),dtype=bool)
    keep[mapped]=False
    old_indices=np.flatnonzero(keep)
    material_slots=[slot.material for slot in obj.material_slots]
    mesh=bpy.data.meshes.new(original.name+" · 松园湖接合显示")
    mesh.from_pydata(np.vstack([take_vertex,new]).tolist() if new else take_vertex.tolist(),[],np.vstack([tri[keep],new_faces]).tolist())
    mesh.update()
    for mat in material_slots:
        mesh.materials.append(mat)
    class_map={role:len(mesh.materials)+i for i,role in enumerate(new_materials)}
    for mat in new_materials.values():
        mesh.materials.append(mat)
    material_indices=take(original.polygons,"material_index",len(tri),"i4")
    edited=material_indices[mapped[parents]].copy()
    for role,slot in class_map.items():
        edited[classes==role]=slot
    mesh.polygons.foreach_set("material_index",np.concatenate([material_indices[keep],edited]))
    source=np.concatenate([old_indices,mapped[parents]])
    copy_layers(original,mesh,source,old_indices,mapped,parents,bary)
    mode=mesh.attributes.new(MARK,"INT","FACE")
    mode.data.foreach_set("value",np.concatenate([np.zeros(len(old_indices),"i4"),classes]))
    derived=bpy.data.objects.new(obj.name+" · 松园湖局部接合",mesh)
    collection.objects.link(derived)
    derived.matrix_world=obj.matrix_world.copy()
    for key,value in obj.items():
        derived[key]=value
    derived[SOURCE_ID]=cid(obj)
    derived["r17_numerically_retained_faces"]=len(old_indices)
    derived["r17_rebuilt_local_faces"]=len(new_faces)
    return derived


def bind_surfaces(scene,phase):
    clips=read(PLAN)["receiver_candidate_clips"]
    tree=scene.collection.children.get(CLIP_COLLECTION)
    if tree is not None:
        return {"previously_loaded":True,"display_surfaces":sum(bool(o.get(SOURCE_ID)) for o in scene.objects)}
    host={cid(obj):obj for obj in scene.objects if obj.type=="MESH" and not obj.hide_render and cid(obj) in RECEIVERS}
    if missing:=set(row["surface_id"] for row in clips)-host.keys():
        raise ValueError(f"场景缺少松园湖接合原网格 {sorted(missing)}")
    installed=bpy.data.collections.new(CLIP_COLLECTION)
    scene.collection.children.link(installed)
    staged={}
    try:
        slots=roles(phase)
        with np.load(CLIP) as data:
            for row in clips:
                oid=row["surface_id"]
                staged[oid]=rewrite_surface(host[oid],row,data,slots,installed)
    except Exception:
        for obj in list(installed.objects):
            bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.collections.remove(installed)
        raise
    saved={}
    for oid,display in staged.items():
        original=host[oid]
        prior=original.data
        rules=[(slot.link,slot.material.name if slot.material else None) for slot in original.material_slots]
        saved[oid]={"original_mesh":prior.name,"installed_mesh":display.data.name,"slot_bindings":rules}
        prior.use_fake_user=True
        original.data=display.data
        for index,(link,mat_name) in enumerate(rules):
            original.material_slots[index].link=link
            if mat_name is not None:
                original.material_slots[index].material=bpy.data.materials[mat_name]
        for label in (SOURCE_ID,"r17_numerically_retained_faces","r17_rebuilt_local_faces"):
            original[label]=display[label]
        bpy.data.objects.remove(display,do_unlink=True)
    installed[HOSTS]=json.dumps(saved,ensure_ascii=False)
    scene.view_layers[0].update()
    placed=[host[oid] for oid in staged]
    return {"display_surfaces":len(placed),"original_receivers":len(host),"retained_faces":sum(o["r17_numerically_retained_faces"] for o in placed),
            "rebuilt_faces":sum(o["r17_rebuilt_local_faces"] for o in placed)}


def apply(scene,finish=True):
    phase="pbr" if finish else "white"
    target=PBR_LIB if finish else WHITE_LIB
    root=scene.collection.children.get(COLLECTION)
    newly_attached=root is None
    if newly_attached:
        with bpy.data.libraries.load(str(target),link=False) as (src,dest):
            if COLLECTION not in src.collections:
                raise ValueError("松园湖小库缺少可独立追加的接回集合")
            dest.collections=[COLLECTION]
        root=dest.collections[0]
        scene.collection.children.link(root)
    if root.get("r17_song_stage")!=phase:
        raise ValueError(f"场景已有松园湖 {root.get('r17_song_stage')}，目标是 {phase}")
    try:
        binding=bind_surfaces(scene,phase)
    except Exception:
        if newly_attached:
            scene.collection.children.unlink(root)
        raise
    return {"collection":root.name,"phase":phase,"source_blend":target.name,"sha256":sha(target),
            "donors":sum(obj.type=="MESH" for obj in root.all_objects),"contact":binding}


def detach(scene):
    display=scene.collection.children.get(CLIP_COLLECTION)
    if display is not None:
        owner={cid(o):o for o in scene.objects if o.get(SOURCE_ID)}
        records=json.loads(display[HOSTS])
        departed=[oid for oid,row in records.items() if oid not in owner or owner[oid].data.name!=row["installed_mesh"]]
        if departed:
            raise ValueError(f"另一步已修改共同瓦片，使用原交接存盘回退：{departed}")
        for oid,row in records.items():
            original=owner[oid]
            original.data=bpy.data.meshes[row["original_mesh"]]
            for i,(link,m) in enumerate(row["slot_bindings"]):
                original.material_slots[i].link=link
                original.material_slots[i].material=bpy.data.materials.get(m) if m else None
            for label in (SOURCE_ID,"r17_numerically_retained_faces","r17_rebuilt_local_faces"):
                del original[label]
        scene.collection.children.unlink(display)
    restoration=scene.collection.children.get(COLLECTION)
    if restoration is not None:
        scene.collection.children.unlink(restoration)


def tree(objects):
    positions=[];faces=[];offset=0
    for obj in objects:
        vertices=world(obj)
        ids=loops(obj.data)
        positions.extend(vertices.tolist())
        faces.extend((ids+offset).tolist())
        offset+=len(vertices)
    return BVHTree.FromPolygons(positions,faces,all_triangles=True)


def height(index,xy,z=23.):
    hit=index.ray_cast((*xy,z),(0.,0.,-1.),30.)[0]
    return float(hit.z) if hit is not None else None


def visible_assets(scene):
    core=scene.collection.children.get(COLLECTION)
    return {cid(o):o for o in core.all_objects if o.type=="MESH" and not o.hide_render} if core else {}


def review(scene):
    by=visible_assets(scene)
    display=scene.collection.children.get(CLIP_COLLECTION)
    required={PLINTH,TERRACE,PIERS,LANDING,BED,TREAD,"R11/PAVING/P01","R11/PAVING/P02","R11/PAVING/P03","R12/ROAD/N01"}
    leaves=[o for o in scene.objects if o.type=="MESH" and o.get(SOURCE_ID) and not o.hide_render]
    if display is None or not leaves or required-by.keys():
        return {"passed":False,"surface_binding":display is not None,"missing":sorted(required-by.keys())}
    public=tree(leaves)
    controls=[(417.792,391.611,9.447848),(402.,374.3,11.702599)]
    anchor=[]
    for x,y,z in controls:
        actual=height(public,(x,y))
        anchor.append({"xy":[x,y],"expected_z_m":z,"actual_z_m":actual,
                       "delta_m":None if actual is None else abs(actual-z)})
    wet=[]
    for x,y in ((275.,345.),(278.,353.),(287.,356.),(293.,367.),(280.,378.),(273.,353.)):
        z=height(public,(x,y),WATER_Z+.025)
        wet.append([x,y,z])
    foundation=tree([by[PLINTH],by[TERRACE]])
    foot=[]
    for q in sorted(key for key in by if key.startswith("R10.GARDEN.pavilion.post.")):
        v=world(by[q]);lo=v.min(axis=0);hi=v.max(axis=0);xy=(lo+hi)[:2]/2.
        support=height(foundation,xy,11.4)
        foot.append({"id":q,"support_z_m":support,"foot_z_m":float(lo[2]),"embed_m":None if support is None else support-float(lo[2])})
    classes=Counter()
    recovered_role_meshes=[]
    for obj in leaves:
        mask=obj.data.attributes.get(MARK)
        if mask is not None:
            classes.update(take(mask.data,"value",len(obj.data.polygons),"i4").tolist())
            continue
        # A later terrain-only edit, for example retirement of the original North Lake skirts,
        # can recreate the host mesh without its custom face layer. Match Songyuan's actual faces.
        record=next(row for row in read(PLAN)["receiver_candidate_clips"] if row["surface_id"]==cid(obj))
        with np.load(CLIP) as proof:
            prefix=record["clip_token"]
            expected=canonical(proof[prefix+"_faces"],scale=1.e3)
            source_classes=proof[prefix+"_roles"]
        actual={r.tobytes() for r in canonical(world(obj)[loops(obj.data)],scale=1.e3)}
        counts=Counter(int(k) for r,k in zip(expected,source_classes,strict=True) if r.tobytes() in actual)
        classes.update(counts)
        recovered_role_meshes.append({"id":cid(obj),"world_geometry_recovered":sum(counts.values()),"stage_control_count":len(expected)})
    passed=(len(foot)==4 and all(p["embed_m"] is not None and -.03<=p["embed_m"]<=.08 for p in foot) and
            all(row["delta_m"] is not None and row["delta_m"]<.03 for row in anchor) and
            sum(s[2] is not None and abs(s[2]-WATER_Z)<.003 for s in wet)>=5 and classes[1]>0 and classes[4]>0)
    return {"passed":passed,"connected_components":len(by),"adapted_terrain_objects":len(leaves),"terrain_classes":dict(classes),
            "gym_and_canteen_thresholds":anchor,"fixed_water_probes":wet,"pavilion_seats":foot,
            "receiver_component_ids":[cid(o) for o in leaves],"face_tag_geometry_recovered":recovered_role_meshes}
