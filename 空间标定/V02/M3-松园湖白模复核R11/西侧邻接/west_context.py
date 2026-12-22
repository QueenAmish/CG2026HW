"""Append the audited 387 exterior and the necessary west-only R09 TIN."""

from collections import Counter
from hashlib import file_digest
from itertools import pairwise
import json
from math import cos, hypot, radians, sin
from pathlib import Path

import bpy
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import numpy as np


HERE=Path(__file__).resolve().parent
R09=HERE.parents[1]/"M3-核心区步行接合R09"
SOURCE=R09/"建筑库"/"000002.blend"
SOURCE_SHA256="1fd7af2d41e4edea6503d1075e32b65926da1b0df5027bf8c1456599fbe74c58"
PART="SYSU-SC-DRAFT-PART-000002"
GROUND="R11/SITE/WEST-CONTEXT/387-NARROW-TIN"
OLD_SITE="site.campus_ground"
REVISION="SYSU-SC-R11-WEST-CONTEXT-387-D01"
SEAM=163.0
SOURCE_ID="R09 · Exterior_000002"
FOOTPRINT=(Vector((141.6,328.4)),Vector((144.4,323.1)),Vector((159.8,322.5)),
           Vector((163.,322.5)),Vector((163.,390.8)),Vector((153.6,390.8)),
           Vector((146.7,389.0)),Vector((141.6,384.2)))
BUILDING_BASIS=(Matrix.Translation((194.532098,335.854319,0))@
                Matrix.Rotation(radians(-9.948),4,"Z"))
FINISH={
    "frame":"window_frame","stone":"sills","lintel":"painted_trim","glass":"curtainwall_glass",
    "wall":"terracotta","metal":"steel","brick":"terracotta_dark","floor":"interior_floor",
    "stone_dark":"steps","column":"post_stone","sign":"bronze","sculpt":"sills",
    "shadow":"dark_frame","roof":"roof","relief":"steps","paving":"path",
}
LAND={
    0:"松园 · 湖畔草坡",43:"松园 · 湖畔草坡",46:"松园 · 湖畔草坡",47:"松园 · 园路小料石",
    99:"松园 · 湖畔草坡",100:"松园 · 园路小料石",123:"松园 · 深色石缝",
    144:"松园 · 深色石缝",151:"松园 · 湖畔草坡",
}
SCALED_FINISHES={"terracotta","terracotta_dark","steel","interior_floor","path","bronze"}
TRUNK_ID="R10-T-SE-01"
SOILS={0,4,5,10,13,19,31,42,43,46,52,71,99,120,130,142,143,151}


def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def key(obj):
    return obj.get("component_id",obj.name)


def bounds(obj):
    coords=[obj.matrix_world@Vector(p) for p in obj.bound_box]
    return [[fn(p[i] for p in coords) for i in range(3)] for fn in (min,max)]


def tree(objs):
    vertices,faces=[],[]
    for obj in objs:
        offset=len(vertices)
        vertices.extend(tuple(obj.matrix_world@v.co) for v in obj.data.vertices)
        faces.extend(tuple(offset+i for i in p.vertices) for p in obj.data.polygons)
    return BVHTree.FromPolygons(vertices,faces)


def _rgb(value):
    channels=(int(value[i:i+2],16)/255 for i in (0,2,4))
    return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in channels)+(1,)


def _allow_materials():
    allowed={mat.get("r10_finish_key"):mat for mat in bpy.data.materials
             if mat.get("r10_finish_part")=="000287" and mat.get("r10_finish_key")}
    name="R11 387 · 棕红石柱（相邻花岗岩材质）"
    tinted=bpy.data.materials.get(name)
    if tinted is None:
        tinted=allowed["steps"].copy()
        tinted.name=name
        del tinted["r10_finish_key"]
        tinted.diffuse_color=_rgb("845144")
        for node in tinted.node_tree.nodes:
            if node.label=="Surface reflectance":
                node.inputs[1].default_value=_rgb("623529")
                node.inputs[2].default_value=_rgb("986150")
            if node.label=="Local gloss variation":
                node.inputs["To Min"].default_value=.34
                node.inputs["To Max"].default_value=.49
    allowed["post_stone"]=tinted
    return allowed


