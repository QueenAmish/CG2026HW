import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from seat29 import *
import bmesh
def save_asset(dest):
 assert dest.resolve().is_relative_to(LOCAL.resolve())and (not dest.exists()or dest.stat().st_nlink==1)
 bpy.context.preferences.filepaths.save_version=0
 assert 'FINISHED'in bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=False)
def revise():
 source=RELEASE/'装配/实网格/000290.blend'
 assert digest(source)==read(OUT/'来源锁定.json')['donor']
 s=op(source);s.view_layers[0].update()
 o=next(q for q in s.objects if str(cid(q))=='R17/DISPLAY/R17_Out_000290_000');m=o.data;d=np.load(IN/'cut.npz')
 assert m.users==1 and not m.library and len(d['v'])==0
 v=xyz(o)
 for i,tri in zip(d['polys'],d['drop']):
    f=m.polygons[int(i)]
    assert f.material_index==17 and len(f.vertices)==3 and (abs(np.sort(v[list(f.vertices)],0)-np.sort(tri,0))).max()<.00007
 # Join the measured cap of the original 353 plinth to the underside of its identically shaped floor.
 h=np.load(IN/'plinth.npz')
 old={tuple(x)for x in h['top'].reshape(-1,3)[:,:2]};new={tuple(x)for x in h['base'].reshape(-1,3)[:,:2]}
 assert old==new and len(old)==32,(len(old),len(new))
 an=[]
 for vertex in m.vertices:
    x,y,z=vertex.co
    if abs(z-12.30)<.000002 and (x,y)in old:
        vertex.co.z=12.365;an.append(vertex.index)
 assert len(an)>=32
 print('353 raised',len(an),flush=True)
 m.update()
 orig=len(m.polygons)
 bm=bmesh.new();bm.from_mesh(m);bm.faces.ensure_lookup_table()
 bmesh.ops.delete(bm,geom=[bm.faces[int(i)]for i in d['polys']],context='FACES')
 bm.to_mesh(m);bm.free();m.update()
 assert len(m.polygons)==orig-len(d['polys'])
 o['r1810_west_trim']=len(d['polys'])
 out=LOCAL/'装配/实网格/000290.blend';save_asset(out)
 write(OUT/'旧面撤回.json',dict(source=digest(source),result=digest(out),before=orig,after=len(m.polygons),drop=len(d['polys']),adjusted=len(an),before_z=12.30,slab=12.36,after_z=12.365))
def labels(o,n,mode='inferred'):
 o['component_id']='R1810/SONG/'+n
 o['entity_id']='SYSU-SC-SITE-WEST353'
 o['part_id']='SYSU-SC-ENVIRONMENT-WEST353-'+n
 o['geometry_revision']='R1810-01';o['evidence']=mode
def masks():
 mod=[]
 for o in list(bpy.data.objects):
    if o.library or str(cid(o))!='R185/MASK/short/0':continue
    f=o.data
    if f.library or f.users>1:o.data=f.copy();f=o.data
    assert np.max(abs(np.asarray(o.matrix_world)-np.eye(4)))<.00001
    xy=xyz(o);f.calc_loop_triangles();origin=np.empty((len(f.loop_triangles),3),'i')
    f.loop_triangles.foreach_get('vertices',origin.ravel());d=np.load(IN/'clear.npz')
    f.clear_geometry();f.from_pydata(np.r_[xy,d['v']].tolist(),[],np.r_[origin,d['f']+len(xy)].tolist());f.update()
    mod.append(len(d['f']));o['r1810_exclusion']=len(d['f'])
 assert len(mod)==1,mod
def layout(detail):
 src=LOCAL/'base_R189.blend'
 if not src.exists():os.link(MASTER,src)
 assert src.samefile(MASTER)and src.stat().st_nlink>=2
 s=op(src);s.view_layers[0].update()
 assert len(bpy.data.libraries)==136 and not any(l.is_missing for l in bpy.data.libraries)
 assert all(Path(bpy.path.abspath(l.filepath)).resolve().is_relative_to(LOCAL.resolve()) for l in bpy.data.libraries)
 assert next(q for q in s.objects if str(cid(q))=='R17/DISPLAY/R17_Out_000290_000').get('r1810_west_trim')==396
 g=bpy.data.collections.new('松园路 · 西口与双园连接');s.collection.children.link(g)
 s['edition_patch']='R18.10';s['parent_R189']=digest(MASTER)
 masks()
 if detail:
    assert read(OUT/'白模验证.json')['passed']
    from garden29 import orchard,stone
    mats=stone()
 else:
    mats=[]
    for name,v in [('砂浆',.38),('道板',.59),('压边',.51),('板二',.6),('板三',.57),('板四',.61)]:
        mat=bpy.data.materials.new('西口预审 · '+name);mat.diffuse_color=(v,v,v,1.);mats.append(mat)
 for key in ['base','flags']:
    d=np.load(IN/('paving-'+key+'.npz'))
    m=bpy.data.meshes.new('松园路口 · '+key);m.from_pydata(d['v'].tolist(),[],d['f'].tolist())
    for item in mats:m.materials.append(item)
    m.polygons.foreach_set('material_index',d['mi']);m.update();assert not m.validate(verbose=True)
    o=bpy.data.objects.new('松园路口 · '+('顺坡板缝基层'if key=='base'else '西门石板与压边'),m);g.objects.link(o);labels(o,key)
    o['top_triangles']=int(d['top']);o['basis']='353 原实面 + 松园路 / 湖侧径 + 弧廊前场实际边缘。延伸段走向推定。'
 # Stone support at the lower landing. Its west corner formerly spanned 8 cm of air.
 foot=np.array([[444.038,293.090],[443.46,292.298],[444.85,291.285],[445.427,292.076]],float)
 mid=foot.mean(0);uv=mid+.975*(foot-mid)
 xy=np.vstack([np.c_[uv,np.full(4,j)]for j in (10.920,11.198)])
 m=bpy.data.meshes.new('西门低台 · 石基')
 m.from_pydata(xy.tolist(),[],[[3,2,1,0],[4,5,6,7]]+[[j,(j+1)%4,(j+1)%4+4,j+4]for j in range(4)])
 m.materials.append(mats[2]);m.update()
 obj=bpy.data.objects.new(m.name,m);g.objects.link(obj);labels(obj,'plinth')
 if detail:orchard(s,g,labels)
 s.view_layers[0].update()
 cams0=bpy.data.collections.new('松园西口 · 复核相机');s.collection.children.link(cams0)
 from mathutils import Vector
 for n,(x,y,l,r)in cams.items():
    c=bpy.data.cameras.new('双园 · '+n);c.lens=l;c.clip_start=.028;c.clip_end=3000
    obj=bpy.data.objects.new(c.name,c);obj.location=x;obj.rotation_euler=(Vector(y)-Vector(x)).to_track_quat('-Z','Y').to_euler();cams0.objects.link(obj)
    labels(obj,'camera/'+n)
 print('scene',len(s.objects),flush=True)
 save_asset(FINAL if detail else LOCAL/'预审.blend')
 assert src.samefile(MASTER)and src.stat().st_nlink>=2 and digest(MASTER)==read(OUT/'来源锁定.json')['source']
 src.unlink()
if __name__=='__main__':
 if sys.argv[-1]=='hall':revise()
 else:layout(sys.argv[-1]=='finish')
