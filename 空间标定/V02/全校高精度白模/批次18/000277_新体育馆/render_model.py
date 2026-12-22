"""Reopen the saved gym model and render named acceptance viewpoints."""
from __future__ import annotations
import argparse
import math
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

def vec(model,p):
    c=model["center_xy"]
    u=model["u_east"]
    v=model["v_north"]
    return Vector((c[0]+u[0]*p[0]+v[0]*p[1],c[1]+u[1]*p[0]+v[1]*p[1],p[2]))

def camera(model,scene,pos,aim,scale=None,lens=29):
    route=scene.collection.children.get("Review_Context")
    if route is None:
        route=bpy.data.collections.new("Review_Context");scene.collection.children.link(route)
    obj=route.objects.get("369 Review Camera")
    if obj is None:
        dat=bpy.data.cameras.new("369 Review Optics")
        obj=bpy.data.objects.new("369 Review Camera",dat)
        route.objects.link(obj)
    obj.location=vec(model,pos)
    obj.rotation_euler=(vec(model,aim)-obj.location).to_track_quat("-Z","Y").to_euler()
    obj.data.type="ORTHO" if scale is not None else "PERSP"
    if scale is not None:obj.data.ortho_scale=scale
    obj.data.lens=lens
    obj.data.clip_start=.045
    obj.data.clip_end=600
    scene.camera=obj
    return obj

def section_cut(root, model, axis, cut):
    """Clip the visible view copy along a world plane without changing the saved file."""
    u=Vector((*model["u_east"],0))
    v=Vector((*model["v_north"],0))
    plane=vec(model,(cut,0,0) if axis=="x" else (0,cut,0))
    normal=u if axis=="x" else v
    for obj in list(root.all_objects):
        if obj.type!="MESH" or obj.hide_render:
            continue
        matrix=obj.matrix_world
        corners=[normal.dot(matrix@Vector(p)-plane) for p in obj.bound_box]
        if max(corners)<-.0001:
            obj.hide_render=True
            continue
        if min(corners)>.0001:
            continue
        selection=[]
        base_mesh=obj.data
        xy=[vertex.co.copy() for vertex in base_mesh.vertices]
        depth=[normal.dot(matrix@q-plane) for q in xy]
        vertices=[]
        faces=[]
        mats=[]
        cuts={}
        def add_poly(points,mat):
            if len(points)<3:
                return
            first=len(vertices)
            vertices.extend(points)
            faces.append(tuple(range(first,first+len(points))))
            mats.append(mat)
        for poly in base_mesh.polygons:
            inds=poly.vertices
            if max(depth[i] for i in inds)<0.:
                continue
            hits=[]
            if min(depth[i] for i in inds)>=0.:
                add_poly([xy[i] for i in inds],poly.material_index)
                continue
            points=[]
            for a,b in zip(inds,tuple(inds[1:])+(inds[0],)):
                da,db=depth[a],depth[b]
                if da>=0.:
                    points.append(xy[a])
                if (da>=0.)!=(db>=0.):
                    pos=xy[a].lerp(xy[b],da/(da-db))
                    points.append(pos)
                    hits.append(pos)
            add_poly(points,poly.material_index)
            if len(hits)==2 and (hits[0]-hits[1]).length>.0002 and obj.get("role") in {"floor","wall","roof","column"}:
                keys=tuple(tuple(round(e,5) for e in a) for a in hits)
                a,b=sorted(keys)
                cuts[a,b]=poly.material_index
        if cuts:
            walk={}
            for a,b in cuts:
                walk.setdefault(a,[]).append(b)
                walk.setdefault(b,[]).append(a)
            spotted=set()
            for a in walk:
                if a in spotted or len(walk[a])!=2:
                    continue
                route=[a]
                prev,now=None,a
                while True:
                    connections=walk[now]
                    if len(connections)!=2:
                        break
                    nxt=next(q for q in connections if q!=prev)
                    if nxt==a:
                        add_poly(route,cuts[tuple(sorted((now,nxt)))])
                        break
                    if nxt in route:
                        break
                    route.append(nxt)
                    prev,now=now,nxt
                spotted.update(route)
        if not faces:
            obj.hide_render=True
            continue
        clone=bpy.data.meshes.new(f"{obj.name} section display")
        clone.from_pydata(vertices,(),faces)
        for mat in base_mesh.materials:
            clone.materials.append(mat)
        for p,k in zip(clone.polygons,mats):
            p.material_index=k
        obj.data=clone



