"""Small CPU detail frames from the independently saved Songyuan libraries."""

import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture_song import scene_input
from song_common import COLLECTION, HERE, R12, R17, read
from songyuan17 import CLIP_COLLECTION, HOSTS, cid


VIEWS={
    "松园湖与湖亭":((306.014,346.209,18.355),(248.846,352.963,11.272),20.0,("000287",)),
    "湖东沿岸同机位":((315.56,352.38,11.04),(300.45,379.88,9.42),33.,("000287","000274")),
    "善思堂临水柱脚":((273.5,362.5,13.4),(244.9,380.8,11.15),37.,("000287",)),
    "湖东北半阶":((300.92,371.42,10.72),(297.68,369.93,8.85),37.,()),
    "同舟轩西引道":((319.2,363.83,11.44),(328.6,369.3,10.35),34.,("000274",)),
    "北广场铺石":((393.6,384.85,10.64389),(381.9,379.5,10.48754),32.,("000277","000278")),
    "北广场两馆阶脚":((386.5,399.3,18.7),(420.4,376.8,10.6),28.,("000277","000278")),
}
SHAPE_ROLES={"wall","roof","door","window","floor","base","foundation","column","balcony","stair","stairs","railing","handrail","canopy","detail"}


def required_context(scene,views):
    index=read(R17/"工作"/"外观构件索引.json.gz")
    parts=sorted({part for view in views for part in VIEWS[view][3]})
    for part in parts:
        path=R17/"预审白模库"/(part+".blend")
        chosen=[]
        for item in index[part]:
            if item["role"] not in SHAPE_ROLES:
                continue
            label=item["name"]
            if any(word in label.lower() for word in ("hinge", "seal", "pull", "screw", "bolt", "fixture", "interior", "cart")):
                continue
            chosen.append(label)
        scene_input(scene,path,list(dict.fromkeys(chosen)),token="仅静帧核看邻栋 "+part)


def setup(scene,phase):
    world=bpy.data.worlds.new("松园湖近景复核日光")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.61,.76,.97,1.)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.42
    scene.world=world
    lamp=bpy.data.lights.new("湖畔自然光","SUN")
    lamp.energy=2.75
    lamp.angle=.10
    sun=bpy.data.objects.new(lamp.name,lamp)
    scene.collection.objects.link(sun)
    sun.rotation_euler=Vector((-.48,.29,-.82)).to_track_quat("-Z","Y").to_euler()
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=12
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=4
    scene.cycles.transmission_bounces=2
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.render.resolution_x=840
    scene.render.resolution_y=530
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.view_settings.view_transform="AgX"
    if phase=="白模":
        mat=bpy.data.materials.new("松园湖同机位中性白模")
        mat.use_nodes=True
        bs=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        bs.inputs["Base Color"].default_value=(.58,.57,.54,1.)
        bs.inputs["Roughness"].default_value=.82
        scene.view_layers[0].material_override=mat
    data=bpy.data.cameras.new("松园湖可复用机位")
    ob=bpy.data.objects.new(data.name,data)
    scene.collection.objects.link(ob)
    scene.camera=ob
    return ob


def render(scene,phase,names):
    required_context(scene,names)
    camera=setup(scene,phase)
    op=HERE/"复核图"/phase
    op.mkdir(exist_ok=True,parents=True)
    root=scene.collection.children[COLLECTION]
    group=scene.collection.children[CLIP_COLLECTION]
    source_ids=json.loads(group[HOSTS])
    originals={cid(o):o for o in scene.objects if o.get("r17_song_display_parent")}
    fixed={key:o.data for key,o in originals.items()}
    for name in names:
        eye,aim,lens,_=VIEWS[name]
        camera.location=eye
        camera.rotation_euler=(Vector(aim)-camera.location).to_track_quat("-Z","Y").to_euler()
        camera.data.lens=lens
        scene.render.filepath=str(op/(name+".png"))
        bpy.ops.render.render(write_still=True)
        if phase=="白模" and name in {"松园湖与湖亭","北广场铺石"}:
            root.hide_render=True
            for key,obj in originals.items():
                obj.data=bpy.data.meshes[source_ids[key]["original_mesh"]]
            scene.render.filepath=str(op/(name+"_接回前.png"))
            bpy.ops.render.render(write_still=True)
            for key,obj in originals.items():
                obj.data=fixed[key]
            root.hide_render=False


if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:]
    render(bpy.context.scene,args[0],args[1:] or list(VIEWS))
