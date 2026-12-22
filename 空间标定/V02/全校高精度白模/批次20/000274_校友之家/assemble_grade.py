"""Assemble the two accepted site surfaces without obscuring the 371 display grading."""
import argparse
from pathlib import Path
import json
import sys

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from verify_alumni import component_index, gate_assert, mesh_tree, read, sample, sha256

TOL=.00005

def append(path,label):
    with bpy.data.libraries.load(str(path),link=False) as (available,requested):
        gate_assert("Campus_Model" in available.collections,str(path)+" has no Campus_Model")
        requested.collections=["Campus_Model"]
    collection=requested.collections[0]
    bpy.context.scene.collection.children.link(collection)
    collection.name=label
    bpy.context.view_layer.update()
    return collection

def chop(poly,axis,value,lower):
    if not poly:
        return []
    def test(vertex):return vertex[axis]<=value+1e-10 if lower else vertex[axis]>=value-1e-10
    result=[]
    previous=poly[-1]
    p_side=test(previous)
    for current in poly:
        c_side=test(current)
        if p_side!=c_side:
            t=(value-previous[axis])/(current[axis]-previous[axis])
            middle=list(previous+(current-previous)*t)
            middle[axis]=value
            result.append(Vector(middle))
        if c_side:
            result.append(current)
        previous=current
        p_side=c_side
    return result

def keep_outside(poly,bounds):
    for axis,val,lower in bounds:
        if not poly:
            return
        outside=chop(poly,axis,val,lower)
        if len(outside)>=3:
            yield outside
        poly=chop(poly,axis,val,not lower)

def identify_edge(a,b,masks):
    for i,(axis,val,lo,hi) in enumerate(masks):
        k=1-axis
        if abs(a[axis]-val)<TOL and abs(b[axis]-val)<TOL and max(a[k],b[k])>=lo-TOL and min(a[k],b[k])<=hi+TOL:
            return i
    return None

def join_edge_lists(point_sets,masks):
    merged=[]
    for points,(axis,val,lo,hi) in zip(point_sets,masks):
        keyed={}
        for point in points:
            if lo-TOL<=point[1-axis]<=hi+TOL:
                keyed[round(point[1-axis],5)]=point
        merged.append([keyed[key] for key in sorted(keyed)])
    return merged

def noded_polygon(poly,merged,masks):
    result=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        if result and (a-result[-1]).length<TOL:
            continue
        result.append(a)
        index=identify_edge(a,b,masks)
        if index is None:continue
        axis=1-masks[index][0]
        lo,hi=sorted((a[axis],b[axis]))
        selected=[q for q in merged[index] if lo+TOL<q[axis]<hi-TOL]
        result.extend(selected if a[axis]<b[axis] else reversed(selected))
    if len(result)>=2 and (result[0]-result[-1]).length<TOL:
        result.pop()
    return result

