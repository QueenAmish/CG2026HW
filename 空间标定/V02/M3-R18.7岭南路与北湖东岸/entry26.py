import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from frame26 import *
from inject26 import guard,store,off
from mathutils import Vector
def build(i):
    dst=FILES[i];src=ENTRY[i]
    dst.parent.mkdir(exist_ok=True,parents=True)
    p=dst.parent/('R188_build_%02d.blend'%i)
    if p.exists():assert p.stat().st_nlink==1
    shutil.copyfile(src,p)
    s=op(p);s.view_layers[0].update()
    assert len(bpy.data.libraries)==131 and not any(o.is_missing for o in bpy.data.libraries)
    assert next(o for o in s.objects if cid(o)=='SYSU/R172/000286/body').hide_render
    guard(False);off(s,'local')
    g=EXTG/'新增入图库/SCX000286.blend'
    with bpy.data.libraries.load(str(g),link=True,relative=True)as (f,t):
        names=['R172_Out_000286','R172_In_000286','R188_Court']
        assert set(names)<=set(f.collections)
        t.collections=names
    for c in t.collections:s.collection.children.link(c)
    group=bpy.data.collections.new('R18.8 · 湖东与庭地');s.collection.children.link(group)
    for key,(a,b,lens,reach)in CAM26.items():
        data=bpy.data.cameras.new('北湖 · '+key);data.lens=lens;data.clip_start=.028;data.clip_end=3400.
        o=bpy.data.objects.new(data.name,data);o.location=a;o.rotation_euler=(Vector(b)-Vector(a)).to_track_quat('-Z','Y').to_euler()
        group.objects.link(o);o['component_id']='R188/CAM/'+key
    s['r188_edition']='R18.8';s['r188_source']=digest(src);s.view_layers[0].update()
    assert len(bpy.data.libraries)==132
    store(dst)
    if p.name=='R188_build_%02d.blend'%i and p.resolve().parent==dst.resolve().parent and digest(p)==digest(src):p.unlink()
    print('saved 188',i,dst.name,flush=True)
if __name__=='__main__':build(int(sys.argv[-1]))
