"""Public hardware built once in world metres. Lamps use a native active-scene variable.
Surveyed component positions are not implied by this display library.
"""
import bpy,sys,math,hashlib
from pathlib import Path
from math import cos,sin,pi,tau
import numpy as np
from mathutils import Vector,Matrix
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project17 import *
from seat17 import TD,LEGEND,LIGHT_TYPES
sys.path[:0]=[str(R16),str(R16/'随包工具'),str(R16/'生活细节')]
from prop_mesh162 import Mesh,material
from prop_assets162 import make
from lamps162 import pole
from metrics17 import mem
CLOCK='照明 · 00 时段';BANK='照明 · 园路与校道';CONTAINER='R17 · 校道灯具与生活细节';BASEID='R17/AMENITY/'
ASSET=TD/'公共物件与灯组.blend'
def switches(s):
    for k,value,t,doc in [(CLOCK,0,2,'0 日间，1 傍晚，2 夜间。符合同一校区显示规则。'),(BANK,1,1,'园路灯位分组开关，日间自动熄灯。')]:
        if k not in s:s[k]=value
        s.id_properties_ui(k).update(min=0,max=t,default=value,description=doc)
def drive(target,attr,evening,late):
    f=target.driver_add(attr);d=f.driver;d.type='SCRIPTED'
    for name,p,default in [('p',CLOCK,0),('on',BANK,1)]:
        v=d.variables.new();v.name=name;v.type='CONTEXT_PROP'
        q=v.targets[0];q.context_property='ACTIVE_SCENE';q.data_path='["'+p+'"]'
        q.use_fallback_value=True;q.fallback_value=default
    d.expression=f'on*(0.0 if p<0.5 else ({evening:.4f} if p<1.5 else {late:.4f}))'
def light_material(kind,mode):
    name='南校园 · 漫射罩/灯珠 · '+kind+' · '+str(mode)
    m=bpy.data.materials.get(name)
    if m:return m
    m=bpy.data.materials.new(name);m.use_nodes=True
    b=next(a for a in m.node_tree.nodes if a.type=='BSDF_PRINCIPLED')
    m.diffuse_color=(.63,.624,.563,1.)
    b.inputs['Base Color'].default_value=m.diffuse_color;b.inputs['Roughness'].default_value=.39
    b.inputs['Emission Color'].default_value=(*((1.,.79,.60)if kind=='street'else (1.,.685,.414)),1.)
    energy={'lantern':4.2,'street':9.6,'globe':2.7,'slim':7.55}[kind]
    drive(b.inputs['Emission Strength'],'default_value',energy if mode>0 else 0,energy*.68 if mode==2 else 0)
    return m
