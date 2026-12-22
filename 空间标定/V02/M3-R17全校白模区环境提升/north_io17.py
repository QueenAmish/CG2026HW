import numpy as np,bpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project17 import *
from ground17 import PROJ,pull
from metrics17 import mem
H=WORK/'北湖'
D=PRE/'北湖'
P152=V02/'M3-R15.2北湖岸线与草地精修'
PLAN=P152/'场地数据/湖岸显示装配.npz'
WHOLE=ROOT/'园林/全校园林环境.blend'
WHITE=PRE/'北湖接合白模.blend'
PBR=ROOT/'装配/北湖接入环境.blend'
def prop(arr):
    return tuple(round(float(x),4)for x in arr)
def scene_objects(scene):
    return {cid(o):o for o in scene.objects if o.type=='MESH'and cid(o).startswith(('CAMPUS/TERRAIN/','CAMPUS/PAVE/','CAMPUS/R05/PAVING/','CAMPUS/R17/EXTRA/N01'))}
def get_xyz(o):
    p=pull(o.data.vertices,'co','f',3).astype(float)
    return p@np.array(o.matrix_world.to_3x3()).T+np.array(o.matrix_world.translation)
def collect():
    bpy.ops.wm.open_mainfile(filepath=str(PROJ),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.view_layers[0].update()
    H.mkdir(parents=True,exist_ok=True);D.mkdir(parents=True,exist_ok=True)
    payload={};a={}
    for key,o in sorted(scene_objects(s).items()):
        p=get_xyz(o)
        okay=(p[:,0]>91)&(p[:,0]<221)&(p[:,1]>445)&(p[:,1]<656)
        if not okay.any():continue
        m=o.data;m.calc_loop_triangles()
        pp=pull(m.loop_triangles,'vertices','i',3)
        idx=pull(m.loop_triangles,'polygon_index','i')
        mats=pull(m.polygons,'material_index','i')
        off='P%02d'%len(a);top=key.startswith('CAMPUS/TERRAIN/')
        a[key]=dict(id=off,p=len(p),f=len(pp),poly=len(mats),bounds=[prop(p.min(0)),prop(p.max(0))],top=top,
            materials=[x.name for x in m.materials],input_slots=[x.name for x in o.material_slots],display=not (o.hide_render or o.hide_viewport))
        payload[off+'v']=p;payload[off+'f']=pp;payload[off+'mi']=mats[idx]
        payload[off+'pi']=idx
        print(off,key,len(p),len(pp),prop(p.min(0)),prop(p.max(0)))
    np.savez_compressed(H/'源面.npz',**payload)
    write(H/'源面.json',dict(source=digest(PROJ),objects=a,signature=digest(H/'源面.npz')))
if __name__=='__main__':collect()
