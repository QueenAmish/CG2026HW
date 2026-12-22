"""Detached source-grade context outside the editable building collection."""
import gzip
import json
import math
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from geometry665 import Mesh
from site665 import LIMITS,Notch_X,Notch_Y,ray


def exterior_context(b,root):
    source=json.loads(gzip.decompress((root/"terrain_input.json.gz").read_bytes()).decode("utf8"))
    surface=BVHTree.FromPolygons([Vector(v) for v in source["vertices"]],source["faces"])
    x0,x1,y0,y1=LIMITS
    xs=sorted({-14.08,28.38,x0,x1,Notch_X,*(i*.46-13.8 for i in range(92))})
    ys=sorted({-32.6,6.36,y0,y1,Notch_Y,*(i*.42-32.2 for i in range(92))})
    n=len(xs)
    local=[]
    for y in ys:
        for x in xs:
            z=ray(surface,b.point((x,y,44)))
            local.append((x,y,z))
    faces=[]
    for j,(a,c) in enumerate(zip(ys,ys[1:])):
        y=(a+c)*.5
        for i,(d,e) in enumerate(zip(xs,xs[1:])):
            x=(d+e)*.5
            occupied=x0<x<x1 and y0<y<y1 and (x<Notch_X or y>Notch_Y)
            if not occupied:
                k=j*n+i
                faces.extend(((k,k+1,k+n+1),(k,k+n+1,k+n)))
    datum=bpy.data.meshes.new("665 frozen outer terrain")
    datum.from_pydata([b.point(k) for k in local],[],faces)
    datum.materials.append(b.palette["ground"])
    datum.update()
    obj=bpy.data.objects.new("665 冻结外缘显示参考",datum)
    collection=bpy.data.collections.new("Context_Reference")
    b.scene.collection.children.link(collection)
    collection.objects.link(obj)
    obj["purpose"]="V01只读外缘显示参考，不进入Campus_Model"
