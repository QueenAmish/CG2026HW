"""Generate the 353 Chunhui white model from the reviewed, V01 registered source dimensions."""
import argparse
import math
from pathlib import Path
import sys
import site

sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(site.getusersitepackages())

import bpy
from mathutils import Matrix, Vector
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points, unary_union

from geometry_353 import Geometry, Project, point_xyz, vector, unit, perp, rect, DOOR, SITE, INF, DORM
from architecture_353 import (Stair, edge_portal, portal_entry, add_lower_shell, level_group, level_plates,
                              residence_shell_and_furnishing, lift_well, high_roof, courtyard_run)
from interiors_353 import dorm_fitout, restaurant
from site_353 import build_site, ground_path, south_return_opening, MAIN_EXTERIOR, EAST_CONTEXT


def ray_boundary(poly, start, direction):
    ray=LineString([start,start+unit(direction)*95]); meet=ray.intersection(poly.exterior)
    pieces=list(meet.geoms) if hasattr(meet,'geoms') else [meet]
    loc=[vector(p.coords[0]) for p in pieces if not p.is_empty and p.geom_type=='Point']
    return min(loc,key=lambda p:np.linalg.norm(p-start))


def transit(core):
    return core.xy(0,-3.37 if core.name=='west' else -3.61)


def connecting_paths(project, cores, court):
    ring=project.forms['high_ring']; corridor=court.buffer(.90,join_style='mitre').exterior
    manually={'west':[(444.9,286.18),(447.12,285.79),(450.65,284.36)],
              'south':[(481.11,261.0),(481.16,264.29),(481.09,266.94),(478.77,269.12),(475.21,271.60)]}
    results={}
    for core in cores:
        if core.name not in manually:continue
        start=core.xy(-2.35 if core.name=='west' else 2.55,-2.545)
        middle=manually[core.name]
        center=nearest_points(Point(middle[-1]),corridor)[1].coords[0]
        results[core.name]=[start,*map(vector,middle),vector(center)]
    return results


def sign_at_south(project,portal):
    collection=project.group('Porticoes_353'); g=Geometry()
    p,u,out=portal['xy'],portal['u'],-portal['in']; z=project.levels['L2']
    path=LineString(project.cad(list(reversed(project.raw['south_portico_pdf'][6:]))))
    distance=path.length*.54
    c=vector(path.interpolate(distance).coords[0])
    left=vector(path.interpolate(distance-.41).coords[0]); right=vector(path.interpolate(distance+.41).coords[0]);u=unit(right-left)
    out=perp(u) if np.dot(perp(u),out)>0 else -perp(u)
    g.prism(path.buffer(.301,cap_style='flat',join_style='mitre').difference(south_return_opening(.80)),z-.465,z+.328,'cream')
    g.prism(path.buffer(.316,cap_style='flat',join_style='mitre').difference(path.buffer(.288,cap_style='flat',join_style='mitre')).difference(south_return_opening(.80)),z-.475,z-.349,'rib')
    g.prism(path.buffer(.177,cap_style='flat',join_style='mitre').difference(south_return_opening(.80)),z+.328,z+.572,'cream')
    project.add('south_chunhui_name_spandrel',g,'trim','Porticoes_353',source=(DOOR,SITE,'CH353-PORTICO-REVERSE'),state='photo_estimated')
    font=Path('C:/Windows/Fonts/msyh.ttc')
    curve=bpy.data.curves.new('Chunhui_name','FONT'); curve.body='春 晖 园'; curve.align_x='CENTER'; curve.size=.49;curve.extrude=.014;curve.resolution_u=4
    if font.exists():
        try:curve.font=bpy.data.fonts.load(str(font),check_existing=True)
        except RuntimeError:curve.body='CHUNHUI'
    else:curve.body='CHUNHUI'
    obj=bpy.data.objects.new('Source sign temporary',curve); collection.objects.link(obj)
    horizontal=np.array([-u[0],-u[1]]) if float(np.dot(perp(u),out))>0 else u
    basis=Matrix((Vector((horizontal[0],horizontal[1],0)),Vector((0,0,1)),Vector((out[0],out[1],0)))).transposed()
    obj.rotation_euler=basis.to_euler(); obj.location=Vector(point_xyz(c+out*.329,z-.151))
    bpy.context.view_layer.objects.active=obj; obj.select_set(True); bpy.ops.object.convert(target='MESH')
    obj=bpy.context.view_layer.objects.active
    relief=Geometry(); relief.new_points([obj.matrix_world @ v.co for v in obj.data.vertices], [list(a.vertices) for a in obj.data.polygons],'frame')
    bpy.data.objects.remove(obj,do_unlink=True)
    project.add('south_name_relief',relief,'sign','Porticoes_353',source=(DOOR,),state='photo_estimated')


