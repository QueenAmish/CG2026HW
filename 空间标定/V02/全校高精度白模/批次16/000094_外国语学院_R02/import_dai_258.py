"""Inspect a user-authorized Dai bust GLB and save neutral, portable mesh coordinates."""
import argparse
import gzip
import hashlib
import io
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector


def source_objects(glb):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    vertices=[]
    faces=[]
    for obj in bpy.context.scene.objects:
        if obj.type!="MESH":
            continue
        mesh=obj.data
        start=len(vertices)
        vertices.extend(tuple(obj.matrix_world @ v.co) for v in mesh.vertices)
        faces.extend(tuple(start+i for i in face.vertices) for face in mesh.polygons)
    if not vertices or not faces:
        raise RuntimeError("No mesh in the downloaded generation")
    return vertices,faces


def split_bounds(vertices):
    return (tuple(min(p[i] for p in vertices) for i in range(3)),
            tuple(max(p[i] for p in vertices) for i in range(3)))


def probe_sample(glb,where):
    vertices,faces=source_objects(glb)
    lo,hi=split_bounds(vertices)
    middle=Vector([(a+b)/2. for a,b in zip(lo,hi)])
    size=Vector(hi)-Vector(lo)
    world=bpy.data.worlds.new("Clay only")
    world.color=(.83,.84,.842)
    bpy.context.scene.world=world
    scene=bpy.context.scene
    scene.render.engine="BLENDER_WORKBENCH"
    scene.render.resolution_x=820
    scene.render.resolution_y=860
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.view_settings.view_transform="Standard"
    shading=scene.display.shading
    shading.color_type="SINGLE"
    shading.single_color=(.756,.760,.749)
    shading.show_cavity=True
    shading.cavity_type="BOTH"
    shading.show_shadows=False
    shading.studio_light="paint.sl"
    shading.show_specular_highlight=False
    lens=bpy.data.cameras.new("Untextured probe")
    lens.type="ORTHO"
    lens.clip_start=max(size.length*.00015,1e-5)
    lens.clip_end=size.length*12.0
    lens.ortho_scale=max(size)*1.34
    cam=bpy.data.objects.new("Untextured probe",lens)
    scene.collection.objects.link(cam)
    scene.camera=cam
    step=size.length*1.98
    where.mkdir(parents=True,exist_ok=True)
    for label,angle in (("minus_x",0),("minus_y",90),("plus_x",180),("plus_y",270)):
        d=math.radians(angle)
        cam.location=middle+Vector((-step*math.cos(d),-step*math.sin(d),size.z*.125))
        cam.rotation_euler=(middle-cam.location).to_track_quat("-Z","Y").to_euler()
        scene.render.filepath=str(where/(label+".png"))
        bpy.ops.render.render(write_still=True)
    return {"bounds":(lo,hi),"source_mesh_vertices":len(vertices),"source_mesh_faces":len(faces)}


def repair_reference_rear(mesh):
    """Blend the generated hair and neck boundary only, beyond the photo's frontal surface."""
    mesh.verts.ensure_lookup_table()
    mesh.verts.index_update()
    where=np.asarray([tuple(v.co) for v in mesh.verts],dtype=np.float64)
    x,y,z=where.T

    def ramp(a,b,v):
        value=np.clip((v-a)/(b-a),0.,1.)
        return value*value*(3.-2.*value)

    weight=ramp(-.044,.038,x)*ramp(.379,.450,z)*(1.-ramp(.690,.759,z))
    weight*=np.maximum(1.-ramp(-.047,-.015,y),ramp(.132,.165,y))
    active=np.flatnonzero(weight>.001)
    mappings=[(index,edge.other_vert(mesh.verts[index]).index)
              for index in active for edge in mesh.verts[index].link_edges]
    dst,src=np.asarray(mappings,dtype=np.int64).T
    degree=np.bincount(dst,minlength=len(where))
    original=where.copy()
    for iteration in range(115):
        means=np.column_stack([
            np.bincount(dst,weights=where[src,axis],minlength=len(where))[active]
            for axis in range(3)
        ])/degree[active,None]
        delta=(means-where[active])*weight[active,None]*.58
        where[active]+=delta
    for index in active:
        mesh.verts[index].co=where[index]
    return len(active),float(np.max(np.linalg.norm(where-original,axis=1)))


def connected_components(data):
    visited=set()
    components=[]
    for v in data.verts:
        if v in visited:
            continue
        island=[v]
        visited.add(v)
        for connected in island:
            for edge in connected.link_edges:
                adjacent=edge.other_vert(connected)
                if adjacent not in visited:
                    visited.add(adjacent)
                    island.append(adjacent)
        components.append(island)
    return components


