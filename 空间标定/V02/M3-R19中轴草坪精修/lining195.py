import sys,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from module195 import *
def mask(ob,ix,m):
 if np.count_nonzero(ix)==0:return 0
 data=ob.data
 indices=np.empty(len(data.polygons),'i');data.polygons.foreach_get('material_index',indices);slot=len(data.materials)
 data.materials.append(m);indices[ix]=slot;data.polygons.foreach_set('material_index',indices);data.update()
 return int(np.count_nonzero(ix))
def apply_sides(s):
 changes={};by={key(o):o for o in s.objects}
 for o in s.objects:
    n=pid(o)
    if n not in units or o.type!='MESH' or o.get('r195_revision'):continue
    role=o.get('role');k=key(o)
    ceil=role in ['floor','ceiling'] or k=='roof-bearing-deck'
    if not (ceil or role=='wall'):continue
    m=o.data;N=len(m.polygons);v=np.empty((N,3),'f');normal=np.empty_like(v)
    m.polygons.foreach_get('center',v.ravel());m.polygons.foreach_get('normal',normal.ravel())
    mat=np.array(o.matrix_world);v=frames[n].inv(v@mat[:3,:3].T+mat[:3,3])
    normal=normal@mat[:3,:3].T;normal[:,:2]=normal[:,:2]@frames[n].T.T
    pts=frames[n].inv(xyz(o));mn=pts.min(0);mx=pts.max(0)
    if ceil:
        count=mask(o,normal[:,2]<-.967,surface('lime'))
        if count:changes[k]=count
        if k=='L3-slab':
            tiles=surface('terracotta');mask(o,(v[:,0]<39.)&(v[:,1]<4.)&(normal[:,2]>.984),tiles)
        continue
    side=None
    if n==91 and '弓顶实墙'in k and '南'not in k or n==89 and '开洞砖墙'in k:
        side=next((dt for t,dt in zip('东南西北','ESWN') if t in k),None)
    if n in (80,81):
        match=re.search('wall-([NESW])-L',k,re.I)
        if match:side=match.group(1)
        if n==81 and side=='N':continue
    if n==124:
        side={'south-long':'S','east':'E','west':'W','north-return':'N','north-east':'N','north-west':'N','porch':'N','porch-east':'E','porch-west':'W','court-return':'W'}.get(k[8:] if '-wall-'in k else '')
    if n==115:side={'BS-E-WS-wall':'W','BS-E-W-wall':'W','BS-E-W3-wall':'W','BS-E-S-wall':'S','BS-E-N3-wall':'N','BS-E-N-wall':'N'}.get(k)
    if not side:continue
    axis=1 if side in ('N','S')else 0;at=mn[axis] if side in ('N','E') else mx[axis]
    pick=(abs(v[:,axis]-at)<.008)&(abs(normal[:,axis])>.985)
    if n==91 and side in ('E','W'):pick&=(v[:,1]>-1.76)
    count=mask(o,pick,surface('lime'))
    if count:changes[k]=count
 # Keep wall panels distinct from the old dark sign band.
 for k,t in [('entry-sign-panel','paper'),('entry-sign-bracket','brushed'),('entry-name-cn','ink'),('entry-name-en','oldwood'),('entry-address-plate','indigo'),('entry-address-277','paper')]:
    ob=by[k];ob.data.materials[0]=surface(t);changes[k]=len(ob.data.polygons)
 for name in ['L1-103-lights']:
    ob=by[name]
    for j,t in enumerate(list(ob.data.materials)):
        if 'ceramic'in t.name:ob.data.materials[j]=surface('lit')
 # A real cabinet front is clear, with the book spines behind it visible in diffuse daylight.
 m=surface('insideglass');g=m.node_tree;out=g.nodes.get('Material Output');base=out.inputs[0].links[0].from_socket
 a=g.nodes.new('ShaderNodeBsdfTransparent');a.location=(42,-492);mix=g.nodes.new('ShaderNodeMixShader');mix.location=(340,-86);mix.inputs[0].default_value=.873
 g.links.new(base,mix.inputs[1]);g.links.new(a.outputs[0],mix.inputs[2]);g.links.new(mix.outputs[0],out.inputs[0])
 for k in ['L3-S03-corridor-wall-door-leaf1','L3-S03-corridor-wall-door-frame']:
    ob=by[k];ob.data.materials[0]=surface('beech')
 P=columns(s,124,'CLINIC-2024-3F');P.start('诊室顶棚吊件','trim','L3-S03')
 for x,y in [(14.227,1.132),(14.227,2.045),(14.227,3.123),(13.119,3.257)]:P.rod((x,y,28.739),(x,y,28.806),.016,'stainless')
 for y in (1.12,3.109):P.box(15.015,y,28.773,1.261,.118,.06,'porcelain')
 for x in (16.708,16.322,15.947):P.box(x,3.999,27.425,.191,.021,.119,'porcelain')
 P.end(.001)
 P=columns(s,91,'BOYA-2023-HALL')
 P.start('会场展板与插座','equipment','L2/E1')
 for x,y,t in [(1.566,.997,1),(6.666,.277,-1)]:
    P.box(x,y,26.605,.036,1.405,.928,'oak')
    P.box(x+t*.021,y,26.605,.014,1.364,.884,'paper')
    P.box(x+t*.032,y,26.931,.008,1.318,.156,'russet')
    for j in range(9):P.box(x+t*.032,y-.16*(j%3==2),26.276+j*.059,.008,1.158-.31*(j%3==2),.019,'fog')
    P.box(x,y-.248,25.394,.076,.217,.109,'porcelain')
 P.end(.002)
 # A slim frame clips to the underside of the concrete landing, outside the lobby passage.
 P=columns(s,80,'INF-NORTH');P.start('候诊墙面','trim','L1-Lobby')
 for x in [9.63,13.33]:
    P.box(x,6.334,22.681,.787,.055,1.061,'walnut')
    P.box(x,6.366,22.681,.735,.016,1.01,'paper')
    P.box(x,6.376,23.094,.691,.009,.137,'green')
    for i in range(10):P.box(x,6.376,22.29+i*.069,.61 if i%3 else .467,.01,.019,'fog')
    P.box(x,6.282,22.68,.746,.062,.917,'oak')
 P.end(.002)
 wr('材质分面',changes)
 return changes
