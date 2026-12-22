import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from implant25 import *
from views25 import CAM
def assemble(i):
    src=SOURCE25[i];p=ENTRY[i];p.parent.mkdir(exist_ok=True,parents=True)
    stage=p.parent/('R187_build_%02d.blend'%i)
    if stage.exists():assert stage.stat().st_nlink==1
    shutil.copyfile(src,stage)
    s=op(stage);s.view_layers[0].update()
    assert len(bpy.data.libraries)==129 and not any(o.is_missing for o in bpy.data.libraries)
    print('base',len(s.objects),[(o.name,o.hide_render)for o in s.objects if o.get('r187_replaced')],flush=True)
    terrain(s,44);mask(False);pave(s)
    for k in CODES:
        fn=SINGLE/'新增入图库'/('SCX'+k+'.blend')
        with bpy.data.libraries.load(str(fn),link=True,relative=True)as (source,dest):
            names=['R172_Out_'+k,'R172_In_'+k]
            assert all(name in source.collections for name in names)
            dest.collections=names
        for obj in dest.collections:s.collection.children.link(obj)
        print('linked',k,len(bpy.data.libraries),flush=True)
    q=bpy.data.collections.new('R18.7 · 岭南路两堂核对');s.collection.children.link(q)
    for name,(a,b,lens,r)in CAM.items():
        data=bpy.data.cameras.new('岭南路 · '+name);data.lens=lens;data.clip_start=.024;data.clip_end=3200.
        o=bpy.data.objects.new(data.name,data);o.location=a;o.rotation_euler=(Vector(b)-Vector(a)).to_track_quat('-Z','Y').to_euler()
        q.objects.link(o);o['component_id']='R187/CAMERA/'+name;o['evidence']='inferred'
    s['r187_edition']='R18.7';s['r187_source']=digest(src)
    s.view_layers[0].update()
    assert len(bpy.data.libraries)==131,len(bpy.data.libraries)
    print('before save',len(s.objects),len(bpy.data.libraries),flush=True)
    finishfile(p)
    if stage.parent==p.parent and stage.name=='R187_build_%02d.blend'%i and digest(stage)==digest(src):stage.unlink()
    print('saved',i,p.name,flush=True)
if __name__=='__main__':assemble(int(sys.argv[-1]))