def normalized(glb,target,angle):
    vertices,faces=source_objects(glb)
    source_bounds=split_bounds(vertices)
    rotate=Matrix.Rotation(math.radians(angle),3,"Z")
    oriented=[rotate@Vector(v) for v in vertices]
    lo,hi=split_bounds(oriented)
    width=hi[1]-lo[1]
    if width<=1e-8:
        raise RuntimeError("Imported bust has no lateral width")
    pivot=Vector(((lo[0]+hi[0])/2.,(lo[1]+hi[1])/2.,lo[2]))
    verts=[tuple((v-pivot)/width) for v in oriented]
    obj=bpy.data.meshes.new("Neutral sculpture source")
    obj.from_pydata(verts,[],faces)
    obj.validate(verbose=False)
    data=bmesh.new()
    data.from_mesh(obj)
    bmesh.ops.remove_doubles(data,verts=list(data.verts),dist=.000024)
    bmesh.ops.dissolve_degenerate(data,edges=list(data.edges),dist=.000008)
    components=connected_components(data)
    detached=[v for island in components if len(island)<80 for v in island]
    if detached:
        bmesh.ops.delete(data,geom=detached,context="VERTS")
    softened,delta=repair_reference_rear(data)
    contact_plane=.0034
    bmesh.ops.bisect_plane(data,geom=[*data.verts,*data.edges,*data.faces],dist=.000002,
                           plane_co=(0,0,contact_plane),plane_no=(0,0,1),
                           clear_outer=False,clear_inner=True)
    boundary=[e for e in data.edges if e.is_boundary and
              all(abs(v.co.z-contact_plane)<.00001 for v in e.verts)]
    if boundary:
        bmesh.ops.holes_fill(data,edges=boundary,sides=0)
    else:
        raise RuntimeError("Contact plane did not open a seat surface")
    pieces=sorted(connected_components(data),key=len,reverse=True)
    detached_after_cut=[]
    for island in pieces[1:]:
        height=max(v.co.z for v in island)-contact_plane
        if len(island)>25 or height>.00024:
            raise RuntimeError("Unexpected substantial fragment while cutting the foot")
        detached_after_cut.extend(island)
    if detached_after_cut:
        bmesh.ops.delete(data,geom=detached_after_cut,context="VERTS")
    for v in data.verts:
        v.co.z=max(0.,v.co.z-contact_plane)
    bmesh.ops.recalc_face_normals(data,faces=list(data.faces))
    remaining=sum(e.is_boundary for e in data.edges)
    if remaining:
        raise RuntimeError(f"Open cleaned bust mesh has {remaining} boundary edges")
    data.to_mesh(obj)
    data.free()
    p_list=[[round(q,6) for q in p.co] for p in obj.vertices]
    f_list=[list(f.vertices) for f in obj.polygons]
    result={"input_sha256":hashlib.sha256(glb.read_bytes()).hexdigest(),
            "best_original_angle_deg":angle,"source_mesh_bounds":source_bounds,
            "source_vertex_count":len(vertices),"source_face_count":len(faces),
            "source_island_sizes":sorted((len(i) for i in components),reverse=True),
            "tiny_detached_vertices_removed":len(detached),
            "thin_contact_slivers_removed":len(pieces)-1,
            "thin_contact_sliver_vertices":len(detached_after_cut),
            "rear_seam_vertices":softened,"rear_max_delta_unit":round(delta,7),
            "flat_contact_trim_unit":contact_plane,"boundary_edges":remaining,
            "vertex_count":len(p_list),"face_count":len(f_list),"shape_bounds_local":split_bounds(p_list),
            "front_direction":"negative building local X","unit_y_width":1.0,
            "vertices":p_list,"faces":f_list}
    with target.open("wb") as record, gzip.GzipFile(filename="",fileobj=record,mode="wb",mtime=0) as zipped:
        with io.TextIOWrapper(zipped,encoding="utf8") as stream:
            json.dump(result,stream,separators=(",",":"),ensure_ascii=False)
    return {k:v for k,v in result.items() if k not in {"vertices","faces"}}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("glb",type=Path)
    parser.add_argument("--probe-dir",type=Path)
    parser.add_argument("--output",type=Path)
    parser.add_argument("--yaw-deg",type=float)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.output and args.yaw_deg is None:
        parser.error("--output requires the yaw identified by checking the untextured probe")
    if args.probe_dir is None and args.output is None:
        parser.error("choose --probe-dir or --output")
    if args.probe_dir:
        print(json.dumps(probe_sample(args.glb,args.probe_dir)))
    if args.output:
        print(json.dumps(normalized(args.glb,args.output,args.yaw_deg)))


if __name__=="__main__":
    main()
