"""Editable pre-pack stair profile and the separately appended exterior apron."""

from collections import defaultdict,deque
from pathlib import Path
import json
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from l02_data import ASSET,BANK,GROUP,IDENTITY,REGISTRY,cid,read


STEP="west_gate_stone_risers_and_bearing_landing"
DRIP="west_gate_stone_drip_and_riser_joints"
RAIL="west_gate_nosings_rails_and_baseplates"
PARTS=(STEP,DRIP,RAIL)
FLAG="r171_l02_roads"
OLD_S=(-4.5061,-2.725,-2.180,-1.635,-1.090,-.545,0.)
NEW_S=(-4.5061,-4.2061,-3.9261,-3.6461,-3.3661,-3.0861,-2.8061)
AXIS=read(BANK)["axis"]
S=Vector((*AXIS["s"],0.))
U=Vector((*AXIS["u"],0.))
ORIGIN=Vector((*AXIS["toe"],0.))
TREAD_Z=(17.31708,17.40766,17.49823,17.58881,17.67939,17.77)


def to_suz(world):
    v=world-ORIGIN
    return np.asarray((v.dot(S),v.dot(U),world.z))


def from_suz(s,u,z):
    p=ORIGIN+S*s+U*u
    p.z=z
    return p


def shift(s):
    if s<OLD_S[0]:
        return s
    if s>OLD_S[-1]:
        return NEW_S[-1]+s
    return float(np.interp(s,OLD_S,NEW_S))


def locate(scene):
    direct={cid(o):o for o in scene.objects if cid(o) in PARTS or o.name in PARTS}
    if len(direct)==len(PARTS):
        return {cid(obj) if cid(obj) in PARTS else obj.name:
                (obj,list(range(len(obj.data.vertices))),list(range(len(obj.data.polygons))))
                for obj in direct.values()}
    row={v[0]:v for vals in read(REGISTRY)["parts"].values() for v in vals if v[0] in PARTS}
    found={}
    for key,r in row.items():
        matches=[o for o in scene.objects if o.name==r[2] or cid(o)=="R17/DISPLAY/"+r[2]]
        if len(matches)!=1 or len(matches[0].data.vertices)<r[3]+r[4]:
            raise ValueError(f"L02 需要完整的一教可编辑构件或当期合批外观 {key}")
        found[key]=(matches[0],list(range(r[3],r[3]+r[4])),list(range(r[5],r[5]+r[6])))
    return found


def islands(mesh,ids,faces):
    adjacent=defaultdict(set)
    for i in faces:
        fx=mesh.polygons[i].vertices
        for a,b in zip(fx,(*fx[1:],fx[0])):
            adjacent[a].add(b)
            adjacent[b].add(a)
    remaining=set(ids)
    while remaining:
        seed=remaining.pop()
        group=[seed]
        queue=deque([seed])
        while queue:
            p=queue.popleft()
            linked=adjacent[p]&remaining
            group.extend(linked)
            queue.extend(linked)
            remaining-=linked
        yield group


def rail_pipe(axis_points):
    sz=axis_points[:,[0,2]]
    center=sz.mean(0)
    curved=sz-center
    _,_,direction=np.linalg.svd(curved,full_matrices=False)
    old=direction[0]
    span=curved@old
    low,high=center+min(span)*old,center+max(span)*old
    left=np.array([shift(low[0]),low[1]])
    right=np.array([shift(high[0]),high[1]])
    longitudinal=right-left
    new=longitudinal/np.linalg.norm(longitudinal)
    lateral_old=np.array([-old[1],old[0]])
    lateral_new=np.array([-new[1],new[0]])
    t=(span-min(span))/np.ptp(span)
    normal=curved@lateral_old
    transformed=left+t[:,None]*longitudinal+normal[:,None]*lateral_new
    result=axis_points.copy()
    result[:,0],result[:,2]=transformed[:,0],transformed[:,1]
    return result


