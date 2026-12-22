from pathlib import Path
import sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from sports_common import LAND, SMALL, WORK, put
from sports17 import cid

bpy.ops.wm.open_mainfile(filepath=str(SMALL))
scene=bpy.context.scene
with bpy.data.libraries.load(str(LAND),link=False) as (source,target):
    target.objects=[n for n in source.objects if any(n.startswith(s) for s in (
        "E-01 N-01 · 接地","E-02 N-01 · 接地","E-01 N-01 · 地面","E-02 N-01 · 地面",
        "E-01 N-02 · 接地","E-02 N-02 · 接地","E-01 N-02 · 地面","E-02 N-02 · 地面"))]
for obj in target.objects:
    scene.collection.objects.link(obj)
scene.view_layers[0].update()
tops={}
for obj in scene.objects:
    if obj.type!="MESH" or obj.hide_render:
        continue
    identity=cid(obj)
    if identity and ("CAMPUS/TERRAIN/-" in identity or "11008736" in identity):
        xform=obj.matrix_world
        xyz=[xform@v.co for v in obj.data.vertices]
        faces=[list(p.vertices) for p in obj.data.polygons]
        tops[identity]=BVHTree.FromPolygons(xyz,faces)

sections=[]
for y in (-145.0,-162.0,-180.0,-205.0,-230.0,-248.0):
    control=[(x,y,0.) for x in [k*.5 for k in range(-647,-370)]]
    section=[]
    for x,y,_ in control:
        hits=[]
        for identity,tree in tops.items():
            point,normal,face,_=tree.ray_cast(Vector((x,y,35)),Vector((0,0,-1)),50)
            if point is not None:
                hits.append((identity,round(point.z,5),round(normal.z,4),face))
        section.append([x,y,*sorted(hits,key=lambda f:-f[1])])
    sections.append(section)
put(WORK/"西球场西横断面来源.json",sections)
for section in sections:
    items=[(r[0],r[2][0],r[2][1],r[2][2]) for r in section if len(r)>2 and (r[2][2]<.69 or len(r)>4)]
    print(section[0][1],len(items),items[:24])
