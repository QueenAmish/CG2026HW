"""Targeted contact sections and projected photographic surveys, preserving all parents."""
from pathlib import Path
import bpy,sys,math,numpy as np,os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from ground17 import pull
from north_io17 import get_xyz
from studies171 import available
from director17 import cam,import_groups
from front_hits171 import name
UP=Vector((0,0,-1))
def config():
    p=read(HIGH/'批次24/000283_161栋/骨架参数.json')
    origin=np.r_[p['origin_xy_m'],0.]
    a=math.radians(p['axis_deg_east_to_north']);r=np.array([[math.cos(a),math.sin(a),0.],[-math.sin(a),math.cos(a),0.],[0,0,1.]])
    e=p['entry'];return origin,r,e
def tree(o,origin=np.zeros(3),basis=np.eye(3)):
    xyz=(get_xyz(o)-origin)@basis.T
    m=o.data;m.calc_loop_triangles()
    ids=pull(m.loop_triangles,'vertices','i',3)
    return BVHTree.FromPolygons(xyz,ids,all_triangles=True),pull(m.loop_triangles,'polygon_index','i')
def hit(o,query,a,b):
    p=query[0].ray_cast((a,b,15.48),UP,30.)
    if p[0] is None:return -100.,''
    face=int(query[1][p[2]])
    k=o.data.polygons[face].material_index
    return float(p[0].z),o.material_slots[k].material.name
def entry(s,obs):
    origin,basis,e=config()
    o=obs['CAMPUS/TERRAIN/2/1/0'];key='000283';add=import_groups(s,LIBS/(key+'.blend'),['R17_Out_'+key])
    s.view_layers[0].update()
    parts=read(SHAPES/(key+'.json.gz'))['parts']['R17_Out_'+key]
    targets=['161-SOUTH-PORCH-APRON','L1-S-PORCH-DECK','161-SITE-STRUCTURAL-PLINTH']
    section={}
    for row in parts:
        item=row[0]
        if item not in targets:continue
        found=next(obj for obj in add[0].objects if obj.name==row[2])
        pack=(get_xyz(found)[row[3]:row[3]+row[4]]-origin)@basis.T
        section[item]={'lo':pack.min(0),'hi':pack.max(0),'points':pack}
    static=tree(o,origin,basis);xc=e['glazed_door_center_x'];v=-e['canopy_projection_m'];half=4.8
    xs=np.linspace(xc-6.,xc+6.,301);ys=np.array([-9.19,-8.25,-7.35,-6.5,-5.5,-4.6,-4.05,v-.014,v+.025,v+.15,v+.30,v+1,v+1.8,v+2.4,-.18])
    data=[[hit(o,static,x,y) for x in xs]for y in ys]
    mesh=(get_xyz(o)-origin)@basis.T
    m=o.data;faces=pull(m.loop_triangles,'vertices','i',3)
    cen=mesh[faces]
    keep=(cen[:,:,0].max(1)>xc-14.)&(cen[:,:,0].min(1)<xc+14.)&(cen[:,:,1].min(1)<1)&(cen[:,:,1].max(1)>-16.)
    polys=pull(m.loop_triangles,'polygon_index','i')[keep]
    mats=pull(m.polygons,'material_index','i')[polys]
    surfaces=[ma.material.name for ma in o.material_slots]
    np.savez_compressed(PLAN/'161南廊复核.npz',xyz=cen[keep],mat=mats,names=surfaces,x=xs,y=ys,h=[[val[0]for val in row]for row in data])
    write(VER/'161门廊承托预审.json',dict(raw_surface=cid(o),terrain_cache=digest(PLAN/'161南廊复核.npz'),
             deck=section,origin=origin,axes=basis,entry=e,sections=[dict(v=y,heights=row[::8])for y,row in zip(ys,data)]))
    print('front',[(round(float(k),2),round(h,3))for k,(h,_)in zip(xs[::10],data[7][::10])],flush=True)
def shore(s,obs):
    east=available()['T01']
    c=cam(s,'T01',east);s.camera=c;s.view_layers[0].update()
    proj=c.matrix_world.copy();origin=proj.translation.copy()
    dg=bpy.context.evaluated_depsgraph_get()
    # At 856 by 535. Aim at the fine triangular line, the dry shelf and the wet stones.
    rows=[]
    for x in range(11,856,15):
        for y in range(260,370,3):
            direction=proj.to_3x3()@Vector(((x-428)/856*36/east['lens'],(267.5-y)/856*36/east['lens'],-1.))
            ok,p,n,i,o,m=s.ray_cast(dg,origin,direction.normalized(),distance=15.)
            if not ok or o.type!='MESH':continue
            j=o.data.polygons[i].material_index
            rows.append((x,y,tuple(p),cid(o),o.material_slots[j].material.name if o.material_slots else '',i))
    write(VER/'园东湖前景湿岸取点.json',rows)
    print('east',len(rows),{t[3] for t in rows},flush=True)
    out={};names=[]
    for o in s.objects:
        if o.hide_render or o.type!='MESH' or not o.data.polygons:continue
        kind=o.get('r17_east_lake_shore_kind','')
        k=cid(o)
        if not (kind or k.startswith(('CAMPUS/TERRAIN','CAMPUS/R17','R17/BANK','SYSU-SC/B3','CAMPUS/PAVE/'))):continue
        box=np.array([o.matrix_world@Vector(a)for a in o.bound_box])
        l,b,h=box.min(0);r,t,z=box.max(0)
        if r<482 or t<-128 or l>596 or b>-38 or h>24 or z<15:continue
        mesh=o.data;mesh.calc_loop_triangles()
        coords=get_xyz(o)[pull(mesh.loop_triangles,'vertices','i',3)]
        pick=(coords[:,:,0].max(1)>=482)&(coords[:,:,1].max(1)>=-128)&(coords[:,:,0].min(1)<=596)&(coords[:,:,1].min(1)<=-38)
        if not pick.any():continue
        j=len(names)
        out['q'+str(j)]=coords[pick]
        out['m'+str(j)]=pull(mesh.loop_triangles,'material_index','i')[pick]
        names.append(dict(id=k,name=o.name,tag=kind,slots=[w.material.name for w in o.material_slots],n=int(pick.sum())))
    np.savez_compressed(PLAN/'园东湖近处碰撞.npz',**out)
    write(PLAN/'园东湖近处碰撞.json',names)
    print('saved sections',len(names),flush=True)
def main():
    file=TEMP/'联合景观.blend';assert digest(file)==read(VER/'联合景观合并复验.json')['sha256']
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.view_layers[0].update()
    obs={cid(o):o for o in s.objects if o.type=='MESH'}
    for g in s.collection.children:
        if '林'in g.name or '标志'in g.name or 'Massing'in g.name:g.hide_viewport=True
    s.view_layers[0].update()
    entry(s,obs);shore(s,obs)
if __name__=='__main__':main()
