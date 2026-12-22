"""Repair unreliable shading normals in R11 and light the enclosed circulation core."""
import bpy
from mathutils import Vector
from pathlib import Path
from collections import Counter
import sys,json
import numpy as np
from site_io import R11,ROOT,read
sys.path.insert(0,str(R11/"灯光"))
import lighting_control as light


def normals(scene):
    result={}
    for o in scene.objects:
        key=o.get("component_id","")
        if o.type!="MESH" or o.hide_render or o.data.attributes.get("source_surface_code") is None:continue
        m=o.data
        if not m.polygons or len(m.loops)!=len(m.polygons)*3:continue
        xyz=np.empty(len(m.vertices)*3,np.float32)
        m.vertices.foreach_get("co",xyz)
        xyz=xyz.reshape(-1,3).astype(np.float64)
        tri=np.empty(len(m.loops),np.int32)
        m.loops.foreach_get("vertex_index",tri)
        tri=tri.reshape(-1,3)
        p=xyz[tri]
        cross=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
        length=np.linalg.norm(cross,axis=1)
        tiny=(length<1.e-4)|(np.abs(cross[:,2])<1.e-8)
        prior=np.empty(len(m.vertices)*3,np.float32)
        m.vertices.foreach_get("normal",prior)
        prior=prior.reshape(-1,3)
        normals=np.zeros_like(xyz)
        up=cross*np.sign(cross[:,2,None])
        up[tiny]=0
        for i in range(3):
            np.add.at(normals,tri[:,i],up)
        sizes=np.linalg.norm(normals,axis=1)
        normals/=np.maximum(sizes[:,None],1.e-12)
        normals[sizes<1.e-12]=(0,0,1)
        wrong=(np.einsum('ij,ij->i',normals,prior)<.75)|(prior[:,2]<.175)
        # Separate degenerate sliver faces from the smoothed fans. Retain every survey coordinate.
        flat=np.any(wrong[tri],axis=1)|tiny
        if not bool(flat.any()):continue
        smooth=np.empty(len(m.polygons),bool)
        m.polygons.foreach_get("use_smooth",smooth)
        smooth[flat]=False
        m.polygons.foreach_set("use_smooth",smooth)
        m.update()
        after=np.empty(len(m.vertices)*3,np.float32)
        m.vertices.foreach_get("co",after)
        assert np.array_equal(after.reshape(-1,3),xyz)
        o["r12_shading_correction"]="Exclude narrow opposing fans from vertex normal interpolation"
        result[key]={"faulty_vertex_fans":int(wrong.sum()),"small_faces":int(tiny.sum()),
                     "flat_shaded_faces":int(flat.sum()),"xyz_change_m":0.,"triangles":len(tri)}
    return result


def lamp_diffuser(group,name,center,mat,stem,encasing):
    x,y,z=center
    v=[];f=[];indices=[]
    for i,(w,d,h,dz) in enumerate([(1.22,.215,.061,-.026),(1.154,.172,.023,-.065)]):
        k=len(v)
        v.extend([(x+u*w/2,y+v0*d/2,z+dz+h*r/2) for r in (-1,1) for u,v0 in [(-1,-1),(1,-1),(1,1),(-1,1)]])
        f.extend([tuple(j+k for j in face) for face in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]])
        indices.extend([i]*6)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(v,[],f)
    mesh.materials.append(encasing)
    mesh.materials.append(mat)
    mesh.polygons.foreach_set("material_index",indices)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    group.objects.link(obj)
    obj["component_id"]="R12/359/STAIR/LENS/"+stem
    obj["part_id"]="SYSU-SC-DRAFT-PART-000278"
    obj["geometry_revision"]="R12-stair-illumination"
    obj["evidence_state"]="inferred"
    edge=obj.modifiers.new("灯具封边","BEVEL")
    edge.segments=3
    edge.width=.007
    return obj


