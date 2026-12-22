"""旧二教实图复核 R2 · Blender 5.2 -b -t 2 --disable-autoexec -P build.py."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from position import *
import bpy,cad,structures,openings,roof,lecture,systems,views,finishes
def registry():
    paths=[];contacts=[]
    def route(name,local,r=.301):
        paths.append(dict(id=name,level='L1',clearance_m=r,points=[xyz(*p)for p in local]))
    def flat(name,pts,r=.301):
        route(name,[(x,y,0.)for x,y in pts],r)
    def contact(key,x,y,z):contacts.append(dict(id=key,xyz=xyz(x,y,z)))
    routes=load('contacts_R172.json')
    for entry in routes['paths']:
        tag=entry['id']
        pts=[tuple(inv(*step['center_xyz']))for step in entry['flight']]
        if tag in STAIRS:
            sign=1 if tag=='E'else -1
            mid=STAIRS[tag]['door']
            pts.extend([(sign*X,mid,.0),(sign*8.015,mid,.0),(sign*7.875,.752,.0)])
        else:
            sign=1 if tag=='S-E'else -1
            pts.extend([(sign*1.176,CROSS,.0),(0.,CROSS,.0),(0.,-YS,.0),(0.,-9.87,.0),(0.,-8.235,.0)])
        route('road_landing.'+tag,pts,.294)
        for step in entry['flight']:
            c=inv(*step['center_xyz'])
            for i,p in enumerate(step['front_edge_xyz']):
                a,b,z=inv(*p)
                contact(step['source_component']+'.'+str(i),.73*a+.27*c[0],.73*b+.27*c[1],c[2])
        contact('threshold.'+tag,*inv(*entry['threshold_xyz']))
    for side,rows in cad.ground['toes'].items():
        for p,index in enumerate([2,len(rows)//2,len(rows)-3]):
            a,b=rows[index];u,v=rows[index+1]
            contact('skirt.'+side+'.'+str(p),*[.075*(a[i]+u[i])+.425*(b[i]+v[i])+(.016 if i==2 else 0) for i in range(3)])
    flat('west_to_east_cross', [(-7.875,.752),(-PASS_Y,.752),(0,.752),(PASS_Y,.752),(7.875,.752)],.345)
    for i in [-1,1]:
        side='W' if i==-1 else 'E'
        x=i*PASS_Y
        flat('aisle.'+side,[(0,-8.235),(x,-8.235),(x,-6.671),(x,.752),(x,5.827),(x,6.633)],.351)
        flat('side.'+side,[(0,-8.235),(i*7.663,-8.235),(i*7.663,.752),(i*7.663,6.652),(x,6.653)],.301)
        route('stage.'+side,[(x,6.633,0),(x,6.823,0),(x,7.121,.15),(x,7.525,.3),(x,8.674,.30)],.262)
    route('behind_lectern',[(-PASS_Y,8.674,.3),(0.,8.634,.3),(2.212,8.634,.3),(PASS_Y,8.674,.3)],.281)
    flat('front_cross', [(-PASS_Y,6.609),(0.,6.609),(PASS_Y,6.609)],.301)
    return dict(**ID,display_revision=REV,name='南校园旧第二教学楼（北侧单厅实图复核）',aliases=['旧二教','第二教学楼（旧址）'],
        current_use=None,building_number=None,cad_labels=['336','1956','B'],scene=cad.scene.name,collection='Campus_Model',coords=C['coordinates'],
        local_origin_world_xyz=[OX,OY,FLOOR],local_x_vector=[CS,SN,0],evidence='evidence.json',visible_datum='EGM2008 display',
        frozen_geometry={'outline':C['frozen_plan'],'area_m2':C['frozen_plan_area_m2'],'roof_z':C['display_roof_z_m']},
        adopted={'wall_xy_m':[2*X,2*Y],'south_offset_m':S_EXT,'south_length_m':S_LENGTH*2,'gross_area_m2':4*X*Y+S_LENGTH*2*S_EXT,
            'roof_nominal_span_m':[2*EW,2*NS],'roof_ridge_axis':'local N–S','wall_thickness_m':T,'state':'inferred',
            'independent_design':'R2 · 2021 施工底图位置校正','terrain_edit':'none','cut_m3':0.,'fill_m3':0.},
        levels=[dict(id='L1',floor_z_m=FLOOR,state='inferred',height_note='单厅，0.30 m 讲台配两处 0.15 m 半阶。')],
        rooms=[dict(id=cad.ROOM,level='L1',name='旧二教电教大课室',use='lecture',state='documented',layout_state='inferred',source_ids=['R07','FIELD11','CAD21'],
            text='重做东西双入口、贯通横道与南廊侧出，不穿入336。',fixture_ids=cad.furniture_ids,clear_plan_m=[2*A,2*B],
            openings=['surround.W','surround.E','surround.S'],expected_occupancy_state='unknown',modelled_seats=240,seat_count_state='inferred')],
        control_points=cad.mark,paths=paths,site_contacts=contacts,role_counts=dict(cad.Counter(obj['role']for obj in cad.items.values())),instances=len(cad.items),surface_sha256=SURFACE,
        seating=dict(row_y=ROWS,banks_by_row={str(j):row_banks(j)for j in range(1,13)},center_pitch=STEP_Y,aisles=[-PASS_Y,PASS_Y],facing='local north'),
        public_approach='contacts_R172.json',footprint_v01='原位有效占地.geojson',adhesion_notes='墙脚顶部沿公共面抬16 mm，门阶与着地板底部沿原三角面嵌入。两路东西侧门和两条南廊短径。',
        scene_library=dict(file='scene.blend',collections=[cad.OUT,cad.IN],transform='identity',optional_sign='050.entry.letters',sign_visible=False),
        source_neighbour=cad.genuine,no_quantified_survey='控制点与脚点误差仅指保存网格工程一致性。')

def persist(name):
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/name),compress=True,check_existing=False)
def build():
    scene=cad.new_scene()
    structures.bearing();openings.all_openings();roof.all_roof()
    lecture.hall();systems.services()
    cad.clear_neighbour()
    sign=cad.items['entry.letters']
    # Blender does not evaluate the matrix of a globally hidden optional sign after reopening.
    # Store that one symbol in V01 coordinates, with an identity object matrix in both saved editions.
    from mathutils import Matrix
    bpy.context.view_layer.update()
    sign.data.transform(sign.matrix_world);sign.matrix_world=Matrix.Identity(4)
    sign['optional_historical_caption']=True
    sign['note']='第二教学楼为旧名，字型和位置推定。现二教 389 栋另见 000289。'
    for k,o in cad.items.items():
        if k.startswith('chair.'):o['chair_state']='inferred'
    mod=registry()
    assert len([k for k in cad.items if k.startswith('chair.')])==240
    write('model.json',mod)
    scene['plate_id']='000050 · 旧第二教学楼'
    scene['placement_sha256']=load('contacts_R172.json')['placement_sha256']
    scene['surface_sha256']=SURFACE
    views.settings(scene,8,False)
    views.seteye(scene,'Overview',(-27.,-19.,6.74),(-1.,0,3.),35,size=(1300,858))
    views.lights(scene,True,False)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.shading.type='SOLID';space.shading.color_type='MATERIAL'
            space.shading.show_cavity=True;space.shading.cavity_type='BOTH'
            space.overlay.show_overlays=False
            space.region_3d.view_perspective='CAMERA'
    persist('model.blend')
    # Re-read the signed white mesh before material conversion. This also releases the temporary neighbour import handle.
    bpy.ops.wm.open_mainfile(filepath=str(HERE/'model.blend'),load_ui=False)
    scene=bpy.context.scene
    sign=bpy.data.objects['050.entry.letters']
    cad.context=bpy.data.collections['R171_original_context'];cad.root=bpy.data.collections['Campus_Model']
    cad.shelves={t:bpy.data.collections[t]for t in (cad.OUT,cad.IN)}
    cad.materials={m.name[6:]:m for m in bpy.data.materials if m.name.startswith('050 · ')}
    assert set(cad.materials)<=set(finishes.P) and 'brick.0'in cad.materials
    views.remove_lights_and_camera(scene)
    for obj in list(cad.context.objects):bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.collections.remove(cad.context,do_unlink=True)
    for c in cad.shelves.values():
        scene.collection.children.link(c)
        cad.root.children.unlink(c)
    bpy.data.collections.remove(cad.root,do_unlink=True)
    for m,mat in cad.materials.items():
        if m.startswith('source.'):continue
        finishes.install(mat,m,True)
    bpy.data.orphans_purge(do_recursive=True)
    scene.name='R172_Lecture_000050_R2'
    sign.hide_render=True;sign.hide_viewport=True
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            from mathutils import Vector
            r=area.spaces.active.region_3d;r.view_perspective='PERSP'
            r.view_location=xyz(-1,0,3.2);r.view_rotation=(Vector(xyz(-1,0,3.2))-Vector(xyz(-25,-17,8))).to_track_quat('-Z','Y')
            r.view_distance=36
    assert len(bpy.data.collections)==2
    assert len(scene.objects)==len(cad.items)
    assert all(o.type=='MESH'for o in scene.objects)
    assert not bpy.data.libraries
    persist('scene.blend')
    print('Built',len(cad.items),'components,',len(cad.furniture_ids),'room fixtures')
if __name__=='__main__':build()

