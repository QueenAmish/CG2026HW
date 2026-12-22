"""Confirm an actual device can rasterize PBR meshes before planning the long camera move."""
import bpy,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
s=bpy.context.scene
s.render.engine="CYCLES" if "--cycles" in sys.argv else "BLENDER_EEVEE"
print(s.render.engine,flush=True)
s.render.resolution_percentage=100
s.render.resolution_x=960;s.render.resolution_y=540
if hasattr(s,"eevee"):
    print([(v,getattr(s.eevee,v)) for v in dir(s.eevee) if ('taa' in v or 'sample' in v or 'shadow' in v) and not v.startswith('__')][:10],flush=True)
    if hasattr(s.eevee,'taa_render_samples'):s.eevee.taa_render_samples=3
s.render.filepath=str(WORK/"试设备.jpg")
s.render.image_settings.file_format="JPEG"
dt=time.time()
bpy.ops.render.render(write_still=True)
print("simple frame",time.time()-dt,flush=True)
