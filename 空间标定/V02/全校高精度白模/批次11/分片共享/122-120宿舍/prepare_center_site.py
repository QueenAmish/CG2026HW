"""Prepare a terrain display patch without changing the frozen TIN."""

import argparse
import gzip
import json
from pathlib import Path
import sys

shared = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(shared/'124-125宿舍'),str(shared/'批八构件基准')]
from plate_layout import PlatePlan
from plan_120 import CourtyardFrame, rectangle
import prepare_site
from shapely.geometry import Polygon
from shapely.ops import unary_union


def add_pit_excavations(folder, info):
    frame = CourtyardFrame(info['frozen_plan'])
    path = folder/'site_display.json.gz'
    payload = json.loads(gzip.decompress(path.read_bytes()))
    source = prepare_site.Surface(payload['site']['vertices'],payload['site']['faces'])
    cutouts = [Polygon([frame.xy(u,v) for u,v in rectangle(*bounds)]) for bounds in frame.pits]
    excavation = unary_union(cutouts)
    mesh = prepare_site.Mesh()
    level = payload['floor_z_m']-.478
    volume = 0.
    deepest = 0.
    for face,plane,group in zip(source.polygons,source.rows,payload['site']['groups']):
        grade = lambda x,y: prepare_site.plane_height(plane,x,y)
        for part in prepare_site.triangles(face.difference(excavation)):
            mesh.add(part,grade,group)
        for part in prepare_site.triangles(face.intersection(excavation)):
            depths = [max(0.,grade(x,y)-level) for x,y in list(part.exterior.coords)[:-1]]
            deepest = max(deepest,*depths)
            volume += part.area*sum(depths)/3
    payload['site'] = mesh.data()
    payload['display_pits'] = {'site_cut_outline_world':[list(p.exterior.coords) for p in cutouts],
                               'estimated_additional_cut_m3':round(volume,5),
                               'maximum_additional_cut_m':round(deepest,5),
                               'design_pit_floor_z_m':payload['floor_z_m']-.355,
                               'state':'inferred'}
    surface = prepare_site.Surface(mesh.vertices,mesh.faces)
    for index,label,u in ((0,'西侧弧墙外邻',-1.53),(1,'东侧弧墙外邻',frame.length+1.45)):
        x,y = frame.xy(u,frame.depth*.5)
        payload['contacts'][index] = {'id':label,'xyz':[x,y,surface.z(x,y)]}
    binary = json.dumps(payload,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf-8')
    path.write_bytes(gzip.compress(binary,mtime=0))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('building',type=Path)
    folder = parser.parse_args().building.resolve()
    info = prepare_site.read(folder/'campus_input.json')
    prepare_site.YardPlan = CourtyardFrame if info['part_id'].endswith('000030') else PlatePlan
    prepare_site.prepare(folder)
    if info['part_id'].endswith('000030'):
        add_pit_excavations(folder,info)
