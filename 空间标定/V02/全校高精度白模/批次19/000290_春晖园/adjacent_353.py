"""Replay 353 and the saved 359 collection, plus the surveyed exterior interface of 357."""
import argparse
import hashlib
import json
from pathlib import Path
import site
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.append(site.getusersitepackages())
from shapely.geometry import LineString, Point, Polygon, mapping, shape
from shapely.ops import nearest_points, unary_union


def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def signature(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def project_xy(objects, roles):
    patches=[]
    for obj in objects:
        if obj.type!='MESH' or obj.get('role') not in roles:continue
        verts=[obj.matrix_world@v.co for v in obj.data.vertices]
        for face in obj.data.polygons:
            seq=[(round(verts[i].x,5),round(verts[i].y,5)) for i in face.vertices]
            polygon=Polygon(seq)
            if polygon.area>1e-6 and polygon.is_valid:
                patches.append(polygon)
    return unary_union(patches)


def ground_tree(objects):
    vs=[];fs=[]
    for obj in objects:
        if obj.type!='MESH' or obj.get('role')!='site':continue
        offset=len(vs);vs.extend(obj.matrix_world@v.co for v in obj.data.vertices)
        fs.extend([offset+i for i in p.vertices] for p in obj.data.polygons)
    return BVHTree.FromPolygons(vs,fs)


def surf(tree,xy):
    p,*_=tree.ray_cast(Vector((xy[0],xy[1],31)),Vector((0,0,-1)),35)
    return None if p is None else round(float(p.z),5)


def main(folder,neighbor):
    model=read(folder/'model.json'); context=read(folder/'开工草图坐标.json'); own=folder/'model.blend'; other=neighbor/'model.blend'
    bpy.ops.wm.open_mainfile(filepath=str(own),load_ui=False)
    building=list(bpy.data.collections['Campus_Model'].all_objects)
    with bpy.data.libraries.load(str(other),link=False) as (source,target):
        target.collections=['Campus_Model']
    bpy.context.scene.collection.children.link(target.collections[0]);bpy.context.view_layer.update()
    near=list(target.collections[0].all_objects)
    roles={'wall','floor','roof','column','window','door','trim'}
    mass1=project_xy(building,roles);mass2=project_xy(near,roles)
    q=context['polygons']['357_low_context']; p357=Polygon(q['outer'],q['holes'])
    g1=ground_tree(building);g2=ground_tree(near)
    overlaps={}
    for ob in building:
        if ob.type!='MESH' or ob.get('role') not in roles:continue
        coords=[ob.matrix_world@Vector(k) for k in ob.bound_box]
        if max(c.x for c in coords)<p357.bounds[0] or max(c.y for c in coords)<p357.bounds[1]:continue
        overlap=project_xy([ob],roles).intersection(p357).area
        if overlap>.0001:overlaps[ob['component_id']]=round(overlap,5)
    targets={'south_359_sample':(442.0,304.0),'353_crossing':(444.5961,294.6627),
             '353_upper_slope_corner':(438.1442,292.782),'context_357_end':tuple(model['adjacent_context']['interface_endpoint_xy'])}
    raw_cross=next(r for r in model['paths'] if r['id']=='east_357_interface')['points']
    near1,near2=nearest_points(mass1,mass2)
    relation={'asm_353_model_sha256':signature(own),'asm_359_model_sha256':signature(other),
              'candidate_353_359_mass_xy_intersection_m2':round(mass1.intersection(mass2).area,4),
              'closest_353_359_shell_points':[[round(x,4) for x in p.coords[0]] for p in (near1,near2)],
              'closest_353_359_xy_m':round(mass1.distance(mass2),4),
              '353_357_drawn_context_intersection_m2':round(mass1.intersection(p357).area,5),
              '353_357_projected_mesh_overlap_components':overlaps,
              '357_endpoint_to_own_context_outline_m':round(p357.distance(Point(targets['context_357_end'])),4),
              '357_endpoint_is_outside_surveyed_context':not p357.covers(Point(targets['context_357_end'])),
              'surface_levels':{name:{'xy':list(xy),'353_saved_surface_z':surf(g1,xy),'359_saved_surface_z':surf(g2,xy)} for name,xy in targets.items()},
              '357_trial_connection_only':True,
              '353_357_reference':'2025-05-23 school fence plan, 357 context outline with no placed 357 candidate mesh',
              'projected_sets':{'353_saved':mapping(mass1.simplify(.035,preserve_topology=True)),
                                '359_saved':mapping(mass2.simplify(.035,preserve_topology=True)),
                                '357_context':mapping(p357)},
              '353_357_route_xyz':raw_cross}
    target=folder/'353与359保存网格及357接点.json'
    target.write_text(json.dumps(relation,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    for k,v in relation.items():
        if k not in ('projected_sets','353_357_route_xyz'):print(k,v)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('folder',type=Path);cli.add_argument('neighbor',type=Path)
    a=cli.parse_args(sys.argv[sys.argv.index('--')+1:]);main(a.folder,a.neighbor)
