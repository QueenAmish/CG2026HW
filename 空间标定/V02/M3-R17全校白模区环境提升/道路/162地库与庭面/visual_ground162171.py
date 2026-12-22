"""Render the signed local 162 slices before and after the reversible public display revision."""

from pathlib import Path
import json
import math
import sys

sys.dont_write_bytecode=True

import bpy
from mathutils import Vector
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from capture162_ground171 import WHITE, capture_key, sha
from check_ground162171 import SAVE, simple
import ground162171 as ground


OUT=HERE/'162同机位'
CAMERAS={
    'west-drive':((-50.55,26.15,11.92),(-50.5,13.4,9.63),42.),
    'east-drive':((50.35,25.8,9.60),(49.40,12.6,7.88),43.),
    'l1-hall':((-37.65,-5.56,12.11),(-33.70,4.60,11.18),29.),
    'central-stair':((12.45,-4.17,14.5),(11.24,-3.55,7.75),37.),
    'north-walk':((4.25,24.72,10.56),(.0,20.95,10.0),34.),
}


def xyz(vec):
    design=json.loads((WHITE/'设计定位.json').read_text(encoding='utf-8'))
    ox,oy=design['origin_xy_m']
    angle=math.radians(design['u_azimuth_ccw_from_world_east_deg'])
    u,v,z=vec
    return ox+math.cos(angle)*u-math.sin(angle)*v,oy+math.sin(angle)*u+math.cos(angle)*v,z


def witness_rooms(scene):
    arrays, records={},[]
    capture_key('000282',lambda row: row[-1] in ('L1-HALL','L1-STAIR-CENTRAL')
                or row[0] in ('L1-HALL-ENCLOSURE','L1-STAIR-CENTRAL-MASONRY'),arrays,records)
    raw=scene.collection.children.get('000282')
    for obj in list(raw.objects):
        bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.collections.remove(raw)
    palette={ 'floor':(.67,.663,.64,1.), 'furniture':(.63,.585,.503,1.),
              'equipment':(.60,.56,.505,1.),'wall':(.78,.765,.722,1.),'door':(.61,.575,.521,1.),
              'ceiling':(.79,.775,.74,1.),'glazing':(.59,.64,.67,1.),'light':(.8,.79,.72,1.)}
    styles={k:simple('162检查·'+k,v) for k,v in palette.items()}
    body=bpy.data.collections.new('162实网格 · 多功能室与梯口')
    scene.collection.children.link(body)
    for row in records:
        geometry=arrays[row['mesh_key']].reshape(-1,3)
        points,inverse=np.unique(geometry,axis=0,return_inverse=True)
        mid=np.round(points.mean(0))
        d=bpy.data.meshes.new(row['id'])
        d.from_pydata((points-mid).tolist(), [],inverse.reshape(-1,3).tolist())
        d.materials.append(styles.get(row['role'],styles['wall']))
        d.update()
        ob=bpy.data.objects.new(row['id'],d)
        ob.location=mid
        body.objects.link(ob)
    bpy.data.orphans_purge(do_recursive=True)


def point(scene,key,data):
    eye, aim, focal=data
    c=bpy.data.cameras.new(key)
    c.lens=focal
    c.clip_start=.03
    c.clip_end=190.
    ob=bpy.data.objects.new(key,c)
    ob.location=xyz(eye)
    ob.rotation_euler=(Vector(xyz(aim))-ob.location).to_track_quat('-Z','Y').to_euler()
    scene.collection.objects.link(ob)
    return ob


def illuminate(scene):
    world=bpy.data.worlds.new('162 neutral sky')
    world.use_nodes=True
    bg=world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value=(.47,.49,.525,1.)
    bg.inputs['Strength'].default_value=.60
    scene.world=world
    light=bpy.data.lights.new('162 neutral sun','SUN')
    light.energy=1.68
    light.angle=math.radians(11.)
    ob=bpy.data.objects.new(light.name,light)
    ob.rotation_euler=(.34,-.37,.29)
    scene.collection.objects.link(ob)
    for name,spot,target,energy,size in (
        ('多功能室核验补光',(-37.,.6,14.8),(-32.,-2.,10.8),440.,3.6),
        ('梯口核验补光',(13.3,-3.15,10.35),(9.9,-3.2,5.2),78.,2.20),
        ('西槽核验补光',(-50.6,11.85,10.31),(-50.6,4.0,7.61),116.,1.65),
        ('东槽核验补光',(49.9,12.17,10.27),(49.9,2.90,6.35),115.,1.65)):
        lamp=bpy.data.lights.new(name,'AREA')
        lamp.energy=energy;lamp.shape='DISK';lamp.size=size
        unit=bpy.data.objects.new(name,lamp);unit.location=xyz(spot)
        unit.rotation_euler=(Vector(xyz(target))-unit.location).to_track_quat('-Z','Y').to_euler()
        scene.collection.objects.link(unit)


def main():
    OUT.mkdir(exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(SAVE),use_scripts=False,load_ui=False)
    scene=bpy.context.scene
    assert ground.review(scene)['passed']
    assert ground.revert(scene)['passed']
    witness_rooms(scene)
    views={key:point(scene,key,value) for key,value in CAMERAS.items()}
    only=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else list(views)
    illuminate(scene)
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=8
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.035
    scene.cycles.max_bounces=4
    scene.render.threads=3
    scene.render.threads_mode='FIXED'
    scene.render.resolution_x=672
    scene.render.resolution_y=420
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.view_settings.view_transform='AgX'
    objects={key:scene.objects.get(key) for key in ('L1-FLOOR-PLATE','B1-ROOF-DECK','B1-CLOSING-WALLS')}
    hashes={}
    for phase in ('改前','改后'):
        if phase=='改后':
            attached=ground.apply(scene)
            assert attached['passed'],attached
        for key in only:
            eye=views[key]
            # These same-view diagnostics isolate the public soil versus the signed slab or path.
            # Overhead decks remain visible for exterior shots and as context at the internal stair.
            for tag,obj in objects.items():
                if obj:
                    obj.hide_render=(key=='central-stair' and tag=='L1-FLOOR-PLATE')
            scene.camera=eye
            output=OUT/(key+'_'+phase+'.png')
            scene.render.filepath=str(output)
            bpy.ops.render.render(write_still=True)
            hashes[output.name]=sha(output)
    for path in OUT.glob('*.png'):
        hashes.setdefault(path.name,sha(path))
    report={'parent_archive_sha256':sha(SAVE),'cameras_v01':{key:{'eye':xyz(eye),'aim':xyz(aim),'lens':f}
                      for key,(eye,aim,f) in CAMERAS.items()},
            'files':hashes,'sectioned_visibility':'Only the L1 slab is hidden for both central stair frames; unmodified signed stair and B1 deck retained.'}
    (HERE/'162同机位核验.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
