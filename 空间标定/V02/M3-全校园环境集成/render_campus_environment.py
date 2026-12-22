"""Render the final saved map with spatial culling for the high-detail library geometry."""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from blender_campus_environment import (
    ROOT, BLEND, EAST, EAST_TREES, PAVING, PILOT, SURFACE, TREES, attach,
    bounds_from_objects, overlap, read, sha, write,
)


class Views:
    def __init__(self,root):
        self.root=root
        self.cameras=read(root/"全校园机位.json")
        self.index=read(root/"场景几何装配.json")["render_spatial_index"]
        self.assets={}
        list_=read(root/"建筑装配清单.json")
        for item in list_["detailed"]:
            part=item["part_id"]
            record=read(root/"装配记录"/f"{part[-6:]}.json")
            a,b=record["bounds_xyz"]
            self.assets[part]=(item["asset"],record["exterior"],(a[0],a[1],b[0],b[1]))
        self.rendered={}
        self.vision=root/"预览"
        self.vision.mkdir(exist_ok=True)

    def scope(self,domain,trees,east_trees,all_terrain=False,volumes=False,camera_name=None):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene=bpy.context.scene
        world=bpy.data.worlds.new("校园审阅背景")
        world.color=(.80,.84,.85)
        scene.world=world
        massed=["Building_Massing"]
        if volumes:
            massed.append("已换白模的体量记录（默认隐藏）")
        layers=[name for name,bounds in self.index["terrain_tiles"].items() if all_terrain or overlap(bounds,domain)]
        if trees:
            layers.extend(name for name,bounds in self.index["canopy_tiles"].items() if all_terrain or overlap(bounds,domain))
        if east_trees:
            layers.append(EAST_TREES)
        local=[name for name,bounds in self.index["environment_objects"].items() if volumes or overlap(bounds,domain)]
        if camera_name:
            local.append(camera_name)
        with bpy.data.libraries.load(str(self.root/BLEND),link=False) as (src,dst):
            if not set(massed+layers).issubset(src.collections) or not set(local).issubset(src.objects):
                raise ValueError("出图索引与最终保存版数据块不同")
            dst.collections=massed+layers
            dst.objects=local
        for group in dst.collections:
            group.hide_render=group.hide_viewport=False
            scene.collection.children.link(group)
        extras=attach(scene.collection,"保存版可见环境对象")
        for item in dst.objects:
            extras.objects.link(item)
        self.scene=scene
        selected=[]
        if not volumes:
            detail=attach(scene.collection,"归档建筑库 · 出图范围")
            for part,(path,name,bounds) in self.assets.items():
                if not overlap(bounds,domain):
                    continue
                with bpy.data.libraries.load(str(self.root/path),link=True,relative=False) as (src,dst):
                    dst.collections=[name]
                if dst.collections[0] is None or dst.collections[0].get("part_id")!=part:
                    raise ValueError(f"白模出图库不符合身份 {part}")
                detail.children.link(dst.collections[0])
                selected.append(part)
        return sorted(selected)

    def image(self,key,camera_source,size,bounds,trees=True,east_trees=False,flat=False,all_terrain=False,volumes=False):
        camera_name=camera_source if isinstance(camera_source,str) else None
        active=self.scope(bounds,trees,east_trees,all_terrain,volumes,camera_name)
        if camera_name:
            camera=self.scene.objects[camera_name]
        else:
            camera=self.fixed_camera(*camera_source)
        scene=self.scene
        scene.camera=camera
        scene.render.engine="BLENDER_WORKBENCH"
        scene.display.render_aa="8"
        shade=scene.display.shading
        shade.light="FLAT" if flat else "STUDIO"
        shade.studio_light="outdoor.sl"
        shade.color_type="MATERIAL"
        shade.background_type="WORLD"
        scene.render.film_transparent=False
        shade.show_specular_highlight=False
        shade.show_shadows=not flat and east_trees
        shade.show_cavity=not flat
        shade.cavity_type="WORLD"
        shade.cavity_ridge_factor=.55
        shade.cavity_valley_factor=.52
        scene.render.resolution_x,scene.render.resolution_y=size
        scene.render.resolution_percentage=100
        scene.render.image_settings.file_format="PNG"
        file=self.vision/f"{key}.png"
        scene.render.filepath=str(file)
        print("RENDER",key,"white-model libraries in frame",len(active),flush=True)
        bpy.ops.render.render(write_still=True)
        self.rendered[key]={"sha256":sha(file),"size":list(size),"camera":camera.name,"near_detail_parts":active,
                            "trees_reference":trees,"garden_r03_trees":east_trees,"uses_context_volumes":volumes,
                            "window_m":list(bounds)}

    def fixed_camera(self,name,location,focus,ortho=None,lens=45.):
        data=bpy.data.cameras.new(name)
        data.lens=lens
        data.clip_start=.1
        data.clip_end=4300.
        obj=bpy.data.objects.new(name,data)
        group=bpy.data.collections.get("临时审阅机位") or attach(self.scene.collection,"临时审阅机位")
        group.objects.link(obj)
        obj.location=Vector(location)
        if abs(location[0]-focus[0])+abs(location[1]-focus[1])>1e-5:
            obj.rotation_euler=(Vector(focus)-obj.location).to_track_quat("-Z","Y").to_euler()
        if ortho:
            data.type="ORTHO"
            data.ortho_scale=ortho
            data.sensor_fit="HORIZONTAL"
        return obj

    def ortho(self):
        width,height=450.,460.
        for i in range(3):
            for j in range(4):
                left,top=-900.+j*width,690.-i*height
                cx,cy=left+width/2.,top-height/2.
                frame=(left-12.,top-height-12.,left+width+12.,top+12.)
                name=f"北向分块_{i}_{j}"
                camera=(name,(cx,cy,520.),(cx,cy,0.),width)
                self.image(name,camera,(675,690),frame,True,False,True)

    def look(self):
        shots=[
            ("01_逸仙路南段","south",(-237.,-665.,136.,-204.),False,False),
            ("02_逸仙路北侧景观道","north",(-101.,128.,369.,642.),False,False),
            ("03_园西湖","west",(-685.,-545.,-332.,-245.),True,False),
            ("04_松园湖","pine",(106.,227.,549.,494.),True,False),
            ("05_园东湖R03同位","R02 · 步道与岸弯正向",(435.,-145.,647.,12.),False,False),
            ("06_园东湖林荫试配","R03 · 林荫试配眼高",(435.,-144.,647.,17.),True,True),
            ("07_亲新广场","square",(493.,-116.,772.,137.),False,False),
        ]
        for name,key,window,trees,east in shots:
            self.image(name,self.cameras[key],(1536,1024),window,trees,east,
                       False,True)

    def oblique(self):
        cam=("全校斜俯",(815.,-1218.,1255.),(20.,2.,0.),1900.)
        self.image("全校斜俯_环境与远景体量",cam,(2200,1580),(-913.,-716.,913.,718.),
                   True,False,False,True,True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root",type=Path,default=ROOT)
    cli.add_argument("--scope",choices=("ortho","look","all"),default="all")
    a=cli.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    app=Views(a.root.resolve())
    if a.scope in ("ortho","all"):
        app.ortho()
        app.oblique()
    if a.scope in ("look","all"):
        app.look()
    write(app.vision/f"保存版出图_{a.scope}.json",{"blend_sha256":sha(app.root/BLEND),"images":app.rendered})
