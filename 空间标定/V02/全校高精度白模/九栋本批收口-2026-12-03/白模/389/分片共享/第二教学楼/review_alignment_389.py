"""Read west-entry image controls and film matching from the final Blender save."""

import json
import sys
from pathlib import Path
from math import dist

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from plan_389 import WEST_CLAD_FRONT, WEST_ENTRY_V, WEST_UPPER_GRADE, WEST_WALL, u, v
from review_render_389 import Review, VIEWS
from survey_389 import GROUND


SOURCE_SIZE=(771,434)
OBSERVED={
    "upper_west_corner":[371,65],
    "threshold_center":[209,399],
    "door_head_center":[207,350],
    "entry_step_front_north":[181,422],
    "entry_step_front_south":[323,423],
}


def nearby(obj,frame,uvw):
    vertices=[obj.matrix_world@p.co for p in obj.data.vertices]
    faces=[tuple(poly.vertices) for poly in obj.data.polygons]
    tree=BVHTree.FromPolygons(vertices,faces)
    goal=Vector(frame.xyz(uvw))
    point,_,_,error=tree.find_nearest(goal,1.25)
    if point is None:
        raise ValueError((obj.name,uvw))
    return point,error


def image_match(root):
    view=Review(root,root/'visual',False)
    view.configure_pose(VIEWS['courtyard_photo'])
    items={obj['component_id']:obj for obj in bpy.data.collections['Campus_Model'].all_objects}
    targets={
        'upper_west_corner':('R-copings',(WEST_WALL-.004,v(864)+.011,31.401)),
        'threshold_center':('L1-slab',(WEST_WALL+.55,WEST_ENTRY_V,GROUND)),
        'door_head_center':('L1-west-portal-window-frames',(WEST_WALL+.55,WEST_ENTRY_V,GROUND+2.41)),
        'entry_step_front_north':('SITE-west-approach-decks',(u(506),WEST_ENTRY_V+.76+2.71,WEST_UPPER_GRADE+.145)),
        'entry_step_front_south':('SITE-west-approach-decks',(u(506),WEST_ENTRY_V+.76-2.75,WEST_UPPER_GRADE+.145)),
    }

    def pixels(point):
        x,y,_ = world_to_camera_view(view.scene,view.camera,point)
        return [round(x*SOURCE_SIZE[0],2),round((1-y)*SOURCE_SIZE[1],2)]

    eye=view.camera.location
    ground=bpy.data.objects["SITE-graded-surface"]
    surface_point,_=nearby(ground,view.frame,(VIEWS['courtyard_photo'].camera[0],VIEWS['courtyard_photo'].camera[1],eye.z))
    camera_ground_clearance=round(eye.z-surface_point.z,3)
    assert camera_ground_clearance>.38,camera_ground_clearance
    rows={}
    for key,(name,p) in targets.items():
        actual,error=nearby(items[name],view.frame,p)
        rendered=pixels(actual)
        rows[key]={'reference_px':OBSERVED[key],'model_px':rendered,'delta_px':round(dist(rendered,OBSERVED[key]),2),
                    'saved_component':name,'mesh_snap_m':round(error,4)}
    facade={}
    for key,z,points in [('fascia_top',GROUND+3.82,((98,289),(404,315))),
                         ('fascia_bottom',GROUND+2.56,((96,325),(403,345)))]:
        endpoints=[pixels(nearby(items['SITE-west-canopy'],view.frame,(WEST_CLAD_FRONT,j,z))[0])
                   for j in (v(505),v(826))]
        ((x0,y0),(x1,y1))=endpoints
        facade[key]={'visible_samples':[],'model_endpoints_px':endpoints}
        # Samples are used in place of endpoints where foliage or the image crop hides the joint.
        for x,y in points:
            expected=round(y0+(x-x0)*(y1-y0)/(x1-x0),2)
            facade[key]['visible_samples'].append({'photo_px':[x,y],'model_line_y_px':expected,
                                                   'vertical_delta_px':round(expected-y,2)})
    data={'source':'SSSE-2023 图1（同用户实拍）','source_size_px':list(SOURCE_SIZE),'camera_parameters':vars(VIEWS['courtyard_photo']),
          'production':'平面按2026采购图。照片摄影点、门头与屋面标高以投影拟合推定。',
          'camera_clearance_above_site_m':camera_ground_clearance,'control_points':rows,'fascia':facade,
          'occlusions':['左端横额转接近裁边并被前树遮挡','右端横额下沿被树干与侧翼遮挡','右翼上半窗列有大面积冠层遮挡',
                        '西广场下级宽阶不完整进入图幅，保留采购图形状'],
          'published_reference':'https://ssse.sysu.edu.cn/node/1022'}
    (root/'西广场照片配准.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n','utf-8')


if __name__=='__main__':
    image_match(Path(sys.argv[-1]).resolve())
