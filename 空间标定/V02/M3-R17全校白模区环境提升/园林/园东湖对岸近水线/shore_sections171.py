"""Publish the exact far-bank/water controls separately from the optional planted ecology."""

import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, mapping, box

from plan_farshore171 import HERE, DATA, RECORD, AUDIT, WATER, Surface, read, write, readback, finite, sha


OFFSETS=np.array([-4.0,-2.,-1.,-.55,-.22,-.08,.025,.085,.15,.28,.48,.72,1.0,1.5,2.,3.,4.,6.,8.,11.,14.])
SECTION=HERE/'园东湖西北岸原岸与水位控制.json'
SPATIAL=HERE/'园东湖实测岸线水面与问题树脚.geojson'


def main():
    note,areas,water,hard,free=readback()
    native=np.load(DATA)
    banks={}
    for sense in ('WEST','NORTH'):
        picked=[native[key] for key,v in note['sources'].items() if v['identity']==f'R17/EAST-LAKE/{sense}/BANK']
        banks[sense]=Surface(np.concatenate(picked))
    checks=[]
    normals={'WEST':np.array([-1.,0.]),'NORTH':np.array([0.,1.])}
    for side,control in [('WEST',np.arange(-106.,-72.,2.)),('NORTH',np.arange(486.,551.,3.))]:
        for val in control:
            chord=LineString([(461.,val),(553.,val)]) if side=='WEST' else LineString([(val,-105.),(val,-43.)])
            hit=water.intersection(chord)
            spans=[hit] if hit.geom_type=='LineString' else [l for l in hit.geoms if l.geom_type=='LineString'] if hasattr(hit,'geoms') else []
            if not spans:continue
            vertices=np.concatenate([np.asarray(g.coords) for g in spans])
            at=np.argmin(vertices[:,0]) if side=='WEST' else np.argmax(vertices[:,1])
            rim=vertices[at]
            xy=rim+OFFSETS[:,None]*normals[side]
            ground=areas['soil'].sample(xy)
            bank=banks[side].sample(xy)
            original_water=areas['water'].sample(xy)
            hard_surface=np.maximum(areas['hard'].sample(xy),areas['sports'].sample(xy))
            section={'id':f'{side}_{val:.2f}','side':side,'fixed_section_axis_m':float(val),
                     'water_edge_xy':rim.tolist(),'inland_unit_vector':normals[side].tolist(),
                     'fields':['distance_to_live_water_edge_m','x_world','y_world','actual_public_soil_z_m',
                               'previous_native_bank_top_z_m','actual_water_mesh_z_m','hard_or_court_top_z_m'],
                     'samples':[[float(distance),float(x),float(y),finite(s),finite(b),finite(v),finite(h)]
                                for distance,(x,y),s,b,v,h in zip(OFFSETS,xy,ground,bank,original_water,hard_surface)]}
            checks.append(section)
    risk=read(AUDIT)
    features=[{'type':'Feature','geometry':mapping(water), 'properties':{'kind':'live_water_projection',
               'source_z_m':WATER,'vertical_status':'saved display only','environment_sha256':note['native_environment_sha256']}}]
    for sense,bank in banks.items():
        features.append({'type':'Feature','geometry':mapping(bank.outline()),'properties':{
            'kind':'prior_native_bank','side':sense,'lowest_vertex_z_m':float(bank.xyz[:,:,2].min()),
            'highest_vertex_z_m':float(bank.xyz[:,:,2].max())}})
    for section in checks:
        samples=section['samples']; h=section['water_edge_xy']; a=samples[0]; b=samples[-1]
        features.append({'type':'Feature','geometry':mapping(LineString([(a[1],a[2]),(b[1],b[2])])),
                         'properties':{'kind':'sampled_cross_section','key':section['id'],'water_xy':h}})
    true_points=[]
    for row in risk['water_before_toe_or_xy_below_problem']:
        x,y,z=row['point']
        features.append({'type':'Feature','geometry':mapping(Point(x,y,z)),
                         'properties':{'kind':'root_visually_behind_water_plane','key':row['id'],
                                       'source':row['source'],'terrain_z_m':row['terrain_z_m'],'in_water_xy':row['xy_on_visible_water']}})
        if row['form']!='shrub':
            true_points.append([x,y,z])
    points=np.asarray(true_points)
    write(SPATIAL,{'type':'FeatureCollection','frame':'V01 world x,y,z. EPSG:32649 shifted origin and EGM2008 display z.', 'features':features})
    write(SECTION,{'source_environment_sha256':note['native_environment_sha256'],'water_display_m':WATER,
                   'water_z_status':'uniform signed display plane; surveyed physical lake level unknown',
                   'current_geometry_npz':DATA.name,'current_geometry_npz_sha256':sha(DATA),
                   'side_profiles':checks,'problem_tree_only_xyz_min':points.min(0).tolist(),
                   'problem_tree_only_xyz_max':points.max(0).tolist(),'problem_tree_only_count':len(points),
                   'projection_explanation':'The visible sheet can cross the sightline even when a stem is outside the wet XY polygon.'})
    print('Far shore sections',len(checks),'tree-only occluded',len(points),points.min(0),points.max(0),flush=True)


if __name__=='__main__':
    main()
