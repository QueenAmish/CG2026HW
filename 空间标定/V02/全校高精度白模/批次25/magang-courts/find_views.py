"""Workstation-only keyframes. Do not archive media."""
from pathlib import Path
import imageio_ffmpeg as ff
from PIL import Image,ImageDraw
import sys
for name,secs in [('21',[331,337,343,349,355,361,420,426,432,438,444,450]),('24',[149,151,153,155,157,159,161,163,165])]:
 src=next(Path('../../../九栋复验工作-20261203').rglob('航片2021高清.mp4')) if name=='21'else next(Path('../../../第15批白模验收记录').rglob('Bili-2024-full.mp4'))
 viz=Image.new('RGB',(1500,281*((len(secs)+2)//3)))
 draw=ImageDraw.Draw(viz)
 for i,s in enumerate(secs):
  inp=ff.read_frames(str(src),input_params=['-ss',str(s),'-threads','1'],output_params=['-threads','1','-frames:v','1'])
  meta=next(inp)
  full=Image.frombytes('RGB',meta['size'],next(inp));inp.close()
  key=(i%3*500,i//3*281)
  viz.paste(full.resize((500,281)),key)
  draw.text(key,str(s),'yellow',stroke_fill='black',stroke_width=1)
  if str(s)in sys.argv:full.save(f'private/{name}_{s}.jpg',quality=95)
 viz.save(f'private/t{name}.jpg',quality=93)