def street_standard(typ,mode):
    if typ=='lantern':
        m=pole([material('granite'),material('brown'),material('green'),light_material('lantern',mode),light_material('lantern',mode)],0)
        m.name='历史片园灯 · 八角金属帽与收分灯杆'
        return m,(0.,0.,2.858)
    g=Mesh()
    old=typ=='globe';base='green' if old else 'black'
    mast=3.51 if old else 5.61
    g.lathe([(-.047,.143),(.025,.15),(.031,.142),(.042,.096)],'stone_edge',sides=24,wear=.12)
    g.lathe([(.032,.113),(.046,.118),(.053,.11),(.065,.095),(.09,.085),(.31,.074),(.35,.075),(.36,.081),(.376,.079),(.395,.065),(.42,.062),(mast-.10,.041),(mast,.043)],base,sides=24,wear=.16)
    for t in [pi/4,3*pi/4,5*pi/4,7*pi/4]:
        g.lathe([(.04,.009),(.056,.009),(.061,.007)],'screw',(.099*cos(t),.099*sin(t),0.),6,.18)
    g.box((-.065,.0,.572),(.021,.068,.225),base,.009,.16,corners=5)
    for z in [.478,.664]:g.lathe([(-.006,.004),(.004,.004)],'screw',(-.076,0.,z),8,.42,rotation=Matrix.Rotation(-pi/2,3,'Y'))
    if old:
        locations=[(0.,0.,3.51)]
        g.lathe([(2.78,.063),(2.82,.087),(2.86,.087),(2.90,.067),(3.05,.061),(3.19,.049)],'green',sides=24,wear=.16)
        for i in range(4):
            d=(i+.5)*pi/2
            pts=[(.052,2.884),(.164,2.913),(.235,2.968),(.274,3.058),(.284,3.163)]
            g.tube([(cos(d)*x,sin(d)*x,z)for x,z in pts],[.031,.028,.028,.028,.026],'green',16,.21)
            locations.append((cos(d)*.284,sin(d)*.284,3.163))
        for j,(x,y,z)in enumerate(locations):
            radius=.171 if j else .206
            g.lathe([(-.045,.028),(-.031,.046),(.007,.081),(.013,.085),(.021,.08)],'black',(x,y,z),24,.24)
            g.lathe([(radius*(1.+sin(q)),max(.001,radius*cos(q)))for q in np.linspace(-pi*.38,pi*.50,17)],'label',(x,y,z),32,.0)
        contact=(0.,0.,2.731)
    else:
        g.lathe([(5.539,.047),(5.569,.051),(5.581,.049),(5.625,.045),(5.640,.001)],base,sides=28,wear=.15)
        g.tube([(.0,.0,5.391),(.281,.0,5.499),(.589,.0,5.57),(.894,.0,5.62),(1.063,.0,5.625)],
           [.038,.036,.033,.031,.031],base,20,.13)
        g.box((1.215,.0,5.627),(.659,.219,.082),base,.033,.15,corners=5)
        g.box((1.270,.0,5.583),(.493,.192,.019),'black',.008,.11,corners=4)
        g.box((1.273,.0,5.571),(.443,.157,.012),'label',.005,0.,corners=4)
        for i in range(7):
            x=1.033+.067*i
            g.box((x,0.,5.672),(.018,.177,.017),base,.006,.14,corners=4)
        for j in [-1,1]:g.box((.968,j*.101,5.611),(.015,.024,.035),'screw',.006,.3)
        contact=(1.257,0.,5.547)
    o=g.object('校道灯头 · '+typ);data=o.data
    mi=material('label')
    for j,k in enumerate(data.materials):
        if k==mi:data.materials[j]=light_material(typ,mode)
    data.name='校道标准件 · '+LEGEND[typ]
    bpy.data.objects.remove(o,do_unlink=True)
    return data,contact
def lum(kind,mode):
    k=f'R17 / {kind} / 配光 {mode}'
    if d:=bpy.data.lights.get(k):return d
    d=bpy.data.lights.new(k,'SPOT')
    d.color=(1.,.807,.646) if kind=='street' else(1.,.714,.463)
    d.spot_size=math.radians(112. if kind=='street' else 141.)
    d.spot_blend=.77;d.shadow_soft_size=.14 if kind=='lantern' else .199
    nominal=133. if kind=='street' else 66. if kind=='globe' else 52.
    drive(d,'energy',nominal if mode>0 else 0,nominal*.69 if mode==2 else 0)
    d.use_custom_distance=True;d.cutoff_distance=25. if kind=='street'else 15.
    return d
def finish(o,row,code):
    o['component_id']=BASEID+code;o['entity_id']='SYSU-SC-DISPLAY-SITE-'+row['district']
    o['role']=row['kind'];o['geometry_revision']='R17-SITE-LIGHT-01'
    o['source_record_id']=' / '.join(row['source'])
    o['support_component']=row['support'];o['evidence_state']='inferred'
    o['nearest_part']=row['near'];o.rotation_euler[2]=row['yaw']
    o['designation']=row['name']
    o['support_contacts']=json.dumps([row['contact_local'],row['ground_z']])
    o['clearance_to_tree_estimate']=float(row['tree_distance'] or -1)
def assembly(scene,records):
    from views17 import KEYS
    root=bpy.data.collections.new(CONTAINER);scene.collection.children.link(root);groups={}
    meshes={};corners={}
    for group,label in KEYS.items():
        col=bpy.data.collections.new('R17 · '+label+' · 照明与小物')
        root.children.link(col);groups[group]=col
    for row in records:
        kind=row['kind'];key=row['id'];col=groups[row['district']]
        x,y,z=row['position'];text=LEGEND[kind]+' · '+row['name']+' '+key[-8:]
        if kind in LIGHT_TYPES:
            prob=int(hashlib.sha256(key.encode()).hexdigest()[-4:],16)
            mode=2 if row['late'] else 1 if prob%6 else 0
            tag=(kind,mode)
            if tag not in meshes:meshes[tag]=street_standard(kind,mode)
            data,point=meshes[tag];o=bpy.data.objects.new(text,data)
            o.location=(x,y,z)
            finish(o,row,key);col.objects.link(o)
            ll=bpy.data.objects.new('配光 · '+key,lum(kind,mode))
            ll.location=o.location+Matrix.Rotation(row['yaw'],3,'Z')@Vector(point)
            finish(ll,row,key+'/LIGHT');col.objects.link(ll)
            ll['role']='r17_area_lamp';ll['active_mode']=mode;ll['source_emitter']=BASEID+key
            ll.rotation_euler[1]=-.11 if kind=='street'else 0.
        else:
            body=make(row);gx,gy=row['inclination']
            body.vertices=[(u,v,w+(gx*u+gy*v)*max(0,1.-max(w,0.)/.14)) for u,v,w in body.vertices]
            o=body.object(text);o.location=(x,y,z-.0025)
            finish(o,row,key);col.objects.link(o)
    root['proposed_placements']=len(records)
    return root
