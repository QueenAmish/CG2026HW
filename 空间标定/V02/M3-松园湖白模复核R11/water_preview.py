"""Run in Blender to render, then in desktop Python with --encode to validate and encode."""
import sys,hashlib,json,subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parent
SCENE=ROOT/"松园湖_建筑与场地复核R11.blend"
def sha(p):
    with p.open("rb") as stream:return hashlib.file_digest(stream,"sha256").hexdigest()


def main():
    stamp=sha(SCENE)
    work=ROOT/"工作/水波帧"/stamp
    work.mkdir(exist_ok=True,parents=True)
    frames=work/"帧.json"
    if "--encode" in sys.argv:
        import imageio_ffmpeg
        record=json.loads(frames.read_text(encoding="utf8"))
        sigs=[sha(work/("%03d.png"%i)) for i in range(96)]
        if record["sha256"]!=stamp or record["frames"]!=sigs or len(set(sigs))<94:raise RuntimeError("帧校验失败")
        dst=ROOT/"预览/松园湖水面_8秒.mp4"
        ff=imageio_ffmpeg.get_ffmpeg_exe()
        subprocess.run([ff,"-loglevel","error","-y","-framerate","12","-i",str(work/"%03d.png"),"-an",
                        "-c:v","libx264","-crf","15","-pix_fmt","yuv420p","-movflags","+faststart",str(dst)],check=True)
        subprocess.run([ff,"-v","error","-xerror","-i",str(dst),"-f","null","-"],check=True)
        record.update({"mp4":sha(dst),"seconds":8,"muted":True})
        (dst.parent/"水面回读.json").write_text(json.dumps(record,ensure_ascii=False,indent=1),encoding="utf8")
        return
    import bpy
    bpy.ops.wm.open_mainfile(filepath=str(SCENE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.camera=next(o for o in scene.objects if o.type=="CAMERA" and o.name.startswith("46_"))
    scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=768,480,100
    scene.render.use_persistent_data=True
    scene.cycles.samples=7
    scene.cycles.adaptive_min_samples=4
    scene.cycles.seed=1279
    scene.cycles.use_animated_seed=False
    record={"sha256":stamp,"camera":scene.camera.name,"frames":[],"fps":12,"scene_fps":24,"render_step":2}
    for i in range(96):
        scene.frame_set(1+2*i)
        out=work/("%03d.png"%i)
        if not out.exists():
            scene.render.filepath=str(out)
            bpy.ops.render.render(write_still=True)
        record["frames"].append(sha(out))
        print("LAKE",i+1,flush=True)
    frames.write_text(json.dumps(record,ensure_ascii=False,indent=1),encoding="utf8")

if __name__=="__main__":main()
