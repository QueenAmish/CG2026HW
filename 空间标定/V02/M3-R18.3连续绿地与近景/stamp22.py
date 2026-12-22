import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edge22 import block
from detail22 import *
from mathutils import Vector
from cams22 import cams
def inject(i):
 p=target(dest(i))
 if digest(p)!=digest(dest(i)):shutil.copyfile(dest(i),p)
 s=op(p)
 host=next(o for o in s.objects if cid(o)=='R171/TURF/DISPERSION')
 g=next(m.node_group for m in host.modifiers if m.type=='NODES'and m.node_group.get('r182_avoid'));block(g,False)
 s['r184_edition']='R18.4';s['r184_parent']=digest(dest(i));s['r184_mode']='display_only'
 c=bpy.data.collections.new('R18.4 · 近景接触面');s.collection.children.link(c)
 for k in ['球场东门','隔湖看球场','球网压脚','南区雨箅','园东近根','南区路肩','园东路树脚','场地鸟瞰']:
    p0,p1,lens,r=cams[k]
    data=bpy.data.cameras.new('场边 · '+k);data.clip_start=.018;data.clip_end=5300;data.lens=lens
    cam=bpy.data.objects.new(data.name,data);cam.location=p0;cam.rotation_euler=(Vector(p1)-Vector(p0)).to_track_quat('-Z','Y').to_euler()
    cam['component_id']='R184/CAM/'+k;cam['evidence']='inferred';c.objects.link(cam)
 s.view_layers[0].update()
 assert len([o for o in s.objects if str(cid(o)).startswith('R184/EDGE/')])==7
 save(p)
 print(i,'saved',digest(p),flush=True)
if __name__=='__main__':
 for i in sys.argv[sys.argv.index('--')+1:]:inject(int(i))
