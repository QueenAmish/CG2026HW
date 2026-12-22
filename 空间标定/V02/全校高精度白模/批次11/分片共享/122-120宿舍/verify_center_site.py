"""Reopen the delivered meshes and test actual foundation contact and shared road grade."""

import argparse
import gzip
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

here = Path(__file__).resolve().parent
sys.path[:0] = [str(here),str(here.parent/'124-125宿舍'),str(here.parent/'批八构件基准')]
from plate_layout import PlatePlan
from plan_120 import CourtyardFrame
from verify_saved_details import read, tree


DOWN = Vector((0,0,-1))


def load_gzip(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def vertical(surface, xy, top, extent=7.):
    value = surface.ray_cast(Vector((*xy,top)),DOWN,extent)[0]
    return None if value is None else value.z


def boundary_rings(geometry):
    parts = geometry['coordinates'] if geometry['type']=='MultiPolygon' else [geometry['coordinates']]
    for part in parts:
        yield from part


def inspect(folder):
    inputs,evidence = read(folder/'campus_input.json'),read(folder/'model.json')
    ground = load_gzip(folder/'site_display.json.gz')
    original = load_gzip(folder/inputs['context_terrain'])
    is_court = inputs['part_id'].endswith('000030')
    frame = (CourtyardFrame if is_court else PlatePlan)(inputs['frozen_plan'])
    gate = frame.door(evidence['geometry_design_variant'])
    bpy.ops.wm.open_mainfile(filepath=str(folder/'model.blend'),load_ui=False)
    bpy.context.view_layer.update()
    bpy_objects = {obj.get('component_id'):obj for obj in bpy.context.scene.objects if obj.type=='MESH'}
    ground_bvh = tree([bpy_objects['display-ground']])
    context = tree([bpy_objects['reference-context']])
    frozen = BVHTree.FromPolygons([Vector(v) for v in original['vertices']],original['faces'])
    plinth = tree([bpy_objects['site-support-plinth']])
    podium = tree([bpy_objects['entry-podium-and-real-stairs']])
    z = ground['floor_z_m']
    walls = []
    edge_error = 0.
    for e in ground['footing_edges_local']:
        nodes = e['nodes']
        u,v = e['inset_uv_m']
        positions = sorted({min(len(nodes)-2,int((len(nodes)-1)*f)) for f in (.08,.27,.49,.68,.88)})
        for i in positions:
            a,b = nodes[i],nodes[i+1]
            x,y = frame.xy((a[0]+b[0])/2+u*.30,(a[1]+b[1])/2+v*.30)
            grade = vertical(ground_bvh,(x,y),z+.26)
            top = vertical(plinth,(x,y),z-.12)
            foot = plinth.ray_cast(Vector((x,y,(a[2]+b[2])/2-1.24)),-DOWN,1.55)[0]
            if grade is None or top is None or foot is None:
                raise ValueError(f'柱基实体或显示地面缺失 ({x:.3f},{y:.3f})')
            error = abs(top-(z-.216))
            edge_error = max(edge_error,max(0.,foot.z-grade),error)
            if foot.z>grade+.03 or error>.009:
                raise ValueError(f'脚点与支承差超限 ({x:.3f},{y:.3f})')
            walls.append({'world_xy_m':[round(x,6),round(y,6)],'display_ground_m':round(grade,6),
                          'footing_lower_m':round(foot.z,6),'footing_top_m':round(top,6)})
    transitions = 0
    maximum = 0.
    for ring in boundary_rings(ground['replacement_outline']):
        for a,b in zip(ring,ring[1:]):
            length = math.dist(a,b)
            if length<.11:
                continue
            dx,dy = .034*(b[1]-a[1])/length,.034*(a[0]-b[0])/length
            for i in range(max(1,math.ceil(length/2.1))):
                t = (i+.5)/max(1,math.ceil(length/2.1))
                x,y = (a[j]+(b[j]-a[j])*t for j in range(2))
                for direction in (-1,1):
                    xy = (x+dx*direction,y+dy*direction)
                    display = vertical(ground_bvh,xy,z+4)
                    surround = vertical(context,xy,z+4)
                    reference = vertical(frozen,xy,z+4)
                    actual = display if display is not None else surround
                    if reference is None or actual is None:
                        raise ValueError(f'贴地补片边线上实际网格无支承 ({xy[0]:.3f},{xy[1]:.3f})')
                    if display is not None and surround is not None and abs(display-surround)>.03:
                        raise ValueError('场地来源在边界有重复且高程不同')
                    maximum = max(maximum,abs(actual-reference))
                    transitions += 1
    if transitions<12 or maximum>.03:
        raise ValueError(f'场地边缘与冻结面最大高差 {maximum:.6f} m')
    steps = []
    entry = ground['entry']
    for j in range(entry['steps']):
        d = entry['wall_to_top_platform_end_m']+entry['stair_tread_m']*(j+.47)
        estimate = z-entry['step_rise_m']*j
        hit = vertical(podium,frame.xy(*gate.station(d)),estimate+.085,.24)
        if hit is None or abs(hit-estimate)>.03:
            raise ValueError(f'主入口实际踏步 {j+1} 在保存版脱离')
        steps.append(round(hit,6))
    output = {'part_id':inputs['part_id'],'passed':True,'scope':'saved_scene_site_and_footing',
               'footing_side_probes':walls,'max_footing_anchor_error_or_air_gap_m':edge_error,
               'patched_boundary_probe_count':transitions,'max_boundary_to_frozen_z_m':maximum,
               'entry_real_step_top_z_m':steps,'display_grade_cut_fill':{key:ground[key] for key in
               ('estimated_cut_m3','estimated_fill_m3','largest_cut_m','largest_fill_m')}}
    if is_court:
        output['internal_lift_pits'] = ground['display_pits']
    return output,tree([bpy_objects['display-ground'],bpy_objects['reference-context']])


def compare_road(buildings, terrains):
    road = 'way/301016485'
    entries = [read(p/'campus_input.json')['nearby_roads'] for p in buildings]
    first = next(r for r in entries[0] if r['osm_id']==road)['geometry_local']['coordinates']
    first = [Vector(pair) for pair in first]
    checks,maximum = 0,0.
    a,b = first[0],first[1]
    direction = b-a
    normal = Vector((-direction.y,direction.x)).normalized()
    for i in range(1,27):
        center = a+direction*(i/28)
        for shoulder in (-.60,0.,.60):
            pt = center+normal*shoulder
            grades = [vertical(t,pt,19.) for t in terrains]
            if None in grades:
                if i not in (1,26):
                    raise ValueError('共路路径在邻接保存版缺显示地面')
                continue
            checks += 1
            maximum = max(maximum,abs(grades[0]-grades[1]))
    if checks<60 or maximum>.03:
        raise ValueError(f'同坐标共路相对高差 {maximum:.6f} m')
    return {'passed':True,'shared_road_id':road,'probes':checks,'max_between_saved_ground_surfaces_m':maximum,
            'part_ids':[read(p/'campus_input.json')['part_id'] for p in buildings]}


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('buildings',nargs='+',type=Path)
    parser.add_argument('--pair-output',type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    terrains = []
    for directory in args.buildings:
        record, ground = inspect(directory.resolve())
        terrains.append(ground)
        (directory/'接地专项回读.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    if args.pair_output:
        pair = compare_road(args.buildings,terrains)
        args.pair_output.write_text(json.dumps(pair,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(pair)
