from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from north_eyes17 import *
def check():
    bpy.ops.wm.open_mainfile(filepath=str(WHITE),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    old=bpy.data.collections.get("全校林荫 · 分枝树冠试配");old.hide_viewport=old.hide_render=True
    for part in ['000049','000011','000289']:lib(s,part,WITH)
    s.view_layers[0].update();dg=bpy.context.evaluated_depsgraph_get();allrows={}
    def hit(v,xyz):
        g,pos,no,idx,o,mt=s.ray_cast(dg,v,xyz)
        if not g:return None
        face=o.data.polygons[idx]
        return dict(pos=list(pos),id=cid(o),material=o.material_slots[face.material_index].name if o.material_slots else '',index=idx,normal=list(no),smooth=face.use_smooth,points=[list(mt@o.data.vertices[j].co) for j in list(face.vertices)[:4]])
    for k,px in [('N08',[(400,547),(440,568),(720,560),(750,574),(720,584),(527,572),(529,557),(527,581),(731,579)]),
        ('N07',[(192,328),(210,323),(220,320),(194,317),(217,381)]),
        ('N13',[(690,419),(781,398),(801,461),(900,442),(827,450),(924,499),(712,460),(810,522),(717,418),(320,296),(170,381)]),
        ('F01',[(290,510),(390,506),(520,521),(581,521),(463,539),(359,526),(359,545)])]:
        spec=survey_views()[k]
        c=cam(s,'test',spec)
        m=c.matrix_world.copy()
        for x,y in px:
            u,v=(x-500)/1000,(333.5-y)/1000
            d=(m.to_3x3() @ Vector((u*36/spec['lens'],v*36/spec['lens'],-1))).normalized()
            a=hit(m.translation,d)
            allrows[f'{k}_{x}_{y}']=a
            if a:print(k,x,y,a['id'][:29],a['material'],[round(u,2)for u in a['pos']],flush=True)
    write(D/'门坪与校道补查像素.json',allrows)
if __name__=='__main__':check()
