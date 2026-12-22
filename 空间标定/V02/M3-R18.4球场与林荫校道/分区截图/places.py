import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from views import *
import eyelevel172 as e
from mathutils import Vector
import numpy as np, time
spots={
'01 松园湖与管理学院':([294.3,346.4,16.8],[246.,369.,18.65],31.,146.),
'02 东区宿舍院落':([547.,207.,78.],[631.,263.,19.5],35.,239.),
'03 图书馆西门引道':([131.75,68.04,23.05],[165.9,61.9,28.26],27.,109.),
'04 西大球场':([-201.,-246.3,39.],[ -260.0,-178.,14.65],29.,210.),
'05 怀士堂':([34.,-85.,19.6],[28.,-142.,23.1],39.,142.),
'07 园西湖与教工活动中心':([-510.,-383.,19.1],[-447.,-354.3,18.3],34.,167.),
'06 英东田径场与球场':([269.,-246.,156.],[375.,-158.,15.],33.,372.),
'08 中山楼东门':([-32.,-314.,18.9],[-61.67,-308.916,26.34],29.,121.),
}
e.EXTRA.update(spots)
def run(i):
 key=next(k for k in spots if int(k[:2])==int(i))
 t=time.time()
 bpy.ops.wm.open_mainfile(filepath=str(HOST),load_ui=False,use_scripts=False)
 s=bpy.context.scene;s.view_layers[0].update()
 assert len(bpy.data.libraries)==129
 cam,r=e.view(s,key);s.view_layers[0].update()
 m0=np.array(cam.matrix_world)
 # Crop for memory in this process only. Use the landscape in the saved assembly; all metric positions stay unchanged.
 cut=e.limited(s,cam,r,key)
 s['取景 · 曝光补偿']=.32
 sun=e.sky17.look(s,0,.22)
 s.render.engine='CYCLES';s.cycles.device='CPU'
 s.render.threads_mode='FIXED';s.render.threads=13
 s.cycles.samples=12;s.cycles.use_denoising=True;s.cycles.max_bounces=6;s.cycles.diffuse_bounces=3
 s.cycles.glossy_bounces=3;s.cycles.transparent_max_bounces=8;s.cycles.transmission_bounces=6
 s.cycles.sample_clamp_indirect=7.;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.043
 s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
 s.render.film_transparent=False;s.render.use_persistent_data=False
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
 s.render.resolution_x=1296;s.render.resolution_y=810;s.render.resolution_percentage=100
 path=ROOTC/'实景机位'/(key+'.png')
 s.render.filepath=str(path)
 print('ready',key,'objects',len(s.objects),e.mem(),flush=True)
 assert min(e.mem())>1.97
 bpy.ops.render.render(write_still=True)
 write(ROOTC/'记录'/(key+'.json'),dict(model=HOST.name,hash=digest(HOST),camera=m0,lens=cam.data.lens,samples=s.cycles.samples,resolution=[s.render.resolution_x,s.render.resolution_y],hash_image=digest(path),sun=sun,exposure=s.view_settings.exposure,cut=cut,mode='R18.4 原位 Cycles 近景。相机视线外的场景按距离裁剪，原模型无修改。'))
 print('saved',key,round(time.time()-t),flush=True)
if __name__=='__main__':
 for i in sys.argv[sys.argv.index('--')+1:]:run(i)