def _unwrap(obj):
    mesh=obj.data
    if not mesh.loops:
        return
    if mesh.users>1:
        obj.data=mesh.copy()
        mesh=obj.data
    to_local=np.asarray(BUILDING_BASIS.inverted()@obj.matrix_world,dtype=np.float32)
    vertices=np.empty((len(mesh.vertices),3),np.float32)
    mesh.vertices.foreach_get("co",vertices.ravel())
    points=vertices@to_local[:3,:3].T+to_local[:3,3]
    normals=np.empty((len(mesh.polygons),3),np.float32)
    mesh.polygons.foreach_get("normal",normals.ravel())
    normals=normals@np.linalg.inv(to_local[:3,:3])
    loops=np.empty(len(mesh.loops),np.int32)
    mesh.loops.foreach_get("vertex_index",loops)
    lengths=np.empty(len(mesh.polygons),np.int32)
    mesh.polygons.foreach_get("loop_total",lengths)
    vertical=np.abs(normals[:,2])<.68
    use_y=vertical&(np.abs(normals[:,0])>=np.abs(normals[:,1]))
    points=points[loops]
    uv=np.column_stack((np.where(np.repeat(use_y,lengths),points[:,1],points[:,0]),
                        np.where(np.repeat(vertical,lengths),points[:,2],points[:,1])))
    layer=mesh.uv_layers.get("R10 Surface Metres")
    if layer is None:
        layer=mesh.uv_layers.new(name="R10 Surface Metres",do_init=False)
    layer.uv.foreach_set("vector",np.asarray(uv,np.float32).ravel())


def seat_finish(objects):
    materials=_allow_materials()
    assignments=Counter()
    for obj in objects:
        targets=[]
        for slot in obj.material_slots:
            name=slot.material.name if slot.material else ""
            base,dot,suffix=name.rpartition(".")
            original=base if dot and suffix.isdecimal() else name
            target=FINISH.get(original)
            if target is None:
                raise RuntimeError(f"Unknown audited 387 exterior finish for {key(obj)}: {original}")
            if original=="frame" and ("door" in key(obj) or key(obj).startswith("foyer.")):
                target="dark_frame"
            targets.append(target)
        if obj.type=="MESH" and any(target in SCALED_FINISHES for target in targets):
            _unwrap(obj)
        for i,target in enumerate(targets):
            slot=obj.material_slots[i]
            slot.link="OBJECT"
            slot.material=materials[target]
            assignments[target]+=1
    return dict(assignments)


def append_hall(scene):
    if digest(SOURCE)!=SOURCE_SHA256:
        raise RuntimeError("The reviewed 387 R09 exterior archive fingerprint does not match")
    with bpy.data.libraries.load(str(SOURCE),link=False) as (src,dst):
        if "Exterior_000002" not in src.collections:
            raise RuntimeError("The archive has no 387 exterior collection")
        dst.collections=["Exterior_000002"]
    collection=dst.collections[0]
    scene.collection.children.link(collection)
    collection.name="387 · 善衡堂 R09 已审室外上下文"
    collection["display_option"]=REVISION
    collection["original_collection"]="Exterior_000002"
    skipped=[]
    for obj in list(collection.all_objects):
        if key(obj)==OLD_SITE or obj.type in {"LIGHT","CAMERA"}:
            skipped.append(key(obj))
            bpy.data.objects.remove(obj,do_unlink=True)
    bpy.context.view_layer.update()
    objects=[obj for obj in collection.all_objects if obj.type in {"MESH","CURVE","FONT","SURFACE"}]
    if any(obj.get("part_id")!=PART or obj.library or obj.data.library for obj in objects):
        raise RuntimeError("The exterior identity or Blender localization differs")
    return objects,{"collection":collection.name,"input":SOURCE_ID,"omitted":skipped,
                    "objects":len(objects),"bounds_xyz":_total_bounds(objects)}


def _total_bounds(objects):
    rows=[bounds(obj) for obj in objects]
    return [[fn(row[side][i] for row in rows) for i in range(3)] for side,fn in enumerate((min,max))]


