"""Build 427 from its frozen campus crop and approved, independent drawings.

Run Blender in background mode with this entry point. prepare_site_427.py
regenerates the saved terrain tessellation from the frozen input.
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))

import bpy
from mathutils import Matrix, Vector

from geom_427 import Model
from rooms_427 import building_rooms
from shell_427 import building_shell


def add_camera(model, tag, pos, look, *, scale=None, lens=45):
    name="CAM427."+tag
    data=bpy.data.cameras.new(name)
    if scale:
        data.type="ORTHO"
        data.ortho_scale=scale
    else:
        data.lens=lens
    data.clip_start=.055
    data.clip_end=1200.
    camera=bpy.data.objects.new(name,data)
    model.review.objects.link(camera)
    camera.location=pos
    camera.rotation_euler=(look-pos).to_track_quat("-Z","Y").to_euler()
    return camera


def cameras(model):
    reference=model.world((25.5,7.5,23.6))
    for name,direction,scale in (
        ("south",(0,-1,0),79.),("east",(1,0,0),42.),("north",(0,1,0),79.),("west",(-1,0,0),42.)):
        add_camera(model,name,reference+Vector(direction)*115+Vector((0,0,17.0)),reference,scale=scale)
    specs=(
        ("exterior",(79.0,-79.0,55.0),(25.5,7.0,22.7),86.0,45),
        ("wall_site",(39.5,-18.0,19.3),(36.7,1.1,15.25),23.9,45),
        ("section",(25.4,-69.0,31.0),(25.4,10.0,23.0),76.7,45),
        ("section_stair",(-26.0,7.3,26.4),(5.0,12.7,22.4),33.3,45),
        ("interior",(43.0,33.1,53.9),(24.0,7.2,14.8),58.3,45),
        ("roof",(50.0,-41.0,100.0),(25.0,8.0,26.5),87.2,60),
        ("near_SW",(-10.1,-17.2,20.2),(9.5,1.6,22.6),None,36),
        ("near_NE",(68.0,28.3,27.8),(46.0,11.6,22.25),None,42),
        ("near_eave",(49.0,-5.7,29.7),(47.0,1.20,31.79),None,48),
        ("entry",(22.9,-17.5,15.44),(22.9,-1.64,17.45),None,33),
        ("entry_detail",(18.1,-8.2,16.36),(23.5,-1.7,16.09),None,27),
        ("corridor_L5",(1.25,8.51,29.66),(22.4,8.56,29.46),None,29),
        ("room_504",(9.63,6.63,29.76),(2.68,2.18,29.35),None,25),
        ("room_101",(1.55,6.73,16.45),(6.12,1.0,15.85),None,32),
        ("room_117",(30.46,6.35,16.39),(35.48,1.6,15.83),None,30),
        ("west_court",(2.0,-17.25,17.7),(22.9,-7.05,14.9),None,34),
        ("annex_off",(75.0,62.0,46.0),(25.4,10.0,22.5),74.0,45),
    )
    for tag,p,g,s,l in specs:
        add_camera(model,tag,model.world(p),model.world(g),scale=s,lens=l)
    for lev,z in model.levels.items():
        add_camera(model,"floor_"+lev,model.world((25.66,9.3,z+85)),model.world((25.66,9.3,z)),scale=78.0)
        camera=bpy.data.objects["CAM427.floor_"+lev]
        camera.rotation_euler=Matrix((model.u,model.v,Vector((0,0,1)))).transposed().to_euler()
    model.scene.camera=bpy.data.objects["CAM427.exterior"]


def build_display_ground(model):
    vertices=[tuple(p) for p in model.site["vertices"]]
    faces=[tuple(t) for t in model.site["faces"]]
    indices=list(model.site["materials"])
    u0,v0,u1,v1=model.site["limits_uv"]
    limits=[(1,v0,0,False),(0,u1,1,False),(1,v1,0,True),(0,u0,1,True)]
    chain=[]
    for axis,plane,along,reverse in limits:
        found=sorted([(p[along],i) for i,p in enumerate(vertices) if abs(p[axis]-plane)<2e-6],reverse=reverse)
        chain.extend([i for _,i in found[0:-1]])
    base_idx=len(vertices)
    bottom_z=11.57
    vertices.extend([(vertices[i][0],vertices[i][1],bottom_z) for i in chain])
    bottom=list(range(base_idx,base_idx+len(chain)))
    for i,start in enumerate(chain):
        j=(i+1)%len(chain)
        faces.append((chain[j],start,bottom[i],bottom[j]))
        indices.append(2)
    vertices.append(((u0+u1)/2,(v0+v1)/2,bottom_z))
    center_idx=len(vertices)-1
    for i,k in enumerate(bottom):
        faces.append((center_idx,bottom[(i+1)%len(bottom)],k))
        indices.append(2)
    return model.mesh("427.site.display",vertices,faces,"site",["site","court","stone"],
                     col=model.ground,refs=["V01/校园显示地形","427-ROAD2022","427-COURT2025","427-ESRI"],
                     walk="support",indices=indices)

def build():
    model=Model(HERE)
    site=build_display_ground(model)
    site["actual_surface"]="按冻结地形采样，院线和其他外边归回原面"
    building_shell(model)
    building_rooms(model)
    cameras(model)
    model.scene.render.resolution_x=1560
    model.scene.render.resolution_y=950
    model.scene["projection_options"]="东、西多边附体候选可独立关闭。具体高度和使用推定。"
    model.scene["section_basis"]="设计楼面采用V01米制与项目EGM2008高程显示口径"
    model.scene["construction_evidence"]="2022规划底图、2024南门、东斜航拍、五站客梯合同与五层504走廊"
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                space=area.spaces.active
                space.region_3d.view_location=model.world((25.0,7.2,22.9))
                space.region_3d.view_distance=72
                space.region_3d.view_rotation=model.scene.camera.rotation_euler.to_quaternion()
                space.clip_end=2000
    model.scene.display.shading.show_specular_highlight=False
    metadata={key:model.input[key] for key in ("part_id","entity_id","geometry_revision")}
    metadata.update({"name":model.input["name"],"scene":model.scene.name,"collection":"Campus_Model",
                     "design_revision":"427-display-study-01",
                     "display_review_revision":"R02",
                     "hidden_historical_candidates":[{"collection":model.historical_candidates.name,
                         "component_id":"427.entry.bust-candidate","default_hidden":True,
                         "in_campus_model":False,"source_id":"427-FRONT2019","state":"inferred"}],
                     "levels":model.design["levels"],"rooms":model.rooms,
                     "control_points":model.controls,"paths":model.paths,"site_contacts":model.contacts,
                     "candidate_projection_subcollections":[v.name for v in model.alt.values()],
                     "orientation":"South entrance; azimuth 193.58° from north",
                     "site_axis_join_world_xyz":[round(float(x),5) for x in model.world((22.9,-17.7,12.62314))],
                     "display_volume_sample_m3":model.site["display_volume_sample_m3"],
                     "display_max_cut_fill_m":model.site["display_max_cut_fill_m"]})
    (HERE/"model.json").write_text(json.dumps(metadata,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf8")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/"model.blend"),compress=True)
    print("427:",len(model.components),"components",len(model.rooms),"rooms",len(model.paths),"route records")

if __name__=="__main__":
    build()




