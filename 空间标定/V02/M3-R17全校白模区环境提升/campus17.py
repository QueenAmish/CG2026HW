"""Assemble the regional public surface as an independent .blend with no external libraries.
The original standalone public works, overlays, and architectural libraries are not modified.
"""
import sys,bpy,hashlib,time,numpy as np,gc
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project17 import *
sys.path[:0]=[str(ROOT/'道路/北门接回'),str(ROOT/'道路/松园湖接回')]
import north_gate17,songyuan17,alumni_approach_finish,north_gate_groves17,songyuan_vegetation17,north_landmarks_r17,old_rim17
from north_join17 import recheck,D,F01
from metrics17 import mem
from seat17 import TD,grid_for,test_grounds
from views17 import steps
MASTER=ROOT/'装配/校园连续地表.blend';MAIN=ROOT/'园林/北湖标志群落/北湖标志群落_园林环境R3.blend'
R3_SHA='dcc3e50c35b55519157365ccb631c96db41feb73a8a00bd119a0345329a74b81'
REPORT=QA/'连续环境重开.json'
PREFLIGHT=QA/'连续环境现场变更.json'
def protect():
    assert digest(MAIN)==R3_SHA
    assert digest(north_gate17.PBR_LIB)=='eda5a07f4e98759ad1591e37037492f8403ac4a44f51612ae14626994acbc145'
    assert digest(songyuan17.PBR_LIB)=='01059c547f0a4fed23525483740bfd2fbb96777450ce83faedb972eaf2614505'
def ready(scene):
    scene.update_tag();scene.view_layers[0].update()
def trace(tag):
    print(tag,mem(),flush=True)
def build():
    protect()
    bpy.context.preferences.edit.use_global_undo=False
    bpy.ops.wm.open_mainfile(filepath=str(MAIN),load_ui=False,use_scripts=False)
    scene=bpy.context.scene;notes={}
    trace('R3 opened')
    notes['song']=songyuan17.apply(scene)
    ready(scene)
    notes['stone']=alumni_approach_finish.apply(scene)
    ready(scene)
    notes['soil']=songyuan_vegetation17.apply(scene)
    trace('song')
    ready(scene)
    notes['rim']=old_rim17.clear_old_rim(scene)
    ready(scene)
    notes['gate']=north_gate17.apply(scene)
    ready(scene)
    notes['groves']=north_gate_groves17.apply(scene)
    ready(scene);trace('links')
    # A fixture used by an earlier white comparison contained duplicate real exterior meshes.
    # The component libraries own every one of these. Do not ship a second copy.
    test_group=scene.collection.children.get('R17 道路补件独立验收 · 建筑原件')
    if test_group:
        notes['exclusion']=[a.name for a in test_group.children]
        scene.collection.children.unlink(test_group)
    scene['r17_state']='R17 public terrain, display only / 98 detailed assets and 198 masses'
    scene['horizontal_crs']='EPSG:32649'
    scene['vertical_datum']='EGM2008';scene['h0_display_m']=0.
    scene['r17_parent_sha256']=R3_SHA;scene.name='中山大学南校园 · R17 公共场地'
    scene['r17_active_profile']='null'
    scene.render.resolution_x=960;scene.render.resolution_y=600;scene.render.resolution_percentage=100
    scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1.
    for o in list(scene.objects):
        if o.type=='LIGHT':o.hide_render=True;o.hide_set(True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.data.orphans_purge(do_recursive=True)
    write(PREFLIGHT,dict(changes=notes,memory=mem()))
    assert not any(len(x.users_id)>0 for x in bpy.data.libraries)
    bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),compress=True)
def validate(src=MASTER):
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    ready(s)
    trace('re-open')
    test={}
    for tag,op in [('song_lake',songyuan17.review),('song_entry',alumni_approach_finish.review),('song_plant',songyuan_vegetation17.review),
           ('black_line',old_rim17.audit_rim),('north_city',north_gate17.review),('north_forecourt',north_gate_groves17.review),('palm',north_landmarks_r17.review)]:
        try:out=op(s)
        except Exception:
            import traceback
            out={'passed':False,'traceback':traceback.format_exc()}
        write(QA/('公共场地_'+tag+'.json'),out)
        test[tag]=out.get('passed',False)
        print('integrated',tag,test[tag],out.get('reason',''),mem(),flush=True)
        gc.collect()
    shore=recheck(s,read(D/'岸石与水面白模复验.json')['installation'])
    test['north_lake']=shore['passed']
    proof=test_grounds(read(TD/'现场落位.json')['objects'],grid_for(s),bpy.context.evaluated_depsgraph_get())
    write(QA/'环境物件落脚接合.json',proof)
    eligible=[]
    seen=set()
    for c in s.collection.children:
        if c.hide_render:continue
        inst=[o for o in c.all_objects if o.type not in {'CAMERA','LIGHT'} and not o.hide_render]
        if not inst:continue
        eligible.append(c.name)
        for o in inst:
            if o.type=='MESH':seen.add(o)
    assert not any('独立验收 · 建筑原件' in name for name in eligible)
    loose=[im.name for im in bpy.data.images if im.source=='FILE' and not im.packed_file and im.users]
    opened={'file':src.name,'sha256':digest(src),'checked':test,'contact_placement_precheck':proof,'water':shore,
            'corners':len([o for o in s.objects if o.type=='CAMERA']),'links':len(bpy.data.libraries),'unpacked_images':loose,
            'site_collections':eligible,'objects':len(s.objects),'surface_mesh_objects':len(seen),
            'packed_images':len([im for im in bpy.data.images if im.packed_file]),
            'passed':all(test.values())and len(bpy.data.libraries)==0 and not loose,'mem':mem()}
    write(REPORT,opened)
    print('loaded',opened['passed'],opened['links'],len(loose),test,'seats pending',len(proof['miss']),flush=True)
    assert opened['passed']
if __name__=='__main__':
    if 'verify' not in sys.argv:build()
    validate()