def review_clock(scene,restore=True):
    lamps=[o for o in scene.objects if o.type=='LIGHT'and o.get('role')=='r17_area_lamp']
    initial=int(scene.get(CLOCK,0));mode=scene.get(BANK,1)
    settings=[];expected=Counter(int(x['active_mode'])for x in lamps)
    for ph,enabled in [(0,1),(1,1),(2,1),(2,0)]:
        scene[CLOCK]=ph;scene[BANK]=enabled;scene.update_tag();scene.frame_set(scene.frame_current)
        scene.view_layers[0].update()
        watts=[float(o.data.energy)for o in lamps]
        target=expected[1]+expected[2] if ph==1 else expected[2] if ph==2 and enabled else 0
        cover=sum(1 for x in watts if x>.01)
        signs=[]
        for mat in bpy.data.materials:
            if not mat.name.startswith('南校园 · 漫射罩/灯珠'):continue
            node=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
            signs.append(float(node.inputs['Emission Strength'].default_value))
        emission_count=sum(x>.001 for x in signs)
        settings.append(dict(phase=ph,active=enabled,on=cover,expected_on=target,peak=max(watts,default=0.),emissive_variants=emission_count,
              passed=cover==target and (emission_count>0 if target else not emission_count)))
    if restore:
        scene[CLOCK]=initial;scene[BANK]=mode;scene.update_tag();scene.frame_set(scene.frame_current);scene.view_layers[0].update()
    return dict(count=len(lamps),checks=settings,passed=bool(lamps) and all(k['passed']for k in settings))
def receipt(scene,records):
    objects={cid(o):o for o in scene.objects if cid(o).startswith(BASEID)}
    err=[];foot=[];missing=[]
    for row in records:
        key=BASEID+row['id']
        if key not in objects:missing.append(key);continue
        ob=objects[key];delta=Vector(ob.matrix_world.translation)-Vector(row['position']);err.append(delta.length)
        # Cast from beneath the closed foot. A broad plate may have no vertex near its bearing centre.
        for (u,w),z in zip(row['contact_local'],row['ground_z']):
            ok,local,_,_=ob.ray_cast((u,w,-.20),(0.,0.,1.),distance=.50)
            if not ok:missing.append((key,'no toe',u,w));continue
            foot.append([key,float((ob.matrix_world@local).z-z)])
    issues=[f for f in foot if f[1]>.015 or f[1]<-.089]
    return dict(passed=not missing and not issues and max(err)<.003,count=len(records),max_shift_m=max(err),missing=missing,
        contacts=len(foot),contact_errors=issues,shoe_to_grade=[min(x[1]for x in foot),max(x[1]for x in foot)])
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene;switches(scene)
    rows=read(TD/'现场落位.json')['objects'];group=assembly(scene,rows)
    scene.view_layers[0].update();scene.name='R17 · 校园园灯和活动设施';scene.unit_settings.system='METRIC'
    print('public ready',len(group.all_objects),mem(),flush=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ASSET),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(ASSET),load_ui=False,use_scripts=False)
    s=bpy.context.scene;clock=review_clock(s);report=receipt(s,rows)
    write(TD/'公共物件回读.json',dict(passed=clock['passed']and report['passed'],sha=digest(ASSET),geometry=report,daylight=clock))
    print('clock',clock,'feet',report['passed'],report['contacts'],report['missing'][:4],report['contact_errors'][:10],flush=True)
    assert report['passed'] and clock['passed']
if __name__=='__main__':build()