def active_ground(scene):
    objects={key(o):o for o in scene.objects if o.type=="MESH"}
    for name in ("R11/SITE/GROUND/359-BASEMENT-CLIP","R10/SITE/GROUND"):
        if name in objects and not objects[name].hide_render:
            return objects[name]
    raise RuntimeError("No active original display terrain at the X163 interface")


def _cross(a,b):
    return a[0]*b[1]-a[1]*b[0]


def _clip(face):
    polygon=list(face)
    for a,b in zip(FOOTPRINT,(*FOOTPRINT[1:],FOOTPRINT[0])):
        nxt=[]
        edge=tuple(b-a)
        for p,q in zip(polygon,(*polygon[1:],polygon[0])):
            ap=_cross(edge,(p[0]-a.x,p[1]-a.y))
            aq=_cross(edge,(q[0]-a.x,q[1]-a.y))
            if ap>=-2e-7:
                nxt.append(p)
            if (ap>2e-7 and aq<-2e-7) or (aq>2e-7 and ap<-2e-7):
                nxt.append(p+((q-p)*ap/(ap-aq)))
        polygon=nxt
        if len(polygon)<3:
            return []
    return polygon


def _height(mesh,x,y):
    out=mesh.ray_cast((x,y,37),(0,0,-1),39)[0]
    return out.z if out is not None else None


def _base_seam(native,reference,y):
    zb=_height(native,SEAM+.00025,y)
    zr=_height(reference,SEAM,y)
    if zb is None or zr is None:
        return None
    return float(zb-zr)


def _seam_nodes(native):
    matrix=native.matrix_world
    uu=np.empty((len(native.data.vertices),3),dtype=np.float32)
    native.data.vertices.foreach_get("co",uu.ravel())
    world=np.asarray(matrix,dtype=np.float64)
    coords=uu@world[:3,:3].T+world[:3,3]
    return sorted({round(v[1],6) for v in coords if abs(float(v[0])-SEAM)<.001 and 322.5<v[1]<390.8})


def _data():
    stamp=json.loads((HERE/"源三角来源.json").read_text(encoding="utf-8"))
    source=HERE/"R09西缘窄带源三角.npz"
    if digest(source)!=stamp["clipdata_sha256"]:
        raise RuntimeError("The portable clip triangulation fingerprint differs")
    with np.load(source) as f:
        return f["vertices"],f["faces"],f["source_face_index"]


def _polygon_triangles(polygon,seams):
    # Keep every active boundary vertex where an old TIN face actually crosses X163.
    result=[]
    for p,q in zip(polygon,(*polygon[1:],polygon[0])):
        result.append(p)
        if abs(p[0]-SEAM)<1e-6 and abs(q[0]-SEAM)<1e-6 and abs(p[1]-q[1])>2e-6:
            ys=[y for y in seams if min(p[1],q[1])+1e-5<y<max(p[1],q[1])-1e-5]
            for y in sorted(ys,reverse=p[1]>q[1]):
                result.append(p+(q-p)*(y-p[1])/(q[1]-p[1]))
    center=np.mean(result,axis=0)
    return ((center,p,q) for p,q in zip(result,(*result[1:],result[0])))


