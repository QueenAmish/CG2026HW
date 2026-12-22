"""Append and compare projected bounds of 488 and the two saved neighbours."""
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.geometry import convex_hull_2d, intersect_line_line_2d

LOCAL=Path(__file__).resolve().parent
REPO=Path(sys.argv[sys.argv.index('--')+1])
ROOT=REPO/'空间标定'/'V02'/'全校高精度白模'
FOLDERS=[LOCAL,ROOT/'批次04'/'000106_张弼士堂',ROOT/'批次05'/'000135_梁銶琚堂']
SHELL={'wall','roof','column','structure','floor','foundation','parapet','balcony','canopy','slab_edge'}


def bring(folder):
    model=json.loads((folder/'model.json').read_text(encoding='utf-8'))
    with bpy.data.libraries.load(str(folder/'model.blend'),link=False) as (loaded,local):
        local.collections=[model['collection']]
    group=local.collections[0]
    bpy.context.scene.collection.children.link(group)
    group.name=model['part_id']
    return model['part_id'],group


def footprint(group):
    points=[]
    for o in group.all_objects:
        if o.type!='MESH' or o.get('role') not in SHELL:
            continue
        points.extend((o.matrix_world @ v.co).to_2d() for v in o.data.vertices)
    unique_points=list({(float(p.x),float(p.y)) for p in points})
    v=[Vector(p) for p in unique_points]
    return [v[i] for i in convex_hull_2d(v)]


def near_point(p,a,b):
    d=b-a
    k=max(0.,min(1.,(p-a).dot(d)/d.length_squared))
    return a+d*k


def separation(one,two):
    best=(float('inf'),None)
    for a,b in zip(one,one[1:]+one[:1]):
        for c,d in zip(two,two[1:]+two[:1]):
            if intersect_line_line_2d(a,b,c,d) is not None:
                return 0.,None
            pairs=[(a,near_point(a,c,d)),(b,near_point(b,c,d)),(near_point(c,a,b),c),(near_point(d,a,b),d)]
            for p,q in pairs:
                distance=(p-q).length
                if distance<best[0]:
                    best=(distance,[list(p),list(q)])
    return best


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    loaded=[bring(item) for item in FOLDERS]
    bpy.context.view_layer.update()
    name, group=loaded[0]
    hull=footprint(group)
    results=[]
    for counterpart,context in loaded[1:]:
        distance,positions=separation(hull,footprint(context))
        results.append({'reference_part_id':counterpart,'separation_m_lower_bound':distance,'world_xy_pair':positions,
                        'passes_separation':distance>0})
    out={'building':name,'method':'minimum distance between convex XY envelopes of loaded architectural mesh vertices. Projected ground patches excluded. A positive lower bound excludes plan overlap.',
         'comparisons':results,'passed':all(q['passes_separation'] for q in results)}
    (LOCAL/'相邻保存网格接边自检.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(out,ensure_ascii=False))


if __name__=='__main__':
    main()
