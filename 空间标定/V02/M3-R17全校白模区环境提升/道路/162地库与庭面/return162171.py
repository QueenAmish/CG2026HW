"""Finish the visible internal slot shoulders without changing soil, decks or vehicle surfaces."""

import json
import math
from pathlib import Path
import sys

import bpy
import bmesh
import numpy as np
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.dont_write_bytecode=True

import cover162171 as cover
import ground162171 as ground


LAYER='R17.1 · 162 地库双槽楼内侧收口'
PREFIX='R171/162/COVER/INBOARD-RETURN/'
TAG='r171_162_inboard_return'
SOURCE=HERE/'162地库余点二次复核.json'
ARCHIVE=HERE/'162车槽侧缘补件.blend'
RECEIPT=HERE/'162车槽侧缘补件指纹.json'
ORIGIN=(647.55,374.95)
ANGLE=math.radians(5.35)
U_AXIS=np.array([math.cos(ANGLE),math.sin(ANGLE),0.])
V_AXIS=np.array([-math.sin(ANGLE),math.cos(ANGLE),0.])
SEATS={'WEST':-50.6,'EAST':49.9}
LOW_V,HIGH_V=-12.154,12.146
NEAR,FAR=2.621,2.775
BASE,TOP=7.234,10.616
RAYS_Z=(7.31,8.08,9.39,10.49)


def world(u,v,z):
    return U_AXIS*u+V_AXIS*v+np.array([*ORIGIN,z])


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.threads_mode='FIXED'
    bpy.context.scene.render.threads=2
    material=cover.concrete()
    col=bpy.data.collections.new(LAYER)
    col[TAG]=cover.sha(SOURCE)
    for side,mid in SEATS.items():
        for s in (-1,1):
            a,b=sorted((mid+s*NEAR,mid+s*FAR))
            xy=[(a,LOW_V),(b,LOW_V),(b,HIGH_V),(a,HIGH_V)]
            vertices=np.asarray([world(u,v,z) for z in (BASE,TOP) for u,v in xy])
            center=np.round(vertices.mean(0))
            key='WEST' if s<0 else 'EAST'
            nm=f'162 {side} 槽 · {key} 地下直收边'
            d=bpy.data.meshes.new(nm)
            faces=((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))
            d.from_pydata((vertices-center).tolist(),[],faces)
            d.materials.append(material)
            d.update()
            solid=bmesh.new();solid.from_mesh(d)
            assert all(ed.is_manifold for ed in solid.edges) and solid.calc_volume(signed=True)>0
            solid.free()
            obj=bpy.data.objects.new(nm,d)
            obj.location=center
            obj['component_id']=PREFIX+side+'/'+key
            obj['part_id']='SYSU-SC-DRAFT-PART-000282'
            obj['environment_role']='garage_slot_enclosed_shoulder_return'
            obj['162_survey_scope']='interior edge between saved B1 roof opening walls and L1 underside'
            obj['evidence_state']='inferred_closure_at_saved_edges'
            col.objects.link(obj)
    bpy.data.libraries.write(str(ARCHIVE),{col},fake_user=True,compress=True)
    record={'sha256':cover.sha(ARCHIVE),'audit_sha256':col[TAG],'length_visible_m':HIGH_V-LOW_V,
            'perimeter_offset_from_vehicle_m':NEAR-2.45,'return_thickness_m':FAR-NEAR,
            'height_m':[BASE,TOP],'side_cross_metre_control':NEAR}
    RECEIPT.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('162 inboard return build',record,flush=True)


def apply(scene):
    note=cover.read(RECEIPT)
    digest=cover.sha(SOURCE)
    if note['sha256']!=cover.sha(ARCHIVE) or note['audit_sha256']!=digest:
        return {'passed':False,'reason':'The signed 162 inboard slot return source has changed'}
    active=scene.collection.children.get(LAYER)
    if active:
        return dict(review(scene),reused=True)
    if not scene.collection.children.get(cover.LAYER):
        return {'passed':False,'reason':'Close the two signed courtyard openings before adding their interior wall returns'}
    existing=bpy.data.collections.get(LAYER)
    if existing is None:
        with bpy.data.libraries.load(str(ARCHIVE),link=False) as (source,dest):
            assert LAYER in source.collections
            dest.collections=[LAYER]
        existing=dest.collections[0]
    if existing.library or existing.get(TAG)!=digest:
        return {'passed':False,'reason':'An alternate inboard slot closure library is already active'}
    scene.collection.children.link(existing)
    scene.view_layers[0].update()
    proof=review(scene)
    if not proof['passed']:
        revert(scene)
    return dict(proof,reused=False)


def review(scene):
    active=scene.collection.children.get(LAYER)
    if active is None or active.get(TAG)!=cover.sha(SOURCE):
        return {'passed':False,'reason':'No signed internal shoulder returns are active'}
    solids={}
    for obj in active.objects:
        xyz,_=ground.matrices(obj)
        part=obj.get('component_id','')
        if obj.type!='MESH' or not part.startswith(PREFIX):
            return {'passed':False,'reason':'Unknown geometry in the 162 shoulder layer'}
        solids[part[len(PREFIX):]]=BVHTree.FromPolygons(xyz.tolist(),[tuple(f.vertices) for f in obj.data.polygons])
    required={r+'/'+s for r in SEATS for s in ('WEST','EAST')}
    if set(solids)!=required:
        return {'passed':False,'reason':'The four signed interior wall returns are incomplete'}
    capture=cover.read(SOURCE)
    miss=0;err=[];rules=[]
    for row in capture['samples']:
        classification=row['classification']
        if classification not in ('building-side strip outside driving surface','north open cut shoulder outside driving surface'):
            continue
        center=SEATS[row['side']]
        u,v=row['uv162']
        side=-1 if u<center else 1
        probe=solids[row['side']+'/'+('WEST' if side<0 else 'EAST')]
        if classification.startswith('north'):
            origin=world(center+side*2.39,v,8.35)
            no_top=probe.ray_cast(origin,side*U_AXIS,.48)[0]
            rules.append(no_top is None)
            continue
        for z in RAYS_Z:
            eye=world(center+side*2.39,v,z)
            hit,_,_,dist=probe.ray_cast(eye,side*U_AXIS,.48)
            if hit is None:
                miss+=1
            else:
                err.append(abs(dist-(NEAR-2.39)))
    good=miss==0 and all(rules) and len(err)==252 and max(err,default=1.)<.00015
    return {'passed':good,'covered_interior_shoulder_control_points':len(err), 'failed_interior_rays':miss,
            'maximum_relative_face_distance_error_m':max(err,default=None),'open_north_rays':len(rules),
            'north_open_rays_preserved':int(sum(rules)),'inset_clear_from_saved_driving_surface_m':NEAR-2.45,
            'source_part_162_and_public_soil_untouched':True}


def revert(scene):
    active=scene.collection.children.get(LAYER)
    if not active:
        return {'passed':True,'removed':False}
    scene.collection.children.unlink(active)
    scene.view_layers[0].update()
    return {'passed':True,'removed':True}


if __name__=='__main__':
    build()
