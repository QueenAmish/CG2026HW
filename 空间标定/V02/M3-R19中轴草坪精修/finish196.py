from pathlib import Path
import sys,bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe19 import *
from views196 import *
from origin196 import camlog
import garden196
def cameras(s):
    old=views();locations=spots()
    # Browser and Blender use the same explicit stations, aim, lens and shift.
    keys={o['r193_shot']:o for o in s.objects if o.get('r193_shot')}
    assert len(keys)==75
    for k,n in [('11c','304 · 原西向位置看侧窗'),('32c','304 · 转角西侧与北院'),('11a','305 · 北门前庭与白柱'),('11d','305 · 西翼及透绿带')]:
        old[k][1]=n;keys[k].name=k+' · '+n
    old['31g'][1]='304 一楼 · 前厅与讨论区';keys['31g'].name='31g · '+old['31g'][1]
    old['31g'][3]=frames[89].pos(4.222,3.665,22.615)
    keys['31g'].rotation_euler=(Vector(old['31g'][3])-keys['31g'].location).to_track_quat('-Z','Y').to_euler()
    trans=next(c for c in s.collection.children if '75机位'in c.name)
    for k,v in locations.items():
        title=v['name'];p=Vector(v['eye']);a=Vector(v['aim']);lens=v['mm']
        c=bpy.data.cameras.new('R196 / '+k);c.lens=lens;c.clip_start=.044;c.clip_end=1150
        cam=bpy.data.objects.new(k+' · '+title,c);trans.objects.link(cam)
        cam['r193_shot']=k;cam.location=p
        angle=np.arctan2(a.z-p.z,(a-p).xy.length);part=0.64 if k not in ('30b','35b','27d','27b')else .80
        cam.rotation_euler=Vector((a.x-p.x,a.y-p.y,(a-p).xy.length*np.tan(angle*part))).to_track_quat('-Z','Y').to_euler()
        c.shift_y=float(np.tan(angle*(1-part))*lens/36)
        old[k]=[k,title,v['eye'],v['aim'],lens,v['kind']]
    s.view_layers[0].update()
    trans.name='核对 · 14区 '+str(len(old))+'机位'
    s['r193_review']=f'R19.6 · {len(old)} 个固定机位'
    s['R19_stage']='R19.6 · 入口方位及各向立面实景对照';s['source195']=parentSig
    s.name='康乐园中轴 · R19.6'
    journal('全部相机',old)
    return camlog(s)
if __name__=='__main__':
 s=openfile(temp196/'shell.blend')
 garden196.run(s)
 r=cameras(s);note('pre-save',r['collections'])
 assert not bpy.data.libraries
 save(target196);note('saved',sha(target196))
