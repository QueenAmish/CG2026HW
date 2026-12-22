from sector25 import *
import imageio_ffmpeg,subprocess
a=V/'九栋复验工作-20261203/私有取证-348/航片2021高清.mp4';b=V/'第15批白模验收记录/取证封存/572私有取证/round2/Bili-2024-full.mp4'
def frame(src,label,at):
 p=REF/(label+str(at)+'.jpg')
 if not p.exists():
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-ss',str(at),'-i',str(src),'-frames:v','1','-q:v','1','-threads','2',str(p)],check=True)
if __name__=='__main__':
 for t in [3,4.5,6.25,275.8,336,399,491.2,492.7,529,418]:frame(a,'air',t)
 print('done',flush=True)
