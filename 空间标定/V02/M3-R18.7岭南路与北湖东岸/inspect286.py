import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from white286 import folder,model
from sector25 import *
from mathutils import Vector
from math import sin,cos
import check_model
output=folder/'visual';output.mkdir(exist_ok=True,parents=True)
def pos(t):
 x,y,z=t;a=np.arctan2(-.193,.981)
 return Vector((209.98+cos(a)*x-sin(a)*y,539.11+sin(a)*x+cos(a)*y,z))
def main():
 s=op(folder/'model.blend')
 s.view_layers[0].update()
 s.render.engine='CYCLES';s.cycles.samples=5;s.cycles.device='CPU';s.cycles.use_denoising=True;s.cycles.max_bounces=4
 s.cycles.diffuse_bounces=2;s.cycles.transparent_max_bounces=5
 s.world=bpy.data.worlds.new('室内外均光');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.74,.775,.8,1)
 s.world.node_tree.nodes['Background'].inputs[1].default_value=.95
 for i,(pow,v)in enumerate([(2.3,(-.64,.44,.41)),(.86,(.72,.428,-.04))]):
    light=bpy.data.lights.new('校园读形','SUN');light.energy=pow;light.angle=.094
    ob=bpy.data.objects.new('光',light);ob.rotation_euler=v;s.collection.objects.link(ob)
 for tag,center,dim,power in [('YP演示1',(34.,62.,17.11),5.2,585),('YP演示2',(44.,67.,17.11),6.,675),('LH补光1',(59.2,23.,15.82),4.,605),('LH补光2',(69.4,16.96,15.82),4.1,553)]:
    lamp=bpy.data.lights.new('检查灯 '+tag,'AREA');lamp.energy=power;lamp.shape='DISK';lamp.size=dim
    arm=bpy.data.objects.new(lamp.name,lamp);arm.location=pos(center);s.collection.objects.link(arm)
 data=bpy.data.cameras.new('复核');cam=bpy.data.objects.new('复核',data);s.collection.objects.link(cam);s.camera=cam;data.clip_start=.02;data.clip_end=450.
 s.render.resolution_x=982;s.render.resolution_y=670;s.render.resolution_percentage=100
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
 target=(36,35.9,14.63)
 views={'south':((36,-121,14.63),target,86),'north':((36,153,14.63),target,86),'west':((-110,35.9,14.63),target,85),'east':((182,35.9,14.63),target,85),'exterior':((-35,137,81),target,119),'wall_site':((-11,24,7),(.4,19.34,6.59),0),'entry_N':((45,86,7.),(40,69,7.83),0),'corner_NW':((-8.,63.,14.3),(3.,51.,13.),0),'corner_SE':((83.,4.,18.),(59.,16.,13.),0),'spandrel':((39.94,79,6.5),(39.94,68.83,10.),0),'roof':((36,35.9,170.),target,114),'interior':((30.6,58.91,15.12),(42.168,70.89,14.8),0),'section':((36,35.9,150.),target,112),'lecture':((54.95,12.97,14.51),(65.81,26.66,14.10),0),'court':((29,27.32,6.1),(31.,49.,13.),0)}
 for it in model['levels']:
    l=it['id'];c=(38.,25.)if l[:2]=='LH'else (40.,58.)
    views['floor_'+l]=((*c,104),(*c,it['floor_z_m']),91 if l[:2]=='LH'else 49)
 rows=read(REPORT/'286白模取景.json')if (REPORT/'286白模取景.json').exists()else {}
 for k,(a,b,span)in views.items():
    if '--'in sys.argv and len(sys.argv)>sys.argv.index('--')+1 and k not in sys.argv[sys.argv.index('--')+1:]:continue
    for o in list(bpy.data.collections['Campus_Model'].all_objects):
        o.hide_render=(k.startswith('floor_')and(o.get('level')!=k[6:]or o.get('role')in ('roof','equipment_roof')))or (k=='section'and o.get('level')not in ['LH1','YP1'])
    data.type='ORTHO' if span else 'PERSP'
    if span:data.ortho_scale=span
    else:data.lens=23 if k in ('interior','wall_site','lecture')else 30
    cam.location=pos(a);cam.rotation_euler=(pos(b)-pos(a)).to_track_quat('-Z','Y').to_euler()
    if k=='roof'or k=='section'or k.startswith('floor_'):cam.rotation_euler=(0.,0.,np.arctan2(-.193,.981))
    s.view_layers[0].update()
    path=output/(k+'.png');s.render.filepath=str(path);bpy.ops.render.render(write_still=True)
    rows[k]=dict(eye=list(pos(a)),target=list(pos(b)),ortho=span,image=digest(path))
    print('saved',k,flush=True)
 write(REPORT/'286白模取景.json',rows)
if __name__=='__main__':main()