def extend_ground(scene):
    native=active_ground(scene)
    current=tree([native])
    points,source_faces,original_indices=_data()
    reference=BVHTree.FromPolygons(points.tolist(),source_faces[:,:3].tolist(),all_triangles=True)
    seams=_seam_nodes(native)
    coordinates,remap,faces,codes,parents=[],{},[],[],[]
    blend={}

    def vert(p):
        x,y,z=p
        if x>SEAM-2.80:
            mark=round(y,6)
            if mark not in blend:
                blend[mark]=_base_seam(current,reference,mark)
            t=max(0,min(1,(x-(SEAM-2.80))/2.80))
            if blend[mark] is not None:
                z+=t*t*(3-2*t)*blend[mark]
        position=(min(float(x),SEAM),float(y),float(z))
        tag=tuple(round(value,6) for value in position)
        if tag not in remap:
            remap[tag]=len(coordinates)
            coordinates.append(position)
        return remap[tag]

    for source,number in zip(source_faces,original_indices):
        p=points[source[:3]]
        inside=all(all(_cross(tuple(b-a),(v[0]-a.x,v[1]-a.y))>=-2e-7
                   for a,b in zip(FOOTPRINT,(*FOOTPRINT[1:],FOOTPRINT[0]))) for v in p)
        polygon=list(p) if inside else _clip(p)
        if not polygon:
            continue
        if inside and all(v[0]<SEAM-2.8 for v in p):
            triplets=[list(p)]
        else:
            triplets=_polygon_triangles(polygon,seams)
        for a,b,c in triplets:
            area=_cross(b-a,c-a)
            if abs(area)<1e-8:
                continue
            faces.append((vert(a),vert(b),vert(c)) if area>0 else (vert(a),vert(c),vert(b)))
            codes.append(int(source[3]))
            parents.append(int(number))

    mesh=bpy.data.meshes.new("387 · R09 窄带原 TIN")
    mesh.from_pydata(coordinates,[],faces)
    used=sorted({LAND[k] for k in codes})
    for name in used:
        mesh.materials.append(bpy.data.materials[name])
    mesh.update()
    mesh.polygons.foreach_set("material_index",np.asarray([used.index(LAND[c]) for c in codes],np.int32))
    mesh.polygons.foreach_set("use_smooth",np.ones(len(faces),dtype=bool))
    for name,data in (("source_surface_code",codes),("r09_source_face_index",parents)):
        attr=mesh.attributes.new(name,"INT","FACE")
        attr.data.foreach_set("value",np.asarray(data,np.int32))
    uv=mesh.uv_layers.new(name="R10 场地米制",do_init=False)
    phi=radians(-9.82671)
    c,s=cos(phi),sin(phi)
    at=(np.asarray(coordinates)[:,:2]-[258.0,347.0])@np.asarray(((c,-s),(s,c)))
    uv.uv.foreach_set("vector",np.asarray([at[l.vertex_index] for l in mesh.loops],np.float32).ravel())
    group=bpy.data.collections.new("387 · 西缘追加地形")
    scene.collection.children.link(group)
    obj=bpy.data.objects.new("387 · X163 外侧 R09 接地与前场",mesh)
    group.objects.link(obj)
    obj["component_id"]=GROUND
    obj["geometry_revision"]=REVISION
    obj["role"]="terrain"
    obj["evidence_state"]="measured"
    obj["source_ids_json"]='["R09-ACTIVE-TIN","R11-X163-FROZEN-SEAM","SH-WEST"]'
    obj["display_option"]=REVISION
    obj["r11_source_terrain"]=key(native)
    bpy.context.view_layer.update()
    return obj,{"faces":len(faces),"bounds_xyz":bounds(obj),"source_face_count":len(set(parents)),
                "primary_terrain":key(native),"retained_current_seam_markers":len(seams),
                "source_footprint_or_unpaired_seam_grades":sum(z is None for z in blend.values()),
                "applied_grade_blend_max_m":max((abs(z) for z in blend.values() if z is not None),default=0.0)}


def _overlaps_zone(obj,xy,padding=9.0):
    lo,hi=bounds(obj)
    return all(lo[i]<xy[i]+padding and hi[i]>xy[i]-padding for i in (0,1))


def _wood_tubes(obj):
    group={}
    contents={}
    # The procedural source authors each closed root, trunk, branch or twig as
    # a connected tube with its first and last polygon as section caps.
    for polygon in obj.data.polygons:
        owner=group.get(polygon.vertices[0],polygon.index)
        present=contents.setdefault(owner,[])
        present.append(polygon)
        for v in polygon.vertices:
            group[v]=owner
    result={}
    for index,faces in contents.items():
        ids=sorted({v for face in faces for v in face.vertices})
        sides=len(faces[0].vertices)
        if len(ids)%sides or ids!=list(range(ids[0],ids[-1]+1)):
            raise RuntimeError("Unexpected detached woody profile in the saved source morphology")
        rings=[]
        radii=[]
        for first in range(ids[0],ids[-1]+1,sides):
            perimeter=[obj.matrix_world@obj.data.vertices[i].co for i in range(first,first+sides)]
            center=sum(perimeter,Vector((0,0,0)))/sides
            rings.append(center)
            radii.append(max((p-center).length for p in perimeter))
        result[index]={"faces":faces,"first":ids[0],"sides":sides,"rings":rings,"radii":radii}
    return result


