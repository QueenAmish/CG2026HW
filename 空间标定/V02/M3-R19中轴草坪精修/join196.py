"""Install verified deltas only. Preserve the integrated R19.5 room, sign and lighting overrides."""
import sys,bpy,numpy as np,math,re,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe19 import *
from context196 import *
from module195 import surface,columns
from finish194 import finish
from skin193 import tint
from outside196 import clear,ramp
B32=batch.parent/'批次32'
nums=[80,81,89,91,124]
def folder(n):return next(B32.glob(f'{n:06d}*')) if n in nums else source(n)
def currentdata(n):return read(folder(n)/'model.json')
def pm(k):
 t=re.sub(r'(^\d+\s*[· ]*|\.\d{3}$)','',k);return t.lower()
def base_surface(n,n0):
 t=pm(n0)
 if 'glass'in t:
    name=next((m for m in bpy.data.materials if m.name.startswith(f'R195 · {n} · glass ')),None)
    if name:
        if t.endswith('frosted'):
            m=name.copy();m.name='R196 · 门诊部磨砂玻璃'
            node=next(q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED');node.inputs['Roughness'].default_value=.532
            return m
        return name
 if t in ['brick_mortar','mortar']:return tint('旧灰缝',(.246,.191,.141),.88,0,.38,5.2,.0021)
 if t.startswith('brick')or t in ('terracotta_relief',):
    if n==81:
        return tint('手砌深砖'if 'trim'in t else '红褐旧砖',(.295,.101,.052)if 'trim'in t else (.402,.17,.087),.786,0,.56,4.71,.0026)
    k=finish(n,'brick',t,{'brick':1.,'brick_trim':.926,'brick_repair':1.051,'brick_detail':.921,'terracotta_relief':.992}.get(t,.94))
    if n in (89,124,91):
        pal={89:((.344,.157,.08),(.479,.277,.153)),124:((.287,.142,.063),(.441,.245,.146)),91:((.243,.069,.036),(.438,.161,.074))}
        for a in k.node_tree.nodes:
            if a.type!='TEX_BRICK':continue
            c0,c1=pal[n]
            mult=.811 if t=='brick_aged'else .903 if t in ['brick_trim','brick_sill']else 1.12 if t=='brick_repair'else 1.
            a.inputs['Color1'].default_value=(*np.array(c0)*mult,1.)
            a.inputs['Color2'].default_value=(*np.array(c1)*mult,1.)
            if n==89 and t=='brick_trim':
                a.inputs['Color1'].default_value=(.261,.069,.036,1);a.inputs['Color2'].default_value=(.391,.106,.054,1)
    return k
 if 'roof'in t or t in ['ridge','tile']:return finish(n,'roof',t,1.125 if 'ridge'in t else 1.)
 if t in ('stone','stone_light','granite_plinth','stonewashed','concrete_band'):
    return finish(n,'stone',t,1.253 if t=='stone_light'else .692 if t in ['concrete_band','granite_plinth']else .905)
 if t=='tileblue':return tint('蓝釉花砖',(.017,.033,.149),.271,.024,.245,4.36,.0014)
 tag={'aluminum':'brushed','sign_brushed_metal':'brushed','pipe_red':'russet','wood_red':'russet','iron_grille':'black','window_frame':'oldwood','brushed':'brushed','ink':'ink','bronze':'small_gold','white':'cornice','tile':'green','cream_facing':'offwhite','interior_floor':'interior','wood':'oldwood','door_dark':'oldwood','door_wood':'oldwood','wood_stained':'oldwood','wood_light':'beech','oldwood':'oldwood','indigo':'indigo','sign_blue':'indigo','sign_white':'paper','plaster':'lime','paint':'lime','copper_aged':'green','pipe_light':'putty','pvc_aged':'putty','paint_pale':'offwhite','metal_ac':'edge','metal_dark':'dh','equipment':'porcelain','metal':'dh','paper':'paper','book':'tealbook','fabric':'fabric_gray','slate':'basalt','casework':'oak','dark_recess':'black','floor':'interior'}
 return surface(tag.get(t,'basalt'))
def inward(o,n,k):
 from lining195 import mask
 m=o.data
 if o.get('role')not in ['wall','floor','ceiling']:return
 size=len(m.polygons)
 a=np.array(o.matrix_world);normal=np.empty((size,3),'f');m.polygons.foreach_get('normal',normal.ravel())
 normal=normal@a[:3,:3].T
 if o.get('role')in ['floor','ceiling']:
    mask(o,normal[:,2]<-.96,surface('lime'));return
 r=None
 if n==89 and ('西砖壁'in k or '北砖壁'in k):r='W'if '西'in k else'N'
 if n==91 and '北壁开间'in k:r='N'
 if n==80 and 'Wall-W-'in k:r='W'
 if n==81 and 'wall-N-'in k:r='N'
 if n==124:
    r={'south-long':'S','east':'E','west':'W','north-return':'N','north-east':'N','north-west':'N','porch':'N','porch-east':'E','porch-west':'W','court-return':'W'}.get(k[8:]if '-wall-'in k else '')
 if not r:return
 w=frames[n].inv(xyz(o));v=np.empty((size,3),'f');m.polygons.foreach_get('center',v.ravel());v=frames[n].inv(v@a[:3,:3].T+a[:3,3])
 ax=1 if r in ('N','S')else 0
 val=np.min(w[:,ax])if r in ('N','E')else np.max(w[:,ax])
 orient=(normal[:,:2]@frames[n].T.T)[:,ax]
 mask(o,(np.abs(orient)>.964)&(np.abs(v[:,ax]-val)<.0017),surface('lime'))
def relocate(s):
 # Preserve both task lights, moving their hanging hardware alongside the smaller table and the walk-through foyer.
 by={key(o):o for o in s.objects}
 ob=by['R195/089/讨论室灯组和会议资料'];m=ob.data
 import bmesh
 bm=bmesh.new();bm.from_mesh(m)
 old=[v for v in bm.verts if v.co.z<23.6]
 bmesh.ops.delete(bm,geom=old,context='VERTS')
 bm.to_mesh(m);bm.free();m.update()
 # All lights are still mounted on the original ceiling.
def install(s):
    result=[];old=read(report/'接入过程.json')['assets']
    for n in nums:
        diff=read(temp196/f'diff{n}.json');m=currentdata(n)
        assert diff['hash']==sha(folder(n)/'model.blend'),n
        info=diff['info'];c=s.collection.children[next(r['collection']for r in old if r['id']==n)]
        extra=['080-R196-W-grade','080-R19-Wall-foot','BS-site','wall-foot-sampled-drainage-strip']
        targets=[k for k in diff['add']+diff['change']if k not in extra and not info[k][5]and not(n==81 and info[k][2]=='site')]
        gone=set(diff['removed']+targets)
        if n==89:gone.update(['R195/089/门牌底板304','R195/089/门牌304','R195/089/券门题额与门旁告示','R195/089/旧居院额'])
        if n==91:gone.update(['R195/091/门牌底板305','R195/091/门牌305','R195/091/院名底板','R195/091/院名'])
        remove=[o for o in list(s.objects) if pid(o)==n and key(o)in gone]
        oldids=[key(o)for o in remove]
        if remove:bpy.data.batch_remove(ids=remove)
        with bpy.data.libraries.load(str(folder(n)/'model.blend'),link=False)as (src,to):
            to.objects=[info[k][1]for k in targets]
        palette={}
        for ob in to.objects:
            k=key(ob);assert k in targets and pid(ob)==n
            ob['display_revision']='R19.6';ob['r196_unit']=n
            for j,name in enumerate(info[k][4]):
                if not name:name='501 roof_tile'if n==81 else 'stone'
                if name not in palette:palette[name]=base_surface(n,name)
                ob.data.materials[j]=palette[name]
            if not len(ob.data.materials):ob.data.materials.append(surface('oldwood'))
            inward(ob,n,k)
            c.objects.link(ob)
        s.view_layers[0].update()
        available={key(o):o for o in c.all_objects if o.type=='MESH'}
        missing=set(info)-set(available)
        assert not [k for k in missing if info[k][2]!='site'],missing
        result.append(dict(id=n,number=ident(n),sha=diff['hash'],prior=diff['old'],new=len(diff['add']),revised=len(diff['change']),retired=oldids,applied=targets,white_count=len(info),included=len(available),excluded=sorted(missing),collection=c.name))
        note('inserted',n,len(available),len(oldids),sorted(missing))
    relocate(s)
    return result
def build():
    assert sha(prior195)==parentSig
    s=openfile(prior195);record=install(s)
    clear(s);s.view_layers[0].update()
    ramp(s,Surface(s));s.view_layers[0].update()
    bpy.data.orphans_purge(do_recursive=True)
    journal('单栋集成',record)
    save(temp196/'shell.blend');note('saved')
if __name__=='__main__':build()
