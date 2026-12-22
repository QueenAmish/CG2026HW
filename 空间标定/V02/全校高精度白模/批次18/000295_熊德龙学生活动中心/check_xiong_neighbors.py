
"""Check east and southeast neighbors from the saved frozen campus mesh, then append 301."""
from __future__ import annotations
from collections import Counter
from hashlib import file_digest
import json
from math import hypot
from pathlib import Path

import bpy
ROOT=Path(__file__).resolve().parent
V02=ROOT.parents[2]
SAVED=V02/'M2-全校园体量'/'中山大学南校园_全校园体量.blend'
MANIFEST=json.loads((ROOT/'model.json').read_text(encoding='utf-8'))
IDS=('SYSU-SC-DRAFT-PART-000031','SYSU-SC-DRAFT-PART-000138','SYSU-SC-DRAFT-PART-000279')
def hash_it(path):
    with path.open('rb') as f:
        return file_digest(f,'sha256').hexdigest()

def perimeter(obj):
    coords=[obj.matrix_world @ v.co for v in obj.data.vertices]
    high=max(v.z for v in coords)
    faces=[tuple(f.vertices) for f in obj.data.polygons if all(abs(coords[x].z-high)<.002 for x in f.vertices)]
    counter=Counter(tuple(sorted((a,b))) for f in faces for a,b in zip(f,f[1:]+f[:1]))
    edge=[(coords[a],coords[b]) for (a,b), count in counter.items() if count==1]
    if not edge:
        raise ValueError(obj.name)
    return edge

def gap(point,a,b):
    vx,vy=b.x-a.x,b.y-a.y
    wx,wy=point.x-a.x,point.y-a.y
    span=vx*vx+vy*vy
    scale=max(0.,min(1.,(vx*wx+vy*wy)/span)) if span else 0.
    return hypot(wx-vx*scale,wy-vy*scale)

def orient(a,b,c):
    return (b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x)

def distance(a,b,c,d):
    boxed=(max(min(a.x,b.x),min(c.x,d.x)) <= min(max(a.x,b.x),max(c.x,d.x)) and
           max(min(a.y,b.y),min(c.y,d.y)) <= min(max(a.y,b.y),max(c.y,d.y)))
    if boxed and orient(a,b,c)*orient(a,b,d)<=0 and orient(c,d,a)*orient(c,d,b)<=0:
        return 0.
    return min(gap(a,c,d),gap(b,c,d),gap(c,a,b),gap(d,a,b))

def main():
    # One reopening of the source massing, then load only the approved building collection.
    bpy.ops.wm.open_mainfile(filepath=str(SAVED),load_ui=False)
    found={o.get('stable_id'):o for o in bpy.context.scene.objects if o.get('stable_id') in IDS}
    if set(found)!=set(IDS):
        raise ValueError(f'Frozen neighborhood IDs unavailable {found.keys()}')
    building=ROOT/'model.blend'
    with bpy.data.libraries.load(str(building),link=False) as (source,target):
        target.collections=['Campus_Model']
    new=target.collections[0]
    bpy.context.scene.collection.children.link(new)
    bpy.context.view_layer.update()
    a={o.get('component_id'):o for o in new.all_objects if o.type=='MESH'}
    outline=perimeter(a['L1.floor.00'])
    neighbors=[]
    for p in IDS:
        ob=found[p]
        loops=perimeter(ob)
        delta=min(distance(a,b,c,d) for a,b in outline for c,d in loops)
        verts=[ob.matrix_world@v.co for v in ob.data.vertices]
        neighbors.append({'part_id':p,'frozen_saved_object':ob.name,'perimeter_edge_count':len(loops),
                          'separation_m':delta,'saved_world_bbox_m':[[min(v[k] for v in verts),max(v[k] for v in verts)] for k in range(3)],
                          'no_footprint_intersection':delta>0.})
    report={'passed':all(r['no_footprint_intersection'] for r in neighbors),'saved_campus_sha256':hash_it(SAVED),
              'candidate_model_sha256':hash_it(building),'appended_collection':'Campus_Model',
              'candidate_part_id':MANIFEST['part_id'],'candidate_mesh_count':len(a),'neighbors':neighbors,
              'candidate_floor_mesh_edges_world_xy_m':{
                  lid:[[list(point[:2]) for point in edge] for edge in perimeter(a[lid+'.floor.00'])]
                  for lid in ('L1','L5')
              }}
    (ROOT/'邻栋保存网格接边.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':
    main()
