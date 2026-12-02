"""Independent planar ownership check and profiles from the two saved ground meshes."""
from __future__ import annotations

import gzip
from pathlib import Path
import json
import math

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
from shapely import union_all
from shapely.geometry import Point, Polygon,shape
from shapely.ops import nearest_points

DIR=Path(__file__).resolve().parent

def read(name):
    return json.loads((DIR/name).read_text(encoding='utf-8'))

def readz(name):
    with gzip.open(DIR/name,'rt',encoding='utf-8') as handler:
        return json.load(handler)

def coverage(obj):
    vertices=np.asarray(obj['vertices_xyz_v01'],dtype=float)
    candidates=[]
    for t in obj['triangles']:
        if (p:=Polygon(vertices[t,:2])).area>1.e-7:
            candidates.append(p)
    return union_all(candidates)


def main():
    m=read('model.json')
    source=read('平面高程与功能策划.json')
    report=read('保存实读及邻界验证.json')
    old=readz('邻475保存场地与底板读回.json.gz')
    current=readz('478保存底板地面回读.json.gz')
    if current['source_sha256']!=report['saved_blend_sha256']:
        raise ValueError('Coordinate audit is detached from the saved scene')
    body=coverage(current['collections']['PLATE-L1']).union(coverage(current['collections']['HALL-DECK']))
    oldbody=coverage(old['components']['PLATE-L1'])
    land=coverage(current['collections']['SITE-478-OWNED'])
    oldland=coverage(old['components']['COURTYARD-DISPLAY'])
    candidate_lines=[]
    near_a,near_b=nearest_points(body,oldbody)
    candidate_lines.append({'new_outline_xy':list(near_a.coords[0]),'old_outline_xy':list(near_b.coords[0]),'gap_m':near_a.distance(near_b)})
    ring=body.exterior
    for station in np.linspace(0,ring.length,max(10,math.ceil(ring.length/.525))):
        starter=ring.interpolate(float(station));end=nearest_points(starter,oldbody)[1]
        d=starter.distance(end)
        if .895<=d<=1.205:
            candidate_lines.append({'new_outline_xy':list(starter.coords[0]),'old_outline_xy':list(end.coords[0]),'gap_m':d})
    saved_site=current['collections']['SITE-478-OWNED']
    saved_xyz=np.asarray(saved_site['vertices_xyz_v01'],dtype=float)
    saved_faces=np.asarray(saved_site['triangles'],dtype=int)
    vectors=saved_xyz[saved_faces]
    cross=np.cross(vectors[:,1]-vectors[:,0],vectors[:,2]-vectors[:,0])
    inverted=int((cross[:,2]<-1e-7).sum())
    duplicate_area=float(cross[:,2].sum()*.5-land.area)
    prepared=readz('贺丹青堂可复现网格底稿.json.gz')['site']
    prepared_faces=np.asarray(prepared['faces'],dtype=int)
    exact_connectivity=(saved_faces.shape==prepared_faces.shape and np.array_equal(np.sort(prepared_faces,axis=1),np.sort(saved_faces,axis=1)))
    xyz=np.asarray(prepared['vertices'],dtype=float)
    basis=np.array([source['grid_basis_u'],source['grid_basis_v']]).T
    expected=xyz.copy()
    expected[:,:2]=np.array(source['center_v01_xy'])+xyz[:,:2]@basis.T
    maximum_saved_vertex_error=float(np.max(np.linalg.norm(expected-saved_xyz,axis=1))) if expected.shape==saved_xyz.shape else None
    terrain_verified=exact_connectivity and maximum_saved_vertex_error is not None and maximum_saved_vertex_error<.00003 and inverted==0 and abs(duplicate_area)<.0004
    inherited_topology={**prepared['topology'],'saved_connectivity_equivalent':bool(exact_connectivity),'saved_max_xyz_error_m':maximum_saved_vertex_error,
                        'num_saved_inverted_faces':inverted,'saved_duplicate_xy_face_sum_m2':duplicate_area,'passed':bool(terrain_verified)}
    land_dup=land.intersection(oldland).area
    body_dup=body.intersection(oldbody).area
    minimum=body.distance(oldbody)
    previous=source['outlines']
    frozen=shape(previous['frozen'])
    candidate=shape(previous['preview_full'])
    movement=report['seam_475_478_reopened_probes']
    seam_max=max((r['absolute_error_m'] for r in movement if r['absolute_error_m'] is not None),default=None)
    road=report['old_new_shared_road']
    passed=bool(terrain_verified and body_dup<.00008 and land_dup<.0045 and minimum>.895 and all(r['supported'] for r in road)
                and seam_max is not None and seam_max<=.022)
    summary={'passed':passed,'exact_scene_sha256':current['source_sha256'],'475_source_sha256':old['source_scene_sha256'],
             '478_saved_ground_floor_area_m2':body.area,'478_saved_vs_frozen_r001_IoU':body.intersection(frozen).area/body.union(frozen).area,
             '478_saved_vs_engineering_candidate_IoU':body.intersection(candidate).area/body.union(candidate).area,
             'both_footprints_overlap_m2':body_dup,'road_union_surface_xy_overlap_m2':land_dup,'old_new_planar_min_gap_m':minimum,
             'reference_numeric_tolerances':{'planar_ground_mesh_area_m2':.0045,'world_min_gap_rounding_m':.005,'seam_z_m':.022},
             'reopened_ground_to_ground_seam_length_m':source['coverage']['reusable_seam_length_m'],
             'saved_outline_gap_samples':candidate_lines[:30],'scene_combined_path_stations':len(road),'neighbor_z_joint_samples':len(movement),'max_seam_height_error_m':seam_max,
             'saved_owned_land_checks':inherited_topology,'source_independent':True}
    (DIR/'两栋同坐标地面实读.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

    cfg=Path('C:/Windows/Fonts/msyh.ttc')
    font_manager.fontManager.addfont(cfg)
    plt.rcParams['font.family']=font_manager.FontProperties(fname=cfg).get_name()
    plt.rcParams['axes.unicode_minus']=False
    fig,(a,b)=plt.subplots(2,1,figsize=(12,7.2),layout='constrained')
    fig.suptitle('478 与 475 · 保存网格的东侧路与门槛支承',fontsize=17,fontweight='bold')
    props=[]
    for i,r in enumerate(road):
        if i:
            previous=road[i-1]['xy_v01']
            distance=props[-1]+math.dist(previous,r['xy_v01'])
        else:distance=0.
        props.append(distance)
    for site,color in (('475','#947c5e'),('478','#537b79')):
        items=[(x,q['display_z_m']) for x,q in zip(props,road,strict=True) if q['site']==site]
        if items:
            a.plot(*zip(*items),lw=2,marker='.',markersize=3,color=color,label=site+' 保存地表')
    a.legend(loc='upper left',fontsize=9)
    a.grid(alpha=.2);a.set_xlabel('同一道路从 475 向 478 的相对距离 · m');a.set_ylabel('保存地面 Z · m')
    a.set_title('同一路面逐点向下读取')
    for plan,name,color in (('FROM-EAST-ROAD-STEPS','主路、三道踏步和门槛','#596c86'),('FROM-EAST-ACCESS-RAMP','另一路坡面与前台','#ac744e')):
        route=next(p['points'] for p in m['paths'] if p['id']==plan)
        length=[0.]
        for p,q in zip(route,route[1:]):
            length.append(length[-1]+math.dist(p[:2],q[:2]))
        b.plot(length,[q[2] for q in route],color=color,marker='.',lw=1.7,markersize=2,label=name)
    b.set_title('两入口线路对应模型实际路线采样点')
    b.set(xlabel='各自路径累计长度 · m',ylabel='保存支承 Z · m')
    b.grid(alpha=.2);b.legend(loc='lower right',fontsize=9)
    (DIR/'visual').mkdir(exist_ok=True)
    fig.savefig(DIR/'visual'/'东路与入口实读剖面.png',dpi=160,facecolor='#fafaf8',bbox_inches='tight')
    print(json.dumps(summary,ensure_ascii=False))
    if not passed:
        raise RuntimeError('Saved projected geometry or paired roads failed')

if __name__=='__main__':
    main()