VIEWS={
 "south":((0,-166,26.5),(0,0,25.9),107,36,(1500,920)),
 "east":((168,0,27),(0,0,26.5),114,36,(1500,920)),
 "north":((0,167,27),(0,0,26.5),107,36,(1500,920)),
 "west":((-164,0,26.5),(0,0,25.9),114,36,(1500,920)),
 "exterior":((112,-149,78),(0,-5,21),157,32,(1550,1110)),
 "wall_site":((104,-127,43),(0,-22,12),125,32,(1490,1000)),
 "roof":((0,-.01,138),(0,0,0),119,33,(1280,1250)),
 "corner_se":((84,-91,50),(3,-14,21),121,34,(1460,1050)),
 "corner_nw":((-100,78,43),(0,10,18.5),123,32,(1450,1030)),
 "south_entry":((40,-79,14.4),(0,-43.80,21),None,29,(1430,940)),
 "south_same_view":((58,-107,11.8),(-4,-37,21.0),None,22,(1490,990)),
 "east_entry":((63,-27,12),(43.4,0,13.5),None,27,(1430,940)),
 "west_entry":((-78,-27,16),( -44.4,0,15.3),None,31,(1430,940)),
 "west_same_view":((-142,1.5,71),(0,-1,16.5),None,36,(1490,990)),
 "interior":((.9,-7,10.48),(.5,27.2,14.7),None,17,(1540,1050)),
 "interior_south_stand":((.4,-36.7,17.9),(0,26.7,17.4),None,19,(1550,1050)),
 "stand_east":((30.2,1.5,16.1),(-13.4,1.8,17.05),None,20,(1480,1080)),
 "grid_and_acoustics":((12,-14,17),(-2,4,33.5),None,24,(1430,970)),
 "open_space_frame":((22,-22,16.2),(-11,7,32.3),None,22,(1430,970)),
 "b1_wushu":((-30.75,-20.20,6.13),(-25,-34.60,6.2),None,21,(1350,890)),
 "b1_kit":((22.60,-12.05,5.83),(25.88,10.43,5.86),None,19,(1450,970)),
 "b1_treadmills":((23.75,-10.48,5.81),(19.93,.50,5.19),None,23,(1450,970)),
 "b1_strength":((22.46,-7.41,5.79),(25.88,-6.60,5.34),None,27,(1450,970)),
 "b1_kit_layout":((32.88,-16.30,27.8),(26.37,1.20,4.50),38,36,(1350,1100)),
 "b1_fencing":((13.9,-11.54,6.2),(-1.7,9.7,6.10),None,24,(1350,900)),
 "section":((-150,-26,54),(15,0,20.0),137,32,(1550,1080)),
 "section_east_west":((22,-143,51),(0,12,18),112,31,(1490,1020)),
 "floor_B1":((0,-.015,120),(0,0,1),105,32,(1300,1260)),
 "floor_L1":((0,-.015,130),(0,0,1),107,32,(1300,1260)),
 "floor_L2":((0,-.015,130),(0,0,1),115,32,(1330,1270)),
 "floor_L3":((0,-.015,130),(0,0,1),106,32,(1300,1260)),
 "campus_join":((124,-95,118),(-3,-47,13),229,32,(1600,1140)),
}
VISIBLE={"floor_B1":{"B1","B1_FURN"},
         "floor_L1":{"L1","L1_FURN","PLAY","SOUND"},
         "floor_L2":{"L2","L2_FURN","PLINTH","L1","PLAY","BOWL","L1_FURN","SOUND"},
         "floor_L3":{"L3","L3_FURN","L1","L2","BOWL","BOWL_UPPER","SOUND","PLAY"}}
