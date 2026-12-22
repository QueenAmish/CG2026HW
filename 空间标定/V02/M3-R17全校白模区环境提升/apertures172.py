from pathlib import Path
import bpy,sys,numpy as np,math,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from library172 import *
from north_io17 import get_xyz
from intake172 import PLANIN
from collections import Counter
def inspect():
    r={}
    for k in read(PLANIN)['placements']:
        bpy.ops.wm.open_mainfile(filepath=str(PILOT/(k+'.blend')),load_ui=False,use_scripts=False)
        s=bpy.context.scene;s.view_layers[0].update()
        items={};keygroup={}
        for obj in s.objects:
            if obj.type!='MESH':continue
            p=get_xyz(obj);m=obj.data
            if not len(p):continue
            kind=obj.get('role');keys=list(obj.keys()) if kind not in keygroup else None
            if keys:keygroup[kind]=keys
            for i,ma in enumerate(m.materials):
                if not ma or not any(x in ma.name.lower()for x in ['glaz','glass','tint','lamp','light','tube','照明','玻璃']):continue
                label=ma.name
                maidx=pull(m.polygons,'material_index','i');selected=maidx==i
                if not selected.any():continue
                xyz=p[pull(m.loops,'vertex_index','i')[np.repeat(selected,pull(m.polygons,'loop_total','i'))]]
                items.setdefault(label,[]).append(dict(id=cid(obj),role=kind,min=xyz.min(0),max=xyz.max(0),count=len(xyz),room=obj.get('room_id'),level=obj.get('level_id')))
        r[k]=dict(materials=items,roles=keygroup)
        print('fixture',k,{n:len(v)for n,v in items.items()},flush=True)
    write(TEMP/'新增十二栋实物灯罩.json',r)
if __name__=='__main__':inspect()
