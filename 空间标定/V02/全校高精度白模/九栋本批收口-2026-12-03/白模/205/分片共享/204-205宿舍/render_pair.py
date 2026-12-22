"""Reopen both final files at their original coordinates for the East Gate photo view."""

import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector,Quaternion

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from render_dorm import Review


def render(base):
    b=base/'000060_南校园建筑 060'
    source=base/'000059_南校园建筑 059'
    out=base/'分片共享'/'204-205宿舍'
    view=Review(b,None,out)
    with bpy.data.libraries.load(str(source/'model.blend'),link=False) as (available, data):
        assert 'Campus_Model' in available.collections
        data.collections=['Campus_Model']
    ref=data.collections[0]
    view.scene.collection.children.link(ref)
    bpy.data.collections['Ground_reference_context'].hide_render=True
    view.render('两栋同坐标西北向',(19.1,16.4,26.1),(-35,77,57),scale=68.6,res=(1700,1120))
    view.render('两栋同坐标东南向',(19.1,16.4,26.1),(62,-44,54),scale=68.6,res=(1700,1120))
    view.render('两栋同坐标屋面',(19.,17.,35.),(19.,17.,100.),scale=52.4,res=(1460,1130),top=True)
    cfg=json.loads((HERE/'aerial_pose_2024.json').read_text('utf-8'))
    width,height=cfg['scene_pixel_size']
    x0,y0,x1,y1=387,449,720,715
    view.eye.location=Vector(cfg['camera_xyz_m'])
    direct=Vector(cfg['aim_xyz_m'])-view.eye.location
    q=direct.to_track_quat('-Z','Y') @ Quaternion((0.,0.,1.),cfg['roll_rad'])
    view.eye.rotation_euler=q.to_euler()
    view.eye.data.type='PERSP'
    view.eye.data.lens=cfg['horizontal_lens_mm_at_sensor_36']
    view.eye.data.sensor_width=36.
    view.scene.display.shading.show_cavity=False
    im=view.scene.render
    im.use_border=im.use_crop_to_border=True
    im.resolution_x,im.resolution_y=width*4,height*4
    im.border_min_x,im.border_max_x=x0/width,x1/width
    im.border_min_y,im.border_max_y=(height-y1)/height,(height-y0)/height
    im.filepath=str(out/'两栋同机位东北航拍.png')
    bpy.ops.render.render(write_still=True)


if __name__=='__main__':render(Path(sys.argv[-1]).resolve())
