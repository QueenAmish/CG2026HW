
"""Compare joined 107 with the saved campus mesh for all immediate neighbor ground edges."""
from collections import Counter
from hashlib import file_digest
import json
from math import hypot
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent
campus_path=Path(sys.argv[sys.argv.index('--')+1])
ids=('000062','000279','000031','000073')
wanted={'SYSU-SC-DRAFT-PART-'+i for i in ids}

def sha(path):
    with path.open('rb') as f:
        return file_digest(f,'sha256').hexdigest()

def edge_geometry(obj,limit='top'):
    coords=[obj.matrix_world@v.co for v in obj.data.vertices]
    z=max(v.z for v in coords)
    faces=[tuple(p.vertices) for p in obj.data.polygons
           if limit=='open' or all(abs(coords[k].z-z)<.002 for k in p.vertices)]
    counter=Counter(tuple(sorted((a,b))) for face in faces for a,b in zip(face,face[1:]+face[:1]))
    out=[(coords[a],coords[b]) for (a,b),count in counter.items() if count==1]
    if not out:
        raise ValueError(f'{obj.name} edge topology is missing')
    return out

def projected_gap(point,a,b):
    dx,dy=b.x-a.x,b.y-a.y
    px,py=point.x-a.x,point.y-a.y
    denom=dx*dx+dy*dy
    along=max(0.0,min(1.0,(px*dx+py*dy)/denom)) if denom else 0
    return hypot(px-dx*along,py-dy*along)

def orient(a,b,c):
    return (b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x)

def segment_distance(a,b,c,d):
    boxed=(max(min(a.x,b.x),min(c.x,d.x)) <= min(max(a.x,b.x),max(c.x,d.x)) and
           max(min(a.y,b.y),min(c.y,d.y)) <= min(max(a.y,b.y),max(c.y,d.y)))
    if boxed and orient(a,b,c)*orient(a,b,d)<=0 and orient(c,d,a)*orient(c,d,b)<=0:
        return 0.
    return min(projected_gap(a,c,d),projected_gap(b,c,d),projected_gap(c,a,b),projected_gap(d,a,b))

def min_gap(a,b):
    return min(segment_distance(*u,*v) for u in a for v in b)

def tree(objects):
    vertices,faces=[],[]
    for ob in objects:
        off=len(vertices)
        vertices.extend(ob.matrix_world @ v.co for v in ob.data.vertices)
        faces.extend([off+i for i in f.vertices] for f in ob.data.polygons)
    return BVHTree.FromPolygons(vertices,faces)

bpy.ops.wm.open_mainfile(filepath=str(campus_path),load_ui=False)
existing={ob.get('stable_id'):ob for ob in bpy.context.scene.objects if ob.get('stable_id') in wanted}
if set(existing)!=wanted:
    raise ValueError(f'Missing saved neighbor: {wanted-set(existing)}')
model_blend=ROOT/'model.blend'
with bpy.data.libraries.load(str(model_blend),link=False) as (source,destination):
    destination.collections=['Campus_Model']
collection=destination.collections[0]
bpy.context.scene.collection.children.link(collection)
bpy.context.view_layer.update()
mesh={ob['component_id']:ob for ob in collection.all_objects if ob.type=='MESH'}
building=edge_geometry(mesh['FLOOR-L1'])
display_site=edge_geometry(mesh['SITE-107'],'open')
new_bvh=tree([ob for ob in mesh.values() if ob.get('role') != 'site'])
neighbors=[]
for part in sorted(existing):
    ob=existing[part]
    edge=edge_geometry(ob)
    row={'part_id':part,'saved_mesh_name':ob.name,'pair_overlap_count_3d':len(new_bvh.overlap(tree([ob]))),
         'min_body_footprint_gap_m':min_gap(building,edge),'min_site_patch_gap_m':min_gap(display_site,edge)}
    neighbors.append(row)
report={'part_id':'SYSU-SC-DRAFT-PART-000280','candidate_model_sha256':sha(model_blend),
        'source_campus_blend':campus_path.name,'source_campus_sha256':sha(campus_path),
        'north_neighbors_read_from_saved_mesh':True,
        'passed':all(r['min_body_footprint_gap_m']>0 and r['min_site_patch_gap_m']>0 and not r['pair_overlap_count_3d'] for r in neighbors),
        'neighbors':neighbors}
(ROOT/'邻栋保存网格接边.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
if not report['passed']:
    raise ValueError('Saved neighbor intersection')

