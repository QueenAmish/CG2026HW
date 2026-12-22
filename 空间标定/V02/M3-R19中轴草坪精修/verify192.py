from pathlib import Path
import sys,types,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from grounds192 import *
from verify19 import clear
def audit(p=target):
 s=openfile(p)
 assert sha(updated)=='2f1508022916082388588ebee2dd3659d2a94db31171d148a06a7aa2d31ed321'
 assert not bpy.data.libraries and not any(o.is_missing for o in bpy.data.objects)
 assert not any(im.source=='FILE'and not im.packed_file for im in bpy.data.images)
 assert not any(n.type=='NODES'and not n.node_group for o in s.objects for n in o.modifiers)
 assert set(pid(o)for o in s.objects if o.type=='MESH'and pid(o))==targets
 assert [s.get('origin_east_m'),s.get('origin_north_m'),s.get('h0_display_m')]==read(QA/'坐标锁定.json')['origin']
 rec=dict(saved=sha(p),input=sha(updated),objects=len(s.objects),packed=len([i for i in bpy.data.images if i.packed_file]),face_count=sum(len(o.data.polygons)for o in s.objects if o.type=='MESH'),buildings=sorted(targets),libraries=0,source_05=sha(source)==read(QA/'坐标锁定.json')['sha256'])
 by={key(o):o for o in s.objects};ctrl=[]
 for k,info in read(QA/'repair-控制点.json').items():
    if k.startswith('R186/AXIS/')and k.split('/')[-1] in ('paving','leaf','branches'):continue
    o=by[k];a=xyz(o);assert len(a)==info['n']
    ctrl.append(abs(a[[0,len(a)//2,-1]]-np.asarray(info['points'])).max())
 rec.update(anchors=3*len(ctrl),max_shift=max(ctrl));note('anchors',rec['anchors'],rec['max_shift'])
 assert rec['max_shift']<.01
 basis=read(proof/'东侧大树.json');tree=[];collisions=[]
 h=Surface(s);adjacent={}
 for item in basis['stems']:
    o=by[item['contact']];x,y,z=item['anchor'];err=h.hit(x,y,only=['soil'])[0]-z
    mesh=o.data;v=xyz(o);first=v.min(0);last=v.max(0)
    t=BVHTree.FromObject(o,h.dg);hits=0
    for a in np.linspace(0,2*math.pi,17,endpoint=False):
        d=Vector((math.cos(a),math.sin(a),0))
        for level in (-.026,.041):
            # A brace root can run beyond 2.5 m. Begin clear of the full root footprint.
            if t.ray_cast(Vector((x,y,z+level))+d*3.65,-d,3.65)[0]is not None:hits+=1
    tree.append([item['site'],err,hits])
    for w in s.objects:
        if w.type!='MESH'or pid(w) not in (4,67,91,96,115,129,139)or not w.data.polygons:continue
        b=bounds(w)
        if not intersects(b,[*first,*last])or b[5]<z+.9 or b[2]>last[2]:continue
        if w not in adjacent:adjacent[w]=BVHTree.FromObject(w,h.dg)
        tree0=t
        if np.max(abs(np.array(w.matrix_world)-np.eye(4)))>.0001:
            inv=np.array(w.matrix_world.inverted())
            tree0=BVHTree.FromPolygons((v@inv[:3,:3].T+inv[:3,3]).tolist(),[f.vertices[:]for f in mesh.polygons])
        overlap=tree0.overlap(adjacent[w])
        bad=[idx for idx,_ in overlap if mesh.polygons[idx].center.z>z+.82]
        if bad:collisions.append([item['site'],w.name,len(bad),list(mesh.polygons[bad[0]].center)])
 rec['trunks']=tree;rec['intersections']=collisions;note('wood',tree,collisions[:3])
 beds=read(proof/'花坛与绿篱.json')['root_records']
 delta=[abs(z-h.hit(x,y)[0])for role,x,y,z,*_ in beds]
 rec['shrubs']=[len(delta),max(delta)]
 rows=read(buf/'routes192.json')
 makepaths=setlanes();traces=check(s,'saved')
 measured=read(buf/'routes192.json')
 txt=bpy.data.texts['中央草坪巡览.py'].as_string()
 assert txt.strip()==(NEW/'中央草坪巡览.py').read_text('utf8').strip()
 mod=types.ModuleType('test192');sys.modules['test192']=mod
 exec(compile(txt,'中央草坪巡览.py','exec'),mod.__dict__)
 assert len(mod.ROADS)==len(rows)==len(measured)==9
 pre=s.camera;mod.register();prop=bpy.context.window_manager.sysu190
 worst=0
 for i,r in enumerate(mod.ROADS):
    v=np.array(r['pts']);t=np.array(measured[i]['pts']);worst=max(worst,float(np.abs(v-t).max()))
    prop.route=str(i)
    for fac in (0.,7.,50.,87.,100.):
        prop.along=fac;cam=mod.station(s,prop)
        assert np.isfinite(np.array(cam.location)).all()
    if i!=2:prop.mode='AIR';mod.station(s,prop);prop.mode='FOOT'
 mod.leave(s);mod.unregister();assert s.camera==pre
 q=next(c for c in s.collection.children if c.get('r19_borrow'))
 assert q.hide_viewport and q.hide_render
 q.hide_viewport=False;q.hide_render=False;s.view_layers[0].update()
 rec['worst_snap']=worst;rec['checks']=traces;rec['station_count']=sum(v['n']for a in traces.values()for v in a)
 rec['surface_gaps']=sum(v['gaps']for a in traces.values()for v in a)
 clear(s,mod.ROADS,rec)
 note('last',rec['surface_gaps'],worst,rec['shrubs'])
 rec['passed']=not any([collisions,rec['crossings'],rec['surface_gaps'],worst>.03,max(delta)>.03,max(abs(v[1])for v in tree)>.03,min(v[2]for v in tree)<34])
 dump(proof/'独立回读.json',rec)
 note('result',rec['passed'])
if __name__=='__main__':audit()
