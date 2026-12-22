"""Check the gallery and suite geometry after reopening the center-slice model."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

here = Path(__file__).resolve().parent
shared = here.parent
sys.path[:0] = [str(here), str(shared / '124-125宿舍'), str(shared / '批八构件基准')]
from plate_layout import PlatePlan
from plan_120 import CourtyardFrame
from verify_gallery import KINDS, WET, contacts
from verify_saved_details import read, tree, vertices


DOWN = Vector((0, 0, -1))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_122(folder):
    info = read(folder / 'model.json')
    require(info['part_id'].endswith('000025'), '该专项需要 122 栋保存版')
    alignment = info['gallery_alignment']
    require(alignment['orientation_state'] == 'photo_estimated', '北廊归向的证据级别不符')
    frame = PlatePlan(read(folder / 'campus_input.json')['frozen_plan'])
    bpy.ops.wm.open_mainfile(filepath=str(folder / 'model.blend'), load_ui=False)
    bpy.context.view_layer.update()
    meshes = {obj['component_id']: obj for obj in bpy.data.collections['Campus_Model'].all_objects if obj.type == 'MESH'}
    levels = {level['id']: level['floor_z_m'] for level in info['levels']}
    require(tuple(levels) == tuple(f'L{i}' for i in range(1, 9)), '122 楼层应为 L1–L8')
    slabs = {level: tree([meshes[f'{level}-continuous-slab']]) for level in levels}
    paths = {path['id'] for path in info['paths']}
    rooms = {room['id']: room for room in info['rooms']}
    counts = Counter()
    support_count = 0
    worst_support = 0.
    for suite in rooms.values():
        if suite['use'] != 'dormitory':
            continue
        key, level = suite['id'], suite['level']
        counts[level] += 1
        require(suite['beds'] == 4 and f'{key}-entry-from-hall' in paths, f'{key} 缺床位或走廊通路')
        furniture = [meshes[c] for c in suite['fixture_ids'] if meshes[c].get('fixture_kind') in KINDS]
        beds = {(obj['bed_slot'], obj['fixture_kind']) for obj in furniture}
        require(beds == {(i, kind) for i in range(1, 5) for kind in KINDS}, f'{key} 缺足数寝具')
        bath, balcony = rooms[suite['private_bathroom_id']], rooms[suite['balcony_id']]
        require(bath['en_suite_for'] == key and balcony['linked_to_suite'] == key, f'{key} 附属空间不匹配')
        require({meshes[c].get('fixture_kind') for c in bath['fixture_ids']} == WET, f'{key} 独卫设施有缺项')
        require({meshes[c].get('fixture_kind') for c in balcony['fixture_ids']} == {'outdoor_unit_and_drying_rail'},
                f'{key} 阳台设施有缺项')
        for annex in (bath, balcony):
            require(f"{annex['id']}-entry-from-suite" in paths, f"{annex['id']} 缺实际门洞通路")
        for obj in furniture + [meshes[c] for c in balcony['fixture_ids']]:
            samples, error = contacts(obj, slabs[level])
            support_count += samples
            worst_support = max(worst_support, error)
    require(dict(counts) == {level: 9 if level == 'L1' else 10 for level in levels}, '122 设计寝室分布异常')
    require('L1-power-room-from-gallery' in paths and 'L1-duty-room-from-gallery' in paths,
            '首层服务空间缺通行')

    profiles = []
    for level, z in levels.items():
        rail = tree([meshes[f'{level}-north-gallery-structure']])
        lights = meshes[f'{level}-gallery-lights']
        cable = meshes[f'{level}-gallery-cable-and-pipes']
        require(len(lights.data.vertices) > 100 and len(cable.data.vertices) > 200, f'{level} 明装设备不完整')
        for station in alignment['survey_stations_local_m']:
            u, y = station['u'], station['edge_v'] if level != 'L1' else frame.depth
            start = Vector(frame.xyz((u, y+.35, z+.54)))
            direction = (Vector(frame.xyz((u, y-.32, z+.54))) - start).normalized()
            lower = rail.ray_cast(start, direction, .67)[0]
            upper = rail.ray_cast(start + Vector((0, 0, 1.08)), direction, .67)[0]
            require(lower is not None and upper is None, f'{level} 走廊外缘需要实体栏板和开敞上部')
            foot = Vector(frame.xyz((u, y-.076, z+.084)))
            deck = slabs[level].ray_cast(foot, DOWN, .23)[0]
            require(deck is not None and abs(deck.z-z) < .005, f'{level} 廊板与栏板分离')
            profiles.append({'level': level, 'local_u_m': u, 'deck_z_m': round(deck.z, 5)})

    lift = info['elevator_display']
    require(lift['documented_stop_levels'] is None, '电梯停止层应保留未知')
    require({entry['level'] for entry in lift['landings']} == set(levels) - {'L2'}, '展示厅门分层异常')
    west, south, east, north = lift['local_shaft_bounds_m']
    center = (west + east) / 2
    shaft_tests = []
    for level, z in levels.items():
        spot = Vector(frame.xyz((center, (south+north)/2, z+.14)))
        opening = slabs[level].ray_cast(spot, DOWN, .26)[0] is None
        require(opening == (level != 'L1'), f'{level} 电梯井楼板洞异常')
        off = Vector(frame.xyz((center+.24, north+.31, z+1.17)))
        direction = (Vector(frame.xyz((center+.24, north-.52, z+1.17))) - off).normalized()
        if level == 'L2':
            wall = tree([meshes[f'{level}-lift-shaft']])
            require(wall.ray_cast(off, direction, .7)[0] is not None, 'L2 无展示厅门时井壁须封闭')
            door = 'sealed_wall'
        else:
            row = next(entry for entry in lift['landings'] if entry['level'] == level)
            opened = level == lift['demonstration_open_at']
            closed_panel = tree([meshes[row['door_component_id']]]).ray_cast(off, direction, .7)[0]
            require((closed_panel is None) == opened and row['route_id'] in paths, f'{level} 电梯厅门及通路异常')
            door = 'open' if opened else 'closed'
        shaft_tests.append({'level': level, 'deck_open': opening, 'demonstration_door': door})
    require(lift['car_open_route_id'] in paths, '演示轿厢缺可走路径')
    car = tree([meshes[lift['car_platform_component_id']]])
    cabin_z = levels[lift['demonstration_open_at']]
    platform_hit = car.ray_cast(Vector(frame.xyz((center, (south+north)/2, cabin_z+.20))), DOWN, .31)[0]
    require(platform_hit is not None and abs(platform_hit.z-cabin_z) < .005, '轿厢没有与候梯楼面相接')

    return {'passed': True, 'part_id': info['part_id'], 'suite_counts_by_floor': dict(counts),
            'resident_furniture_and_condenser_support_probes': support_count,
            'maximum_actual_furniture_support_error_m': worst_support,
            'gallery_parapet_and_deck_checks': profiles, 'gallery_fixture_floors': len(levels),
            'lift_geometry': shaft_tests, 'documented_stop_levels': None}


def check_120(folder):
    model = read(folder/'model.json')
    require(model['part_id'].endswith('000030'),'该专项需要 120 栋保存版')
    data = read(folder/'campus_input.json')
    frame = CourtyardFrame(data['frozen_plan'])
    bpy.ops.wm.open_mainfile(filepath=str(folder/'model.blend'),load_ui=False)
    bpy.context.view_layer.update()
    meshes = {o['component_id']:o for o in bpy.data.collections['Campus_Model'].all_objects if o.type=='MESH'}
    z = {item['id']:item['floor_z_m'] for item in model['levels']}
    require(len(z)==8 and model['levels'][-1]['program']=='equipment_and_roof_access','L8 仅作维护和机房')
    x0,x1,y0,y1 = frame.courtyard
    a,b,c,d = frame.checked_addition
    floor = model['design_display_elevations_m']['first_floor']
    highest = model['design_display_elevations_m']['highest_roof']
    whole = tree(list(meshes.values()))
    pit_checks = []
    for west,east,south,north in frame.pits:
        point = Vector(frame.xyz(((west+east)/2,(south+north)/2,floor-.152)))
        hit = whole.ray_cast(point,DOWN,.44)[0]
        require(hit is not None and abs(hit.z-(floor-.355))<.005,'首层底坑被铺装或场地网格封住')
        pit_checks.append(round(hit.z,6))
    uncovered = []
    for u in [x0+.61+i*(a-x0-1.24)/11 for i in range(12)]+[b+.41,x1-.40]:
        for v in [y0+.59+i*(y1-y0-1.18)/6 for i in range(7)]:
            point = Vector(frame.xyz((u,v,highest+1.)))
            hit = whole.ray_cast(point,DOWN,highest-floor+2)[0]
            require(hit is not None and abs(hit.z-(floor-.05))<.005,
                    f'天井开敞区域被遮住 u={u:.4f}, v={v:.4f}')
            uncovered.append([round(u,5),round(v,5),round(hit.z,6)])

    occupied = {key:tree([meshes[key+'-ring-deck']]) for key in z}
    end_checks = []
    for key,level_z in z.items():
        for u in (-.84,frame.length+.81):
            aim = Vector(frame.xyz((u,frame.depth*.50,level_z+.07)))
            actual = occupied[key].ray_cast(aim,DOWN,.18)[0]
            require(actual is not None and abs(actual.z-level_z)<.004,f'{key} 短边弧形实体台未随楼板接合')
            end_checks.append([key,u,round(actual.z,5)])

    outline = [frame.uv(v.x,v.y) for v in vertices(meshes['L8-lift-annex-deck'])]
    check = [min(p[0] for p in outline),min(p[1] for p in outline),
             max(p[0] for p in outline),max(p[1] for p in outline)]
    error = max(abs(u-v) for u,v in zip(check,(a,c,b,d)))
    require(error<.005 and abs(x1-check[2]-2.44)<.005,'双梯附体图定边界或东侧间距偏离')
    lift = model['elevator_display']
    require(lift['count']==2 and lift['actual_stop_levels'] is None, '双梯及真实停止层记录错误')
    require({(entry['level'],entry['lift_number']) for entry in lift['landings']}==
            {(f'L{i}',n) for i in range(1,8) for n in (1,2)},'双梯厅门应分别覆盖七个住层')
    entry_v,rear_v = lift['shaft_v_m']
    routes = {route['id'] for route in model['paths']}
    shaft_checks = []
    for row in lift['landings']:
        lev,number = row['level'],row['lift_number']
        left,right = lift['shaft_u_m'][number-1]
        center = (left+right)/2
        level_z = z[lev]
        floor_tree = tree([meshes[lev+'-lift-annex-deck']])
        point = Vector(frame.xyz((center,(entry_v+rear_v)/2,level_z+.09)))
        require(floor_tree.ray_cast(point,DOWN,.23)[0] is None,f'{lev} {number} 号井道楼板未留孔')
        frame_tree = tree([meshes[row['frame_component_id']]])
        door_tree = tree([meshes[row['door_component_id']]])
        iris_open = row['car_open_route'] is not None
        require(row['arrival_route'] in routes and row['known_actual_stop'] is None,'缺候梯路径或错误标注实际停层')
        for dx in (-.271,.182,.372):
            start = Vector(frame.xyz((center+dx,entry_v-.22,level_z+1.15)))
            toward = (Vector(frame.xyz((center+dx,entry_v+.63,level_z+1.15)))-start).normalized()
            require(frame_tree.ray_cast(start,toward,.78)[0] is None,f'{lev} 门套挡住井道实洞')
            require((door_tree.ray_cast(start,toward,.78)[0] is None)==iris_open,
                    f'{lev} {number} 号梯演示开闭状态和实体不符')
        if iris_open:
            require(row['car_open_route'] in routes, f'{lev} {number} 号梯缺演示轿厢实际路')
            route_key = f'{lev}-lift-{number}'
            platform = tree([meshes[route_key+'-car-platform']]).ray_cast(point,DOWN,.23)[0]
            ceiling = tree([meshes[route_key+'-car-body']]).ray_cast(point,-DOWN,2.36)[0]
            require(platform is not None and ceiling is not None and abs(platform.z-level_z)<.005 and
                    ceiling.z-platform.z>2.16, f'{lev} {number} 号梯轿厢净高或承托不成立')
        shaft_checks.append({'level':lev,'lift_number':number,'floor_has_shaft_hole':True,
                             'display_door_state':'open' if iris_open else 'closed'})

    rooms = {row['id']:row for row in model['rooms']}
    count = Counter()
    footing,maximum = 0,0.
    for key,room in rooms.items():
        level = room['level']
        if room['use']=='dormitory':
            require(level!='L8' and room['beds']==6 and key+'-entry-from-hall' in routes,
                    f'{key} 床位和路径登记错误')
            count[level] += 1
            assets = [meshes[name] for name in room['fixture_ids']]
            for kind in ('resident_bed','study_desk_and_chair'):
                slots = {obj.get('bed_slot') for obj in assets if obj.get('fixture_kind')==kind}
                require(slots==set(range(1,7)), f'{key} 缺编号的实体 {kind}')
            require(sum(obj.get('fixture_kind')=='three_person_lockers' for obj in assets)==2,f'{key} 柜组未配足')
            for slot in range(1,7):
                bed = meshes[f'{key}-bed-{slot}']
                coords = vertices(bed)
                local = [frame.uv(v.x,v.y) for v in coords]
                ux = (min(p[0] for p in local)+max(p[0] for p in local))/2
                vy = (min(p[1] for p in local)+max(p[1] for p in local))/2+.001
                bottom = min(p.z for p in coords)
                frame_mesh = meshes[f'{key}-bunk-frame-{(slot+1)//2}']
                hit = tree([frame_mesh]).ray_cast(Vector(frame.xyz((ux,vy,bottom+.022))),DOWN,.055)[0]
                require(hit is not None and abs(hit.z-bottom)<.006,f'{key} 第 {slot} 张床垫与床架分离')
                footing += 1
                maximum = max(maximum,abs(hit.z-bottom))
            bath,terrace = [rooms[room[k]] for k in ('private_bathroom_id','balcony_id')]
            require({meshes[s].get('fixture_kind') for s in bath['fixture_ids']}==WET,f'{key} 独卫设施有缺项')
            require(bath['en_suite_for']==key and terrace['linked_to_suite']==key,f'{key} 附属房归属错误')
            for child in (bath,terrace):
                require(child['id']+'-entry-from-suite' in routes,f"{child['id']} 缺实际通行路线")
            for obj in [meshes[terrace['fixture_ids'][0]],*assets]:
                if obj.get('fixture_kind') in {'study_desk_and_chair','bunk_frame','outdoor_unit_and_drying_rail'}:
                    samples,e = contacts(obj,occupied[level])
                    footing += samples
                    maximum = max(maximum,e)
    require(dict(count)=={f'L{i}':15 if i==1 else 16 for i in range(1,8)},'120 的保存版寝室数异常')
    systems = {'drive_motor_and_coupling','grooved_sheave_and_ropes','motor_control_cabinet','mounted_cable_raceway'}
    machine_supports = []
    slab = tree([meshes['L8-lift-annex-deck']])
    for number in (1,2):
        key = f'L8-machinery-{number}'
        machinery = {meshes[k]['fixture_kind']:meshes[k] for k in rooms[key]['fixture_ids']}
        require(set(machinery)==systems and key+'-accessible-maintenance' in routes,
                f'{key} 缺独立可编辑绳轮、传动、控制柜、沿墙布线或通行')
        require(len(machinery['grooved_sheave_and_ropes'].data.vertices)>1400 and
                len(machinery['motor_control_cabinet'].data.vertices)>220, f'{key} 专项设施细节未落实为网格')
        n,worst = 0,0.
        for kind in ('drive_motor_and_coupling','motor_control_cabinet'):
            tested,e = contacts(machinery[kind],slab)
            n += tested
            worst = max(worst,e)
        machine_supports.append({'room_id':key,'floor_contact_probes':n,'max_contact_error_m':worst})
    return {'passed':True,'part_id':model['part_id'],'suite_counts_by_floor':dict(count),
            'resident_beds':sum(count.values())*6,'furnishing_support_probes':footing,
            'largest_furnishing_support_error_m':maximum,
            'open_court_vertical_samples':uncovered,'curved_end_deck_reads':end_checks,
            'registered_lift_bounds_error_m':error,'court_to_annex_east_gap_m':x1-check[2],
            'lift_state_probes':shaft_checks,'L1_accessible_shaft_pit_floor_z_m':pit_checks,
            'machine_room_supports':machine_supports,'maintenance_only_level':'L8'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('building', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    folder = args.building.resolve()
    if read(folder/'campus_input.json')['part_id'].endswith('000030'):
        result = check_120(folder)
        output = folder/'内院双梯与寝具专项自检.json'
    else:
        result = check_122(folder)
        output = folder/'寝具北廊与井道专项自检.json'
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(output)
