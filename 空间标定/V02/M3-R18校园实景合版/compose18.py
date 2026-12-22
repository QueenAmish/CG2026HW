import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from apply18 import *
from junction18 import conceal,changed
from mathutils import Vector
TILES=sorted((REV/'连片分区').glob('*.blend'))
FIELDS={'英东运动场':'Field_Track','松涛园弧廊':'R18_359','岭南林下':'R18_Grove'}
if (R18LIB/'道路收口.blend').exists():FIELDS['道路收口']='R18_Road'
VANTAGE={
'英东南看台':([353,-156,16.7],[350,-239,21],42),
'英东北向南':([373,-26,135],[355,-188,15],32),
'英东弯道':([423.8,-156.7,16.80],[383,-227.6,17.1],30),
'松涛园檐下':([388.52,386.62,14.84],[402,366.7,16.85],31.),
'管理学院水廊':([290.4,358.88,14.47],[257.31,369.97,17.15],40.),
'图书馆门庭':([105.31,143.58,19.84],[128.,142.,21.7],34.),
'马岗林缘':([365.95,253.,19.2],[384.,247.,19.28],33.)
}
def retired():
 d=read(TRACK.parent/'旧对象互斥.json')
 return {v['id']for v in d['sports']}|{'SYSU/R172/'+v['part_id'][-6:]+'/body'for v in d['buildings']}
def retire(s,objects):
 memo={}
 def patch(c):
    if c in memo:return memo[c]
    kids=[(v,patch(v))for v in c.children]
    obs=[o for o in c.objects if o in objects]
    if not obs and not any(a!=b for a,b in kids):memo[c]=c;return c
    d=c.copy() if c.library else c
    for o in obs:d.objects.unlink(o)
    for l,r in kids:
        if l!=r:d.children.unlink(l);d.children.link(r)
    memo[c]=d
    return d
 patch(s.collection)
def assign(s,node,out):
 path=R18LIB/(node+'.blend')
 with bpy.data.libraries.load(str(path),link=True,relative=True)as (a,b):
    assert FIELDS[node]in a.collections
    b.collections=[FIELDS[node]]
 c=b.collections[0]
 s.collection.children.link(c)
 c.library.filepath='//'+os.path.relpath(path,out.parent).replace(os.sep,'/')
 return c
def setup(s,out):
 old=retired()
 bad={o for o in s.objects if cid(o) in old}
 assert len(bad)==len(old),(len(bad),old-{cid(o)for o in bad})
 retire(s,bad)
 nf=conceal(s)
 print('retired',nf,flush=True)
 packs={k:len(assign(s,k,out).all_objects)for k in FIELDS}
 atlas={g.name.split(' / ')[1]:g for g in bpy.data.node_groups if g.name.startswith('R18 / ') and g.bl_idname=='ShaderNodeTree'}
 local=[]
 for m in list(bpy.data.materials):
    if m.library or not m.node_tree:continue
    slug,tint=finish(m,'','接驳',None)
    if slug and overlay(m,atlas,slug,tint,False,'接驳'):local.append(m.name)
 print('add',packs,len(local),flush=True)
 s.view_layers[0].update()
 assert not (old&{cid(o) for o in s.objects})
 rows=changed(s)
 s['r18_shared']='V01 / EPSG:32649 / EGM2008 display only'
 s['r18_original']=digest(MAST)
 s['r18_provenance']='115 · 场地补件独立 · SCX339 未审批'
 s['r18_vegetation']='inferred'
 s.render.engine='CYCLES';s.cycles.samples=32;s.cycles.use_denoising=True
 c=bpy.data.collections.new('R18 · 原位检查');s.collection.children.link(c)
 for name,(pt,focus,fl)in VANTAGE.items():
    cam=bpy.data.cameras.new(name);cam.lens=fl;cam.clip_start=.04;cam.clip_end=5600
    o=bpy.data.objects.new(name,cam);c.objects.link(o);o.location=pt
    o.rotation_euler=(Vector(focus)-Vector(pt)).to_track_quat('-Z','Y').to_euler()
    o['r18_check']=name;o['component_id']='R18/CAM/'+name
 for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type!='VIEW_3D':continue
        space=area.spaces.active
        space.shading.type='SOLID';space.shading.color_type='MATERIAL';space.shading.light='STUDIO'
        space.shading.show_cavity=True;space.shading.cavity_type='WORLD'
        space.overlay.show_overlays=False;space.clip_end=6600.
 s.view_layers[0].update()
 print('save',len(s.objects),len(bpy.data.libraries),flush=True)
 save(out)
 write(D/'log'/('合版'+out.stem+'.json'),dict(file=out.relative_to(DST).as_posix(),packs=packs,local=local,canopy=rows,retired=sorted(old)))
def main(index):
 src=MAST if index==0 else TILES[index-1]
 target=TARGET if index==0 else DST/'连片分区'/src.name
 target.parent.mkdir(exist_ok=True,parents=True)
 tmp=target.with_name('_src'+str(index)+'.blend')
 shutil.copyfile(src,tmp)
 try:
    s=op(tmp)
    print('reloaded',index,len(s.objects),len(bpy.data.libraries),flush=True)
    missing=[l.filepath for l in bpy.data.libraries if l.is_missing]
    assert not missing,missing
    setup(s,target)
 finally:tmp.unlink(missing_ok=True)
if __name__=='__main__':
 for n in sys.argv[sys.argv.index('--')+1:]:main(int(n))
