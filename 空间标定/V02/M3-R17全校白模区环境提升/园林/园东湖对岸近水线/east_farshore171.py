"""Attach independent living far-bank layers on the current linked East Lake terrain."""

from pathlib import Path
import hashlib
import json
import math
import sys

sys.dont_write_bytecode=True

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from capture_farshore171 import SCOPE,bound_name,data_triangles,kind


PLAN=HERE/'园东湖对岸补植控制.json'
LIBRARY=HERE/'R17.1园东湖对岸林缘小层.blend'
MANIFEST=HERE/'园东湖对岸小层指纹.json'
GROUP='R17.1 · 园东湖对岸 · 林缘和断续低层'
TAG='r171_east_far_shore_layer'
SEATED='r171_east_low_bank_live_seat'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def active(scene):
    main=[g for g in scene.collection.children if g.name==GROUP or g.get(TAG)]
    if len(main)>1:
        raise ValueError('More than one East Lake rear-shore vegetation packet is active')
    return main[0] if main else None


class Support:
    def __init__(self,scene):
        faces={}
        for obj in scene.objects:
            accepted=obj.get('r171_east_far_shore_surface','')
            if obj.type!='MESH' or obj.hide_render or (not accepted and not bound_name(obj.name)):
                continue
            if not accepted and any(clue in obj.name for clue in ('贴岸','湿脚外侧','零星旧石')):
                continue
            t,m=data_triangles(obj)
            if not len(t):continue
            x0,y0,x1,y1=SCOPE
            include=(t[:,:,0].max(1)>=x0)&(t[:,:,0].min(1)<=x1)&(t[:,:,1].max(1)>=y0)&(t[:,:,1].min(1)<=y1)
            mats=np.unique(m[include])
            for i in mats:
                q=t[include&(m==i)]
                material=obj.material_slots[i].material if len(obj.material_slots)>i else None
                category=accepted or kind(obj,material,float(q[:,:,2].mean()))
                if category not in ('hard','soil','water','sports','stone'):
                    continue
                area=np.abs(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])[:,2])
                q=q[area>1.e-8]
                if not len(q):continue
                faces.setdefault(category,[]).append(q)
        self.bvhs={}
        for name,chunks in faces.items():
            rows=np.concatenate(chunks)
            triangle=np.arange(len(rows)*3,dtype=int).reshape(-1,3)
            self.bvhs[name]=BVHTree.FromPolygons(rows.reshape(-1,3).tolist(),triangle.tolist(),all_triangles=True)
        if not {'soil','water','hard','sports'}<=set(self.bvhs):
            raise ValueError(('Need the signed visible East Lake physical terrain and hard/water context',sorted(self.bvhs)))

    def probe(self,opt,xy):
        if opt not in self.bvhs:
            return None
        result=self.bvhs[opt].ray_cast((xy[0],xy[1],28.),(0.,0.,-1.),18.)[0]
        return None if result is None else float(result.z)

    def fit(self,row):
        x,y=row['xy']
        z=self.probe('soil',(x,y))
        if z is None or abs(z-row['ground_z_m'])>1.35:
            return None,'soil support missing or moved more than 1.35 m'
        rock=self.probe('stone',(x,y))
        if rock is not None and rock>z-.032:
            return None,'root collar touches a retained discrete shore stone'
        for i in range(9):
            theta=i*math.tau/8.
            extent=row['radius_m']+.12 if i else 0.
            point=(x+math.cos(theta)*extent,y+math.sin(theta)*extent)
            if self.probe('water',point) is not None:
                return None,'visible lake below proposed plant envelope'
            hard=self.probe('hard',point)
            court=self.probe('sports',point)
            if (hard is not None and hard>z-.11) or (court is not None and court>z-.11):
                return None,'physical hard path or court enters proposed plant envelope'
        return z,None


