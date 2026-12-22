"""Render native geometry with fixed cameras and the time-of-day state recorded for every image."""
from pathlib import Path
import sys,argparse
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from site_io import *


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("--test",action="store_true")
    cli.add_argument("--clay",action="store_true")
    cli.add_argument("--before",action="store_true")
    cli.add_argument("--ids",nargs="+")
    cli.add_argument("--out",default="预览")
    cli.add_argument("--time",type=int,default=0)
    cli.add_argument("--samples",type=int,default=22)
    cli.add_argument("--width",type=int,default=1152)
    options=cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    folder=ROOT/options.out
    folder.mkdir(exist_ok=True,parents=True)
    path=BASE if options.before else ROOT/"工作/合成试样.blend" if options.test else FINAL
    stamp=sha(path)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    if options.before:
        from compose import add_lenses
        add_lenses(scene)
    scene["照明 · 00 时段"]=options.time
    scene.update_tag()
    scene.frame_set(1)
    bpy.context.view_layer.update()
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_depth="8"
    if options.clay:
        scene.render.engine='BLENDER_WORKBENCH'
        scene.display.render_aa='8'
        s=scene.display.shading
        s.type="SOLID";s.light="STUDIO";s.color_type="SINGLE";s.single_color=(.62,.65,.64)
        s.show_cavity=True;s.cavity_type="BOTH";s.show_shadows=False
        scene.view_settings.view_transform="Standard";scene.view_settings.look="None"
        scene.world.color=(.68,.72,.71)
    else:
        scene.render.engine="CYCLES"
        scene.render.use_persistent_data=True
        scene.cycles.samples=options.samples
        scene.cycles.adaptive_threshold=.032
        scene.cycles.adaptive_min_samples=min(6,options.samples)
    values={"01":.40,"03":.5,"05":1.15,"06":.65,"10":.87,"11":.51,"12":.81,"13":.62,
            "14":.61,"15":.89,"20":1.42,"23":1.42,"24":1.45,"45":.39,"57":.72,"58":.67,
            "65":.44,"66":.55,"67":.45,"68":.62,"69":.42,"70":.35}
    report_path=folder/f"保存件机位{options.time}.json"
    report=read(report_path) if report_path.exists() else {}
    if report.get('scene')!=stamp:report={"scene":stamp,"renders":{}}
    for key in options.ids:
        eye=next(o for o in scene.objects if o.type=="CAMERA" and o.name.startswith(key+"_"))
        scene.camera=eye
        scene.render.resolution_x=options.width
        scene.render.resolution_y=round(options.width*(.562 if key=='65' else .625))
        scene.view_settings.exposure=0. if options.clay else values.get(key,.12)+[0,.74,1.48][options.time]
        dst=folder/(eye.name+("","_暮","_夜")[options.time]+".png")
        scene.render.filepath=str(dst)
        print("RENDER",dst.name,flush=True)
        bpy.ops.render.render(write_still=True)
        report["renders"][dst.name]={"sha256":sha(dst),"width":options.width,"engine":scene.render.engine,
                                    "time":options.time,"samples":options.samples,"exposure":scene.view_settings.exposure}
        write(report_path,report)
        print("READY",dst.name,flush=True)

if __name__=="__main__":main()
