from pathlib import Path
import sys,bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from skin193 import *
from flora193 import install
def build(s):
    assert not bpy.data.libraries and not s.get('r193_review')
    pal=palette()
    add_paving(s,pal);withdraw(s)
    from trim193 import clean
    clean(s)
    exterior(s,pal);fenestration(s,pal)
    install(s)
    import groundcoat193
    groundcoat193.add(s,pal)
    s.name='R19.3 · 中轴全片区'
    jobs=rec('锁定相机.json')
    s['r193_review']=f'{len(zones)} areas, {len(jobs)} fixed views. Estimates and station logs in 核对'
    s['R19_stage']='R19.3 · 全区近景'
    s['r193_parent']=sha(prev)
    col=group(s,f'核对 · {len(zones)}区 {len(jobs)}机位')
    for k,n,o,q,l,mode in jobs:
        c=bpy.data.cameras.new('R193 '+k);c.clip_start=.06;c.clip_end=1300;c.lens=l
        ob=bpy.data.objects.new(k+' · '+n,c);col.objects.link(ob)
        ob.location=o;ob.rotation_euler=(Vector(q)-Vector(o)).to_track_quat('-Z','Y').to_euler()
        ob['r193_shot']=k
    script=(D/'camera193.py').read_text('utf8')
    (NEW/'全区取景.py').write_text(script,'utf8')
    text=bpy.data.texts.new('全区取景.py');text.write(script)
    s.view_layers[0].update()
    note('assembled',len(s.objects))
if __name__=='__main__':
    s=openfile(prev);build(s);save(dest);note('saved',dest.stat().st_size,sha(dest))
