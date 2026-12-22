"""Verify photo directions against the previous cafe shell and true tree solids; no hidden obstructions."""
from pathlib import Path
import bpy,sys,math,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from director17 import import_groups
import edition171 as ed
from front_hits171 import name
from north_io17 import get_xyz
from ground17 import pull
import eyes171
def bvh(o):
    m=o.data;m.calc_loop_triangles()
    return BVHTree.FromPolygons(get_xyz(o),pull(m.loop_triangles,'vertices','i',3),all_triangles=True),pull(m.loop_triangles,'polygon_index','i')
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    col=import_groups(s,LIBS/'000047.blend',['R17_Out_000047'])[0]
    g=import_groups(s,LIBS/'000291.blend',['R17_Out_000291'])[0]
    s.view_layers[0].update()
    q=eyes171.field({})['L25']
    c=ed.adjusted_camera(s,'L25',q);dg=bpy.context.evaluated_depsgraph_get()
    rays=[]
    for x in [320,540,625,688,760,810,880]:
        for y in [35,146,360,490,565]:
            n=c.matrix_world.to_3x3()@Vector(((x-450)*36./q['lens']/900,(299-y)*36./q['lens']/900,-1.))
            ok,p,normal,face,o,v=s.ray_cast(dg,c.matrix_world.translation,n.normalized(),distance=70.)
            if ok:rays.append([x,y,tuple(p),o.name,name(o,face),round((p-c.matrix_world.translation).length,3)])
    print('rays',[(r[0],r[1],r[3],r[4],r[5])for r in rays if r[1]==360],flush=True)
    with bpy.data.libraries.load(str(ed.lecture_trees.LIBRARY),link=False) as (a,d):d.collections=[ed.lecture_trees.GROUP]
    trees=d.collections[0];s.collection.children.link(trees);s.view_layers[0].update()
    match=[];summ=[];cafe={}
    for o in list(col.all_objects)+list(g.all_objects):
        if o.type!='MESH' or o.hide_render:continue
        t,ix=bvh(o)
        cafe[o]=(t,ix)
        for plant in trees.all_objects:
            if plant.type!='MESH' or plant.hide_render:continue
            tt,ix0=bvh(plant);over=t.overlap(tt)
            if not over:continue
            sample=[name(o,ix[h[0]])for h in over[::max(1,len(over)//9)][:10]]
            pts=np.array([plant.matrix_world@plant.data.polygons[ix0[h[1]]].center for h in over[::max(1,len(over)//1200)]])
            match.append([plant.name,o.name,len(over),sample,pts.min(0),pts.max(0)])
    print('trunks',len(trees.all_objects),'conflicts',len(match),str(match)[:394],flush=True)
    # Keep nearby faces with their component ID, sufficient for numerical resection and camera clearance.
    chart={};rows=[]
    for o,(acc,ix) in cafe.items():
        v=get_xyz(o);m=o.data;m.calc_loop_triangles()
        coords=v[pull(m.loop_triangles,'vertices','i',3)]
        g=(coords[:,:,0].min(1)<136.)&(coords[:,:,0].max(1)>118.)&(coords[:,:,1].max(1)>227.)&(coords[:,:,1].min(1)<252.)&(coords[:,:,2].min(1)<26.)
        if not np.any(g):continue
        chart['tri'+str(len(rows))]=coords[g]
        rows.append([o.name,int(g.sum())])
    np.savez_compressed(PLAN/'一教及餐厅实障.npz',**chart)
    write(VER/'一教相机邻体复验.json',dict(view=q,triangles=rows,rays=rays,clashes=match,tree_source=digest(ed.lecture_trees.LIBRARY)))
if __name__=='__main__':main()