def _supporting_wood(tubes,counts):
    values=[]
    for tag,row in tubes.items():
        portion=counts[tag]
        points=row["rings"][:portion]
        radii=row["radii"]
        for j,(x,y) in enumerate(pairwise(points)):
            division=max(1,int((y-x).length/.057))
            for step in range(division+1):
                u=step/division
                radius=radii[j]+(radii[j+1]-radii[j])*u
                values.append((x.lerp(y,u),tag,radius))
    locator=KDTree(len(values))
    for index,(center,_,_) in enumerate(values):
        locator.insert(center,index)
    locator.balance()
    return locator,values


def _has_wood(query,spatial,before=None):
    kd,values=spatial
    for _,index,dist in kd.find_range(query,.62):
        _,other,radius=values[index]
        if (before is None or other<before) and dist<radius+.049:
            return True
    return False


def _replace_tree_member(old,mesh,suffix):
    candidate=old.copy()
    candidate.data=mesh
    candidate.name=old.name+" · 修剪显示"
    old.users_collection[0].objects.link(candidate)
    candidate["component_id"]="R11.WEST." + TRUNK_ID + "." +suffix
    candidate["source_geometry_revision"]=old.get("geometry_revision","")
    candidate["geometry_revision"]=REVISION
    candidate["reference_component"]=key(old)
    candidate["evidence_state"]="inferred"
    old["r11_west_hidden_before"]=bool(old.hide_render)
    old["r11_west_display_successor"]=key(candidate)
    old.hide_render=True
    old.hide_set(True)
    return candidate


def _pruned_shoots(leaves,original,new,solids):
    if leaves is None:
        return None,0
    original_mesh=leaves.data
    keep=[]
    for v in original_mesh.vertices:
        p=leaves.matrix_world@v.co
        if (_has_wood(p,original) and not _has_wood(p,new)) or solids.find_nearest(p,.075)[0] is not None:
            continue
        keep.append(v.index)
    removed=len(original_mesh.vertices)-len(keep)
    if not removed:
        return leaves,0
    target=bpy.data.meshes.new(leaves.name+" · 剩余枝梢")
    target.from_pydata([tuple(original_mesh.vertices[i].co) for i in keep],[],[])
    for attr in original_mesh.attributes:
        if attr.name.startswith(".") or attr.name=="position" or attr.domain!="POINT":
            continue
        clone=target.attributes.new(attr.name,attr.data_type,"POINT")
        field="vector" if "VECTOR" in attr.data_type or "2D" in attr.data_type else "value"
        if attr.data_type in ("FLOAT_COLOR","BYTE_COLOR"):
            field="color"
        for j,i in enumerate(keep):
            setattr(clone.data[j],field,getattr(attr.data[i],field))
    target.update()
    return _replace_tree_member(leaves,target,"shoots"),removed


