"""Identify visible surfaces and distinguish foam, glass and a true geometric opening."""
from pathlib import Path
import sys,bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from studies171 import available
from director17 import import_groups,cam
from mathutils import Vector
from functools import lru_cache
@lru_cache(maxsize=6)
def lookup(b):
    q=read(SHAPES/(b+'.json.gz'))
    return {v[2]:[row for row in data if row[2]==v[2]]for data in q['parts'].values()for v in {row[2]:row for row in data}.values()}
def name(o,face):
    b=code(o)
    if not (SHAPES/(b+'.json.gz')).exists():return cid(o)
    for q in lookup(b).get(o.name.split('.')[0],[]):
        if q[5]<=face<q[5]+q[6]:return q[0]
    return cid(o)
def scene(b,include):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    import_groups(s,LIBS/(b+'.blend'),['R17_Out_'+b,'R17_In_'+b])
    if include:
        with bpy.data.libraries.load(str(SURF),link=True)as(a,t):
            t.objects=[q for q in a.objects if q.startswith(tuple(include)) and '林荫'not in q]
        for v in t.objects:s.collection.objects.link(v)
    s.view_layers[0].update()
    return s
def sample(key,b,pixels,include):
    s=scene(b,include);q=available()[key];ob=cam(s,key,q)
    dg=bpy.context.evaluated_depsgraph_get()
    m=ob.matrix_world.copy();rows=[]
    for x,y in pixels:
        n=(m.to_3x3() @ Vector(((x-414)/828*36/q['lens'],(259-y)/828*36/q['lens'],-1.))).normalized()
        origin=m.translation.copy();hits=[]
        for j in range(4):
            ok,loc,norm,ix,o,mat=s.ray_cast(dg,origin,n,distance=87.)
            if not ok:break
            material=o.material_slots[o.data.polygons[ix].material_index].material
            hits.append(dict(k=name(o,ix),ob=o.name,pt=list(loc),N=list(norm),face=ix,mat=material.name if material else '',color=list(material.diffuse_color)if material else []))
            origin=loc+n*.0018
        rows.append(dict(x=x,y=y,hits=hits))
    write(VER/(key+'人眼像素核对.json'),rows)
    print(key,'sensors',len(rows),flush=True)
if __name__=='__main__':
    sample('N14','000289',[(x,y) for x in (475,487,495,502,508,513)for y in (266,273,280,286,292,299)],['E+00 N+01 · '])
    sample('D06','000283',[(x,y)for x in (649,693,720,731,739,766)for y in (431,450,467,482)],['E+02 N+01 · '])
    sample('L02','000291',[(621,443),(533,431),(408,411),(373,225),(531,227),(324,218),(527,119),(406,215),(497,115),(668,122),(330,174),(297,225),(318,297)],['E+00 N+01 · '])
