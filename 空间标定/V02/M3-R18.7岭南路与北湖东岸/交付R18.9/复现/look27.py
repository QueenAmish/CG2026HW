import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from ground27 import *
from facade23 import finish,colarr,feed,make,mix,scale,matnoise,maprange
from collections import Counter
names={
 'alu':('acb1a8','Al'), 'frame':('75796f','Al'),'sill':('918b78','Al'),'iron':('544f43','Al'),'metal':('70695f','Al'),
 'chalk':('d2c5ad','limestone'),'edge':('a39b8a','limestone'),'cream':('d4cab3','Al'),'lime':('c8b8a2','limestone'),
 'pipe':('ddd8c2','paint'),'smoke':('6a756f','roof'),'sea':('526e69','roof'),'faded':('b6b4aa','Al'),
 'grille':('3a3933','paint'),'blue':('294e69','paint'),'shadow':('353f38','paint')}
def iron(k):
 c,kind=names[k];m=finish({'Al':'iron','limestone':'ashlar','paint':'teak','roof':'glaze'}[kind],c)
 m.name='R189 · 生活区 · '+k;del m['r185_basis']
 bs=m.node_tree.nodes.get('Principled BSDF')
 if kind=='Al':bs.inputs['Metallic'].default_value=.51 if k in ('sill','frame','alu','iron','metal')else .15
 m['r189_evidence']='inferred';return m
def from_src(orig,record,kind):
 # Keep the underlying scan/bump chain. Change the albedo and the scale of weathering in metres.
 age=record['age'];k=record['code'];m=orig.copy();m.name='R189 '+k+' · '+kind
 g=m.node_tree;bs=next(n for n in g.nodes if n.type=='BSDF_PRINCIPLED' and n.outputs[0].is_linked)
 q=bs.inputs[0];orig_rgb=q.links[0].from_socket if q.is_linked else tuple(q.default_value)
 x,y=bs.location;pos=make(g,'NewGeometry',x-1940,y+1680).outputs['Position']
 if kind.startswith('mirror'):
    j=int(kind[-1])
    h=['384545','4a554f','5d6260','74746a'][j]
    vals=colarr(h)
    a=matnoise(g,scale(g,pos,(2.6,2.6,.081),x-1480,y+1160),1.12,x-1210,y+1160,'室内垂帘')
    k0=maprange(g,a,.24,.75,.63,1.13,x-925,y+1160)
    b=mix(g,.57,vals,k0,x-652,y+1110,'MULTIPLY')
    rgb=mix(g,.58,orig_rgb,b,x-344,y+936)
    # Shallow glass in existing context masses, vary the reflection without synthesizing a room.
    bs.inputs['Metallic'].default_value=[.14,.26,.23,.155][j]
    bs.inputs['IOR'].default_value=1.498
    rough=maprange(g,a,.21,.79,.13+.031*j,.26+.046*j,x-400,y-840)
    feed(g,bs.inputs['Roughness'],rough)
 else:
    roof=kind=='roof'
    vals=colarr('9d9887' if roof else record['shade'])
    b=mix(g,.42 if roof else .55,orig_rgb,vals,x-1060,y+900)
    coat=matnoise(g,scale(g,pos,(1.,1.,.11 if not roof else 1.),x-1500,y+1560),1.9 if roof else 5.6,x-1120,y+1500,'天面水迹'if roof else '雨水沿墙')
    b1=maprange(g,coat,.216,.685,1.08,1-age*.4,x-840,y+1390)
    rgb=mix(g,.79,b,b1,x-545,y+1150,'MULTIPLY')
 feed(g,q,rgb)
 m.diffuse_color=tuple(.49*a+.51*b for a,b in zip(m.diffuse_color,vals))
 return m
