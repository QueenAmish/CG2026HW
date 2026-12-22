"""Trace selected original sightlines against the reopened, unmodified white pass."""
from pathlib import Path
import sys,numpy as np,bpy,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project17 import *
from white_views17 import lib,STAGE,WITH,cam
from views17 import steps
SAMPLES={
    'L02':[(277,336),(280,326),(294,368),(233,368),(480,487),(165,345),(186,348),(174,365),(202,493),(246,450),(720,371),(771,138)],
    'L06':[(684,578),(791,573),(634,570),(641,626),(740,610),(502,582),(815,482),(513,455),(930,507),(340,574)],
    'W01':[(258,443),(478,426),(521,442),(535,413),(572,431),(327,406),(375,451),(344,462),(611,476),(739,457)],
    'W02':[(285,370),(573,365),(515,441)],
    'N01':[(198,602),(416,585),(547,631),(607,618),(709,615),(175,600)],
    'N02':[(249,365),(411,361),(460,321),(389,415),(80,545)],
    'E02':[(527,345),(661,157)],'E04':[(528,525),(525,332)],'D01':[(530,352)],'D03':[(528,329)],
    'H08':[(390,460),(464,386),(350,523)],'H01':[(334,615),(503,572),(146,539)],
    'S04':[(253,512),(685,536),(490,558)]}
def points(o):
    dat=np.empty(len(o.data.vertices)*3,'f');o.data.vertices.foreach_get('co',dat)
    return dat.reshape(-1,3)@np.array(o.matrix_world.to_3x3()).T+np.array(o.matrix_world.translation)
def facets(o):
    me=o.data;me.calc_loop_triangles();faces=np.empty(len(me.loop_triangles)*3,'i')
    me.loop_triangles.foreach_get('vertices',faces)
    return faces.reshape(-1,3)
def trace(s,codes,rays,pt):
    allparts={};selected=set(codes);out={}
    target=[o for o in s.objects if o.type=='MESH' and not o.hide_render and len(o.data.polygons) and
         (code(o) in selected or cid(o).startswith(('CAMPUS/','R17/')) or any(c.name.endswith(('R03 · 精修接入','实景支持的石板与场地细部','亲新广场与样段接续')) for c in o.users_collection))]
    values=[[]for _ in rays]
    for ob in target:
        if ob.parent and ob.parent.hide_render:continue
        glob=np.array([ob.matrix_world@Vector(u) for u in ob.bound_box])
        lo,hi=glob.min(0),glob.max(0)
        if not np.isfinite(glob).all():continue
        part=code(ob)
        if part not in selected and not cid(ob).startswith(("CAMPUS/TERRAIN/","CAMPUS/PAVE/","CAMPUS/R17/","SYSU-SC/B3A-01","R17/")):continue
        pos,vec,limit=pt
        ev=np.where(np.abs(vec)>.000001,vec,np.float64(.000001))
        a=(lo-pos)/ev;b=(hi-pos)/ev
        ok=np.flatnonzero(np.minimum(np.maximum(a,b).min(1),limit)>=np.maximum(np.minimum(a,b).max(1),0.))
        if not len(ok):continue
        xyz=points(ob);faces=facets(ob)
        if not len(faces):continue
        bvh=BVHTree.FromPolygons(xyz.tolist(),faces.tolist(),all_triangles=True)
        for j in ok:
            x,n,i,d=bvh.ray_cast(pos[j],vec[j],limit[j])
            if x is None:continue
            face=ob.data.loop_triangles[i];slot=face.material_index
            m=ob.material_slots[slot].material if len(ob.material_slots)>slot else None
            values[j].append({"owner":cid(ob),"part":part,"name":ob.name,"position":list(x),"distance":float(d),"normal":list(n),
                "triangle":xyz[faces[i]],"slot":int(slot),"material":m.name if m else None,"index":int(i)})
    for q,items in zip(rays,values):out[q]=sorted(items,key=lambda h:h['distance'])[:5]
    return out
def run(output='问题像素与地面控制.json'):
    plan=read(PRE/'分区放行.json')
    views=steps();results={}
    for g in plan['regions']:
        paths=[k for k in SAMPLES if views[k]['group']==g]
        if not paths:continue
        bpy.ops.wm.open_mainfile(filepath=str(STAGE),load_ui=False,use_scripts=False)
        s=bpy.context.scene;codes=plan['regions'][g]['parts']
        queries=[];orig=[];direction=[];dist=[]
        for key in paths:
            q=views[key]
            c=cam(s,key,q);m=c.matrix_world.copy();eye=m.translation.copy();origin=np.array(eye)
            xy=np.array(q['aim'][:2]);axis=xy-origin[:2];axis=axis/max(.00001,np.linalg.norm(axis))
            for j in (-16,-9,-3,0,3,5,9,13,24):
                at=origin[:2]+j*axis
                for h in (69.,min(45.,eye.z+1.5)):
                    queries.append(f'{key}-grade{j}-{int(h)}');orig.append([at[0],at[1],h]);direction.append([0.,0.,-1.]);dist.append(110.)
            for x,y in SAMPLES[key]:
                u,v=(x-528)/1056,(330-y)/1056
                if q.get('ortho'):
                    start=m@Vector((u*q['ortho'],v*q['ortho'],0.));d=m.to_3x3()@Vector((0.,0.,-1.))
                else:
                    start=eye;d=(m.to_3x3()@Vector((u*36/q['lens'],v*36/q['lens'],-1.))).normalized()
                queries.append(key+'-'+str(x)+'-'+str(y));orig.append(list(start));direction.append(list(d));dist.append(225.)
        for code1 in codes:
            b=read(R09/'装配记录'/(code1+'.json'))['bounds_xyz']
            if any(np.linalg.norm(np.mean(b,axis=0)[:2]-np.array(views[k]['aim'][:2]))<110 for k in paths):lib(s,code1,WITH)
        s.view_layers[0].update()
        hits=trace(s,codes,queries,(np.asarray(orig),np.asarray(direction),np.asarray(dist)))
        results.update(hits);write(PRE/output,results)
        print(g,len(queries),len(s.objects),flush=True)
if __name__=='__main__':run()
