"""Encode the actual ray-traced camera samples as a silent H.264 loop."""
from pathlib import Path
import subprocess
import imageio_ffmpeg

from scene_io import PREVIEW, SCENE, WORK, digest, read, write


def main():
    directory=WORK/"波动帧"/digest(SCENE)
    frames=read(directory/"采样.json")
    for n,f in enumerate(frames["frames"]):
        if digest(directory/f"{n:03d}.png") != f["sha256"]:
            raise ValueError("逐帧来源已变")
    if len(frames["frames"]) != 96 or len({row["sha256"] for row in frames["frames"]}) < 90:
        raise ValueError("需要完整的动态波场")
    target=PREVIEW/"松园湖水面_8秒.mp4"
    cmd=[imageio_ffmpeg.get_ffmpeg_exe(),"-hide_banner","-loglevel","error","-y",
         "-framerate",str(frames["fps"]),"-i",str(directory/"%03d.png"),
         "-an","-c:v","libx264","-crf","15","-pix_fmt","yuv420p","-movflags","+faststart",str(target)]
    subprocess.run(cmd,check=True)
    subprocess.run([cmd[0],"-v","error","-xerror","-i",str(target),"-f","null","-"],check=True)
    frames.update({"video":target.name,"sha256":digest(target),"duration_s":8.0,"resolution":[640,400]})
    write(PREVIEW/"水面逐帧记录.json",frames)
    print("MOTION",frames["sha256"],flush=True)


if __name__=="__main__":
    main()
