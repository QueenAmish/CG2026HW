"""Identify the surfaces in the supplied overview using the actual saved camera and meshes."""

from collections import Counter
import sys
from pathlib import Path

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r151 import BASE,BASE_SHA,CHECK,EXTENT,HALL,LAKE,PLAZA,WORK,digest,write


def arrays(o):
    mesh=o.data
    coords=np.empty(len(mesh.vertices)*3,np.float32)
    mesh.vertices.foreach_get("co",coords)
    t=np.array(o.matrix_world)
    xyz=coords.reshape(-1,3).astype(np.float64)@t[:3,:3].T+t[:3,3]
    mesh.calc_loop_triangles()
    f=np.empty(len(mesh.loop_triangles)*3,np.int32)
    mesh.loop_triangles.foreach_get("vertices",f)
    i=np.empty(len(mesh.loop_triangles),np.int32)
    mesh.loop_triangles.foreach_get("polygon_index",i)
    return xyz[f.reshape(-1,3)],i


def status(m):
    if m is None:
        return None
    node=next((n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED"),None) if m.node_tree else None
    return {"name":m.name,"base_colour":list(node.inputs["Base Color"].default_value) if node else list(m.diffuse_color),
            "base_is_linked":bool(node and node.inputs["Base Color"].is_linked)}


def image_points(scene):
    probes={"学人馆浅色区":[(503,482),(516,487),(548,476),(591,463),(628,452),(660,438),(676,430),(507,497)],
            "牌坊浅色区":[(745,425),(771,439),(794,451),(803,431),(813,414),(844,427),(855,432),(827,398)],
            "北湖水面":[(555,531),(586,511),(631,489),(694,468)]}
    camera=scene.objects["N01_松园湖至滨江接续"]
    scene.render.resolution_x=1328
    scene.render.resolution_y=1062
    frame=camera.data.view_frame(scene=scene)
    mx,Mx=min(v.x for v in frame),max(v.x for v in frame)
    my,My=min(v.y for v in frame),max(v.y for v in frame)
    direction=camera.rotation_euler.to_matrix()@Vector((0,0,-1))
    graph=bpy.context.evaluated_depsgraph_get()
    result={}
    for group,points in probes.items():
        rows=[]
        for x,y in points:
            u=mx+(Mx-mx)*(x+.5)/1328
            v=My-(My-my)*(y+.5)/1062
            a=camera.matrix_world@Vector((u,v,0.))
            yes,hit,_,face,o,_=scene.ray_cast(graph,a,direction,distance=1600.)
            if not yes:
                rows.append({"pixel":[x,y],"hit":False})
                continue
            material=None
            if o.type=="MESH" and 0<=face<len(o.data.polygons):
                m=o.data.polygons[face].material_index
                if m<len(o.material_slots):
                    material=status(o.material_slots[m].material)
            rows.append({"pixel":[x,y],"xyz_m":list(hit),"component":o.get("component_id",""),
                         "name":o.name,"face_index":face,"material":material})
        result[group]=rows
    return result


def main():
    assert digest(BASE)==BASE_SHA
    bpy.ops.wm.open_mainfile(filepath=str(BASE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    x0,y0,x1,y1=EXTENT
    selected={}
    data={}
    objects=[]
    for o in scene.objects:
        if o.hide_render:
            continue
        key=str(o.get("component_id",""))
        if o.type=="EMPTY" and key.startswith("R15/GREEN/CAMPUS/T"):
            p=o.matrix_world.translation
            objects.append({"id":key,"xyz_m":list(p),"height_m":o.get("display_height_m"),
                            "radius_m":o.get("crown_radius_m"),"source":o.get("source_record_id")})
        if o.type!="MESH" or not len(o.data.polygons):
            continue
        if (key not in (HALL,PLAZA,LAKE,"SITE-graded-surface")
                and not key.startswith(("R15/CONTEXT/","R15/ROAD/","R15/NORTH/","R15/CITY/GROUND/"))
                and o.data.attributes.get("source_surface_code") is None):
            continue
        points=[o.matrix_world@Vector(v) for v in o.bound_box]
        low,high=np.min(points,axis=0),np.max(points,axis=0)
        if high[0]<x0-2 or low[0]>x1+2 or high[1]<y0-2 or low[1]>y1+2:
            continue
        xyz,i=arrays(o)
        normal=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
        visible=normal[:,2]>1.e-9
        # Older hall and small planting terrain contain some reversed faces.
        if key in (HALL,LAKE,"R15/CONTEXT/GROUND"):
            visible=np.abs(normal[:,2])>1.e-9
        token=f"surface_{len(selected):03d}"
        mats=np.empty(len(o.data.polygons),np.int32)
        o.data.polygons.foreach_get("material_index",mats)
        data[token]=xyz[visible]
        data[token+"_material"]=mats[i[visible]]
        code=o.data.attributes.get("source_surface_code")
        if code:
            v=np.empty(len(o.data.polygons),np.int32)
            code.data.foreach_get("value",v)
            data[token+"_code"]=v[i[visible]]
        selected[token]={"id":key,"name":o.name,"part_id":o.get("part_id"),"level":o.get("network_layer"),
                         "role":o.get("r15_role",o.get("role")),"extents_m":[low.tolist(),high.tolist()],
                         "triangles":int(visible.sum()),"materials":[status(s.material) for s in o.material_slots]}
    np.savez_compressed(WORK/"R15真实表面三角组.npz",**data)
    write(WORK/"R15真实表面索引.json",{"source_sha256":BASE_SHA,"surfaces":selected,"trees":objects})
    rays=image_points(scene)
    write(CHECK/"原图两处浅色区域保存件射线.json",{"source_sha256":BASE_SHA,"pixels_size":[1328,1062],
          "groups":rays,"main_hits":{k:dict(Counter(r.get("component","未命中") for r in v)) for k,v in rays.items()}})
    print({k:dict(Counter(a.get("component","none") for a in v)) for k,v in rays.items()},flush=True)
    print("R151 saved surface scan",len(selected),len(objects),flush=True)


if __name__=="__main__":
    main()