def room_service_features(project,level):
    idx=int(level[1:]); z=project.levels[level]; group=level_group(level)
    if idx<3:return
    region=project.forms['high_ring'];
    for label,p in [('NW',(476.5,305.2)),('SE',(479.33,263.0))]:
        p=vector(p)
        if not region.covers(Point(p).buffer(.23)):continue
        g=Geometry(); g.box(p,z+.49,(.30,.215,.59),'cream');g.box(p+[0,.112],z+.55,(.23,.019,.42),'glass')
        g.cylinder(p+[.035,.036],z+.158,.073,.34,'metal',20)
        project.add(f'{level}_{label}_gallery_extinguisher',g,'equipment',group,source=(DORM,INF))


def put_routes(project,cores,ports,court,connect,step_seqs,site_faces,z_at):
    west,south,canteen=cores
    z=project.levels['L1']; pub=ports['public']; core_w=ports['res_w']; core_s=ports['res_s']; hall=[portal_entry(pub,4.2),vector((464.82,274.3)),vector((466.82,287.68))]
    southern=site_faces['south']['path']; east=site_faces['east']['path']; west_out=site_faces['west_dorm']['path']; south_out=site_faces['south_dorm']['path']
    main_in=ground_path(MAIN_EXTERIOR+[tuple(southern[0][:2])],z_at)
    project.route('campus_south_approach','L1',main_in[:-1]+southern+[point_xyz(p,z) for p in hall],clearance=.17)
    project.route('east_357_interface','L1',ground_path(EAST_CONTEXT,z_at),clearance=.14,kind='outdoor_context')
    project.route('eastern_secondary_entry','L1',ground_path([EAST_CONTEXT[4],east[0][:2]],z_at)[:-1]+east+[point_xyz(east[-1][:2]+np.asarray(ports['east']['in'])*1.05,z)],clearance=.14)
    for core,port,in_path in ((west,core_w,west_out),(south,core_s,south_out)):
        way=[in_path[-1][:2],transit(core),core.xy(0,-2.51),core.bottom()]
        project.route(core.name+'_residence_street_to_stair','L1',in_path+[point_xyz(p,z) for p in way[1:]],clearance=.14,kind='residence')
    c_points=[portal_entry(pub,1.38),vector((466.2,266.45)),transit(canteen),canteen.xy(0,-2.53),canteen.bottom()]
    canteen_route=[point_xyz(p,z) for p in c_points]+step_seqs['canteen'][0]
    upper=project.levels['L2']
    canteen_route += [point_xyz(p,upper) for p in (canteen.xy(0,-2.55),transit(canteen),vector((466.86,264.75)),vector((466.15,267.31)),vector((465.7,274.8)),vector((467.0,282.6)))]
    project.route('public_stair_to_second_floor','L2',canteen_route,clearance=.14)
    for core in (west,south):
        for idx,s in enumerate(step_seqs[core.name],start=2):
            level=f'L{idx}'; zr=project.levels[level]
            exit_pts=[core.xy(0,-2.545),connect[core.name][0]]
            if idx>=3:
                end=connect[core.name][-1]
                goal=court.buffer(.90,join_style='mitre').exterior.interpolate(8 if core.name=='west' else 38).coords[0]
                exit_pts+=connect[core.name][1:]
                exit_pts+=courtyard_run(court,end,goal)[1:]
            route=s+[point_xyz(p,zr) for p in exit_pts]
            project.route(f'{core.name}_residence_stair_to_{level}',level,route,clearance=.105 if idx>=3 else .14,kind='residence')


