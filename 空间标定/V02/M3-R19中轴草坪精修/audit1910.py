from pathlib import Path
import sys,bpy,numpy as np,collections,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context1910 import *
from base19 import note,key
from probe19 import xyz
import audit199,herb199,crown1910
from mathutils import Vector
from inspect198 import geom
from origin196 import camlog
def compare_geo(scene,restored):
    old=np.load(T10/'original-palms.npz')
    for name in old.files:
        p=xyz(bpy.data.objects[name]);original=old[name]
        if '干与托叶'in name:
            foot=original[:,2]<original[:,2].min()+.65
            assert np.max(abs(p[foot]-original[foot]))<.00001
        restored[name]=original
    cleaned=types.SimpleNamespace(objects=[o for o in scene.objects if not key(o).startswith('R1910/')])
    # Blender skips evaluation for the disabled legacy lamp. Force evaluation on this readback only.
    oldlamp=bpy.data.objects['八棱园灯 · 逸仙路 9482-037']
    assert oldlamp.hide_viewport and oldlamp.hide_render
    try:
        oldlamp.hide_viewport=False;bpy.context.view_layer.update()
        before=read(T10/'geometry-before.json')[oldlamp.name][3]
        delta=float(np.max(abs(np.array(oldlamp.matrix_world)-before)))
        note('retired lamp pose',delta)
        assert delta<1e-6
        v=geom(cleaned,restored)
        keep10('原有几何核查',dict(old_lamp_delta=delta,original_meshes=len(cleaned.objects),digest=v,expected=read8('几何指纹回验')['expected']))
        return v
    finally:
        oldlamp.hide_viewport=True;bpy.context.view_layer.update()
import types
def inspect_scene(s):
    assert s['source199']==sha(M9)==s199
    assert get10('公开路径整理')['output']==sha(M10)
    assert not bpy.data.libraries
    assert not any(i.source=='FILE'and not i.packed_file for i in bpy.data.images)
    assert not any(Path.home().name.lower() in str(p).lower() and ('UserData' in p or 'Users' in p)for p in bpy.utils.blend_paths(absolute=False))
    for k in ['全区取景.py','校园与入楼巡览.py']:
        assert bpy.data.texts[k].as_string()==(R10/k).read_text('utf8')
    ctr=camlog(s);assert ctr['unique']==108
    lookup={v[0]:v[3]for v in ctr['catalog']}
    assert all(np.max(np.abs(np.subtract(lookup[v[0]],v[3])))<.00001 for v in check9('最终相机核验')['catalog'])
    lg=get10('路灯');o=s.objects[lg['mesh']];x,y,z=lg['foot'];light=s.objects[lg['lamp']]
    assert all(s.objects[n].hide_render for n in lg['hide'])
    assert abs(light.data.energy)<.00001 and light.data.animation_data
    times=[];key1='照明 · 00 时段';key2='照明 · 园路与校道'
    start=(s.get(key1,0),s.get(key2,1));glass=bpy.data.materials[lg['shade']].node_tree.nodes.get('Principled BSDF')
    try:
        for ph,on in [(0,1),(1,1),(2,1),(2,0)]:
            s[key1]=ph;s[key2]=on;s.update_tag();s.frame_set(s.frame_current);s.view_layers[0].update()
            times.append([ph,on,float(light.data.energy),glass.inputs['Emission Strength'].default_value])
    finally:
        s[key1],s[key2]=start;s.update_tag();s.frame_set(s.frame_current);s.view_layers[0].update()
    keep10('灯光分时',times)
    note('times',times)
    assert not crown1910.collision(s)
    h,obs=herb199.index(s)
    station=audit199.route_tree()
    r=station.find((x,y,0))[2]-.217
    samples=[]
    for t in np.arange(24)*np.pi/12:
        a=x+.203*np.cos(t);b=y+.203*np.sin(t);q=h.hit(a,b,z+.19,z-.21)
        assert q[1]=='soil'and -.108<q[0]-z<.046,q
        samples.append(q[0]-z)
    note('lamp support',r,min(samples),max(samples))
    group=get10('草层');total=0;logs=[]
    for k,info in group['sites'].items():
        host=s.objects[info['name']];v=xyz(host);n=len(v);total+=n
        assert n==info['count']
        r0=np.empty(n,'f');host.data.attributes['r199_radius'].data.foreach_get('value',r0)
        bad=[];diff=[];clear=[]
        for i,(a,b,t)in enumerate(v):
            h0=herb199.ground(h,(a,b),t)
            if h0 is None or herb199.blockers(obs,a,b,t):bad.append(i);continue
            diff.append(abs(t-h0));clear.append(station.find((a,b,0))[2]-float(r0[i]))
        logs.append(dict(name=k,count=n,miss=bad,min_clearance=min(clear),max_offset=max(diff)))
    shoots=[]
    for name,(parent,n) in get10('横枝附生').items():
        tree=crown1910.bvh(s.objects[parent],bpy.context.evaluated_depsgraph_get())
        v=xyz(s.objects[name]);assert len(v)==n
        gap=max(tree.find_nearest(Vector(p))[3]for p in v)
        shoots.append(dict(tree=parent,count=n,peak=gap))
    note('new',total,'worst',min(a['min_clearance']for a in logs),sum(len(q['miss'])for q in logs),'shoots',max(a['peak']for a in shoots))
    keep10('保存版新增构件',dict(sha=sha(M10),base=s199,lamp=dict(offsets=samples,clearance=r,day=light.data.energy),palms=0,herb=logs,shoots=shoots,images=len(bpy.data.images),cameras=ctr['unique']))
def verify(s):
    inspect_scene(s)
    audit199.geom=compare_geo
    audit199.save9=keep10;audit199.M9=M10
    audit199.verify(s)
