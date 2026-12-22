"""Build the surveyed 346 shell, rooms and interior in place and reopen for the scene material conversion."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from position import *
import bpy,cad,fabric,stairs,fenestration,roof346,rooms,views,finishes
def manifest(scene):
    controls=cad.mark[:]
    def station(x,y,z):return xyz(x,y,z)
    approach=[(PORTAL,10.77,-.302),(PORTAL,10.41,-.151),(PORTAL,10.04,0),(PORTAL,9.812,0),(PORTAL,9.141,.008),(PORTAL,8.571,.008),(PORTAL,8.074,0),(PORTAL,7.452,0),(PORTAL,5.617,0)]
    paths=[]
    def route(name,room,path,buffer=.242):
        paths.append(dict(id=name,room_id=room,level=room[:2],points=[xyz(*p)for p in path],clearance_m=buffer))
    def at(z,p):return [(*v,z)for v in p]
    start=approach[-1:]
    route('Yixian_to_lobby','L1-V',approach,.33)
    for key,uv in [('W',[(9.501,5.08),(7.601,5.08),(5.69,5.08)]),('C',[(11.957,5.52),(11.957,3.92),(11.957,2.20)]),
      ('A',[(17.675,5.52),(17.675,3.92),(17.675,2.20)]),('F',[(19.975,5.623),(19.975,1.553),(19.975,.031),(19.975,-1.44),(21.921,-1.44)]),
      ('B',[(26.369,5.62),(26.369,.85),(26.369,.03),(26.369,-1.229),(28.036,-1.229)]),
      ('Q',[(20.95,5.62),(20.95,2.11),(21.392,2.11)]),
      ('H',[(20.443,5.617),(20.443,6.80),(20.443,10.099),(22.77,10.099),(27.52,10.099),(28.54,10.099)])]:
        path=start+at(0.,uv)
        if key=='H':path+=[(29.027,10.099,.158),(29.678,10.099,.158)]
        route('lobby_to_'+key,'L1-'+key,path)
    route('lobby_to_return','L1-S',start+[(27.875,5.614,0.)],.31)
    route('east_return_1_2','L2-S',stairs.route(0),.32)
    for key,uv in [('W',[(10.890,5.343),(8.277,5.08),(7.517,5.08),(5.54,5.08)]),
                   ('C',[(13.18,5.47),(13.18,3.908),(13.18,2.46)]),('A',[(17.73,5.43),(17.73,3.909),(17.73,2.196)]),
                   ('R',[(25.834,5.455),(25.834,4.049),(25.834,2.055)]),('V',[(14.86,5.492),(12.77,6.404)])]:
        route('meeting_to_'+key,'L2-'+key,at(L2,[(29.623,5.632)]+uv))
    route('east_return_2_3','L3-S',[(29.623,5.632,L2)]+stairs.route(1),.32)
    for key,x in [('D',22.325),('E',25.926)]:
        route('upper_core_to_'+key,'L3-'+key,at(L3,[(29.623,5.632),(x,5.441),(x,4.137),(x,2.552)]))
    table=[]
    for key,(name,use,eid)in rooms.NAMES.items():
        ids=[k for k,ob in cad.items.items()if ob.get('room_id')==key]
        assert len(ids)>0 and any(p['room_id']==key for p in paths),key
        table.append(dict(id=key,name=name,level=key[:2],use=use,layout_state='inferred',source_ids=[eid,'DESIGN']if eid!='DESIGN'else ['DESIGN'],
            state='inferred',fixture_ids=ids,**(dict(modelled_seats=42,seat_count_state='inferred')if key=='L1-H'else{})))
    assert all(o.get('room_id')in rooms.NAMES for o in cad.items.values()if o.get('role')in ('furniture','equipment','stage'))
    points=[]
    for j,edge in enumerate(cad.ground['rim']):
        a,b,z,x,y,u=edge[len(edge)//2]
        if j in [7,8]:continue
        points.append(dict(id='toe.'+str(j),xyz=station(.36*a+.64*x,.36*b+.64*y,.36*z+.64*u+.015)))
    for name,x,y,z in [('N.left',8.005,10.79,-.302),('N.middle',PORTAL,10.79,-.302),('N.right',18.33,10.79,-.302),('N.threshold',PORTAL,8.105,0.)]:
        points.append(dict(id=name,xyz=station(x,y,z)))
    return dict(**ID,display_revision=REV,display_name='346 栋通讯楼（首层继续教育办公室）',school_number=346,source_year=1948,
        registered_name=C['name'],scene=scene.name,collection='Campus_Model',levels=[dict(id='L%d'%(i+1),floor_z_m=FLOOR+z,state='inferred')for i,z in enumerate([L1,L2,L3])],
        rooms=table,paths=paths,site_contacts=points,control_points=controls,coordinates=C['coordinates'],angle_local_ccw=math.degrees(ALPHA),
        origin=xyz(0.,0.,0.),unit_m=1,source_public_sha256=SURFACE,neighbours=cad.genuine,roof_era='2021/2024 aerial estimate; separate B2 and B3 spine levels inferred',
        footprint=load('建筑与北阶外廓.geojson')['features'][0],public_access='contacts_R172.json',original_plan=C['frozen_plan'],plate='scene.blend',
        collections=[cad.OUT,cad.IN],assembly_mode='Identity world-metre link; no grade mesh.',occupancy_and_date_limits='CAD 楼号及年代注记。近代继续教育办事用途与历时讲学厅线索并存。格局、房间用途分配和座数均推定。')
def save(file):
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/file),compress=True,check_existing=False)
def main():
    s=cad.new_scene();fabric.shell();fenestration.divisions();stairs.stair();roof346.build();rooms.build();rooms.details()
    cad.clear_neighbour()
    write('model.json',manifest(s))
    s['source_public_sha256']=SURFACE
    s['building']='东北区346通讯楼';s['evidence']='evidence.json'
    views.settings(s,8,False)
    views.seteye(s,'Northwest',(-10.1,26.12,7.89),(12.9,4.21,4.421),30,size=(1432,968))
    views.lights(s,True,False)
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            sp=a.spaces.active;sp.overlay.show_overlays=False
            sp.shading.type='SOLID';sp.shading.color_type='MATERIAL';sp.shading.show_cavity=True;sp.shading.cavity_type='BOTH'
            sp.region_3d.view_perspective='CAMERA'
    save('model.blend')
    bpy.ops.wm.open_mainfile(filepath=str(HERE/'model.blend'),load_ui=False)
    s=bpy.context.scene
    views.remove_lights_and_camera(s)
    ref=bpy.data.collections['R171_original_context']
    for o in list(ref.all_objects):bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.collections.remove(ref,do_unlink=True)
    src=bpy.data.collections['Campus_Model']
    for child in list(src.children):
        s.collection.children.link(child);src.children.unlink(child)
    bpy.data.collections.remove(src,do_unlink=True)
    bpy.data.orphans_purge(do_recursive=True)
    for m in bpy.data.materials:
        if m.name.startswith('045 · '):finishes.install(m,m.name[6:],True)
    s.name='R172_Communications_346'
    from mathutils import Vector
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            sp=a.spaces.active.region_3d
            sp.view_perspective='PERSP';sp.view_distance=38.
            sp.view_location=xyz(12.9,4.21,4.421);sp.view_rotation=(Vector(xyz(12.9,4.21,4.421))-Vector(xyz(-10.1,26.12,7.89))).to_track_quat('-Z','Y')
    assert sorted(bpy.data.collections.keys())==[cad.IN,cad.OUT]and not bpy.data.libraries
    assert all(o.type=='MESH'for o in s.objects)
    save('scene.blend')
    print('346',len(s.objects),'meshes',len(bpy.data.materials),'materials')
if __name__=='__main__':main()

