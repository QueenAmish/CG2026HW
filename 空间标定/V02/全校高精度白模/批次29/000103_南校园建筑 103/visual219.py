"""Reopen the saved model and render matching evidence views and actual mesh sections."""

import argparse
from dataclasses import dataclass
import sys
import tempfile
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import basis219 as b
from build219 import camera
from geometry219 import material


@dataclass(frozen=True)
class View:
    eye: tuple
    target: tuple
    size: tuple = (1100,640)
    lens: float = 32
    scale: float = 0
    plan: bool = False
    cut: tuple = ()
    old: bool = False


OVERVIEW = View((238,47,35.4),(166,-1.2,18.9),(1380,730),25)
VIEWS = {
    "exterior": OVERVIEW,
    "before_exterior": View(OVERVIEW.eye, OVERVIEW.target, OVERVIEW.size, OVERVIEW.lens, old=True),
    "north": View((104.5,68,19.15),(104.5,0,19.15),(2380,520),scale=221),
    "south": View((104.5,-68,19.15),(104.5,0,19.15),(2380,520),scale=221),
    "east": View((258,0,20.56),(212.1,0,20.56),scale=13.88),
    "west": View((-48,-.23,19.92),(-3.1,-.23,19.92),scale=13.68),
    "wall_site": View((176,11.30,18.14),(187.9,5.18,17.59),lens=36),
    "entry_east": View((217.9,7.5,18.19),(211.65,.54,17.96),lens=29),
    "corner_SE": View((218.5,-10.72,20.35),(208.0,-2.61,18.9),lens=34),
    "corner_NW": View((-10.48,10.51,20.20),(2.5,-.04,18.86),lens=31),
    "roof": View((223.4,16.7,41.2),(164.5,-.25,21.3),lens=32),
    "roof_top": View((103.8,0,135.),(103.8,0,20.6),(2040,540),scale=224),
    "north_detail": View((123.4,14.3,20.39),(121.3,4.94,18.25),lens=36),
    "south_detail": View((158.0,-16.,19.44),(155.5,-4.97,18.11),lens=39),
    "interior": View((211.51,-4.24,18.10),(164.9,-1.43,18.63),lens=23),
    "carriage": View((190.0,-.16,18.38),(181.3,.03,18.51),lens=31),
    "carriage_guard": View((176.92,-4.14,19.05),(179.60,-2.68,18.98),lens=56),
    "carriage_guard_back": View((182.06,3.89,19.33),(183.66,2.75,18.86),lens=52),
    "track_joint": View((177.95,-3.93,17.48),(179.65,-3.19,17.44),lens=55),
    "drain_joint": View((205.85,7.71,20.56),(206.58,5.65,20.19),lens=53),
    "pool_end": View((211.20,3.85,18.45),(205.78,-.64,17.32),lens=24),
    "control_room": View((3.13,1.84,18.07),(-1.90,1.4,17.63),lens=26),
    "maintenance_room": View((2.97,-1.56,18.09),(-1.17,-3.88,17.57),lens=21),
    "floor_L1": View((103.8,0,135.),(103.8,0,15.9),(2040,540),scale=222,plan=True),
    "floor_L1_east": View((203.2,0,43.4),(203.2,0,16.1),scale=27,plan=True),
    "floor_L1_west": View((10.8,0,42.1),(10.8,0,15.9),scale=31,plan=True),
    "section": View((144.5,-4.09,20.41),(116.8,-.12,17.77),scale=17.8,cut=(0,119.21)),
    "section_deep": View((51.7,-4.64,19.42),(30.99,0,17.9),scale=17.8,cut=(0,32.00)),
    "section_transition": View((111.11,27.0,21.41),(104.89,-.21,17.23),scale=26.0,cut=(1,0.0)),
    "section_entry": View((218.90,17.2,19.41),(211.20,0,17.58),scale=15.8,cut=(1,0.0)),
}

SCENE_VIEWS = {
    "scene_low_air": View(OVERVIEW.eye, OVERVIEW.target,(1180,680),OVERVIEW.lens),
    "scene_entry": View(VIEWS["entry_east"].eye,VIEWS["entry_east"].target,(1000,620),29),
    "scene_tank": View(VIEWS["interior"].eye,VIEWS["interior"].target,(1030,620),23),
}


def neutral_light(scene, folder):
    """Load one grayscale inspection preset for the current render process."""
    axis_lights = (
        (.67,.21,(-.58,.44,.688)), (.19,.13,(.72,.14,.678)),
        (.27,.04,(-.26,-.81,-.525)), (.24,.06,(.61,-.28,-.742)),
    )
    preset = ["version 1", *(f"light_ambient.{axis} 0.14" for axis in "xyz")]
    for i,(strength, shine, direction) in enumerate(axis_lights):
        preset.extend((f"light[{i}].flag 1",f"light[{i}].smooth .48"))
        for j,axis in enumerate("xyz"):
            preset.extend((f"light[{i}].col.{axis} {strength}", f"light[{i}].spec.{axis} {shine}",
                           f"light[{i}].vec.{axis} {direction[j]}"))
    path=Path(folder)/"neutral219.sl"
    path.write_text("\n".join(preset)+"\n",encoding="ascii")
    bpy.context.preferences.studio_lights.load(str(path),"STUDIO")
    scene.display.shading.studio_light=path.name