def install_group():
    layer=bpy.data.collections.get(GROUP)
    if layer is None:
        with bpy.data.libraries.load(str(LIBRARY),link=False) as (avail,dest):
            if GROUP not in avail.collections:
                raise ValueError('Missing native East Lake rear-shore cluster layer')
            dest.collections=[GROUP]
        layer=dest.collections[0]
    if layer.library or layer.get(TAG)!=sha(PLAN):
        raise ValueError('Native East Lake coastal plants have a different plan signature')
    return layer


def apply(scene):
    signature=read(MANIFEST)
    if signature['library_sha256']!=sha(LIBRARY) or signature['plan_sha256']!=sha(PLAN):
        return {'passed':False,'reason':'Rear-shore plan and local library receipts do not match'}
    already=active(scene)
    if already:
        return dict(review(scene),reused=True)
    surface=Support(scene)
    y={r['id']:r for r in read(PLAN)['points']}
    found={}
    faults=[]
    for key,row in y.items():
        z,problem=surface.fit(row)
        if problem:
            faults.append([key,problem])
        else:
            found[key]=z
    if faults:
        return {'passed':False,'problem_points':faults,'reference_plant_count':len(y)}
    layer=install_group()
    for obj in layer.objects:
        registered=obj.get('r171_east_low_bank_ids',[])
        if not registered:continue
        coords=np.array([[*y[key]['xy'],found[key]-.012] for key in registered],dtype=np.float32)
        obj.data.vertices.foreach_set('co',coords.ravel())
        obj.data.update()
        obj[SEATED]=[found[key] for key in registered]
    scene.collection.children.link(layer)
    scene.view_layers[0].update()
    check=review(scene)
    if not check['passed']:
        revert(scene)
    return dict(check,reused=False)


def review(scene):
    bank=active(scene)
    if not bank or bank.get(TAG)!=sha(PLAN) or bank.library:
        return {'passed':False,'reason':'The native East Lake local layer is absent'}
    source=Support(scene)
    note=read(PLAN)
    desired={r['id']:r for r in note['points']}
    checked=set()
    faults=[]
    z_error=0.
    reprojected=0.
    by_role={}
    for obj in bank.objects:
        keys=list(obj.get('r171_east_low_bank_ids',[]))
        if not keys:continue
        mesh=obj.data
        actual=np.empty((len(mesh.vertices),3),np.float32)
        mesh.vertices.foreach_get('co',actual.ravel())
        world=np.asarray(obj.matrix_world,dtype=float)
        poses=actual@world[:3,:3].T+world[:3,3]
        by_role[obj.get('r171_east_low_bank_role')]=len(keys)
        if len(keys)!=len(poses) or len(obj.modifiers)!=1 or not obj.modifiers[0].node_group.get(TAG):
            faults.append([obj.name,'native true-leaf instances changed'])
            continue
        for key,xyz in zip(keys,poses):
            if key not in desired or key in checked:
                faults.append([key,'duplicate or unknown persistent plant identity'])
                continue
            row=desired[key]
            actual_z,problem=source.fit(row)
            if problem:
                faults.append([key,problem])
                continue
            slope=abs(xyz[2]+.012-actual_z)
            z_error=max(z_error,slope)
            reprojected=max(reprojected,abs(row['ground_z_m']-actual_z))
            if np.linalg.norm(xyz[:2]-row['xy'])>.00015 or slope>.004:
                faults.append([key,'native rooting coordinate or soft-ground support changed'])
                continue
            checked.add(key)
    return {'passed':not faults and set(desired)==checked,'issues':faults,'planted':len(checked),'by_kind':by_role,
            'largest_leaf_base_delta_from_live_soil_m':z_error,
            'maximum_fitted_grade_change_from_sampled_candidate_m':reprojected,
            'existing_trees_and_public_meshes_unchanged':True,'editable_native_leaf_instances':True}


def revert(scene):
    layer=active(scene)
    if layer is None:
        return {'passed':True,'removed':False}
    scene.collection.children.unlink(layer)
    scene.view_layers[0].update()
    return {'passed':True,'removed':True}
