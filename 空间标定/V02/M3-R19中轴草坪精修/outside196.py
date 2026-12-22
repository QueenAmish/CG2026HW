"""Localized ground, lamp and tree corrections, in the coordinate frame of the merged scene."""
from pathlib import Path
import sys,bpy,bmesh,math,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe19 import xyz,key,Surface,bounds
from grove194 import Geometry,tree,leaflet,leafmat,flat,UP,Vector
from module195 import columns,surface,SPEC
from context196 import *
from terrain194 import contains
from math import sin,cos,pi,tau
import random
def replace(o,patch,raw):
 m=o.data;f=np.load(patch);prior=np.load(raw)
 assert len(prior['v'])==len(m.vertices) and np.max(abs(xyz(o)-prior['v']))<1.e-5
 assert np.max(abs(np.array(o.matrix_world)-np.eye(4)))<1.e-6
 bm=bmesh.new();bm.from_mesh(m);bm.faces.ensure_lookup_table()
 take=[bm.faces[i]for i in f['remove']]
 layers=list(bm.faces.layers.float.values())
 values={int(i):(bm.faces[i].material_index,bm.faces[i].smooth,[bm.faces[i][layer] for layer in layers])for i in set(f['source'])}
 pool={tuple(v.co):v for face in take for v in face.verts}
 for tri,src in zip(f['vertices'],f['source']):
    vs=[]
    for pt in tri:
        k=tuple(pt.astype('f'))
        if k not in pool:pool[k]=bm.verts.new(k)
        vs.append(pool[k])
    if len(set(vs))<3:continue
    if bm.faces.get(vs):vs=[bm.verts.new(v.co)for v in vs]
    face=bm.faces.new(vs);mi,sm,attrs=values[int(src)];face.material_index=mi;face.smooth=sm
    for layer,val in zip(layers,attrs):face[layer]=val
 bmesh.ops.delete(bm,geom=take,context='FACES')
 bm.normal_update();bm.to_mesh(m);bm.free();m.update()
 return dict(removed=len(take),triangles=len(f['source']),mesh=o.name)
def clear(s):
 changelog=[];index=read(job/'field.json')
 for q in index:
    j=q['index'];changelog.append(replace(s.objects[q['name']],temp196/f'grass{j}.npz',W/f'saved{j}.npz'))
 q=next(z for z in read(temp196/'soil.json')if z[1]=='E+00 N-01 · 接地与绿地')
 changelog.append(replace(s.objects[q[1]],temp196/'slope.npz',temp196/f'map{q[0]}.npz'))
 mask=read(temp196/'plantcuts.json')
 drop=[];reports=[];plants=[]
 for o in list(s.objects):
    if o.type!='MESH' or len(o.data.polygons) or not len(o.data.vertices):continue
    if not any(k in o.data.attributes for k in ['plant_scale','ground_kind']):continue
    v=xyz(o)
    big=any(a in o.name for a in ('broadleaf','open_canopy','fig_forked','small_dappled','上层林冠','林缘乔木'))
    ix=contains(v[:,:2],mask,.32 if big else .039)
    if big:
        plants.extend([list(p)for p in v[ix]])
    if not ix.any():continue
    m=o.data
    if m.users>1:o.data=m=m.copy()
    reports.append([o.name,int(ix.sum())])
    bm=bmesh.new();bm.from_mesh(m);bm.verts.ensure_lookup_table();take=[bm.verts[i]for i in np.flatnonzero(ix)]
    bmesh.ops.delete(bm,geom=take,context='VERTS');bm.to_mesh(m);bm.free();m.update()
    if not m.vertices:drop.append(o)
 for o in list(s.objects):
    if o.type!='MESH' or not len(o.data.polygons)or not any(k in o.name for k in ['伏根','附干根束','根际实叶','相接的根','树下枯落','腐屑','落叶','斜坡与红楼边']):continue
    v=xyz(o);ix=contains(v[:,:2],mask,.095)
    for p in plants:ix|=(np.linalg.norm(v[:,:2]-np.array(p[:2]),axis=1)<.59)
    if not ix.any():continue
    if o.data.users>1:o.data=o.data.copy()
    m=o.data;bm=bmesh.new();bm.from_mesh(m);bm.verts.ensure_lookup_table()
    todo=set(bm.verts[i]for i in np.flatnonzero(ix));erase=set()
    while todo:
        u=todo.pop()
        if u in erase:continue
        erase.add(u);todo.update(q.other_vert(u)for q in u.link_edges if q.other_vert(u)not in erase)
    bmesh.ops.delete(bm,geom=list(erase),context='VERTS')
    bm.to_mesh(m);bm.free();m.update()
    if not m.vertices:drop.append(o)
 if drop:bpy.data.batch_remove(ids=drop)
 s.view_layers[0].update();journal('场地挖切',dict(terrain=changelog,anchors=reports,relieved=plants))
def lamprail(P,path,rad,n=12):
 g=Geometry();rng=random.Random(2584)
 pts=[Vector(t)for t in path]
 g.tube(pts,[rad]*len(path),n,rng,0,0.)
 P.poly(g.verts,g.faces,'stainless')
