from pathlib import Path
import sys,bpy,time,math,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base19 import *
from mathutils import Vector
s=openfile(source);note('Opened',len(s.objects))
def lib(o):return Path(o.library.filepath).name if o.library else '-'
def choose(o):
 k=key(o);i=pid(o)
 if o.type=='LIGHT':
    x,y,z=o.matrix_world.translation
    return '光源' if o.data.type=='SUN'or (i in targets or within(x,y)) else ''
 if o.hide_render or o.type not in ('MESH','EMPTY','CURVE','FONT'):return ''
 if o.type=='EMPTY' and o.instance_type!='COLLECTION':return ''
 if i!=None:
    if i not in targets:return ''
    if i in fringe:return '边界建筑'
    if i in [80,115]:return '背景体量'
    return '区内建筑'
 if k.startswith('R186/BEYOND'):return ''
 if k.startswith('R186/AXIS'):return '纪念构筑'
 if o.type=='EMPTY':
    return '树下设施' if within(*o.matrix_world.translation.xy)else ''
 if not hit(bounds(o)):return ''
 if o.type=='MESH'and not o.data.polygons:return '林木与花灌'
 if '根' in o.name or k.startswith(('R183','R171/TURF','R172/PLANT')):return '根系与地被'
 return '地表与附属'
# Preserve scene ID for lighting drivers. Make independent collections without mutating the donor libraries.
picked=[(o,choose(o))for o in s.objects];picked=[(o,k)for o,k in picked if k]
note('picked',len(picked),collections.Counter(c for o,c in picked))
rows=list(csv.reader((R/'分区与建筑.csv').read_text('utf-8-sig').splitlines()))[1:]
names={int(r[0][1:]):r[1]for r in rows}
# Interiors served by other regional views in the original split.
appendlog={}
for i in [43,67,98,288,7]:
 p=R/'装配/实网格'/('%06d.blend'%i)
 if not p.exists():continue
 with bpy.data.libraries.load(str(p),link=True,relative=True)as(src,dst):
    target=[c for c in src.collections if c=='R17_In_%06d'%i]
    appendlog[i]=[list(target),list(src.collections[:5])]
    dst.collections=target
 for col in dst.collections:
    if not col:continue
    seen={key(o)for o,k in picked}
    for o in col.all_objects:
        if key(o)not in seen and not o.hide_render and o.type=='MESH':picked.append((o,'边界建筑'if i in fringe else '区内建筑'))
note('loaded',appendlog)
for c in list(s.collection.children):s.collection.children.unlink(c)
for o in list(s.collection.objects):s.collection.objects.unlink(o)
s.camera=None
groups={};parts={};meta=[]
for o,g in picked:
 if g not in groups:
    col=bpy.data.collections.new('中轴 · '+g);s.collection.children.link(col);groups[g]=col
 col=groups[g];i=pid(o)
 if i and ('建筑'in g or g=='背景体量'):
    if i not in parts:
        parts[i]=bpy.data.collections.new('P%06d · %s'%(i,names[i]))
        col.children.link(parts[i])
    col=parts[i]
 col.objects.link(o)
 meta.append([i,g,o.name,key(o),lib(o),len(o.data.polygons)if o.type=='MESH'else 0])
note('retained',len(s.objects),len(parts))
dump(QA/'原位选择.json',dict(parts=sorted(parts),supplement=appendlog,records=meta))
dump(QA/'坐标锁定.json',dict(baseline=source.name,sha256=sha(source),origin=[s.get('origin_east_m'),s.get('origin_north_m'),s.get('h0_display_m')],extent=core,apron=regions[1:],inner=inner,fringe=fringe))
for t in bpy.data.texts:
 if not t.library:t.use_fake_user=False
gc()
note('purged',len(bpy.data.objects),len(bpy.data.libraries),len(s.objects))
s.name='R19 · 中轴草坪'
s['R19_core']=list(core);s['R19_units']='V01, EPSG:32649, project Z, 1 m'
s['R19_basis']=source.name
cam=bpy.data.cameras.new('中轴 · 总览');cam.type='ORTHO';cam.ortho_scale=485;cam.clip_end=2000.
o=bpy.data.objects.new(cam.name,cam);s.collection.objects.link(o);s.camera=o
o.location=(165,-398,425);o.rotation_euler=(Vector((53,-31,17))-o.location).to_track_quat('-Z','Y').to_euler()
s.render.resolution_percentage=100;s.render.resolution_x=1280;s.render.resolution_y=1080
bpy.context.view_layer.update()
save(cut);note('selected',cut.stat().st_size)
