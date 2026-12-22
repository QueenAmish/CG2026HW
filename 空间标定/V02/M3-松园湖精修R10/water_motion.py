"""Render one full cycle from the saved R10 lake; sample every other frame."""
import sys
from pathlib import Path
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene_io import DATA, SCENE, WORK, digest, read, write


def main():
    fingerprint = digest(SCENE)
    if fingerprint != read(DATA/"集成记录.json")["sha256"]:
        raise ValueError("水面动画需从同一保存文件渲染")
    bpy.ops.wm.open_mainfile(filepath=str(SCENE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.camera=bpy.data.objects["01_松园湖与善思堂"]
    scene.render.use_persistent_data=True
    scene.render.resolution_x=640
    scene.render.resolution_y=400
    scene.render.resolution_percentage=100
    scene.cycles.samples=6
    scene.cycles.use_animated_seed=False
    scene.cycles.seed=386
    scene.cycles.adaptive_min_samples=4
    scene.render.image_settings.file_format="PNG"
    directory=WORK/"波动帧"/fingerprint
    directory.mkdir(exist_ok=True,parents=True)
    frames=[]
    for number, frame in enumerate(range(1,scene.frame_end+1,2)):
        target=directory/f"{number:03d}.png"
        scene.frame_set(frame)
        if not target.is_file():
            scene.render.filepath=str(target)
            bpy.ops.render.render(write_still=True)
        frames.append({"frame":frame,"sha256":digest(target)})
        print("WATER MOTION",number+1,frame,flush=True)
    write(directory/"采样.json",{"scene_sha256":fingerprint,"camera":scene.camera.name,
                               "frames":frames,"fps":scene.render.fps//2})


if __name__=="__main__":
    main()