def ramp(s,h):
 P=columns(s,80,'279-W-2026')
 def ground(x,y):
    a,b=P.frame.xy(x,y)
    z,k,*_=h.hit(a,b,23,15,only=['soil']);assert k=='soil',(x,y,z,k)
    return z
 P.start('西窗槽边及透水铺地','paving',walk='support')
 def tile(x0,x1,y0,y1,nx,ny):
    for i in range(nx):
        for j in range(ny):
            x=x0+(x1-x0)*i/nx;y=y0+(y1-y0)*j/ny;X=x+(x1-x0)/nx-.003;Y=y+(y1-y0)/ny-.003
            corners=[(a,b,ground(a,b)+.014)for a,b in [(x,y),(X,y),(X,Y),(x,Y)]]
            P.panel(corners,.117,'concrete'if (i*3+j)%5 else 'edge_stone')
 tile(-4.687,-.121,1.495,5.572,14,12)
 tile(-10.997,-4.682,3.544,5.571,20,6)
 for j in range(15):
    y=1.53+j*.268;P.box(-.196,y,ground(-.196,y)+.025,.157,.034,.018,'dh')
 P.end(.0015)
 P.start('西翼折返坡面和落地梁','ramp',walk='support')
 info=[]
 def deck(a,b,c,d,z1,z2,across):
    poly=[(a,c,z1),(b,c,z2 if across else z1),(b,d,z2),(a,d,z1 if across else z2)]
    P.panel(poly,.179,'edge_stone')
    # Side spandrels extend to the base and leave no daylight below the slab.
    for e in [-1,1]:
        yy=c if e<0 else d;xx=a if e<0 else b
        q=[(a,yy,z1),(b,yy,z2),(b,yy+.059*e,z2),(a,yy+.059*e,z1)]if across else [(xx,c,z1),(xx+.059*e,c,z1),(xx+.059*e,d,z2),(xx,d,z2)]
        P.solid([(x,y,ground(x,y)-.11)for x,y,z in q],[(x,y,max(z,ground(x,y)+.026))for x,y,z in q],'concrete')
    info.append(poly)
 low=max(ground(x,3.529)for x in np.arange(-6.432,-4.653,.18))+.017
 middle=19.979;high=max(20.265,ground(5.25,-2.61)+.023)
 # True running grade, with a level turn at the south end.
 a,b=-6.432,-4.684;c,d=-3.447,-1.772
 P.panel([(a,c,middle),(b,c,middle),(b,d,middle),(a,d,middle)],.436,'concrete')
 deck(a,b,d,3.55,middle,low,False);deck(b,5.22,c,d,middle,high,True)
 P.panel([(5.22,c,high),(6.776,c,high),(6.776,d,high),(5.22,d,high)],.48,'concrete')
 # Return to the south apron with actual step tops, not a bare edge.
 for j in range(3):
    y=d+j*.379;top=high+(ground(6.006,-.671)+.018-high)*(j+1)/3
    P.box(6.,y+.188,top-.122,1.55,.379,.244,'concrete')
 for zz in [low-.15,middle-.171,high-.17]:assert zz>18.9
 P.end(.002)
 P.start('西翼双道不锈钢扶手','rail')
 rail=[]
 def run(a,b,za,zb):
    a=np.array(a);b=np.array(b);delta=b-a;L=np.linalg.norm(delta);direction=delta/L
    h0=np.array([*a,za]);h1=np.array([*b,zb]);starts=[]
    for t in np.linspace(0,1,math.ceil(L/1.48)+1):
        v=h0+t*(h1-h0);x,y,z=v
        P.rod((x,y,z-.032),(x,y,z+(.832 if t==0 or t==1 else .908)),.019,'stainless')
        P.rod((x,y,z-.016),(x,y,z+.074),.037,'brushed',n=16)
        starts.append(list(v))
    for height,r in [(.56,.016),(.91,.026)]:
        if height<.6:P.rod((*a,za+height),(*b,zb+height),r,'stainless',n=14)
        else:
            # Openings are returned into the end posts with curved sweeps and socket sleeves.
            pts=[]
            for ang in np.linspace(0,pi/2,9):
                t=.092*(1-sin(ang));pt=a+direction*t;pts.append((*pt,za+height-.092+.092*cos(ang)))
            pts=pts[::-1];path=pts.copy()
            for ang in np.linspace(0,pi/2,9):
                t=.092*(1-sin(ang));pt=b-direction*t;path.append((*pt,zb+height-.092+.092*cos(ang)))
            # First and last posts terminate in the short socket beneath each bent end.
            lamprail(P,path,r,14)
    rail.append(starts)
 for x in [a+.058,b-.058]:run((x,d+.057),(x,3.485),middle,low)
 for y in [c+.058,d-.058]:run((b+.056,y),(5.193,y),middle,high)
 run((a+.09,c+.056),(b-.059,c+.056),middle,middle)
 run((a+.056,c+.14),(a+.056,d-.053),middle,middle)
 P.end(.001)
 journal('西墙与坡脚',dict(from_source='门诊部_02，低端与折接位置参考，远端深度为局部推定',slabs=info,posts=rail,levels=[low,middle,high]))
 return P