def frozen_terrain(collection):
    data = b.terrain_input()
    mesh = bpy.data.meshes.new("冻结地表")
    mesh.from_pydata(data["vertices"],[],data["faces"])
    mesh.materials.append(material("ground"))
    obj = bpy.data.objects.new("冻结地表全版",mesh)
    collection.objects.link(obj)
    return obj


def frozen_mass(collection, terrain):
    from mathutils.bvhtree import BVHTree

    soup = BVHTree.FromPolygons([vert.co for vert in terrain.data.vertices],
                               [tuple(face.vertices) for face in terrain.data.polygons],all_triangles=True)
    base=[]
    for x,y in b.FROZEN_RING[:-1]:
        hit=soup.ray_cast(Vector((x,y,50)),Vector((0,0,-1)),40)[0]
        base.append((x,y,hit.z))
    crown=[(x,y,b.INPUT["display_roof_z_m"]) for x,y,_z in base]
    # The polygon order of the frozen file is clockwise.
    faces=[(0,1,2,3),(7,6,5,4),(1,0,4,5),(2,1,5,6),(3,2,6,7),(0,3,7,4)]
    mesh=bpy.data.meshes.new("冻结墙脚和顶面")
    mesh.from_pydata(base+crown,[],faces)
    mesh.materials.append(material("concrete"))
    obj=bpy.data.objects.new("V01 原平顶体量",mesh)
    collection.objects.link(obj)


def section_objects(collection, model, direction, limit):
    """Make temporary cap-filled cuts in copies of intersected saved meshes."""
    normal=(1,0,0) if direction==0 else (0,1,0)
    co=(limit,0,0) if direction==0 else (0,limit,0)
    for original in model:
        layer=original.get("view_layer_hint")
        if layer in {"water","glass"}:
            original.hide_render=True
            continue
        coords=[vec[direction] for vec in original.bound_box]
        low,high=min(coords),max(coords)
        if high<=limit:
            continue
        original.hide_render=True
        if low>=limit:
            continue
        mesh=original.data.copy()
        cut=bmesh.new()
        cut.from_mesh(mesh)
        bmesh.ops.bisect_plane(cut,geom=cut.verts[:]+cut.edges[:]+cut.faces[:],dist=1e-6,
                               plane_co=co,plane_no=normal,clear_outer=True,clear_inner=False)
        rims=[edge for edge in cut.edges if edge.is_boundary and all(abs(v.co[direction]-limit)<1e-4 for v in edge.verts)]
        if rims and layer != "ground":
            caps=bmesh.ops.holes_fill(cut,edges=rims).get("faces",[])
            mesh.materials.append(material("rail"))
            for face in caps:
                face.material_index=len(mesh.materials)-1
            bmesh.ops.recalc_face_normals(cut,faces=cut.faces[:])
        cut.to_mesh(mesh)
        cut.free()
        mesh.update()
        obj=bpy.data.objects.new(f"剖开 · {original.name}",mesh)
        obj.matrix_world=original.matrix_world.copy()
        collection.objects.link(obj)


def emit(scene,model,root,key,view,white,samples):
    preview=bpy.data.collections.new("219 · 临时验收视图")
    scene.collection.children.link(preview)
    for obj in model:
        layer=obj.get("view_layer_hint")
        obj.hide_render = (white and layer=="glass") or (view.plan and layer in {"roof","structure"}) or view.old
    contexts=[obj for obj in scene.objects if obj.get("local_reference")]
    for obj in contexts:
        obj.hide_render=bool(view.cut or view.old or view.plan)
    if view.cut:
        section_objects(preview,model,*view.cut)
    if view.old:
        terrain=frozen_terrain(preview)
        frozen_mass(preview,terrain)

    scene.camera=camera(preview,key,view.eye,view.target,length=view.lens,scale=view.scale)
    scene.render.resolution_x,scene.render.resolution_y=view.size
    if not white:
        scene.cycles.samples=samples
    scene.render.filepath=str(root/f"{key}.png")
    bpy.context.view_layer.update()
    try:
        bpy.ops.render.render(write_still=True)
    finally:
        for obj in list(preview.objects):
            data=obj.data
            kind=obj.type
            bpy.data.objects.remove(obj,do_unlink=True)
            if data and not data.users:
                (bpy.data.meshes if kind=="MESH" else bpy.data.cameras).remove(data)
        bpy.data.collections.remove(preview)
    print(f"Rendered {key}",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("views",nargs="*")
    parser.add_argument("--scene",action="store_true")
    parser.add_argument("--samples",type=int,default=12)
    source=[] if "--" not in sys.argv else sys.argv[sys.argv.index("--")+1:]
    args=parser.parse_args(source)
    white=not args.scene
    bpy.ops.wm.open_mainfile(filepath=str(b.ROOT/("model.blend" if white else "scene.blend")),load_ui=False)
    scene=bpy.context.scene
    choices=VIEWS if white else SCENE_VIEWS
    output=b.ROOT/"visual"
    output.mkdir(exist_ok=True)
    model=list(bpy.data.collections["Campus_Model"].all_objects)
    with tempfile.TemporaryDirectory(prefix="blender-219-") as folder:
        if white:
            neutral_light(scene,folder)
        for name in args.views or choices:
            emit(scene,model,output,name,choices[name],white,args.samples)
