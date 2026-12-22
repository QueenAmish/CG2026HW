import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from sector27 import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import random
sys.path.insert(0,str(r17/'园林'))
import tree_forms_r17 as tf
from live27 import tags
def grow(g):
 cases=read(TRACE/'园东路三株.json')
 test=[]
 for t in cases:
    k=t['id']
    wall=np.array([.991637313,.129055954])
    # Crowns favour the open street and avoid the eaves; range per shoot is in metres.
    ring=[]
    for a in np.arange(12)*math.pi/6:
        d=np.dot(wall,[math.cos(a),math.sin(a)])
        ring.append(min(1.17,max(.235,(1.19+.5*t['lean'][0]*-1)/(max(.25,d)*t['R']))))
    proto=tf.prototype(t['kind'],'near',877+k,size=(t['H'],t['R'],t['dbh'],t['h']),sector_scales=ring,lean=t['lean'])
    c=Vector(t['p'])
    trunk=next(o for o in proto.objects if '干枝木质'in o.name)
    verts=xyz(trunk);near=verts[verts[:,2]<7.9]
    excess=float(max(near[:,:2]@wall))
    if excess>.67:
        # Bend only growth facing the shop, with a uniform envelope shared by branches and leaf anchors.
        for o in proto.objects:
            v=xyz(o).astype(float);d=v[:,:2]@wall
            dx=np.maximum(0.,d-.48)*(1.-np.clip((v[:,2]-7.92)/1.19,0,1))
            v[:,:2]-=dx[:,None]*wall*.935
            o.data.vertices.foreach_set('co',v.astype('f').ravel());o.data.update()
    p=xyz(trunk);skeleton=p[p[:,2]<7.3];clearance=-t['offset']-.65-float(max(skeleton[:,:2]@wall))
    print('canopy bounds',k,len(p),p.min(0),p.max(0),clearance,flush=True)
    assert clearance>.55
    # Individual root collars flare into the soil. Each root merges under the stem and tapers below grade.
    mesh=tf.Wood();rng=random.Random(2310+k*67)
    for j in range(8):
        angle=(j+rng.random()*.49)*math.tau/8
        d=Vector((math.cos(angle),math.sin(angle),0));e=Vector((-d.y,d.x,0))
        r=rng.uniform(.325,.471)*min(1.,.85/(abs(float(np.array(d[:2])@wall))+.02))
        ps=[d*u*r+e*(math.sin(u*3.5)*.045)+Vector((0,0,z))for u,z in [(.12,.44),(.417,.19),(.58,.094),(.795,.031),(1.,-.057)]]
        mesh.tube(ps,[.062,.079,.063,.043,.013],11,rng,ridges=.16)
    rr=mesh.bark_mesh('园东路 · 树根 %d'%k,[trunk.data.materials[0]])
    root=bpy.data.objects.new(rr.name,rr);proto.objects.link(root)
    o=bpy.data.objects.new('园东路 · 梯口乔木 %d'%(k+1),None);o.instance_type='COLLECTION';o.instance_collection=proto
    o.location=c;o.empty_display_size=.13;tags(o,'TREE%02d'%k,'AY');o['source']=t['scope'];o['r189_service_tree']=k+1
    g.objects.link(o)
    test.append(dict(key=str(cid(o)),p=list(c),form=t['kind'],envelope=clearance,h=t['H'],samples=len(skeleton),soil_low=float(p[:,2].min()),root_curve_count=8,leaf_anchors=sum(len(ob.data.vertices)for ob in proto.objects if len(ob.modifiers))))
 for image in bpy.data.images:
    if image.users and image.source=='FILE'and not image.packed_file:image.pack()
 write(TRACE/'树池冠幅.json',test)
 print('3 trees',test,flush=True)
if __name__=='__main__':
 bpy.ops.wm.read_factory_settings(use_empty=True)
 c=bpy.data.collections.new('R189_Grove275');bpy.context.scene.collection.children.link(c)
 grow(c);save(TEMP/'trees-M.blend',True)