def add(s,retire351=False,retail=False):
 retire(s)
 by={str(cid(o)):o for o in s.objects}
 if retire351:
    ob=by['SYSU/R172/000133/body'];ob.hide_render=True;ob.hide_viewport=True;ob['r189_replaced']=True
 if retail:
    ob=by['SYSU/R172/000275/body'];ob.hide_render=True;ob.hide_viewport=True;ob['r189_replaced']=True
 mats={n:iron(n)for n in names}
 history=[]
 for row in read(TRACE/'保存窗位配件.json'):
    k=row['code']
    if k=='000275' and retail:continue
    o=by['SYSU/R172/'+k+'/body'];m=o.data
    assert m.users==1 and not o.hide_render and len(m.materials)==len(forms[k]['slots'])
    for j,name in enumerate(forms[k]['slots']):
        if name.startswith('mirror')or name in ['wall','roof']:m.materials[j]=from_src(m.materials[j],row,name)
    data=np.load(TEMP/('ac'+k+'.npz'))
    n=bpy.data.meshes.new('R189 · 街区 / '+k)
    n.from_pydata(data['v'].tolist(),[],data['f'].tolist());n.update()
    for key in row['mats']:n.materials.append(mats[key])
    n.polygons.foreach_set('material_index',data['mi'])
    assert not n.validate(verbose=True)
    item=bpy.data.objects.new('R189 · 窗、排风、遮阳、栏板 '+k,n);o.users_collection[0].objects.link(item)
    item['component_id']='R189/Detail/'+k
    for key in ('part_id','entity_id','geometry_revision'):item[key]=o[key]
    item['evidence']='inferred';item['sources']='west48 west54 west58 west60 / R172 window plane'
    item['r189_class']='context';item['r189_assembly']=json.dumps(row['counts'],ensure_ascii=False)
    history.append(dict(code=k,mesh=str(cid(item)),vertices=len(n.vertices),faces=len(n.polygons),source=digest(TEMP/('ac'+k+'.npz')),stored_collection=o.users_collection[0].name))
    print('local',k,len(n.vertices),len(n.polygons),flush=True)
 for row in read(TRACE/'屋面补件.json'):
    k=row['code'];parent=by['SYSU/R172/'+k+'/body'];data=np.load(TEMP/('acr'+k+'.npz'))
    me=bpy.data.meshes.new('R189 · 天面 '+k)
    me.from_pydata(data['v'].tolist(),[],data['f'].tolist());me.update()
    for key in row['mats']:me.materials.append(mats[key])
    me.polygons.foreach_set('material_index',data['mi'])
    assert not me.validate()
    obj=bpy.data.objects.new('露台 · 设备和屋面细部 '+k,me);parent.users_collection[0].objects.link(obj)
    obj['component_id']='R189/Deck/'+k
    for prop in ('part_id','entity_id','geometry_revision'):obj[prop]=parent[prop]
    obj['evidence']='inferred';obj['source']='原始天面标高和四角内缩，逐栋按顶面空间补候选设备。'
    obj['r189_deck']=len(row['features'])
 for k,item in read(TRACE/'体量屋面内部缝.json').items():
    key='SYSU/R172/'+k+'/body'
    if key not in by or by[key].hide_render:continue
    me=by[key].data
    assert len(me.polygons)==item['original'] and me.users==1
    bm=bmesh.new();bm.from_mesh(me);bm.faces.ensure_lookup_table()
    part=[bm.faces[i]for i in item['faces']]
    assert all(v.co.z>forms[k]['tops']['shaped_eave']-.057 for f in part for v in f.verts)
    bmesh.ops.delete(bm,geom=part,context='FACES')
    bm.to_mesh(me);bm.free();me.update()
    assert len(me.polygons)==item['original']-item['deleted']
    by[key]['r189_ghost_caps']=item['deleted']
 write(TRACE/'生活区装配.json',history)
def inject(res=False,retail=False):safe_lib('原位体量与屋面.blend',lambda s:add(s,res,retail))
if __name__=='__main__':inject(sys.argv[-1] in ('351','both'),sys.argv[-1]=='both')
