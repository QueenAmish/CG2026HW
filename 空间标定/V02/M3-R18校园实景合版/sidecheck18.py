import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base18 import *
from mathutils.bvhtree import BVHTree
from mathutils import Vector
s=op(DST/'装配/实网格/000288.blend');cam=Vector((145.8,64.25,22.98));to=Vector((163.4,61.,24.04))
rot=(to-cam).to_track_quat('-Z','Y')
def ray(x,y):return (rot@Vector(((x-476)*36/952,(298-y)*36/952,-29))).normalized()
rows=read(SHAPES/'000288.json.gz')['parts']['R17_Out_000288']
for o in s.objects:
 if 'Out'not in o.name:continue
 t=BVHTree.FromObject(o,bpy.context.evaluated_depsgraph_get())
 for x,y in [(802,454),(814,433),(828,418),(735,420),(716,421),(800,447)]:
    im=o.matrix_world.inverted()
    v,n,i,l=t.ray_cast(im@cam,im.to_3x3()@ray(x,y),80)
    if not v:continue
    print(x,y,(o.matrix_world@v)[:],next((r[0]for r in rows if r[2]==o.name and r[5]<=i<r[5]+r[6]),None),o.data.materials[o.data.polygons[i].material_index].name)
