"""Read the final meshes and locate any inaccessible room or unsupported contact."""

from array import array
from collections import Counter
import hashlib
import json
from math import ceil
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))

import basis351 as b


def three(xyz):
    return [round(float(v),5) for v in xyz]


def local(world):
    return three((*b.local(world.x,world.y),world.z))


def saved_model(name):
    bpy.ops.wm.open_mainfile(filepath=str(b.HERE/name),load_ui=False)
    bpy.context.view_layer.update()
    col=bpy.data.collections["Campus_Model"]
    objects=[o for o in col.all_objects if o.type=="MESH"]
    return {o["component_id"]:o for o in objects}


def tree(objects, roles=None):
    vertices, faces, source = [],[],[]
    for key,obj in objects.items():
        if roles is not None and obj.get("walk_role") not in roles:
            continue
        mesh=obj.data
        index=len(vertices)
        vertices.extend(obj.matrix_world@v.co for v in mesh.vertices)
        faces.extend(tuple(index+i for i in face.vertices) for face in mesh.polygons)
        source.extend([key]*len(mesh.polygons))
    return BVHTree.FromPolygons(vertices,faces),source


def validate_routes(rows, support, obstacle, include_intermediate=False):
    ground, slabs = support
    walls, ids = obstacle
    faults=[]
    stats=Counter()
    defect_sources=Counter()
    maximum=0.
    for path in rows:
        label=path.get("id",path.get("room_id"))
        points=[Vector(p) for p in path["points"]]
        route_samples=list(points)
        if include_intermediate:
            for a,c in zip(points,points[1:]):
                jumps=max(1,ceil((c-a).length/.22))
                route_samples.extend(a.lerp(c,i/jumps) for i in range(1,jumps))
        for point in route_samples:
            stats["support_checks"]+=1
            hit, _, index, _=ground.ray_cast(point+Vector((0,0,.078)),Vector((0,0,-1)),.255)
            if hit is None or abs(point.z-hit.z)>.030:
                key=slabs[index] if index is not None else "no_hit"
                faults.append(dict(route=label,kind="support",at_local=local(point),hit=key,
                                   hit_local=local(hit) if hit else None))
                defect_sources[key]+=1
            elif hit is not None:
                maximum=max(maximum,abs(point.z-hit.z))
        for step,(a,c) in enumerate(zip(points,points[1:]),1):
            along=c-a
            if along.length<1e-6:
                continue
            side=Vector((-along.y,along.x,0.)).normalized()
            width=path["clearance_m"]
            for distance in (0.,width,-width):
                for height in (.64,1.48):
                    stats["clearance_rays"]+=1
                    hit, _, index, _=walls.ray_cast(a+side*distance+Vector((0,0,height)),along.normalized(),along.length)
                    if hit is not None:
                        key=ids[index]
                        faults.append(dict(route=label,segment=step,kind="obstacle",from_local=local(a),
                                           to_local=local(c),offset=distance,height=height,at_local=local(hit),hit=key))
                        defect_sources[key]+=1
    return dict(routes=len(rows), stats=dict(stats),max_support_difference_m=maximum,
                fault_count=len(faults),fault_components=dict(defect_sources.most_common()),faults=faults)


def joins(objects):
    rows=[]
    for key,obj in objects.items():
        if obj.get("role") not in {"stair","railing","drain"}:
            continue
        mesh=obj.data
        degree=Counter(tuple(sorted(edge)) for p in mesh.polygons for edge in p.edge_keys)
        opening=[edge for edge,count in degree.items() if count!=2]
        rows.append(dict(component=key,edges=len(degree),open_or_nonmanifold_edges=len(opening),
                         sample_local=local(obj.matrix_world@mesh.vertices[opening[0][0]].co) if opening else None))
    return dict(sample_count=len(rows),topology_faults=[x for x in rows if x["open_or_nonmanifold_edges"]],
                total_edges=sum(x["edges"] for x in rows))


def shaft_checks(support):
    surface,ids = support
    out=[]
    for label,x,y,level_ids in (("main",28.73,22.63,("L1",*b.UPPER,"RF")),
                               ("west",2.35,40.03,b.UPPER)):
        for level in level_ids:
            z=b.ROOF if level=="RF" else b.LEVELS[level]
            origin=Vector(b.world(x,y,z+.09))
            hit,_,idx,_=surface.ray_cast(origin,Vector((0,0,-1)),.29)
            out.append(dict(stair=label,level=level,point=three(origin),void_clear=hit is None,
                            obstructing_support=ids[idx] if idx is not None else None))
    return out