def deform(role,mesh,ids,face_area,mat):
    before={i:to_suz(mat@mesh.vertices[i].co) for i in ids}
    if role==STEP:
        return {i:(shift(s),u,z) for i,(s,u,z) in before.items()}
    result={}
    for group in islands(mesh,ids,face_area):
        a=np.asarray([before[i] for i in group])
        spans=np.ptp(a,axis=0)
        if role==RAIL and spans[0]>.65 and spans[1]<.22 and spans[2]>.25:
            new=rail_pipe(a)
        else:
            new=a.copy()
            center=float((a[:,0].min()+a[:,0].max())*.5)
            new[:,0]+=shift(center)-center
        result.update(zip(group,new))
    return result


def review_building(scene):
    source=locate(scene)
    obj,ids,face_ids=source[STEP]
    all_local=np.asarray([to_suz(obj.matrix_world@obj.data.vertices[i].co) for i in ids])
    ends=[]
    for z in TREAD_Z:
        values=all_local[abs(all_local[:,2]-z)<.003,0]
        ends.append(round(float(values.max()),6) if len(values) else None)
    passed=all(x is not None and abs(x-y)<.006 for x,y in zip(ends,NEW_S[::-1][:-1],strict=True))
    transform=obj.matrix_world
    indices={i:k for k,i in enumerate(ids)}
    verts=[transform@obj.data.vertices[i].co for i in ids]
    faces=[list(indices[i] for i in obj.data.polygons[p].vertices) for p in face_ids]
    entry=BVHTree.FromPolygons(verts,faces)
    anchors=[]
    for i,(a,b) in enumerate(zip(NEW_S[::-1][:-1],NEW_S[::-1][1:])):
        for u in (-6.89,0.,6.89):
            s=(a+b)*.5
            p=from_suz(s,u,TREAD_Z[i])
            h,*_=entry.ray_cast(p+Vector((0,0,.02)),Vector((0,0,-1)),.06)
            matches=h is not None and abs(h.z-TREAD_Z[i])<.002
            anchors.append({"level":i+1,"s":s,"u":u,"xyz":[round(t,5) for t in p],
                            "mesh_z":round(h.z,6) if h is not None else None,"passed":matches})
    passed=passed and all(a["passed"] for a in anchors)
    return {"passed":passed,"profile_s":ends,"rises":len(TREAD_Z),"top_z":float(all_local[:,2].max()),
            "geometry_parts":list(source),"width_m":round(float(np.ptp(all_local[:,1])),5),
            "route_anchors":anchors}


def apply_building(scene):
    """Reprofile the three editable components before a private 000291 is packed."""
    scene.view_layers[0].update()
    if review_building(scene)["passed"]:
        return {"applied":False,"geometry_parts":list(PARTS),"reprofiled":True}
    found=locate(scene)
    obj,ids,_=found[STEP]
    old=np.asarray([to_suz(obj.matrix_world@obj.data.vertices[i].co) for i in ids])
    if abs(float(old[:,0].max())-OLD_S[-1])>.008 or abs(float(old[:,2].max())-TREAD_Z[-1])>.004:
        raise ValueError("L02 梯脚或入口平面已另有几何改动")
    objects={obj.name:obj for obj,_,_ in found.values()}
    for o in objects.values():
        if o.data.users>1:
            o.data=o.data.copy()
    for role,(o,indices,faces) in found.items():
        matrix=o.matrix_world.copy()
        inverse=matrix.inverted()
        patch=deform(role,o.data,indices,faces,matrix)
        for i,(s,u,z) in patch.items():
            o.data.vertices[i].co=inverse@from_suz(s,u,z)
        o.data.update()
    scene.view_layers[0].update()
    proof=review_building(scene)
    if not proof["passed"]:
        raise ValueError(f"西阶六跑几何复查失败：{proof}")
    return {"applied":True,"geometry_parts":list(PARTS),"reprofiled":True}


