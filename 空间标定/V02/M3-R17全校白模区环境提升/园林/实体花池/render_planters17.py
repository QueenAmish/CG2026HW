"""Compare the saved planters under identical local cameras and inspect each planted bed."""

import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
V02 = ROOT.parent
sys.path.insert(0, str(HERE))
from identify_planters17 import read, sha
from planter17 import PLAN, LIBRARY, apply, peak_rss_mib
from sample_planter_context17 import BASE, NORTH_APPROACH


RAYS = {
    '000289': [
        ('N14', (165.2,460.3,8.21), (186.,458.,8.54), 28.),
        ('入口浅槽近景', (174.7,445.9,8.97), (180.1,448.9,7.61), 35.),
    ],
    '000051': [('拱窗下砖槽', (135.96,301.65,14.34), (137.63,300.26,13.19), 39.)],
    '000287': [('回廊内侧种植岛', (215.8,375.14,13.24), (221.41,379.03,10.02), 27.)],
    '000292': [('第三教学楼北侧花池', (23.12,-311.7,19.88), (24.57,-315.46,17.73), 31.)],
}
TILES = {'000051': 'E+00 N+01', '000287':'E+00 N+01', '000289':'E+00 N+01', '000292':'E+00 N-02'}
OUTPUT = HERE / '同机位与逐池检查'
HDR = V02 / 'M3-R15.2北湖岸线与草地精修/材质/partly_cloudy_4k.hdr'


def context(scene, code):
    with bpy.data.libraries.load(str(ROOT/'装配/实网格'/(code+'.blend')),link=False) as (available, local):
        expected = 'R17_Out_' + code
        if expected not in available.collections:
            raise ValueError(f'Missing exterior layer {expected}.')
        local.collections = [expected]
    scene.collection.children.link(local.collections[0])
    with bpy.data.libraries.load(str(BASE),link=False) as (available, pieces):
        extras = NORTH_APPROACH if code=='000289' else (
            '中轴东道 · 一教及北草坪 · 花岗岩与平接边石',) if code=='000292' else ()
        pieces.objects = [n for n in available.objects if n in extras or (n.startswith(TILES[code]) and
                          any(word in n for word in ('接地与绿地','道路与广场')))]
    for obj in pieces.objects:
        scene.collection.objects.link(obj)


def daylight(scene):
    world = bpy.data.worlds.new('花池局部日光')
    world.use_nodes=True
    nodes,link=world.node_tree.nodes,world.node_tree.links
    env=nodes.get('Background')
    env.inputs['Strength'].default_value=1.03
    if HDR.is_file():
        weather=nodes.new('ShaderNodeTexEnvironment')
        weather.image=bpy.data.images.load(str(HDR), check_existing=True)
        coordinate=nodes.new('ShaderNodeTexCoord')
        rotated=nodes.new('ShaderNodeVectorRotate')
        rotated.rotation_type='Z_AXIS'
        rotated.inputs['Angle'].default_value=math.radians(112.)
        link.new(coordinate.outputs['Generated'],rotated.inputs['Vector'])
        link.new(rotated.outputs[0],weather.inputs['Vector'])
        clamp=nodes.new('ShaderNodeVectorMath')
        clamp.operation='MINIMUM'
        clamp.inputs[1].default_value=(6.,6.,6.)
        link.new(weather.outputs['Color'],clamp.inputs[0])
        link.new(clamp.outputs[0],env.inputs['Color'])
    else:
        env.inputs['Color'].default_value=(.55,.65,.79,1.)
    scene.world=world
    sun=bpy.data.lights.new('现场斜照','SUN')
    sun.angle=math.radians(7.6)
    sun.energy=1.81
    sun.color=(1.,.94,.86)
    lamp=bpy.data.objects.new(sun.name,sun)
    scene.collection.objects.link(lamp)
    lamp.rotation_euler=Vector((.623,.272,-.734)).to_track_quat('-Z','Y').to_euler()


def setup(scene):
    daylight(scene)
    data=bpy.data.cameras.new('实体花池复验相机')
    camera=bpy.data.objects.new(data.name,data)
    data.clip_start,data.clip_end=.033,201.
    scene.collection.objects.link(camera)
    scene.camera=camera
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.064
    scene.cycles.max_bounces=5
    scene.cycles.transmission_bounces=2
    scene.render.threads_mode='FIXED'
    scene.render.threads=3
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.view_settings.view_transform='AgX'
    scene.view_settings.exposure=.19
    neutral=bpy.data.materials.new('同机位中性表面')
    neutral.use_nodes=True
    shader=neutral.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(.55,.55,.55,1.)
    shader.inputs['Roughness'].default_value=.71
    return camera, neutral


