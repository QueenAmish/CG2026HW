"""Read the requested master and render the saved mesh from durable station cameras."""
import sys,json,argparse,time,hashlib
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from integration import TARGET,PARENT,read,write,digest,camera_setup


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("--ids",nargs="+",required=True)
    cli.add_argument("--version",choices=["r10","test","trial","full"],default="full")
    cli.add_argument("--clay",action="store_true")
    cli.add_argument("--size",type=int,default=1152)
    cli.add_argument("--samples",type=int,default=18)
    cli.add_argument("--out",default="预览")
    cli.add_argument("--exposure",type=float,default=None)
    cli.add_argument("--time",type=int,default=0)
    args=cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    source={"r10":PARENT,"test":ROOT/"工作/白模检查.blend","full":TARGET,"trial":ROOT/"工作/试装配.blend"}[args.version]
    sha=digest(source)
    folder=ROOT/args.out
    folder.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    if args.version=="r10":camera_setup(scene)
    scene.frame_set(1)
    if args.time:
        if "照明 · 00 时段" not in scene:raise RuntimeError("未启用分时控制")
        scene["照明 · 00 时段"]=args.time
        scene.update_tag()
        scene.frame_set(1)
        bpy.context.view_layer.update()
    if args.clay:
        scene.render.engine='BLENDER_WORKBENCH'
        scene.display.render_aa="8"
        shading=scene.display.shading
        shading.type="SOLID"
        shading.light="STUDIO"
        shading.color_type="MATERIAL"
        shading.show_shadows=False
        shading.show_cavity=True
        shading.cavity_type="BOTH"
        shading.curvature_ridge_factor=1.05
        shading.curvature_valley_factor=.75
        shading.cavity_ridge_factor=.65
        shading.cavity_valley_factor=.73
        shading.show_specular_highlight=True
        shading.show_object_outline=False
        scene.world.color=(.67,.71,.72)
        scene.view_settings.look="None"
        scene.view_settings.view_transform="Standard"
        for m in bpy.data.materials:
            c=m.name.lower()
            rgb=(.32,.384,.418) if any(w in c for w in ("glass","glass pane","window","tint","rail_glass")) else (
                (.49,.54,.52) if any(w in c for w in ("facing brick","tile ribs","slate","frame","roof tile")) else (.75,.756,.738))
            m.diffuse_color=(*rgb,1.)
        for o in scene.objects:
            key=o.get("component_id","")
            if (o.get("part_id","").startswith(("R10-TREES","R10-UNDERSTORY","R10-BUFFER")) or
                key.startswith(("R10.COVER.","R10.GARDEN.plants.","R10/GARDEN/COURT","R10/INNER386/修剪带"))):
                o.hide_render=True
    else:
        scene.render.engine='CYCLES'
        scene.render.use_persistent_data=True
        scene.cycles.samples=args.samples
        scene.cycles.adaptive_min_samples=min(args.samples,6)
        scene.cycles.adaptive_threshold=.035
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_depth="8"
    scene.render.resolution_percentage=100
    scene.render.resolution_x=args.size
    scene.render.resolution_y=round(args.size*.625)
    settings=read(ROOT.parent/"M3-松园湖精修R10"/"场地/集成记录.json")
    exposure={r["key"][:2]:r["exposure"] for r in settings["cameras"] if "exposure" in r}
    plain=scene.view_settings.exposure
    manifest=folder/("机位记录"+str(args.time)+".json")
    if manifest.exists():meta=read(manifest)
    else:meta={}
    if meta.get("sha256")!=sha:meta={"sha256":sha,"views":{}}
    for key in args.ids:
        cam=next(o for o in scene.objects if o.type=="CAMERA" and o.name.startswith(key+"_"))
        scene.camera=cam
        if args.clay:scene.view_settings.exposure=0
        elif args.exposure is not None:scene.view_settings.exposure=args.exposure
        else:scene.view_settings.exposure=exposure.get(key,plain)
        target=folder/(cam.name+("","_暮","_夜")[args.time]+".png")
        scene.render.filepath=str(target)
        print("START",cam.name,flush=True)
        bpy.ops.render.render(write_still=True)
        meta["views"][target.name]={"sha256":digest(target),"camera":cam.name,"exposure":scene.view_settings.exposure,
                  "view":args.version,"size":args.size,"renderer":scene.render.engine,"time":args.time}
        write(manifest,meta)
        print("SHOT",cam.name,flush=True)

if __name__=="__main__":main()
