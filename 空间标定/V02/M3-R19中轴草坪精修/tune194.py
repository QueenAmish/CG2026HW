import bpy,math,sys,numpy as np,bmesh
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from center194 import *
from shots194 import cameras
from terrain194 import *
from grove194 import *
from terrain194 import contains
from base19 import openfile,save
def corridor(p,q,width):
    d=np.array(q)-p;u=width*np.array([-d[1],d[0]])/np.linalg.norm(d)
    return [p-u,q-u,q+u,p+u,p-u]
def corridors():
 rows=read(job/'avoid.json')['low']
 for a,b,w in [([130.112,-134.64],[135.85,-148.57],1.25),([63.21,-83.38],[83.16,-86.4],1.36),([-106.34,-89.51],[-107.51,-95.59],1.56),([155.05,-186.7],[150.48,-187.18],1.32),([199.18,-81.498],[204,-82.61],1.21),([159.72,-86.9],[158.06,-97.2],1.384),([143.7,67.56],[153.57,65.40],3.931),([153.59,65.4],[169.22,61.97],6.34)]:
    rows.append(corridor(a,b,w))
 return rows
def fine(s):
 h=Surface(s);hit=[];moved=[]
 # Ease the scaffold limbs upward above the first union. Apply one displacement to stems,
 # terminal shoots and fine branches so the opening to the bronze inscription stays continuous.
 basis=read(report/'重点树形.json')
 for ob in s.objects:
    role=ob.get('r194_role')
    if role not in ('trunk','leaves','branch') or ob.get('part_id')!='R194-PLANT-04':continue
    stem=next(r for r in basis if r['key'].split(' · ')[0]==key(ob).split(' · ')[0])
    vec=xyz(ob);base=stem['base'];origin,A,B=axes(4);side=(vec[:,:2]-origin)@B
    rel=vec[:,2]-base[2];t=np.clip((rel-2.45)/2.94,0,1);f=t*t*(3-2*t)
    vec[:,2]+=f*(.77+1.34*np.exp(-((side+.18)/4.55)**2))
    ob.data.vertices.foreach_set('co',vec.astype('f').ravel());ob.data.update()
 light=next(o for o in s.objects if o.type=='LIGHT'and '301016547-002'in o.name)
 t0=light.matrix_world.translation
 pole=next(o for o in s.objects if o.type=='MESH'and '301016547-002'in key(o))
 v=xyz(pole);foot=v[v[:,2]<v[:,2].min()+.029]
 center=foot.mean(0);note('pole',pole.name,center)
 for x,y in [(133.94,-137.73),(134.44,-138.12),(134.65,-138.55),(126.75,-135.46),(127.51,-135.38)]:
    z,k,*_=h.hit(x,y,25,16)
    if k!='soil':continue
    if any(h.hit(x+a,y+b,z+.63,z-.61)[1]!='soil'for a,b in [(.2,0),(-.2,0),(0,.2),(0,-.2)]):continue
    if np.linalg.norm(np.array([x,y])-[130.41,-135.32])<2.55:continue
    delta=Vector((x,y,z-.009))-Vector(center)
    for u in (pole,light):
        m=u.matrix_world.copy();m.translation+=delta;u.matrix_world=m
    moved.append(dict(mesh=key(pole),light=light.name,src=center,dst=[x,y,z],translation=list(delta),state='inferred'))
    break
 assert moved
 masks=corridors()
 objs=[]
 for ob in s.objects:
    if ob.type!='MESH' or len(ob.data.polygons):continue
    ground='ground_kind' in ob.data.attributes
    plant='plant_scale'in ob.data.attributes
    if not ground and not plant:continue
    tree=plant and any(k in ob.name for k in ['broadleaf','fig_forked','open_canopy','small_dappled','林缘乔木','上层林冠'])
    p=xyz(ob);xy=p[:,:2]
    inside=contains(xy,masks,.175 if ground else .067)
    if tree:inside|=np.linalg.norm(xy-[71.69,-87.51],axis=1)<.45
    if not inside.any():continue
    if ob.data.users>1:ob.data=ob.data.copy()
    m=ob.data;bm=bmesh.new();bm.from_mesh(m);bm.verts.ensure_lookup_table()
    targets=[bm.verts[i] for i in np.flatnonzero(inside)]
    hit.append(dict(name=ob.name,kind='legacy'if ground else 'tree'if tree else'plant',count=len(targets)))
    bmesh.ops.delete(bm,geom=targets,context='VERTS');bm.to_mesh(m);bm.free();m.update()
    if not m.vertices:objs.append(ob)
 # Clean up only the secondary root strips of the displaced old roadside tree.
 for ob in list(s.objects):
    if ob.type!='MESH' or not len(ob.data.polygons) or not any(k in ob.name for k in ['根际实叶','伏根','与地形相接的根','附干根束']):continue
    v=xyz(ob)
    ix=np.linalg.norm(v[:,:2]-[71.69,-87.51],axis=1)<.604
    if not ix.any():continue
    m=ob.data;bm=bmesh.new();bm.from_mesh(m);bm.verts.ensure_lookup_table()
    todo=set(bm.verts[i]for i in np.flatnonzero(ix));seen=set()
    while todo:
        a=todo.pop()
        if a in seen:continue
        seen.add(a);todo.update(x.other_vert(a)for x in a.link_edges if x.other_vert(a)not in seen)
    bmesh.ops.delete(bm,geom=list(seen),context='VERTS');bm.to_mesh(m);bm.free();m.update()
    if not m.polygons:objs.append(ob)
 if objs:bpy.data.batch_remove(ids=objs)
 s.view_layers[0].update()
 # Correct the station inside the south wall of Yongfang Hall. Reapply camera coordinates at save time.
 new=cameras();camset={ob.get('r193_shot'):ob for ob in s.objects if ob.get('r193_shot')}
 for k in new:
    if k not in camset:continue
    cam=camset[k];_,name,pos,aim,lens,mode=new[k]
    cam.location=pos;cam.rotation_euler=(Vector(aim)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=lens;cam.name=k+' · '+name
 s.view_layers[0].update()
 auditlog('全部相机',new)
 auditlog('林径清障',dict(pole=moved,removed=hit,old_source=sha(model)))
 note('remove',sum(m['count']for m in hit),moved)
if __name__=='__main__':
 s=openfile(model);fine(s)
 save(job/'tune.blend')
 note('wrote corrected',sha(job/'tune.blend'))