def _prune_tree(root,wood,leaves,original,solids,hits,land,native):
    tubes=_wood_tubes(wood)
    collisions={target for _,target in solids.overlap(original)}
    counts={key:len(row["rings"]) for key,row in tubes.items()}
    previous=counts.copy()
    for tag,row in tubes.items():
        used=[face for face in row["faces"] if face.index in collisions]
        if not used:
            continue
        if row["sides"]>=12:
            raise RuntimeError("The woody collision involves the established main trunk")
        first=min((i-row["first"])//row["sides"] for face in used for i in face.vertices)
        counts[tag]=first if first>=2 else 0
    old_support=_supporting_wood(tubes,previous)
    for _ in range(5):
        new_support=_supporting_wood(tubes,counts)
        failed=[]
        for tag,row in tubes.items():
            if not counts[tag] or row["rings"][0].z<root.matrix_world.translation.z+.70:
                continue
            attach=row["rings"][0]
            if _has_wood(attach,old_support,tag) and not _has_wood(attach,new_support,tag):
                failed.append(tag)
        if not failed:
            break
        for tag in failed:
            counts[tag]=0
    new_support=_supporting_wood(tubes,counts)
    points,faces,smoothed=[],[],[]
    for tag,row in tubes.items():
        keep=counts[tag]
        if not keep:
            continue
        index=row["first"]
        sides=row["sides"]
        last=index+keep*sides
        offset=len(points)
        points.extend(tuple(wood.data.vertices[i].co) for i in range(index,last))
        for polygon in row["faces"]:
            if max(polygon.vertices)>=last:
                continue
            faces.append(tuple(offset+i-index for i in polygon.vertices))
            smoothed.append(polygon.use_smooth)
        if keep<previous[tag]:
            faces.append(tuple(range(offset+(keep-1)*sides,offset+keep*sides)))
            smoothed.append(False)
    out=bpy.data.meshes.new(wood.name+" · 无碰撞枝条")
    out.from_pydata(points,[],faces)
    for slot in wood.material_slots:
        out.materials.append(slot.material)
    out.update()
    out.polygons.foreach_set("use_smooth",np.asarray(smoothed,dtype=bool))
    candidate=_replace_tree_member(wood,out,"wood")
    _,removed_shoots=_pruned_shoots(leaves,old_support,new_support,solids)
    bpy.context.view_layer.update()
    after=len(solids.overlap(tree([candidate])))
    if after:
        raise RuntimeError(f"The pruned tree still has {after} shell contacts")
    anchor=root.matrix_world.translation
    height=_height(land,anchor.x,anchor.y)
    if height is None or abs(height-anchor.z)>.03:
        raise RuntimeError("After pruning, the fixed root does not match the ground datum")
    return {"status":"reversible pruning with the root retained","id":TRUNK_ID,
            "origin_before_world_xyz":list(anchor),"origin_after_world_xyz":list(anchor),
            "old_contacts_with_387_triangles":hits,"new_contacts_with_both_halls_triangles":after,
            "tubes_shortened":sum(0<n<previous[k] for k,n in counts.items()),
            "detached_tubes_removed":sum(n==0 for n in counts.values()),
            "lost_twig_shoot_anchors_removed":removed_shoots,
            "root_to_ground_abs_m":abs(height-anchor.z),"source_footing":key(native)}


def _rooted_tree(scene,exterior):
    root=next((obj for obj in scene.objects if obj.type=="EMPTY" and
               (obj.get("id")==TRUNK_ID or obj.get("entity_id")==TRUNK_ID)),None)
    wood=next((obj for obj in scene.objects if key(obj)==TRUNK_ID+"-wood" and not obj.hide_render),None)
    leaves=next((obj for obj in scene.objects if key(obj)==TRUNK_ID+"-shoots" and not obj.hide_render),None)
    if root is None or wood is None:
        return {"status":"source tree absent","id":TRUNK_ID}
    old=root.matrix_world.translation.copy()
    solid_roles={"wall","column","window","roof","foundation","door","floor","stair","detail","beam","handrail"}
    architecture=[o for o in scene.objects if o.type=="MESH" and not o.hide_render
                  and o.get("part_id") in {PART,"SYSU-SC-DRAFT-PART-000287"}
                  and o.get("role") in solid_roles and _overlaps_zone(o,old)]
    solids=tree(architecture)
    western=tree([o for o in exterior if o.type=="MESH" and _overlaps_zone(o,old)])
    vertices=[tuple(wood.matrix_world@v.co) for v in wood.data.vertices]
    faces=[tuple(p.vertices) for p in wood.data.polygons]
    order=np.asarray(vertices,dtype=np.float64)
    original=BVHTree.FromPolygons(vertices,faces)
    hits=len(western.overlap(original))
    if hits==0:
        return {"status":"already clear of the west context","id":TRUNK_ID,"new_tree_origin":list(old)}
    align=active_ground(scene)
    land=tree([align])
    source_code=align.data.attributes.get("source_surface_code")
    hard=[]
    for o in scene.objects:
        cid=key(o).lower()
        if o.type!="MESH" or o.hide_render or not _overlaps_zone(o,old,4.7):
            continue
        if ("road" in cid or "pave" in cid or "square" in cid or "forecourt" in cid or
            "entry.landing" in cid or "entry.arc_stair" in cid):
            hard.append(o)
    hardscape=tree(hard) if hard else None
    sprigs=[tuple(leaves.matrix_world@v.co) for v in leaves.data.vertices] if leaves is not None else []
    forward=[]
    for d in range(-14,15):
        for e in range(-14,15):
            distance=hypot(d,e)*.24
            if 0<distance<=3.30:
                forward.append((distance,d*.24,e*.24))
    forward.sort()
    gauge=((0.,0.),(.55,0.),(-.55,0.),(0.,.55),(0.,-.55),(.41,.39),(-.41,.39),(.41,-.39),(-.41,-.39))

    def rooted(px,py):
        for dx,dy in gauge:
            x,y=px+dx,py+dy
            point,normal,index,_=land.ray_cast((x,y,25),(0,0,-1),30)
            if point is None or normal.z<.78 or (source_code is not None and source_code.data[index].value not in SOILS):
                return None
            if hardscape is not None and hardscape.ray_cast((x,y,point.z+2.0),(0,0,-1),2.22)[0] is not None:
                return None
            if dx==dy==0:
                anchor=float(point.z)
        return anchor

    chosen=None
    for distance,dx,dy in forward:
        x,y=old.x+dx,old.y+dy
        z=rooted(x,y)
        if z is None:
            continue
        dz=z-old.z
        candidate=BVHTree.FromPolygons((order+[dx,dy,dz]).tolist(),faces)
        if solids.overlap(candidate):
            continue
        # The source leaves are Geometry Nodes instances over saved shoot anchors.
        # Leave a modest branch-tip clearance without rebuilding those instances.
        if any(solids.find_nearest((p[0]+dx,p[1]+dy,p[2]+dz),.13)[0] is not None
               for p in sprigs):
            continue
        chosen=Vector((x,y,z))
        break
    if chosen is None:
        return _prune_tree(root,wood,leaves,original,solids,hits,land,align)
    root["r11_west_original_xyz"]=list(old)
    root["r11_west_scene_change"]="reversible translation from woody overlap, sheltered same green verge"
    root["r11_west_position_status"]="inferred"
    matrix=root.matrix_world.copy()
    matrix.translation=chosen
    root.matrix_world=matrix
    root["root_z_display"]=chosen.z
    for obj in root.children:
        if "root_z_display" in obj:
            obj["root_z_display"]=chosen.z
    bpy.context.view_layer.update()
    confirmed=tree([wood])
    after=len(solids.overlap(confirmed))
    if after:
        raise RuntimeError("Actual translated woody mesh still intersects a hall")
    return {"status":"reversible same-verge translation","id":TRUNK_ID,
            "origin_before_world_xyz":list(old),"origin_after_world_xyz":list(chosen),
            "horizontal_translation_m":hypot(chosen.x-old.x,chosen.y-old.y),
            "old_contacts_with_387_triangles":hits,"new_contacts_with_both_halls_triangles":after,
            "new_root_soil_z_m":chosen.z,"root_bearing_probe_count":len(gauge),
            "source_footing":key(align)}


def apply(scene):
    """Use after the main R11 road, paving, planting, and shoreline stages."""
    if any(key(obj)==GROUND for obj in scene.objects):
        return {"already_applied":True,"revision":REVISION}
    bpy.context.view_layer.update()
    lights=sum(obj.type=="LIGHT" for obj in scene.objects)
    exterior,record=append_hall(scene)
    record["source_sha256"]=SOURCE_SHA256
    record["assigned_pbr_slots"]=seat_finish(exterior)
    _,ground=extend_ground(scene)
    tree_note=_rooted_tree(scene,exterior)
    return {"revision":REVISION,"exterior":record,"western_tin":ground,
            "nearby_tree":tree_note,
            "lights_added":sum(obj.type=="LIGHT" for obj in scene.objects)-lights}