def group(scene):
    return next((c for c in scene.collection.children if c.get(FLAG)==1),None)


def apply_site(scene):
    """Append the public forecourt piece once the corrected 000291 is in the same scene."""
    if (ready:=group(scene)) is not None:
        return {"applied":False,"components":len(ready.objects)}
    if not review_building(scene)["passed"]:
        raise ValueError("先接入已收短西阶的 000291 建筑外观")
    now=bpy.data.collections.get(GROUP)
    if now is None:
        with bpy.data.libraries.load(str(ASSET),link=False) as (src,dst):
            dst.collections=[GROUP] if GROUP in src.collections else []
        if not dst.collections:
            raise ValueError("未找到西阶外侧补坪独立小库")
        now=dst.collections[0]
    if now.get(FLAG)!=1:
        raise ValueError("西阶外侧补坪集合不是本站签版")
    scene.collection.children.link(now)
    return {"applied":True,"components":len(now.objects)}


def rollback_site(scene):
    now=group(scene)
    if now:
        scene.collection.children.unlink(now)
    return {"unlinked":bool(now)}


def chart(scene):
    data=locate(scene)
    apron=group(scene)
    mats=list(apron.objects) if apron else []
    root_sources=[o for o in scene.objects if cid(o) in {"CAMPUS/TERRAIN/0/1/0","CAMPUS/R06/ENTRY/000291"}]
    data_trees={}

    def tree(obj,ids=None):
        matrix=obj.matrix_world
        vert=[matrix@v.co for v in obj.data.vertices]
        selected=obj.data.polygons if ids is None else (obj.data.polygons[i] for i in ids)
        return BVHTree.FromPolygons(vert,[list(p.vertices) for p in selected])

    host,_,ids=data[STEP]
    data_trees[STEP]=tree(host,ids)
    for obj in root_sources+mats:
        data_trees[cid(obj)]=tree(obj)

    def hits(s,u):
        start=from_suz(s,u,19.25)
        seen=[]
        for k,mesh in data_trees.items():
            hit,*_=mesh.ray_cast(start,Vector((0,0,-1)),5.)
            if hit:
                seen.append((float(hit.z),k))
        return sorted(seen,reverse=True)

    rows=[]
    m=0
    for u in (-7.32,-6.,-4.0,-2.,0.,2.,4.,6.,7.32):
        a=[[round(t,5),hits(t,u)] for t in np.linspace(NEW_S[-1]-.035,.12,173)]
        m+=sum(not h for s,h in a)
        rows.append({"u":u,"sections":a})
    ends=[]
    for side in (-1,1):
        for s in np.linspace(NEW_S[-1]+.06,-.09,13):
            left,right=hits(s,side*7.421),hits(s,side*7.48)
            ends.append({"side":"north" if side>0 else "south","s":float(s),
                         "inboard":left[:1],"outside":right[:1],
                         "edge_difference_m":round(left[0][0]-right[0][0],6) if left and right else None})
    return rows,m,ends


def review_site(scene):
    scene.view_layers[0].update()
    base=review_building(scene)
    if not base["passed"] or group(scene) is None:
        return {"passed":False,"building":base,"ground_group":bool(group(scene))}
    profiles,holes,end_profiles=chart(scene)
    max_jump=0.
    true_controls=0
    for lane in profiles:
        rows=lane["sections"]
        for (s0,a),(s1,b) in zip(rows[1:],rows[2:]):
            if a and b and s0>NEW_S[-1]+.005:
                max_jump=max(max_jump,abs(b[0][0]-a[0][0]))
                true_controls+=1
    return {"passed":holes==0 and max_jump<.027,"building":base,"forecourt_controls":true_controls,
            "empty_support_locations":holes,"apron_local_max_step_m":max_jump,
            "profiles":profiles,"south_north_ends":end_profiles}


apply=apply_site
review=review_site