def fixture_support(objects, support):
    surface,keys = support
    rows=[]
    for key,obj in objects.items():
        if obj.get("role")!="furniture" or not obj.get("room_id"):
            continue
        verts=obj.data.vertices
        low=min(v.co.z for v in verts)
        probes=[]
        for v in verts:
            if v.co.z-low<.018:
                probes.append(v)
                if len(probes)==5:
                    break
        error=[]
        for p in probes:
            point=obj.matrix_world@p.co
            hit,_,_,_=surface.ray_cast(point+Vector((0,0,.035)),Vector((0,0,-1)),.20)
            error.append(abs(hit.z-point.z) if hit else None)
        rows.append(dict(component=key,samples=len(probes),pass_count=sum(v is not None and v<.028 for v in error),
                         point=local(obj.matrix_world@probes[0].co)))
    return dict(components=len(rows),support_stations=sum(row["samples"] for row in rows),
                faults=[row for row in rows if row["pass_count"]==0])


def entry_footings(objects):
    key="351/site/shop"
    grade,_=tree({key:objects[key]},{"support"})
    samples={
        "351/site/shop.landing": ((55.01,1.27),(56.05,1.27),(55.01,6.021),(56.05,6.021)),
        "351/site/shop.side-shop-steps": ((55.01,6.07),(55.01,7.145),(56.60,6.07),(56.60,7.145)),
    }
    report={}
    for component,points in samples.items():
        obj=objects[component]
        bottom=min((obj.matrix_world@vertex.co).z for vertex in obj.data.vertices)
        result=[]
        for x,y in points:
            hit,*_=grade.ray_cast(Vector(b.world(x,y,bottom+1.3)),Vector((0,0,-1)),1.7)
            if hit is None:
                raise ValueError(f"Entrance slab has no underlying grade at {(x,y)}")
            result.append(hit.z-bottom)
        report[component]=dict(samples=len(result),minimum_embedment_m=min(result),pass_grade=min(result)>.022)
    return report


def doorway_sweeps(objects):
    """Probe the portal volumes with all visible saved meshes, including terrain."""
    context={o["component_id"]:o for o in bpy.context.scene.objects
             if o.type=="MESH" and o.get("role")=="reference" and not o.hide_render}
    mesh,labels=tree(objects | context)
    b1,l1=b.LEVELS["B1"],b.LEVELS["L1"]
    portals=(
        ("postal_main","x",(-.44,.54),(41.50,42.66),b1,1.73,None),
        ("postal_metal_leaf_virtually_open","x",(-.48,.324),(38.125,39.185),b1+.198,1.66,"351/B1/post.utility_door"),
        ("shop_main","x",(54.67,55.50),(1.87,5.52),l1,1.94,None),
        ("shop_side","x",(54.68,55.71),(6.28,6.90),l1+.015,1.80,None),
        ("dorm_south","y",(-1.53,-.79),(20.19,21.99),l1,1.96,None),
        ("roof_service","x",(24.315,25.09),(23.01,24.27),b.ROOF,1.66,None),
    )

    def probe(a,c,exclude):
        origin,finish=Vector(b.world(*a)),Vector(b.world(*c))
        unit=(finish-origin).normalized()
        remaining=(finish-origin).length
        while remaining>.00004:
            hit,_,face,distance=mesh.ray_cast(origin,unit,remaining)
            if hit is None:
                return None
            key=labels[face]
            if key!=exclude:
                return {"component":key,"hit_local":local(hit),"ray_local":[a,c]}
            advance=distance+.0006
            origin+=unit*advance
            remaining-=advance
        return None

    report=[]
    for name,axis,depth,span,floor,high,exclude in portals:
        def xyz(n,s,h):
            return (n,s,h) if axis=="x" else (s,n,h)

        faults=[]
        columns=0
        horizontal=0
        for i in range(7):
            s=span[0]+i*(span[1]-span[0])/6
            for j in range(15):
                n=depth[0]+j*(depth[1]-depth[0])/14
                hit=probe(xyz(n,s,floor+high),xyz(n,s,floor+.028),exclude)
                columns+=1
                if hit:
                    faults.append(hit)
            for h in (.057,.18,.33,.52,.64,.79,.87,1.01,1.23,1.48,high):
                hit=probe(xyz(depth[0],s,floor+h),xyz(depth[1],s,floor+h),exclude)
                horizontal+=1
                if hit:
                    faults.append(hit)
        report.append(dict(portal=name,section_width_m=round(span[1]-span[0],4),clear_height_probed_m=high,
                           virtual_open_leaf=exclude,vertical_probes=columns,horizontal_probes=horizontal,
                           faults=len(faults),examples=faults[:3]))
    return report


