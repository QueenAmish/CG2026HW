from pathlib import Path
import sys,bpy,types,math,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from touch193 import *
from verify19 import clear
def audit():
 s=openfile(dest);g=groups(s);by={key(o):o for o in s.objects};q=rec('锁定相机.json')
 report=dict(sha=sha(dest),source=sha(prev),objects=len(s.objects),geometry=sum(len(o.data.polygons)for o in s.objects if o.type=='MESH'),embedded=len([i for i in bpy.data.images if i.packed_file]),libraries=[o.filepath for o in bpy.data.libraries],missing=[o.name for o in bpy.data.objects if o.is_missing],unpacked=[im.name for im in bpy.data.images if im.source=='FILE' and not im.packed_file],no_nodes=[o.name for o in s.objects for m in o.modifiers if m.type=='NODES'and not m.node_group],parts=sorted(set(pid(o)for o in s.objects if pid(o))))
 assert report['source']==read(QA/'R192/独立回读.json')['saved']and set(report['parts'])==targets
 # Reopen and operate each new Blender camera from the embedded, opt-in control panel.
 orig=s.camera;module=types.ModuleType('viewsR193');sys.modules[module.__name__]=module
 txt=bpy.data.texts['全区取景.py'].as_string()
 assert txt.strip()==(NEW/'全区取景.py').read_text('utf8').strip()
 exec(compile(txt,'全区取景.py','exec'),module.__dict__);module.register()
 wm=bpy.context.window_manager;panel=wm.r193_view;tested=[]
 for i,(k,n,pt,aim,l,m)in enumerate(q):
    panel.index=k
    if not i:assert 'FINISHED'in bpy.ops.view3d.r193_choose()
    s.view_layers[0].update()
    assert s.camera.get('r193_shot')==k and (s.camera.location-Vector(pt)).length<.001 and abs(s.camera.data.lens-l)<1e-5
    tested.append(k)
 assert 'FINISHED' in bpy.ops.view3d.r193_leave()and s.camera==orig
 module.unregister();report['camera_ids']=tested;note('camera',len(tested))
 ctr=read(QA/'repair-控制点.json');anchors=[]
 for k,row in ctr.items():
    if k.split('/')[-1]in ('paving','branches','leaf'):continue
    if k not in by:raise KeyError(k)
    o=by[k];v=xyz(o)
    anchors.append(float(np.max(abs(v[[0,len(v)//2,-1]]-np.array(row['points'])))))
 report.update(control_points=len(anchors)*3,max_shift=max(anchors))
 surf=Surface(s);pairs=rec('旧锚点避让.json')['lamps'];lampchecks=[]
 for row in pairs:
    ob=by[row['key']];x,y,z=row['position']
    p=xyz(ob);foot=p[p[:,2]<p[:,2].min()+.024];d=[]
    for a,b,c in foot:
        hit=surf.hit(a,b,z+.16,z-.36)
        if hit[1]=='missing':d.append(None)
        else:d.append(float(c-hit[0]))
    lampchecks.append(dict(key=key(ob),n=len(foot),moved_to=[x,y,z],miss=d.count(None),peak=max(abs(v)for v in d if v is not None),light=row['matches'][0],matching=bool(s.objects.get(row['matches'][0]))))
 report['lampchecks']=lampchecks
 # Trace two-sided contact at all new shafts and leaf placement points.
 roots=[];plants=rec('新增原位植被.json')
 for o in s.objects:
    if o.get('r193_role')!='anchor':continue
    for x,y,z in xyz(o):
        hit=surf.hit(x,y,z+.4,z-.41)
        roots.append([abs(z-hit[0]),int(hit[1]!='soil')])
 report.update(new_point_anchors=len(roots),point_failures=sum(r[1]for r in roots),point_max_error=max(r[0]for r in roots))
 real=[]
 for j,r in enumerate(rec('近景主枝复验.json')):
    k=r['id'];base=Vector(r['anchor']);o=by[k]
    t=BVHTree.FromObject(o,surf.dg);hits=0
    for a in np.arange(20)*math.tau/20:
        v=Vector((math.cos(a),math.sin(a),0))
        for dh in [-.023,.035]:
            if t.ray_cast(base+v*3.4+Vector((0,0,dh)),-v,3.4)[0]is not None:hits+=1
    real.append([k,hits,40,abs(surf.hit(*base[:2],base[2]+.19)[0]-base.z),r['nonmanifold']])
 report['individual']=real
 palms=[]
 for i,(zone,p,H,typ,u,w)in enumerate(plants['palms']):
    key0='R193/GARDEN/'+zone+'/palm'+str(i)+'干与托叶'
    o=by[key0];coord=xyz(o)
    palms.append([key0,abs(surf.hit(*p[:2],p[2]+.17)[0]-p[2]),float(coord[:,2].min()-p[2])])
 report['palms']=palms
 note('trees',len(roots),report['point_failures'],real)
 # Query the actual proposed surface, the original road and the real exterior steps.
 local=rec('场地分区.json');coverage={}
 for site in local:
    o=next(o for o in s.objects if o.name==site['title'])
    raw=xyz(o);m=o.data
    centers=np.empty((len(m.polygons),3),'f');m.polygons.foreach_get('center',centers.ravel())
    normals=np.empty_like(centers);m.polygons.foreach_get('normal',normals.ravel())
    tops=centers[normals[:,2]>.88];fail=[];worst=0.
    for x,y,z in tops[::max(1,len(tops)//225)]:
        h=surf.hit(float(x),float(y),float(z)+.00001,float(z)-.12,only=['soil'])
        gap=float(z-h[0]);worst=max(worst,gap)
        if not -.001<=gap<=.03:fail.append([float(x),float(y),float(z),gap])
    coverage[o.name]=dict(count=len(tops[::max(1,len(tops)//225)]),max_lift=worst,fail=len(fail),sample=fail[:3])
 report['paving']=coverage;note('paving',len(coverage),sum(v['fail']for v in coverage.values()))
 # Same nine original paths, sampled from the saved hotkeys rather than the design curves.
 import ast,base64,zlib
 code=bpy.data.texts['中央草坪巡览.py'].as_string()
 paths=json.loads(zlib.decompress(base64.b85decode(ast.literal_eval(next(l[5:]for l in code.splitlines()if l.startswith('PACK='))))))
 log0=[];side=[.47,.46,.44,.53,.4,.43,.39,.39,.35]
 for j,road in enumerate(paths):
    v=np.array(road['pts']);t=np.gradient(v[:,:2],axis=0);t/=np.maximum(1.e-7,np.linalg.norm(t,axis=1)[:,None]);r=np.c_[t[:,1],-t[:,0]]
    traces=[]
    for u in [0.,-side[j],side[j]]:
        err=[];fg=ss=0
        for p,x0 in zip(v,u*r):
            zz,kind,ob,idx,slot=surf.hit(*(p[:2]+x0),p[2]+1.0,p[2]-.8)
            if kind=='missing':fg+=1
            elif kind=='soil':ss+=1
            err.append(abs(zz-p[2]))
        traces.append(dict(side=u,n=len(err),miss=fg,soil=ss,max_offset=max(err)))
    log0.append(dict(name=road['title'],samples=traces))
 report['routes']=log0
 for c in s.collection.children:
    if c.get('r19_borrow'):c.hide_viewport=False;c.hide_render=False
 s.view_layers[0].update()
 clear(s,paths,report)
 report['note']='按原场景位置读取，非实测。路线仅核查已记录中心和两侧，中心前进方向另查腰部和眼高静态构件。植被实例的全部枝梢及任意漫游未覆盖。'
 log('主审回读.json',report)
 note('final audit',report['sha'],report['control_points'],report['max_shift'])
if __name__=='__main__':audit()
