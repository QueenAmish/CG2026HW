"""Appendable 705 basement and ramp relief for one scene-local public terrain carrier."""

from collections import defaultdict
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
CODE = "000113"
TABLE = HERE / "000113-专用承托区.json"
PLAN = HERE / "000113-单瓦片裁接.npz"
MARK = "r171_000113_local_soil_relief"
ANCESTRY = "r171_113_original_polygon"
TOL = .00023


def read():
    return json.loads(TABLE.read_text(encoding="utf-8"))


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def tile_for(scene, tile=None):
    record=read()
    if tile is not None:
        if isinstance(tile,str):
            tile=scene.objects.get(tile)
        if not tile or tile.type!="MESH":
            raise ValueError("The selected public carrier is not a mesh in the target scene")
        return tile
    choices=[obj for obj in scene.objects if obj.type=="MESH" and
             (obj.get("component_id")==record["tile_key"] or obj.name==record["mesh_name"])]
    if len(choices)!=1:
        raise ValueError(f"Load a single carrier with {record['tile_key']}, found {len(choices)}")
    return choices[0]


def digest(mesh):
    key=sha256()
    key.update(repr([m.name if m else None for m in mesh.materials]).encode("utf-8"))
    for part,attr,size,dtype in ((mesh.vertices,"co",3,np.float32),(mesh.loops,"vertex_index",1,np.int32),
                                 (mesh.polygons,"loop_start",1,np.int32),(mesh.polygons,"material_index",1,np.int32)):
        data=np.empty(len(part)*size,dtype=dtype)
        part.foreach_get(attr,data)
        key.update(data.tobytes())
    return key.hexdigest()


def matches(actual,expected):
    if len(actual)!=len(expected):
        return False
    return any(np.max(np.linalg.norm(np.roll(actual, shift, axis=0)-expected,axis=1)) <= TOL
               for shift in range(len(actual)))


def prepare(old,obj,plan):
    desired=defaultdict(list)
    for i,face in enumerate(plan["indices"]):
        desired[int(face)].append(plan["new"][i])
    world=obj.matrix_world
    xf=np.asarray(world,dtype=float)
    inverse=np.linalg.inv(xf)
    source_vertices=[np.array(v.co,dtype=float) for v in old.vertices]
    points=[tuple(p) for p in source_vertices]
    position_key={}
    point_own=[];point_weights=[]
    faces=[];extras=[]
    parent=[];extra_parents=[]
    corner_own=[];corner_weights=[];extra_corners=[]
    omitted=[]
    for face,expected in zip(plan["ids"],plan["raw"],strict=True):
        if not 0<=face<len(old.polygons):
            raise ValueError(f"Original terrain face {face} is outside the selected carrier")
        p=old.polygons[int(face)]
        actual=np.array([world @ old.vertices[v].co for v in p.vertices])
        if not matches(actual,expected):
            raise ValueError(f"Original terrain face {face} on {obj.name} differs from the signed 113 input")
    for p in old.polygons:
        if p.index not in desired:
            faces.append(tuple(p.vertices));parent.append(p.index)
            for i in p.loop_indices:
                corner_own.append((i,i,i));corner_weights.append((1.,0.,0.))
            continue
        verts=list(p.vertices)
        loops=list(p.loop_indices)
        original=np.array([world @ old.vertices[v].co for v in verts])
        a,b,c=original[:, :2]
        basis=np.column_stack((b-a,c-a))
        inv=np.linalg.inv(basis)
        first_written=False
        for child,triangle in enumerate(desired[p.index]):
            original_area=np.cross(triangle[1]-triangle[0],triangle[2]-triangle[0])[2]*.5
            candidate=((triangle-xf[:3,3])@inverse[:3,:3].T).astype(np.float32)
            precision_world=candidate.astype(float)@xf[:3,:3].T+xf[:3,3]
            final_area=np.cross(precision_world[1]-precision_world[0],precision_world[2]-precision_world[0])[2]*.5
            if final_area<=1e-10:
                if original_area>5e-5:
                    raise ValueError(f"Sub-triangle on face {p.index} has lost {original_area:g} m² at mesh precision")
                omitted.append([p.index,child,original_area])
                continue
            this=[]; corner_rows=[]
            for wp,co in zip(triangle,candidate,strict=True):
                xy=inv @ (wp[:2]-a)
                weight=(1.-sum(xy),xy[0],xy[1])
                closest=int(np.argmin(np.linalg.norm(original-wp,axis=1)))
                if np.array_equal(np.asarray(old.vertices[verts[closest]].co,dtype=np.float32),co):
                    vertex=verts[closest]
                else:
                    key=tuple(map(float,co))
                    vertex=position_key.get(key)
                    if vertex is None:
                        vertex=len(points)
                        position_key[key]=vertex
                        points.append(tuple(co))
                        point_own.append(verts);point_weights.append(weight)
                this.append(vertex)
                corner_rows.append((loops,weight))
            if len(set(this))!=3:
                raise ValueError(f"Sub-triangle on original face {p.index} collapsed in the carrier's coordinates")
            if not first_written:
                faces.append(tuple(this));parent.append(p.index)
                first_written=True
                for own,weight in corner_rows:corner_own.append(own);corner_weights.append(weight)
            else:
                extras.append(tuple(this));extra_parents.append(p.index);extra_corners.extend(corner_rows)
        if not first_written:
            raise ValueError(f"No representable child remains for original face {p.index}")
    faces.extend(extras);parent.extend(extra_parents)
    for own,weight in extra_corners:corner_own.append(own);corner_weights.append(weight)
    if sum(row[2] for row in omitted)>.0001:
        raise ValueError("The sum of fragments below the native mesh precision exceeded 1 cm²")
    return points,faces,np.asarray(parent,dtype=np.int64),((np.asarray(point_own),np.asarray(point_weights)),
           (np.asarray(corner_own),np.asarray(corner_weights))),omitted