def geometry_hash(obj):
    mesh=obj.data
    xyz=array("f",[0.])*(3*len(mesh.vertices))
    mesh.vertices.foreach_get("co",xyz)
    connect=array("i",[0])*len(mesh.loops)
    mesh.loops.foreach_get("vertex_index",connect)
    ends=array("i",[0])*len(mesh.polygons)
    mesh.polygons.foreach_get("loop_total",ends)
    transform=array("f",[value for row in obj.matrix_world for value in row])
    sha=hashlib.sha256()
    for values in (xyz,connect,ends,transform):
        sha.update(values.tobytes())
    return sha.hexdigest()


def comparison(expected):
    actual=saved_model("scene.blend")
    different=sorted(key for key,obj in actual.items() if key not in expected or expected[key]!=geometry_hash(obj))
    materials={mat.name for obj in actual.values() for mat in obj.data.materials if mat}
    return dict(outside=bpy.data.collections.get("R172_Out_000133") is not None,
                inside=bpy.data.collections.get("R172_In_000133") is not None,
                geometries=len(actual), same_as_white_model=len(expected)==len(actual) and not different,
                changed_geometry=different,scene_procedural_materials=len(materials), missing_assets=sum(lib.is_missing for lib in bpy.data.libraries))


def archived_delta(expected):
    archived=saved_model("私有取证/封存-R02-门槛回读/model.blend")
    old={key:geometry_hash(obj) for key,obj in archived.items()}
    affected=[r for r in doorway_sweeps(archived) if r["portal"].startswith("postal")]
    return {"changed":sorted(key for key in expected.keys() & old.keys() if expected[key]!=old[key]),
            "added":sorted(expected.keys()-old.keys()),"removed":sorted(old.keys()-expected.keys()),
            "postal_old_doorway_reproduction":affected}


def run(quick=False):
    manifest=json.loads((b.HERE/"model.json").read_text(encoding="utf-8"))
    components=saved_model("model.blend")
    support=tree(components,{"support","both"})
    obstacle=tree(components,{"obstacle","both"})
    full=validate_routes(manifest["paths"],support,obstacle)
    each=validate_routes(manifest["room_routes"],support,obstacle,include_intermediate=True)
    portal_sweeps=doorway_sweeps(components)
    report=dict(part_id=b.CAMPUS["part_id"],route_checks=full,room_checks=each,shaft_checks=shaft_checks(support),
                entrance_clearance=portal_sweeps,
                physical_levels=len(manifest["levels"]),functional_rooms=len(manifest["rooms"]))
    if not quick:
        signatures={key:geometry_hash(obj) for key,obj in components.items()}
        report.update(rod_stair_meshes=joins(components), furnished_feet=fixture_support(components,support),
                      shop_footings=entry_footings(components),
                      integration_scene=comparison(signatures),
                      archived_R02_mesh_delta=archived_delta(signatures))
    print(json.dumps({"path_faults":full["fault_count"],"room_faults":each["fault_count"],
                      "entrance_faults":[r for r in portal_sweeps if r["faults"]],
                      "worst_paths":full["faults"][:9],"worst_rooms":each["faults"][:6]},ensure_ascii=False),flush=True)
    path=b.HERE/"独立保存网格回读.json"
    temp=path.with_suffix(".r03.tmp.json")
    temp.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    temp.replace(path)
    if full["fault_count"] or each["fault_count"] or any(r["faults"] for r in portal_sweeps):
        raise ValueError("Physical path checks found saved-mesh obstructions. See the localized report.")


if __name__=="__main__":
    run("--quick" in sys.argv)
