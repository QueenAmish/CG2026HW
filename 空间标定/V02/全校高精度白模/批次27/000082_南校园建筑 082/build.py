"""Rebuild the early Bradley House in the common metric campus scene. Blender -b -t 2 -P build.py."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from position import *
import cad,walls324,joinery,roof324,living,stair324,views,finishes,bpy
def registry():
    routes=[]
    def add(room,key,path,w=.225):
        routes.append(dict(id=key,level=room[:2]if room.startswith('L')else'L1',room_id=room,points=[xyz(*v)for v in path],clearance_m=w))
    add('L1-P','forecourt_to_porch',[(0,-5.447,-.147),(0,-5.048,0),(0,-4.335,0),(0,-3.842,0)],.314)
    add('L1-F','porch_to_entrance',[(0,-3.842,0),(0,-2.943,0),(0,-2.123,0),(0,-1.076,0),(0,1.144,0)],.31)
    for j,z in enumerate([0.,F2],1):
        t='L%d-'%j
        for side,q in [(-1,'W'),(1,'E')]:
            add(t+q,t+'side_'+q,[(0,1.144,z),(0.,-1.074,z),(side*1.811,-1.074,z),(side*2.895,-1.074,z)])
        add(t+'R',t+'rear_room',[(0.,1.144,z),(-3.171,1.144,z),(-3.171,1.857,z),(-3.171,2.712,z)])
        add(t+'B',t+'wash',[(0.,1.144,z),(-.588,1.144,z),(-.588,2.023,z),(-.588,3.044,z)])
    add('W1-K','four_west_risers',[(0,1.144,0)]+stair324.wing_route(),.216)
    add('W1-U','internal_to_wash',stair324.wing_route()[-1:]+[(SERVICE,.883,UP),(SERVICE,1.931,UP),(SERVICE,3.197,UP)],.204)
    add('W1-U','uphill_door',[(SERVICE,5.431,UP-.151),(SERVICE,5.097,UP),(SERVICE,4.672,UP),(SERVICE,4.19,UP),(SERVICE,3.197,UP)],.24)
    add('L2-F','return_to_upper',[(0.,1.144,0.),(1.615,1.144,0.)]+stair324.east_route(),.239)
    add('L2-P','gallery',[(.0,1.144,F2),(.0,-1.32,F2),(.0,-2.938,F2),(.0,-3.661,F2),(4.775,-3.661,F2)],.204)
    records=[]
    for key,(name,use)in living.NAMES.items():
        fix=[k for k,o in cad.items.items()if o.get('room_id')==key]
        assert len(fix)>0 and any(v['room_id']==key for v in routes)
        records.append(dict(id=key,level=key[:2]if key.startswith('L')else'L1',name=name,use=use,state='inferred',
            fixture_ids=fix,source_ids=['DESIGN','SYS'],display_floor_z_m=FLOOR+(UP if key.startswith('W')else F2 if key.startswith('L2')else 0)))
    assert all(o.get('room_id')in living.NAMES for o in cad.items.values()if o['role']in ('furniture','equipment'))
    checks=[]
    for j,path in enumerate(cad.ground['rim']):
        x,y,z,u,v,w=path[len(path)//2]
        if j in (0,6):continue
        checks.append(dict(id='toe.%02d'%j,xyz=xyz(x*.32+u*.68,y*.32+v*.68,z*.32+w*.68+.012)))
    for key,x,y,z in [('south',0.,-5.432,-.147),('north',SERVICE,5.44,UP-.151),('landing',0,-4.88,0),('wing_top',SERVICE,4.861,UP)]:
        checks.append(dict(id='entry.'+key,xyz=xyz(x,y,z)))
    return dict(**ID,display_revision=REV,display_name='324 白德理屋 · 教师住宅历史复原',building_number=324,original_number=53,
        scene=cad.scene.name,collection='Campus_Model',source_era='约 1927 年早期住宅',coordinates=C['coordinates'],origin=xyz(0.,0.,0.),angle_ccw=math.degrees(ALPHA),
        levels=[dict(id='L1',floor_z_m=FLOOR,state='inferred',west_annex_floor_m=FLOOR+UP),dict(id='L2',floor_z_m=FLOOR+F2,state='inferred')],
        rooms=records,paths=routes,site_contacts=checks,control_points=cad.mark,ground_sha256=SURFACE,neighbours=cad.genuine,
        outline='建筑台阶与檐线.geojson',frozen_plan=C['frozen_plan'],historical_reference='evidence.json',public_approach='contacts_R172.json',
        placement_revision=load('contacts_R172.json')['display_revision'],placement_sha256=load('contacts_R172.json')['placement_sha256'],
        assembly=dict(file='scene.blend',groups=[cad.OUT,cad.IN],transform='identity'),state='历史形态推定。室内布局、床数、附翼进深和朝向未实测。')
def save(name):
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/name),compress=True,check_existing=False)
def main():
    s=cad.new_scene()
    walls324.build();joinery.rooms();roof324.build();stair324.build();living.build()
    cad.clear_neighbour();write('model.json',registry())
    import joints324
    joints324.export()
    s['source_public_sha256']=SURFACE;s['building']='324 Bradley House';s['evidence']='evidence.json'
    views.settings(s,8,False)
    views.seteye(s,'Bradley_1927',(-14.35,-26.47,6.27),(-2.66,0.,3.576),39,size=(1450,954))
    views.lights(s,True,False)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            v=area.spaces.active;v.overlay.show_overlays=False
            v.shading.type='SOLID';v.shading.color_type='MATERIAL';v.shading.show_cavity=True;v.shading.cavity_type='BOTH'
            v.region_3d.view_perspective='CAMERA'
    save('model.blend')
    bpy.ops.wm.open_mainfile(filepath=str(HERE/'model.blend'),load_ui=False)
    s=bpy.context.scene
    views.remove_lights_and_camera(s)
    ref=bpy.data.collections['R171_original_context']
    for o in list(ref.all_objects):bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.collections.remove(ref,do_unlink=True)
    pack=bpy.data.collections['Campus_Model']
    for section in list(pack.children):s.collection.children.link(section);pack.children.unlink(section)
    bpy.data.collections.remove(pack,do_unlink=True)
    bpy.data.orphans_purge(do_recursive=True)
    for m in bpy.data.materials:
        if m.name.startswith('082 · '):finishes.install(m,m.name[6:],True)
    s.name='R172_House324'
    from mathutils import Vector
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            v=a.spaces.active.region_3d;v.view_perspective='PERSP';v.view_distance=26.
            v.view_location=xyz(-2.66,0.,3.576)
            v.view_rotation=(Vector(v.view_location)-Vector(xyz(-14.35,-26.47,6.27))).to_track_quat('-Z','Y')
    assert sorted(bpy.data.collections.keys())==[cad.IN,cad.OUT]and not bpy.data.libraries
    assert all(o.type=='MESH'for o in s.objects)
    save('scene.blend')
    print('324',len(s.objects),'components',len(bpy.data.materials),'materials')
if __name__=='__main__':main()