SECTION={"section":("x",-1.83), "section_east_west":("y",-10.55)}

def hide_for_view(root, scene, name):
    visible=VISIBLE.get(name)
    if name.startswith("b1_"):
        visible={"B1","B1_FURN","B1_CEILING"}
    if visible is not None:
        for layer in root.children:
            on=layer.name.removeprefix("GYM_369_") in visible
            for ob in list(layer.objects):
                ob.hide_render=not on
    if name=="b1_kit_layout":
        for ob in list(root.all_objects):
            ob.hide_render=not (ob.get("fitness_type") or ob.get("component_id")=="369-B1-base-slab")
    if name=="open_space_frame":
        for ob in list(root.all_objects):
            if ob.get("component_id") in {"369-acoustic-tile-canopy"}:
                ob.hide_render=True
    if name.startswith("floor_"):
        for ob in list(root.all_objects):
            if ob.get("component_id") in {"369-soft-ducts","369-north-screen-acoustic-wall","369-display-hall"}:
                ob.hide_render=True

def switch_light(scene,name):
    scene.render.engine="BLENDER_WORKBENCH"
    shading=scene.display.shading
    shading.light="STUDIO"
    scene.display.render_aa="16"
    shading.color_type="MATERIAL"
    shading.studiolight_rotate_z=.12 if name in ["east","south","exterior","corner_se"] else .44
    shading.background_type="WORLD"
    shading.show_shadows=not name.startswith("floor")
    if name.startswith("floor"):
        shading.studiolight_rotate_z=.23
        shading.show_shadows=True
        scene.view_settings.exposure=.37
    shading.show_cavity=True
    shading.cavity_type="BOTH"
    shading.cavity_ridge_factor=.92
    shading.cavity_valley_factor=1.05
    shading.curvature_ridge_factor=1.08
    shading.curvature_valley_factor=.72
    shading.show_object_outline=False
    scene.world.color=(.76,.78,.775)
    scene.render.image_settings.file_format="PNG"
    scene.render.film_transparent=False
    scene.view_settings.view_transform="Standard"


def interior_lights(model,scene,name):
    area="Review_Context"
    review=scene.collection.children[area]
    scene.render.engine="BLENDER_EEVEE"
    scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value=(.73,.76,.77,1)
    bg.inputs["Strength"].default_value=.18
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    settings=getattr(scene,"eevee",None)
    if settings and hasattr(settings,"taa_render_samples"):
        settings.taa_render_samples=28
    def luminaire(a,b,power,size):
        data=bpy.data.lights.new("Gym review area","AREA")
        data.energy=power
        data.shape="DISK"
        data.size=size
        data.use_shadow=len(review.objects)<6
        obj=bpy.data.objects.new(f"Gym review light {len(review.objects):02}",data)
        review.objects.link(obj)
        obj.location=vec(model,a)
        obj.rotation_euler=(vec(model,b)-obj.location).to_track_quat("-Z","Y").to_euler()
    if name in {"b1_kit","b1_treadmills","b1_strength"}:
        for i,x in enumerate((20.5,25.0,31.4)):
            for y in (-8.5,-3.4,1.69,6.78,11.87):
                luminaire((x,y,7.04),(x,y,4.3),177 if i<2 else 157,2.5)
        luminaire((25.2,-11.5,6.02),(26.0,-3.1,5.36),117,5.0)
        return
    if name.startswith("b1_"):
        zones={"b1_wushu":(-27,-28),"b1_fencing":(3,2)}
        x,y=zones[name]
        for a,b in [(-3,-4),(3,-4),(-3,5),(3,5)]:
            luminaire((x+a,y+b,7.20),(x+a,y+b,4.3),340,4.2)
        luminaire((x,y-7,6.1),(x,y+4,5.65),180,4.5)
        return
    for x in (-20,0,20):
        for y in (-24,0,23):
            luminaire((x,y,24.5),(x,y,8.7),4000,14.)
    for x in (-18,18):
        luminaire((x,13,16),(x*.72,35.25,19.3),2800,12.)
        luminaire((x,-3,16),(x*.91,3,32.7),3150,12.)
    luminaire((-12,-12,13.5),(-31,0,16.1),2600,9.)
    luminaire((12,-12,13.5),(31,0,16.1),2600,9.)
    luminaire((0,10,14),(0,-38,17),4400,13.)