def main(folder):
    project=Project(folder)
    poly=project.forms['skirt_wall']; court=Polygon(project.forms['high_ring'].interiors[0]); verts=project.levels
    west=Stair('west',(439.7,286.10),140); south=Stair('south',(478.47,260.5),0)
    canteen=Stair('canteen',(470.50,267.35),-42,w=3.3)
    cores=[west,south,canteen]
    ports={'public':edge_portal(poly,project.working_xy('main_south_door'),2.58),
           'east':edge_portal(poly,project.working_xy('east_secondary_door'),1.77)}
    ports['public_right_pair']=edge_portal(poly,vector((467.4,262.61)),1.64)
    for label,core in [('res_w',west),('res_s',south)]:
        prefix=transit(core)
        point=ray_boundary(poly,core.center,-core.v)
        if core.name=='south':point=point+vector((2.15,-.71))
        ports[label]=edge_portal(poly,point,1.38)
    connect=connecting_paths(project,cores,court)
    reserved_wings=[LineString(c).buffer(1.02,cap_style='round') for c in connect.values()]
    project.layout['outer_portals_xy']={k:v['xy'].tolist() for k,v in ports.items()}
    project.layout['cores']={k.name:{'center_xy':k.center.tolist(),'front_landing_xy':transit(k).tolist(),'bounds_xy':list(k.footprint.bounds),'region_xy':list(k.footprint.exterior.coords),'hole_xy':list(k.hole.exterior.coords)} for k in cores}
    print('SITE AND PORTALS',project.layout['outer_portals_xy'],flush=True)
    faces,z_at=build_site(project,ports)
    print('SITE READY',flush=True)
    add_lower_shell(project,ports,cores)
    level_plates(project,cores,z_at)
    sign_at_south(project,ports['public'])
    stair_sequences={core.name:[] for core in cores}
    for idx,level in enumerate(verts,start=1):
        group=level_group(level); z=verts[level]; stop=verts.get(f'L{idx+1}',project.sketch['roof']['high_slab_z_m'])
        housing=[]
        for core,options in ((west,[(1,-1),(-1,-1),(1,1),(-1,.8),(1,-2.15)]),(south,[(0,5.1),(-1,-1),(1,-1),(-1,1),(1,.8)])):
            stair_room=project.room(level+'-'+core.name+'-stair',level,core.name+' 宿舍楼梯与电梯厅','stairwell',source=(DORM,'CH353-LIFT21',INF))
            core.enclosure(project,level,group,stop-z-.22,lift=True)
            lift_well(project,core,level,stair_room,options)
            if idx<9:stair_sequences[core.name].append(core.run(project,level,f'L{idx+1}',group,stair_room))
        if idx<=2:
            room=project.room(level+'-PUBLIC-STAIR',level,'独立餐厅楼梯','stairwell',source=(SITE,DOOR,INF))
            canteen.enclosure(project,level,group,stop-z-.22)
            if idx==1:stair_sequences['canteen'].append(canteen.run(project,level,'L2',group,room))
    residence_entries=residence_shell_and_furnishing(project,court,[west,south],reserved_wings,dorm_fitout)
    for level in ('L1','L2'):
        z=verts[level]; public=ports['public']; east=ports['east']
        main=[portal_entry(public,0),portal_entry(public,4.20),(464.82,274.3),(466.82,287.68)]
        dining_direction=[(462.2,265.8),(466.2,266.45),transit(canteen),(466.86,264.75),(466.15,267.31),(465.7,274.8),(467.0,282.6)]
        service_clear=LineString([east['xy'],portal_entry(east,2.1)]).buffer(.84)
        lower_res=[LineString([ports[name]['xy'],transit(core)]).buffer(.89) for name,core in [('res_w',west),('res_s',south)]]
        reserved=[LineString(main).buffer(.94),LineString(dining_direction).buffer(.84),
                  service_clear,*lower_res,*[t.footprint.buffer(.26) for t in cores]]
        restaurant(project,level,reserved)
    for level in verts:room_service_features(project,level)
    high_roof(project,cores)
    put_routes(project,cores,ports,court,connect,stair_sequences,faces,z_at)
    context={'357_context_file':'开工草图坐标.json','physical_masses':['SYSU-SC-DRAFT-PART-000290'],
             'public_east_hall_scope':'neighbor 357 operational affiliation, external interface in this model',
             'interface_endpoint_xy':EAST_CONTEXT[-1],
             'assumed_contact_definition':project.sketch['relationship_353_357']}
    project.save({'adjacent_context':context,'geometry_basis':'2025 353 perimeter, separate two and nine levels; 2019 entrance and 2021–26 records','program_counts':{'dormitory_rooms':len(residence_entries),'restaurant_stalls':{'L1':5,'L2':6}}})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--target',type=Path,default=Path(__file__).resolve().parent)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    main(args.target)