def contours(alumni,neighbor,target):
    placement=alumni.matrix_world.copy()
    inverse=placement.inverted()
    coords=[v.co.copy() for v in alumni.data.vertices]
    x0=min(p.x for p in coords); x1=max(p.x for p in coords)
    y0=min(p.y for p in coords); y1=max(p.y for p in coords)
    bounds=[(0,x0,True),(0,x1,False),(1,y0,True),(1,y1,False)]
    masks=[(0,x0,y0,y1),(0,x1,y0,y1),(1,y0,x0,x1),(1,y1,x0,x1)]
    tree=mesh_tree([neighbor])
    seam_adjustments=[]
    for point in coords:
        if any(abs(point[axis]-value)<TOL for axis,value,_,_ in masks):
            w=placement@point
            h=sample(tree,w.x,w.y)
            if h is not None:
                seam_adjustments.append(abs(point.z-h))
                point.z=h
    neighbor_points=[inverse@(neighbor.matrix_world@vert.co) for vert in neighbor.data.vertices]
    geometry=[]
    boundary=[[] for _ in masks]
    neighbor.data.calc_loop_triangles()
    for tri in neighbor.data.loop_triangles:
        original=[neighbor_points[i] for i in tri.vertices]
        low_x,high_x=min(v.x for v in original),max(v.x for v in original)
        low_y,high_y=min(v.y for v in original),max(v.y for v in original)
        if high_x<x0 or low_x>x1 or high_y<y0 or low_y>y1:
            geometry.append(original)
            continue
        if x0<low_x and high_x<x1 and y0<low_y and high_y<y1:
            continue
        for piece in keep_outside(original,bounds):
            geometry.append(piece)
            for point in piece:
                for i,(axis,value,low,high) in enumerate(masks):
                    if abs(point[axis]-value)<TOL and low-TOL<=point[1-axis]<=high+TOL:
                        boundary[i].append(point)
    for point in coords:
        for i,(axis,value,lo,hi) in enumerate(masks):
            if abs(point[axis]-value)<TOL and lo-TOL<=point[1-axis]<=hi+TOL:
                boundary[i].append(point)
    merged=join_edge_lists(boundary,masks)
    all_geometry=geometry+[[coords[i] for i in face.vertices] for face in alumni.data.polygons]
    full_vertices=[];index={};faces=[]
    def vertex_key(point):
        return tuple(round(v,5) for v in point)
    for poly in all_geometry:
        clean=noded_polygon(poly,merged,masks)
        if len(clean)<3:
            continue
        face=[]
        for point in clean:
            key=vertex_key(point)
            if key not in index:
                index[key]=len(full_vertices)
                full_vertices.append(point)
            face.append(index[key])
        if len(set(face))==len(face):
            faces.append(face)
    surface=bpy.data.meshes.new("Stitched display terrain · 371 and 359")
    surface.from_pydata(full_vertices,[],faces)
    surface.update()
    surface.polygons.foreach_set("use_smooth", [True]*len(surface.polygons))
    united=bpy.data.objects.new("Stitched display terrain · 371 and 359",surface)
    target.objects.link(united);united.matrix_world=placement
    surface.materials.append(alumni.data.materials[0])
    alumni.hide_render=True; alumni.hide_set(True)
    neighbor.hide_render=True; neighbor.hide_set(True)
    bpy.context.view_layer.update()
    common=mesh_tree([united])
    values=[]
    for i,(axis,val,lower) in enumerate(bounds):
        k=1-axis
        for q in merged[i][1:-1]:
            xy=placement@q
            if sample(tree,xy.x,xy.y) is None:
                continue
            sign=1 if lower else -1
            p1=q.copy();p2=q.copy()
            p1[axis]=val-.012*sign;p2[axis]=val+.012*sign
            w1,w2=placement@p1,placement@p2
            s1,s2=sample(common,w1.x,w1.y),sample(common,w2.x,w2.y)
            if s1 is not None and s2 is not None:
                values.append(dict(world_xy=[xy.x,xy.y],delta_m=abs(s1-s2),axis=axis))
    overlap_probes=0
    occluding_surface_probes=0
    expected_alumni=mesh_tree([alumni])
    for x in (-10.,-7.,-4.,0.3,3.,6.,9.,12.,15.,18.,21.,24.):
        for y in (-8.,-5.,-1.,2.,5.,8.,11.,14.,17.,20.):
            plan=placement@Vector((x,y,0))
            a=sample(expected_alumni,plan.x,plan.y)
            n=sample(tree,plan.x,plan.y)
            if a is None or n is None:
                continue
            overlap_probes+=1
            visible=sample(common,plan.x,plan.y)
            gate_assert(visible is not None and abs(a-visible)<.006,
                        "A neighboring display surface obscures the alumni grade")
            extra=sample(common,plan.x,plan.y,visible-.003)
            occluding_surface_probes+=int(extra is not None)
    gate_assert(occluding_surface_probes==0,"Coincident site patch remains after clipping")
    display_bounds=[list(placement@Vector((*point,0)))[:2] for point in
                    [(x0,y0),(x1,y0),(x1,y1),(x0,y1),(x0,y0)]]
    highest=None if not values else max(row["delta_m"] for row in values)
    gate_assert(highest is not None and highest<.03,"Cannot stitch two saved terrain surfaces "+str(highest))
    return {"new_site_face_count":len(faces),"clipped_songtao_face_pieces":len(geometry),
            "replacement_boundary_xy":display_bounds,
            "max_boundary_adjustment_m":max(seam_adjustments), "shared_edge_comparison_count":len(values),
            "interior_overlap_retest_points":overlap_probes,"duplicate_surface_probes":occluding_surface_probes,
            "highest_24mm_boundary_transition_m":highest,
            "target_source_objects":[alumni["component_id"],neighbor["component_id"]],
            "peak_samples":sorted(values,key=lambda v:-v["delta_m"])[:5]}

def preview(args):
    ours=ROOT/"model.blend"
    neighbor_path=args.songtao.resolve()
    before=(sha256(ours),sha256(neighbor_path))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name="371 Unit and Songtao Support Edge"
    scene.unit_settings.system="METRIC"
    a=append(ours,"000274 校友之家")
    b=append(neighbor_path,"000278 松涛园")
    inputs=component_index(a);targets=component_index(b)
    diagnostic=bpy.data.collections.new("Local terrain composition")
    scene.collection.children.link(diagnostic)
    record=contours(inputs["site-grade"],targets["site-local-adjustment"],diagnostic)
    if args.render:
        from render_alumni import setup
        scene.world=bpy.data.worlds.new("Neutral region")
        setup(scene)
        scene.display.shading.show_shadows=False
        data=bpy.data.cameras.new("North sector contextual preview")
        camera=bpy.data.objects.new("North sector contextual preview",data)
        diagnostic.objects.link(camera)
        data.type="ORTHO"
        data.clip_end=500
        scene.camera=camera
        scene.render.resolution_x=1600; scene.render.resolution_y=1060
        for name,eye,aim,scale in (
            ("paired_359_site",(307,434,103),(386,345,14.0),162),
            ("paired_359_joint",(307,404,57),(350,358,10.7),55.0),
        ):
            camera.location=eye
            camera.rotation_euler=(Vector(aim)-camera.location).to_track_quat("-Z","Y").to_euler()
            data.ortho_scale=scale
            scene.render.filepath=str(ROOT/"visual"/(name+".png"))
            bpy.ops.render.render(write_still=True)
    after=(sha256(ours),sha256(neighbor_path))
    gate_assert(before==after,"A delivered source file changed")
    record.update(passed=True, source_model_hashes={"000274":before[0],"000278":before[1]},
                  mode="Independent display reassembly, both source model files unchanged")
    (ROOT/"两栋保存场地组合回读.json").write_text(json.dumps(record,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in record.items() if k not in ("peak_samples","replacement_boundary_xy")},ensure_ascii=False),flush=True)

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("songtao",type=Path)
    cli.add_argument("--render",action="store_true")
    values=sys.argv[sys.argv.index("--")+1:]
    preview(cli.parse_args(values))