DATA_TYPES={"FLOAT":("value",1,np.float32),"FLOAT2":("vector",2,np.float32),"FLOAT_VECTOR":("vector",3,np.float32),
            "FLOAT_COLOR":("color",4,np.float32),"BYTE_COLOR":("color",4,np.float32),"INT":("value",1,np.int32),
            "BOOLEAN":("value",1,np.bool_)}


def interpolate(value,rows,weights):
    if np.issubdtype(value.dtype,np.floating):
        return np.sum(value[rows]*weights[:,:,None],axis=1)
    return value[rows[np.arange(len(rows)),np.argmax(weights,axis=1)]]


def transfer_attributes(old,new,parent,blend):
    passed=[]
    skipped=[]
    point,corner=blend
    required={"position","material_index","sharp_face","custom_normal",".corner_vert",".corner_edge",".edge_verts",ANCESTRY}
    old_edge={tuple(sorted(tuple(e.vertices))):e.index for e in old.edges}
    edges=np.array([old_edge.get(tuple(sorted(tuple(e.vertices))),-1) for e in new.edges])
    for attribute in old.attributes:
        if attribute.name in required or attribute.name.startswith(".") or getattr(attribute,"is_internal",False):
            continue
        spec=DATA_TYPES.get(attribute.data_type)
        if not spec:
            skipped.append(attribute.name)
            continue
        field,size,dtype=spec
        values=np.empty(len(attribute.data)*size,dtype=dtype)
        attribute.data.foreach_get(field,values)
        values=values.reshape(-1,size)
        if attribute.domain=="POINT":
            values=np.concatenate((values,interpolate(values,*point)))
        elif attribute.domain=="FACE":
            values=values[parent]
        elif attribute.domain=="CORNER":
            values=interpolate(values,*corner)
        elif attribute.domain=="EDGE":
            matched=edges>=0
            rebound=np.zeros((len(edges),size),dtype=dtype)
            rebound[matched]=values[edges[matched]]
            values=rebound
        else:
            skipped.append(attribute.name)
            continue
        dest=new.attributes.get(attribute.name) or new.attributes.new(attribute.name,attribute.data_type,attribute.domain)
        dest.data.foreach_set(field,np.asarray(values,dtype=dtype).ravel())
        passed.append(f"{attribute.domain}/{attribute.name}")
    if old.attributes.get("custom_normal"):
        source=np.array([n.vector for n in old.corner_normals],dtype=float)
        applied=interpolate(source,*corner)
        adjusted=np.array([p.normal for p in new.polygons],dtype=float)
        original=np.array([p.normal for p in old.polygons],dtype=float)
        angles=np.einsum("ij,ij->i",adjusted,original[parent])
        for p in new.polygons:
            if angles[p.index]<.990:
                applied[p.loop_start:p.loop_start+p.loop_total]=adjusted[p.index]
        norms=np.linalg.norm(applied,axis=1)
        applied[norms>0.]=applied[norms>0.]/norms[norms>0.,None]
        new.normals_split_custom_set(applied.tolist())
        passed.append("CORNER/custom_normal")
    return passed,skipped


