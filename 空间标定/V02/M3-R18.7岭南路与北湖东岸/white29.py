import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from seat29 import *
from mathutils import Vector
def render():
 s=op(LOCAL/'预审.blend');s.view_layers[0].update()
 assert digest(LOCAL/'预审.blend')==read(OUT/'白模验证.json')['sha']
 # Restrict diagnostic collection to the actual wall, steps, lighting poles and terrain.
 keep={'CAMPUS/TERRAIN/1/1/0','R17/DISPLAY/R17_Out_000290_000','R17/DISPLAY/R17_Out_000278_000','R17/AMENITY/PATH-301016520-004','R17/AMENITY/PATH-301016548-009','R18/NETWORK/LINK/197','R182/FLAGS/paths/0382','R189/STONES/ARC359_tiles'}
 col=bpy.data.collections.new('测量');s.collection.children.link(col)
 for o in list(s.objects):
    k=str(cid(o))
    if k in keep or k.startswith('R1810/SONG/')and o.type=='MESH':
        col.objects.link(o)
 for c in list(s.collection.children):
    if c!=col:s.collection.children.unlink(c)
 for x in list(s.collection.objects):s.collection.objects.unlink(x)
 s.view_layers[0].update()
 mat=bpy.data.materials.new('中性近白');mat.use_nodes=True;mat.node_tree.nodes.get('Principled BSDF').inputs[0].default_value=(.52,.536,.53,1.)
 mat.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.8;s.view_layers[0].material_override=mat
 env=bpy.data.worlds.new('漫射天光');env.use_nodes=True;env.node_tree.nodes.get('Background').inputs[0].default_value=(.63,.655,.71,1.);s.world=env
 sunlight=bpy.data.lights.new('正交侧光','SUN');sunlight.energy=2.5;sunlight.angle=.14
 sun=bpy.data.objects.new(sunlight.name,sunlight);sun.rotation_euler=(.89,-.44,.4);col.objects.link(sun)
 s.render.engine='CYCLES';s.cycles.samples=4;s.cycles.device='CPU';s.cycles.use_denoising=True
 s.render.resolution_x=876;s.render.resolution_y=570;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG'
 s.render.use_compositing=False
 s.view_settings.exposure=-.21
 for label,(eye,aim,lens)in {'正投影':([429,292,78],[429,292,10],0),'台阶外缘':([440.15,294.3,12.1],[444.52,292.16,11.55],33),'校道交接':([426,287,14.06],[431.17,284.34,11.78],29)}.items():
    c=bpy.data.cameras.new(label);c.lens=lens or 40
    if not lens:c.type='ORTHO';c.ortho_scale=68
    o=bpy.data.objects.new(label,c);col.objects.link(o);o.location=eye;o.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    s.camera=o;s.render.filepath=str(OUT/(label+'.png'));s.view_layers[0].update()
    bpy.ops.render.render(write_still=True);print(label,len(s.objects),flush=True)
if __name__=='__main__':render()
