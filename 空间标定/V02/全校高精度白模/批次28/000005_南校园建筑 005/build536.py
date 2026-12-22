"""Assemble this site's five documented levels at native scale. No post-construction scene transform."""
from pathlib import Path
import sys,os
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
for key in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:os.environ[key]='1'
from align536 import *
import bpy,stage536 as site,kit536 as K,lens536 as lens,surface536 as shader
import openings536 as op,flights536 as stair,roofs536 as roofs,plan536 as plan,sweep536
from mathutils import Vector
def cabinet(s):
    rooms=[]
    for key,room in plan.rooms.items():
        fixtures=[n for n,o in K.items.items()if o.get('room_id')==key]
        assert fixtures,key
        rooms.append(dict(**room,fixture_ids=fixtures))
    assert all(k.get('room_id')in plan.rooms for k in K.items.values() if k['role']in ('equipment','furniture'))
    routes=[]
    def trace(key,target,points,w=.222):
        routes.append(dict(id=key,level=target.split('-')[0],room_id=target,clearance_m=w,points=[xyz(*q)for q in points]))
    contacts=[]
    for name,d in ENTRIES.items():
        toe=d['axis'];runs=[d['wall']]+[d['apron']+i*(toe-d['apron'])/(d['n']-1)for i in range(d['n'])]
        pts=[(*loc(name,0.,(v+u)/2),tile['top'])for v,u,tile in zip(runs,runs[1:],site.survey['steps'][name])][::-1]
        contacts.append(dict(id='first.'+name,xyz=xyz(*pts[0])))
        contacts.append(dict(id='door.'+name,xyz=xyz(*loc(name,0.,d['wall']-.157),d['z'])))
        pts.extend([(*loc(name,0.,d['wall']-.157),d['z']),(*loc(name,0.,d['wall']-.909),d['z'])])
        if name=='north':
            inside=pts[-1]
            trace('northern.landing','L1-H',pts+[(-2.447,7.291,NORTH),(-2.447,6.565,NORTH)]+stair.stair_path(-2.447,6.417,4.527,NORTH,FLOOR,7)+[
                (-2.447,4.355,FLOOR),(-2.447,.0,FLOOR),(0.,.0,FLOOR)],.261)
            trace('north.lower','B1-H',[inside,(0.,6.584,NORTH)]+stair.stair_path(0.,6.417,2.841,NORTH,B1,14)+[
                (0.,2.709,B1),(0.,0.,B1)],.256)
        else:trace(name+'.door','L1-H',pts+[(0.,.0,FLOOR)],.271)
    for n in range(3):
        trace('southern.window.'+str(n),['L2-H','L3-H','ATT-H'][n],stair.opening_return(n),.245)
    for room,(x,y,sn)in plan.front.items():
        z=LEVELS[room.split('-')[0]]
        trace('access.'+room,room,[(0.,0.,z),(x,0.,z),(x,y-sn*.574,z),(x,y+sn*.531,z),(x,y+sn*1.163,z)],.207)
    for j,edge in enumerate(site.survey['toes']):
        for t in (.026,.289,.707,.966):
            x,y,z,u,v,h=edge[round((len(edge)-1)*t)]
            contacts.append(dict(id='edge.%d.%s'%(j,t),xyz=xyz(.327*x+.673*u,.327*y+.673*v,.327*z+.673*h+.013)))
    assert all(r['id']in {v['room_id']for v in routes}for r in rooms)
    return dict(**ID,display_revision=REV,scene=s.name,collection='Campus_Model',name='536 史达理堂 / 陆达理堂',building_number=536,
        coordinates=C['coordinates'],origin=[OX,OY,0.],angle_ccw=math.degrees(ALPHA),levels=[dict(id=k,floor_z_m=z,state='inferred')for k,z in LEVELS.items()],
        rooms=rooms,paths=routes,site_contacts=contacts,control_points=K.mark,openings=op.cuts,original_number=52,
        building_ground='R17场地基准.json',ground_sha256=SURFACE,placement_sha256=sha(HERE/'contacts_R172.json'),
        approved_input=C['frozen_plan'],display_footprint='建筑与入口外廓.geojson',interior_grade_clip='地下层墙芯裁地.geojson',
        adjacent='西邻接边.json',assembly=dict(file='scene.blend',groups=[K.OUT,K.IN],transform='identity'),
        timeline='物理学院教学时期。半地下、三层、阁层和三入口有资料。光学教具与分室设计为推定。')
def save(file):
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/file),compress=True,check_existing=False)
def build():
    s=site.setup()
    for key,fn in [('wall bases and steps',site.site_edges),('floors',site.floors),('faces',op.make),('returns',stair.build),('roof',roofs.make),('rooms',plan.build)]:
        fn();print(key,len(K.items),sum(len(o.data.vertices)for o in K.items.values()),flush=True)
    sweep536.export();write('model.json',cabinet(s))
    lens.settings(s,6,False)
    lens.seteye(s,'North court',(22.,64.,30.48),(-.82,.093,25.473),34,size=(1680,969))
    lens.lamp(s,(-35,44,66),(0,0,23),2.498,.104,typ='SUN')
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            space=a.spaces.active;space.overlay.show_overlays=False;space.shading.type='SOLID';space.shading.color_type='MATERIAL'
            space.shading.show_cavity=True;space.shading.cavity_type='BOTH';space.region_3d.view_perspective='CAMERA'
    save('model.blend')
    bpy.ops.wm.open_mainfile(filepath=str(HERE/'model.blend'),load_ui=False)
    s=bpy.context.scene;lens.remove_lights_and_camera(s)
    ref=bpy.data.collections['536_public_reference']
    for obj in list(ref.all_objects):bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.collections.remove(ref,do_unlink=True)
    root=bpy.data.collections['Campus_Model']
    for group in list(root.children):s.collection.children.link(group);root.children.unlink(group)
    bpy.data.collections.remove(root,do_unlink=True);bpy.data.orphans_purge(do_recursive=True)
    for m in bpy.data.materials:
        if m.name.startswith('005 · '):shader.install(m,m.name[6:],True)
    s.name='536_Willard_Straight'
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            v=a.spaces.active.region_3d;v.view_perspective='PERSP';v.view_distance=60.;v.view_location=xyz(0.,0.,25.)
            v.view_rotation=(Vector(v.view_location)-Vector(xyz(16.,63.,31.5))).to_track_quat('-Z','Y')
    assert all(o.type=='MESH'for o in s.objects)and sorted(bpy.data.collections.keys())==[K.IN,K.OUT]
    save('scene.blend')
    print('536 saved',len(s.objects),flush=True)
if __name__=='__main__':build()