def apply(scene,code=CODE,tile=None):
    if str(code)!=CODE:
        return {"code":str(code),"passed":True,"applicable":False}
    obj=tile_for(scene,tile)
    old=obj.data
    if obj.library or old.library:
        raise ValueError("Apply to a local append of the one 705 terrain carrier")
    record=read()
    checksum=sha(PLAN)
    assert checksum==record["patch_sha256"]
    if old.get(MARK):
        return review(scene,code,obj)
    with np.load(PLAN) as plan:
        points,faces,parent,blend,omitted=prepare(old,obj,plan)
        modified=set(map(int,plan["ids"]))
    mesh=bpy.data.meshes.new(old.name+" · 705 专用覆土")
    mesh.from_pydata(points,[],faces)
    for m in old.materials:
        mesh.materials.append(m)
    for p,i in zip(mesh.polygons,parent,strict=True):
        p.material_index=old.polygons[int(i)].material_index
        p.use_smooth=old.polygons[int(i)].use_smooth
    transferred, skipped=transfer_attributes(old,mesh,parent,blend)
    if skipped:
        bpy.data.meshes.remove(mesh)
        raise ValueError("Unresolved public terrain attributes: "+", ".join(skipped))
    source=mesh.attributes.new(ANCESTRY,"INT","FACE")
    source.data.foreach_set("value",parent.astype(np.int32))
    mesh.update()
    mesh[MARK]=checksum
    mesh["r171_113_previous_mesh"]=old.name
    mesh["r171_113_previous_sha256"]=digest(old)
    mesh["r171_113_previous_fake_user"]=old.use_fake_user
    mesh["r171_113_transfer"]=json.dumps(transferred)
    mesh["r171_113_modified_faces"]=len(modified)
    mesh["r171_113_smaller_than_mesh_precision"]=json.dumps(omitted)
    mesh["r171_113_installed_digest"]=digest(mesh)
    old.use_fake_user=True
    obj.data=mesh
    bpy.context.view_layer.update()
    return review(scene,code,obj)


def review(scene,code=CODE,tile=None):
    if str(code)!=CODE:
        return {"code":str(code),"passed":True,"applicable":False}
    obj=tile_for(scene,tile)
    mesh=obj.data
    if not mesh.get(MARK):
        return {"code":CODE,"passed":False,"applied":False}
    old=bpy.data.meshes.get(mesh.get("r171_113_previous_mesh",""))
    if old is None:
        return {"code":CODE,"passed":False,"reason":"Missing the original carrier for independent readback"}
    world=obj.matrix_world
    errors=[]
    omitted=json.loads(mesh.get("r171_113_smaller_than_mesh_precision","[]"))
    with np.load(PLAN) as plan:
        expected=defaultdict(list)
        for j,face in enumerate(plan["indices"]):expected[int(face)].append(plan["new"][j])
        drop={(i,j) for i,j,_ in omitted}
        expected={k:[t for j,t in enumerate(v) if (k,j) not in drop] for k,v in expected.items()}
        labels=np.empty(len(mesh.polygons),dtype=np.int32)
        mesh.attributes[ANCESTRY].data.foreach_get("value",labels)
        rows=defaultdict(list)
        for i,face in enumerate(labels):
            if face in expected:rows[int(face)].append(i)
        for face,fragments in expected.items():
            actual=rows[face]
            if len(actual)!=len(fragments) or actual[0]!=face:
                errors.append(face)
                continue
            for index,probe in zip(actual,fragments,strict=True):
                p=mesh.polygons[index]
                current=np.array([world @ mesh.vertices[v].co for v in p.vertices])
                if p.material_index!=old.polygons[face].material_index or not matches(current,probe):
                    errors.append(index)
        protected=np.flatnonzero(~np.isin(np.arange(len(old.polygons)),plan["ids"]))
        untouched=sum(tuple(mesh.polygons[i].vertices)==tuple(old.polygons[i].vertices) and
                      mesh.polygons[i].material_index==old.polygons[i].material_index and labels[i]==i for i in protected)
    source_vertices_unchanged=all(a.co==b.co for a,b in zip(old.vertices,mesh.vertices[:len(old.vertices)],strict=True))
    return {"code":CODE,"passed":not errors and untouched==len(protected) and source_vertices_unchanged,
            "applied":True,"tile":obj.name,"source_polygons":len(old.polygons),"current_polygons":len(mesh.polygons),
            "moved_original_faces":int(mesh["r171_113_modified_faces"]),"unchanged_polygon_indices":int(untouched),
            "original_vertices_unchanged":source_vertices_unchanged,"transferred_attributes":json.loads(mesh["r171_113_transfer"]),
            "unrepresentable_fragment_count":len(omitted),"unrepresentable_area_m2":round(sum(row[2] for row in omitted),9),
            "errors":errors,"plan_sha256":mesh[MARK]}


def undo(scene,code=CODE,tile=None):
    if str(code)!=CODE:
        return {"code":str(code),"passed":True,"applicable":False}
    obj=tile_for(scene,tile)
    mesh=obj.data
    if not mesh.get(MARK):
        return {"code":CODE,"passed":True,"applied":False}
    if digest(mesh)!=mesh.get("r171_113_installed_digest"):
        return {"code":CODE,"passed":False,"reason":"A later terrain edit must be reversed before removing 000113"}
    old=bpy.data.meshes.get(mesh.get("r171_113_previous_mesh",""))
    if not old or digest(old)!=mesh.get("r171_113_previous_sha256"):
        return {"code":CODE,"passed":False,"reason":"Original terrain carrier is absent or changed"}
    obj.data=old
    old.use_fake_user=bool(mesh["r171_113_previous_fake_user"])
    bpy.data.meshes.remove(mesh)
    bpy.context.view_layer.update()
    return {"code":CODE,"passed":True,"applied":False,"restored_sha256":digest(old)}