def append_neighbor(path, scene):
    neighbor=path / "model.blend"
    with bpy.data.libraries.load(str(neighbor),link=False) as (source,target):
        target.collections=["Campus_Model"]
    linked=target.collections[0]
    if linked is None:
        raise RuntimeError("359 Campus_Model cannot be appended")
    scene.collection.children.link(linked)
    linked.name="359 Songtao at frozen shared origin"
    return linked

def comparison_context(coord,scene):
    # The camera looks beyond both clipped campus pieces. Keep the distant matte outside Campus_Model.
    collection=scene.collection.children["Review_Context"]
    mesh=bpy.data.meshes.new("South comparison background")
    corners=[vec(coord,p) for p in [(-115,-142,7.36),(131,-142,7.36),(131,-39,7.36),(-115,-39,7.36)]]
    mesh.from_pydata(corners,(),[(0,1,2,3)])
    neutral=bpy.data.materials.new("South comparison matte")
    neutral.diffuse_color=(.56,.58,.57,1.)
    mesh.materials.append(neutral)
    collection.objects.link(bpy.data.objects.new("Diagnostic plaza continuation outside saved models",mesh))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("folder",type=Path)
    parser.add_argument("--views",nargs="+",choices=sorted(VIEWS))
    parser.add_argument("--neighbor",type=Path,help="Optional path to the accepted 359 model directory")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    folder=args.folder.resolve()
    output=folder/"visual"
    output.mkdir(exist_ok=True)
    manifest=json.loads((folder/"model.json").read_text(encoding="utf-8"))
    coord=manifest["coordinate_detail"]
    candidate=args.neighbor
    if candidate is None and len(folder.parents)>=3:
        candidate=folder.parents[2] / "全校高精度白模" / "批次17" / "000278_松涛园"
    neighbor=candidate if candidate and (candidate/"model.blend").is_file() else None
    names=args.views or [name for name in VIEWS if name!="campus_join" or neighbor is not None]
    if "campus_join" in names and neighbor is None:
        parser.error("campus_join requires --neighbor pointing to 359's saved model folder")
    for name in names:
        bpy.ops.wm.open_mainfile(filepath=str(folder/"model.blend"),load_ui=False)
        layer=bpy.data.scenes[manifest["scene"]]
        bpy.context.window.scene=layer
        root=bpy.data.collections[manifest["collection"]]
        hide_for_view(root,layer,name)
        if name in SECTION:
            section_cut(root,coord,*SECTION[name])
        if name in {"campus_join","south_same_view"} and neighbor is not None:
            joined=append_neighbor(neighbor,layer)
            if name=="south_same_view":
                for obj in list(joined.all_objects):
                    obj.hide_render=obj.get("component_id") not in {"site-local-adjustment","site-north-plaza-bollards"}
        pos,aim,scale,lens,res=VIEWS[name]
        camera(coord,layer,pos,aim,scale,lens)
        if name=="south_same_view":
            comparison_context(coord,layer)
        switch_light(layer,name)
        if name in {"interior","interior_south_stand","stand_east","grid_and_acoustics","open_space_frame","b1_wushu","b1_kit","b1_fencing","b1_treadmills","b1_strength"}:
            interior_lights(coord,layer,name)
        layer.render.resolution_x,layer.render.resolution_y=res
        layer.render.resolution_percentage=100
        layer.render.filepath=str(output/f"{name}.png")
        bpy.ops.render.render(write_still=True)
        print(f"GYM369 rendered {name} from reopened model",flush=True)

if __name__=="__main__":
    main()

