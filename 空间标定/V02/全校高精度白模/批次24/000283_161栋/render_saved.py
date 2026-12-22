"""Reopen the saved dormitory and render elevations, cutaways and evidence poses."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from geom161 import read,write,digest


def shot(name,eye,target,scale,size=(1460,920),**flags):
    return {"name":name,"eye":eye,"target":target,"scale":scale,"size":size,**flags}


def shots(floors):
    z={level["id"]:level["floor_z_m"] for level in floors}
    f=z["L1"]
    c=(60.58,9.5,31.65)
    all_views=[
        shot("south",(60.58,-158,31.65),c,137,(1520,895),cardinal="south"),
        shot("north",(60.58,160,31.65),c,137,(1520,895),cardinal="north"),
        shot("east",(180,9.5,31.65),c,55.7,(920,1050),cardinal="east"),
        shot("west",(-62,9.5,31.65),c,55.7,(920,1050),cardinal="west"),
        shot("axis_west",(-68,9.58,31.65),(60.58,9.58,31.65),53.0,(920,1080),no_context=True),
        shot("axis_east",(180,9.58,31.65),(60.58,9.58,31.65),53.0,(920,1080),no_context=True),
        shot("exterior",(122,-101,77),(60.58,8.5,31.9),140,(1530,950)),
        shot("wall_site",(133,-20,19.4),(114.4,4.8,12.32),33,(1400,960)),
        shot("wall_site_west",(-10.3,-6.65,21.7),(3.3,4.1,12.25),20,(1300,930)),
        shot("site_shared_north",(66.3,50.58,19.2),(64.5,18.76,12.2),35,(1460,940)),
        shot("section",(56.5,-135,47.1),(60.58,10.2,31.7),132,(1550,960),cut=(1,5.30,1),no_context=True),
        shot("section_stair",(63.0,-18,31.9),(65.0,7.2,26.3),23.0,(1380,990),
             cut=(1,4.80,1),levels={f"L{i}" for i in range(4,9)},no_context=True),
        shot("section_west_stair",(16.0,5.2,31.1),(20.6,12.88,22.0),24,(1330,930),
             cut=(1,10.97,1),levels={f"L{i}" for i in range(2,7)},no_context=True),
        shot("roof",(96.0,59,106),(61,9.5,52.0),134,(1490,873),levels={"RF"},no_context=True),
        shot("roof_plan",(60.58,9.58,153.),(60.58,9.58,53.22),128,(1620,560),levels={"RF"},
             top=True,no_context=True),
        shot("roof_plant",(71.0,39.8,62.0),(69.2,10.1,55.0),49,(1380,970),levels={"RF"},no_context=True),
        shot("corner_nw",(-15.7,38.2,27.2),(13.1,13.3,23.5),51,(1330,1000)),
        shot("corner_se",(137.,-26.2,29.3),(104.6,6.8,23.95),56,(1340,970)),
        shot("source_west_aerial",(-64,55.8,86),(60.6,9.56,36.5),40,(1490,935),persp=True),
        shot("source_north_arcade",(60.7,43.7,20.0),(59.4,17.98,17.2),44,(1490,950),persp=True),
        shot("source_north_2024",(54.0,69.0,67.0),(65.0,15.8,39.5),33,(1490,943),persp=True),
        shot("entrance",(65.9,-15.55,14.0),(66.2,-1.3,13.4),26,(1480,943)),
        shot("entry_through",(65.64,-1.08,f+1.60),(68.53,2.88,f+1.53),17.5,(1450,970),persp=True,
             levels={"L1","L2"},no_context=True),
        shot("lobby_notice",(67.70,.72,f+1.44),(65.60,3.81,f+1.61),20,(1400,945),persp=True,
             levels={"L1","L2"},no_context=True),
        shot("arcade",(76.85,27.3,14.0),(66.1,18.92,13.1),23,(1450,940)),
        shot("arcade_bay_joint",(67.90,22.9,12.65),(66.2,18.62,12.68),7.5,(1440,980)),
        shot("interior",(42.31,6.11,f+1.51),(42.05,1.66,f+1.38),20,(1380,940),persp=True,
             levels={"L1","L2"},no_context=True),
        shot("source_l1_room",(42.43,6.32,f+1.49),(41.82,1.47,f+1.45),19,(1460,970),persp=True,
             levels={"L1","L2"},no_context=True),
        shot("l1_room_plan",(41.72,4.22,f+33),(41.72,4.22,f),9.92,(1050,1080),levels={"L1"},top=True,
             no_context=True,hide={"corridor_luminaires","south_entry_depth","arcade_slab_edge"}),
        shot("bathroom",(41.74,7.13,f+1.39),(40.49,7.10,f+1.12),12.6,(1420,1010),
             levels={"L1","L2"},persp=True,no_context=True),
        shot("bathroom_plan",(41.08,7.24,f+8.0),(41.08,7.24,f),4.3,(1030,960),levels={"L1"},top=True,
             no_context=True,cut=(2,f+1.81,-1)),
        shot("suite_doorway",(42.37,7.77,f+1.37),(41.90,3.68,f+1.33),15.7,(1480,980),
             levels={"L1","L2"},persp=True,no_context=True),
        shot("balcony",(40.70,.98,f+1.44),(43.24,.73,f+1.05),19,(1320,980),persp=True,
             levels={"L1","L2"},no_context=True),
        shot("corridor",(58.6,9.47,z["L6"]+1.49),(38.5,9.52,z["L6"]+1.46),24,(1450,920),
             persp=True,levels={"L6"},no_context=True),
        shot("typical_room",(30.85,6.09,z["L6"]+1.47),(29.83,1.61,z["L6"]+1.46),20,(1400,940),
             persp=True,levels={"L6","L7"},no_context=True),
    ]
    for lid,el in z.items():
        hidden={"corridor_luminaires","south_entry_depth","arcade_slab_edge"}
        if lid=="RF":
            hidden.update(("roof_headhouse_roof",))
        all_views.append(shot(f"floor_{lid}",(60.58,8.63,el+122),(60.58,8.63,el),126.0,
                             (1740,630),levels={lid},top=True,no_context=True,hide=hidden))
    return all_views


def clip_object(obj,cut):
    axis,dist,sign=cut
    extent=[sign*(v.co[axis]-dist) for v in obj.data.vertices]
    if not extent or max(extent)<.0001:
        obj.hide_render=True
        return None
    if min(extent)>-.0001:
        return None
    original=obj.data
    data=original.copy()
    bm=bmesh.new()
    bm.from_mesh(data)
    co=[0.,0.,0.]
    co[axis]=dist
    normal=[0.,0.,0.]
    normal[axis]=sign
    res=bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],dist=.0005,
                               plane_co=co,plane_no=normal,clear_inner=True)
    edges=[edge for edge in res["geom_cut"] if isinstance(edge,bmesh.types.BMEdge) and edge.is_boundary]
    if edges:
        bmesh.ops.holes_fill(bm,edges=edges,sides=0)
    bm.to_mesh(data)
    bm.free()
    obj.data=data
    return obj,original,data


def main(root,names,preview=False):
    blend=root/"model.blend"
    meta=read(root/"model.json")
    design=read(root/"骨架参数.json")
    out=root/("_private/preview" if preview else "visual")
    out.mkdir(parents=True,exist_ok=True)
    saved_hash=digest(blend)
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False)
    scene=bpy.data.scenes[meta["scene"]]
    cam=scene.camera
    sh=scene.display.shading
    scene.render.image_settings.color_mode="RGB"
    scene.render.image_settings.compression=30
    scene.render.film_transparent=False
    scene.render.engine="BLENDER_WORKBENCH"
    scene.display.render_aa="8"
    mangle=math.radians(design["axis_deg_east_to_north"])
    s,c=math.sin(mangle),math.cos(mangle)
    x,y=design["origin_xy_m"]
    def xyz(t):
        u,v,z=t
        return Vector((x+c*u-s*v,y+s*u+c*v,z))
    all_objects=list(bpy.data.collections[meta["collection"]].all_objects)
    visual_context=bpy.data.objects.get("161-CONTEXT-FROZEN-OUTSIDE")
    known=shots(meta["levels"])
    index=out/"render_manifest.json"
    if index.exists() and read(index)["model_sha256"]==saved_hash:
        manifest=read(index)
    else:
        manifest={"model_sha256":saved_hash,"renderer":"Blender 5.2 Workbench","views":{}}
    if names-set(item["name"] for item in known):
        raise ValueError(f"Unknown views {sorted(names-set(item['name'] for item in known))}")
    for row in known:
        name=row["name"]
        if names and name not in names:
            continue
        hidden=row.get("hide",set())
        check_level=row.get("levels")
        for obj in all_objects:
            hide=(bool(check_level and obj.get("level_id") not in check_level)
                  or obj.get("feature") in hidden)
            if obj.hide_render!=hide:
                obj.hide_render=hide
        if visual_context:
            visual_context.hide_render=bool(row.get("no_context"))
        changes=[]
        if cut:=row.get("cut"):
            for obj in all_objects:
                if not obj.hide_render:
                    result=clip_object(obj,cut)
                    if result:
                        changes.append(result)
        focus=xyz(row["target"])
        eye=xyz(row["eye"])
        cam.data.type="PERSP" if row.get("persp") else "ORTHO"
        if cardinal:=row.get("cardinal"):
            directions={"south":(0,-1,0),"north":(0,1,0),"west":(-1,0,0),"east":(1,0,0)}
            eye=focus+145*Vector(directions[cardinal])
        cam.location=eye
        if row.get("top"):
            cam.rotation_euler=(0,0,mangle)
        else:
            cam.rotation_euler=(focus-eye).to_track_quat("-Z","Y").to_euler()
        if cam.data.type=="PERSP":
            cam.data.lens=row["scale"]
        else:
            cam.data.ortho_scale=row["scale"]
        cam.data.clip_start=.042
        cam.data.clip_end=730
        scene.render.resolution_x,scene.render.resolution_y=row["size"]
        scene.render.resolution_percentage=60 if preview else 100
        sh.show_shadows=not(row.get("top") or row.get("persp") and row.get("no_context"))
        sh.show_cavity=True
        sh.curvature_ridge_factor=1.34
        sh.curvature_valley_factor=1.13
        scene.render.filepath=str(out/(name+".png"))
        bpy.context.view_layer.update()
        bpy.ops.render.render(write_still=True)
        for obj,original,data in changes:
            obj.data=original
            bpy.data.meshes.remove(data)
        manifest["views"][name]={"eye_world_m":tuple(eye),"target_world_m":tuple(focus),
                                 "eye_uv_m":row["eye"],"lens_or_width":row["scale"],
                                 "cut_local":row.get("cut"),"sha256":digest(out/(name+".png"))}
        write(index,manifest)
        print(f"Rendered {name} from {saved_hash[:12]}",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("views",nargs="*")
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--preview",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    main(args.root.resolve(),set(args.views),args.preview)