def interior(scene):
    recipe=read(R11/"复核/集成记录.json")["steps"]["lighting_control"]
    use={"371-gallery":2.91,"371-salon":1.24,"359-western":1.73,"386-L2":1.60}
    changes=[]
    for row in recipe["light_sources"]:
        if row["zone"] not in use or row["power"][1]==0:continue
        loc=bpy.data.lights[row["data"]]
        watts=row["power"]
        watts[0]=round(watts[1]*use[row["zone"]],6)
        d=next(f for f in loc.animation_data.drivers if f.data_path=="energy")
        d.driver.expression=light._formula(watts)+"*(g==1)"+d.driver.expression.split("*(g==1)")[-1]
        changes.append(row["id"])
    for row in recipe["mesh_lenses"]:
        if row["zone"] not in use: continue
        tree=bpy.data.materials[row["id"]].node_tree
        for sock in row["sockets"]:
            values=sock["values"]
            if values[1]==0: continue
            values[0]=round(values[1]*use[row["zone"]],6)
            d=next(f for f in tree.animation_data.drivers if f.data_path==sock["path"])
            d.driver.expression=light._formula(values)+"*(g==1)"+d.driver.expression.split("*(g==1)")[-1]
    group=bpy.data.collections.new("R12 · 松涛园东翼梯间常用灯")
    scene.collection.children.link(group)
    zone="359-stairs"
    prop="照明 · 359 东翼梯间"
    recipe["group_properties"][zone]=prop
    light.KEYS[zone]=prop
    light._scene_property(scene,prop,1,2,"0 关闭，1 分时，2 手动常亮。走道灯具位置与功率为推定。")
    lens=bpy.data.materials.new("359 · 梯间磨砂漫射灯罩")
    lens.use_nodes=True
    bs=lens.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Emission Color"].default_value=(1.,.925,.802,1.)
    socket=bs.inputs["Emission Strength"]
    values=[1.34,1.52,.56]
    path=light._add_driver(scene,socket,"default_value",values,zone,2.)
    casing=next(m for m in bpy.data.materials if "359 | Brushed stainless" in m.name)
    record={"id":lens.name,"source":"enclosed landings","zone":zone,"sockets":[{"path":path,"values":values}],"fixtures":[]}
    surfaces=[(336.11,[13.18,17.33,21.28,25.23,29.13,32.74]),(342.66,[15.285,19.335,23.285,27.21,32.74])]
    anchors=[]
    for i,(y,slabs) in enumerate(surfaces):
        for n,z in enumerate(slabs):
            x=439.77 if not i else 438.97
            stem=f"{i+1}-{n+1:02}"
            ob=lamp_diffuser(group,"梯间灯罩 "+stem,(x,y,z),lens,stem,casing)
            record["fixtures"].append(ob["component_id"])
            data=bpy.data.lights.new("梯间照明 "+stem,"AREA")
            data.shape="RECTANGLE"
            data.size=1.12;data.size_y=.175
            data.color=(1.,.904,.78)
            factor=1.33 if i==1 and n==4 else 1.
            watts=[round(w*factor,5) for w in (53.,66.,22.)]
            data.energy=watts[0]
            light._add_driver(scene,data,"energy",watts,zone,73.)
            lamp=bpy.data.objects.new("359 东梯 · "+stem,data)
            group.objects.link(lamp)
            lamp.location=(x,y,z-.09)
            lamp["component_id"]="R12/359/STAIR/SOURCE/"+stem
            lamp["r11_light_zone"]=zone
            lamp["status"]="inferred"
            recipe["light_sources"].append({"id":lamp.name,"data":data.name,"zone":zone,"power":watts})
            anchors.append([x,y,z])
    recipe["mesh_lenses"].append(record)
    recipe["sources_by_group"][zone]=len(anchors)
    scene["r11_lighting_receipt"]=json.dumps(recipe,ensure_ascii=False)
    scene.update_tag()
    scene.frame_set(1)
    bpy.context.view_layer.update()
    return {"enabled_spaces":list(use),"rebalanced":changes,"stair_positions":anchors,"illumination":recipe}