def individual(row):
    lo, top, hi, bottom=row['original_bounds']
    cx,cy=(lo+hi)*.5,(top+bottom)*.5
    size=max(hi-lo,bottom-top)
    z=sum(p['z_m'] for p in row['source_coping_check'])/len(row['source_coping_check'])
    if row['part'] == '000292':
        eye=(cx-size*.21,cy+size*.51,z+size*.51)
    elif row['part'] == '000287':
        eye=(cx-size*.48,cy-size*.23,z+size*.67)
    else:
        eye=(cx-size*.54,cy+size*.18,z+size*.53)
    return eye,(cx,cy,z-.075),26.


def draw(scene, c, neutral, folder, name, position, label, width, height, samples, mute=False):
    eye,aim,lens = position
    c.location=eye
    c.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    c.data.lens=lens
    scene.render.resolution_x,scene.render.resolution_y=width,height
    scene.cycles.samples=samples
    scene.view_layers[0].material_override=neutral if mute else None
    target=folder/f'{name}_{label}.png'
    scene.render.filepath=str(target)
    bpy.ops.render.render(write_still=True)
    return dict(file=target.name, eye_v01=list(eye), aim_v01=list(aim), focal_mm=lens, sha256=sha(target),
                display='neutral' if mute else 'material', complete=label!='改前')


def output_for(code, notes, mode):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    context(scene,code)
    control,flat=setup(scene)
    installed=apply(scene)
    if installed['added']!=[code]:
        raise ValueError(f'Expected exactly the active planter layer for {code}.')
    foliage=scene.collection.children.get('R17 · 实体花池 · '+code)
    directory=OUTPUT/code
    directory.mkdir(exist_ok=True,parents=True)
    records=[]
    previous = read(directory/'机位与图样_all.json') if (directory/'机位与图样_all.json').is_file() else {}
    if mode in {'pilot','pairs','all','retake'}:
        for label,*spec in RAYS[code]:
            for before in (True,False):
                foliage.hide_render=before
                if before and mode=='retake':
                    file=directory/(label+'_改前.png')
                    saved=next((r for r in previous.get('camera_checks', ()) if r['file']==file.name),None)
                    if saved and file.is_file() and sha(file)==saved['sha256']:
                        records.append(saved)
                        continue
                img=draw(scene,control,flat,directory,label,spec,'改前' if before else '改后',850,545,17)
                records.append(img)
            records.append(draw(scene,control,flat,directory,label,spec,'白模',740,473,10,mute=True))
    if mode in {'audit','all','retake'}:
        foliage.hide_render=False
        for bed in (r for r in notes['beds'] if r['part']==code):
            label='逐池_'+bed['id'].rsplit('/',1)[1]
            records.append(draw(scene,control,flat,directory,label,individual(bed),'材质',558,398,12))
        if code=='000289' and mode in {'all','retake'}:
            nearby=[r for r in notes['planting'] if r['id'].startswith('R17/PLANTER/000289/01/') and r['form']=='evergreen']
            r=min(nearby,key=lambda p:(p['xyz_m'][0]-178.8)**2+(p['xyz_m'][1]-449.0)**2)
            x,y,z=r['xyz_m']
            macro=((x-.61,y-.27,z+.325),(x,y,z+.037),53.)
            records.append(draw(scene,control,flat,directory,'叶尖碎叶与根际微距',macro,'材质',880,582,25))
    with (directory/f'机位与图样_{mode}.json').open('w',encoding='utf-8') as file:
        json.dump(dict(source_blend_sha256=sha(LIBRARY), fixtures_path='装配/实网格/'+code+'.blend',
                       camera_checks=records, peak_process_rss_mib=peak_rss_mib()),file,ensure_ascii=False,indent=2)
        file.write('\n')


def main():
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['all']
    mode=args[0]
    if mode not in {'pilot','all','audit','pairs','retake'}:
        raise ValueError('The requested group of local views does not exist.')
    notes=read(PLAN)
    requested=args[1:] or (['000289'] if mode=='pilot' else sorted(notes['counts']))
    for code in requested:
        output_for(code,notes,mode)
        seen=peak_rss_mib()
        print('Local planter views',code,mode,'peak MiB',seen,flush=True)
        if seen and seen>1900 and code!=requested[-1]:
            raise ValueError('The measured working set reached the current local rendering budget.')


if __name__=='__main__':
    main()
