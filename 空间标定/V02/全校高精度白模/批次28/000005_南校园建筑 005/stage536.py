"""Attach the labelled R17 triangles and real west-neighbour controls before creating any walls."""
from align536 import *
import bpy,kit536 as K,gzip,numpy as np
from mathutils import Vector
def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.name='536_Straight_Hall'
    s.unit_settings.system='METRIC';s.unit_settings.scale_length=1.
    s.render.engine='CYCLES';s.render.threads_mode='FIXED';s.render.threads=2
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    s.world=bpy.data.worlds.new('536 | daylight');s.world.use_nodes=True
    root=bpy.data.collections.new('Campus_Model');s.collection.children.link(root)
    for name in [K.OUT,K.IN]:
        c=bpy.data.collections.new(name);root.children.link(c);K.shelves[name]=c
        for k,v in ID.items():c[k]=v
        c['display_revision']=REV;c['ground_sha256']=SURFACE;c['placement_sha256']=sha(HERE/'contacts_R172.json')
    ref=bpy.data.collections.new('536_public_reference');s.collection.children.link(ref)
    r=load('R17场地基准.json');f=HERE/'R17实地截片.npz'
    assert r['surface']==SURFACE and sha(f)==r['snapshot']
    with np.load(f)as zone:
        tri=zone['public'];lab=zone['labels']
    m=bpy.data.meshes.new('R17 536 cropped terrain')
    m.from_pydata(tri.reshape(-1,3).tolist(),[],np.arange(len(tri)*3).reshape(-1,3).tolist());m.update()
    m.materials.append(K.new_material('source.grade'));m.materials.append(K.new_material('source.path'))
    m.polygons.foreach_set('material_index',lab[:,0].copy())
    ground=bpy.data.objects.new('R17.1 survey triangles outside basement centreline',m)
    ground['read_only']=True;ground['source_sha256']=SURFACE;ref.objects.link(ground)
    # Explicit approved 537 outline overlay only, removed from the model and link library.
    west=load('西邻接边.json')
    pts=west['neighbour_outline']
    gate=bpy.data.meshes.new('537 perimeter')
    gate.from_pydata([[*p,west['z']]for p in pts[:-1]],[],[tuple(range(len(pts)-1))]);gate.update()
    o=bpy.data.objects.new('537 west footprint control',gate);ref.objects.link(o);o.hide_render=True
    s['public_reference']=SURFACE;s['placement_revision']=REV
    return s
def grade():
    with gzip.open(HERE/'贴脚与阶底.json.gz','rt',encoding='utf8')as f:return json.load(f)
survey=grade()
def toe(x,y):
    return min((abs(x-u)+abs(y-v),z)for edge in survey['toes']for u,v,z,*rest in edge)[1]
def steps():
    for key,dims in ENTRIES.items():
        body=K.Kit('steps.'+key,'stair',walk='both',refs=('DRAW','GROUND','DESIGN'))
        for i,unit in enumerate(survey['steps'][key]):
            mesh=np.array(unit['bottom']);z=unit['top']
            if key=='east':mesh=mesh[::-1]
            high=mesh.copy();high[:,:,2]=z
            nr,nc=mesh.shape[:2]
            lo=body.vert(mesh.reshape(-1,3));hi=body.vert(high.reshape(-1,3))
            for j in range(nr-1):
                for k in range(nc-1):
                    a=j*nc+k
                    body.face((lo+a,lo+a+1,lo+a+nc+1,lo+a+nc),'basalt')
                    body.face((hi+a,hi+a+nc,hi+a+nc+1,hi+a+1),'step')
            rim=[j*nc for j in range(nr)]+[(nr-1)*nc+k for k in range(1,nc)]+[j*nc+nc-1 for j in range(nr-2,-1,-1)]+list(range(nc-2,0,-1))
            for j,k in zip(rim,rim[1:]+rim[:1]):body.face((lo+j,lo+k,hi+k,hi+j),'sill'if i else'stone')
            v1=abs(mesh[0,-1,1 if key=='north'else 0])
            width=dims['width']*.5
            for delta in (.036,.058):
                body.plan([loc(key,a,v1-b)for a,b in [(-width+.056,delta), (width-.056,delta),(width-.056,delta+.007),(-width+.056,delta+.007)]],z,z+.0013,'basalt')
        body.finish(check=(0,hi,-1))
def site_edges():
    k=K.Kit('base.walls','site',walk='both',refs=('GROUND','DESIGN'))
    for a,b,c,d in [(-X,X,-Y,-Y+T),(-X,X,Y-T,Y),(-X,-X+T,-Y+T,Y-T),(X-T,X,-Y+T,Y-T)]:
        k.box(a,b,c,d,B1-.572,B1,'basalt')
    k.finish(check=(0,6,-1))
    k=K.Kit('site.nosing','site',walk='both',refs=('GROUND','DESIGN'))
    for j,edge in enumerate(survey['toes']):
        for a,b in zip(edge,edge[1:]):
            x,y,z,u,v,h=a;xx,yy,zz,uu,vv,hh=b
            center=(x+xx)*.5 if j%2==0 else (y+yy)*.5
            if abs(center)<(0.,1.21,3.13,1.125)[j]:continue
            k.prism([(x,y,z+.013),(u,v,h+.013),(uu,vv,hh+.013),(xx,yy,zz+.013)],(0.,0.,-.089),'stone')
    k.finish()
    steps()
def slab(label,z,rectangles,thickness=.217,top='terra'):
    k=K.Kit(label,'floor',walk='both',refs=('HALL','DESIGN'))
    for a,b,c,d in rectangles:
        k.box(a,b,c,d,z-thickness,z-.032,'plaster')
        k.box(a,b,c,d,z-.032,z,top)
    k.finish(check=(0,7,12,-1))
def floors():
    A=X-T;D=Y-T
    slab('floor.B1',B1,[(-A,A,-D,D)],.211,'salt')
    slab('floor.gate',NORTH,[(-3.48,3.48,6.417,D)],.16)
    slab('floor.L1',FLOOR,[(-A,A,-D,1.79),(-A,-3.48,1.79,D),(3.48,A,1.79,D),(-3.48,-1.442,1.79,4.527),
                       (1.442,3.48,1.79,4.527),(-1.442,1.442,1.79,2.82)])
    for level,z in [('L2',F2),('L3',F3),('ATT',ATT)]:
        slab('floor.'+level,z,[(-A,-3.476,-D,D),(3.476,A,-D,D),(-3.476,3.476,-1.683,D)],top='terra' if level!='ATT'else'oak')
    # Raised checker tile layer is 1.5 mm proud. Door sills are kept flush.
    for level,z in LEVELS.items():
        if level=='B1':continue
        k=K.Kit('chequer.'+level,'finish',K.IN,walk='both',refs=('HALL','DESIGN'))
        for j in range(-5,5):
            for i in range(-80,80):
                x=i*.306;y=j*.306
                if level=='ATT'and abs(x)>17.:continue
                k.box(x+.002,x+.304,y+.002,y+.304,z,z+.00152,'terracotta'if (i+j)%2 else'ivory')
        k.finish()
