"""Close the exposed underside of the Songyuan north step and split the oversized riser.
Explicitly a display intervention, not a measured stair. Never replace the original coping."""
from project162 import *
import bpy,numpy as np,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from site_support import world_vertices,triangles
ID='R162/SONGYUAN/SHORE/LANDING'
OLD='R10.GARDEN.shore.north.retaining_tread'
PAD='R11/SITE/GROUND/359-BASEMENT-CLIP'
a=np.array([296.9134521484,369.7111206055])
b=np.array([298.0670166016,370.7131652832])
vec=b-a;span=np.linalg.norm(vec)
nose=np.array([vec[1],-vec[0]])/span
def pt(u,v):
    return a+vec*u+nose*v
def tree(o):
    return BVHTree.FromPolygons(world_vertices(o).tolist(),triangles(o).tolist(),all_triangles=True)
def elev(t,p,under=False):
    h,_n,i,_=t.ray_cast((*p,8.2 if under else 9.6),(0.,0.,1. if under else -1.),2.)
    if h is None:return None
    return float(h.z)
def measure(s):
    by={key(o):o for o in s.objects if o.type=='MESH' and not o.hide_render}
    t=tree(by[OLD]);g=tree(by[PAD]);new=tree(by[ID]) if ID in by else None
    vals=[]
    for u in np.linspace(.089,.986,97):
        p=pt(u,-.0025)
        h=elev(t,p);lo=elev(t,p,True)
        z=elev(g,p);z1=elev(g,pt(u,.531))
        n=elev(new,pt(u,.251)) if new else z1
        l=elev(new,pt(u,.005),True) if new else lo
        vals.append([u,h,lo,z,z1,n,l])
    u,h,lo,z,z1,n,l=np.array(vals).T
    return {"origin":OLD,"existing_gap":float(max(lo-z)),"new_overlap_min":float(min(z-l)),
        "old_max_rise":float(max(h-z)), "first_rise_range": [float(min(n-z1)),float(max(n-z1))],
        "second_rise_range":[float(min(h-n)),float(max(h-n))],"sections":vals,"new_present":bool(new)}
def apply(s):
    by={key(o):o for o in s.objects if o.type=='MESH' and not o.hide_render}
    if ID in by:return measure(s)
    g=tree(by[PAD]);old=by[OLD]
    q=world_vertices(old)
    assert all(np.min(np.linalg.norm(q[:,:2]-p,axis=1))<.0002 for p in (a,b))
    points=[];faces=[];indices=[]
    def vert(x,v,z):
        points.append((*pt(x,v),z))
        return len(points)-1
    def face(f,m=0):faces.append(f);indices.append(m)
    def height(u):
        return 8.806+.016*u
    # Two inward laps below the original stone, four distinct riser and tread stones with recessed joints.
    def tier(x0,x1,start,end,z0,z1,material,deep=False):
        # x runs inland, v runs toward the plaza. Their ordered cross product points down.
        l=[vert(x,v,(elev(g,pt(x,v))-.028 if deep else height(x)+z0-.057))
              for x,v in [(x0,start),(x0,end),(x1,end),(x1,start)]]
        h=[vert(x,v,height(x)+(z0 if v==start else z1))
              for x,v in [(x0,start),(x0,end),(x1,end),(x1,start)]]
        face(h,material);face(l[::-1],material)
        for i in range(4):
            j=(i+1)%4;face([l[i],l[j],h[j],h[i]],material)
    # A recessed mortar bed prevents any daylight, including in the two side returns.
    for j in range(23):
        u0=.011+j*.989/23;u1=.011+(j+1)*.989/23
        tier(u0,u1,-.070,.481,-.057,-.058,1,True)
    tier(.011,1.,-.014,.504,-.005,-.009,1)
    for j,(u0,u1) in enumerate(zip([.011,.26,.503,.754],[.26,.503,.754,1.])):
        tier(u0+.0011,u1-.0011,-.009,.512,.001,-.003,0 if j%3 else 2)
    m=bpy.data.meshes.new('松园湖 · 东端踏步盖板与暗缝座')
    m.from_pydata(points,[],faces);m.update()
    mat=old.data.materials[0];m.materials.append(mat)
    for i,scale in enumerate((.55,.944)):
        n=mat.copy();n.name='R162 · 松园湖踏步'+('深色砂浆' if i==0 else '磨损面板')
        n.diffuse_color=(*[v*scale for v in mat.diffuse_color[:3]],1.)
        if n.use_nodes:
            from_node=next((a for a in n.node_tree.nodes if a.type=='OUTPUT_MATERIAL' and a.inputs['Surface'].is_linked),None)
            bsd=next((a for a in n.node_tree.nodes if a.type=='BSDF_PRINCIPLED'),None)
            if bsd:
                color=bsd.inputs['Base Color']
                if color.is_linked:
                    fac=n.node_tree.nodes.new('ShaderNodeMixRGB');fac.blend_type='MULTIPLY';fac.inputs[0].default_value=1.
                    fac.inputs[2].default_value=(scale,scale,scale,1.)
                    n.node_tree.links.new(color.links[0].from_socket,fac.inputs[1]);n.node_tree.links.new(fac.outputs[0],color)
                else:color.default_value=(*[v*scale for v in color.default_value[:3]],1.)
        m.materials.append(n)
    m.polygons.foreach_set('material_index',np.array(indices,'i'))
    obj=bpy.data.objects.new('松园湖北步道 · 压边与半阶',m);s.collection.objects.link(obj)
    obj["component_id"]=ID;obj["role"]="landing";obj["source_record_id"]=OLD+" + "+PAD
    obj['entity_id']='SYSU-SC-ENV-SURFACE';obj['geometry_revision']='R162-SONGYUAN-01'
    obj['evidence_state']='inferred';obj['use']='display only, divide step and close joint at surveyed meshes'
    mod=obj.modifiers.new("踏面磨角","BEVEL");mod.width=.00105;mod.segments=2
    s.view_layers[0].update()
    return verify(s)
def verify(s):
    q=measure(s)
    assert q["new_present"] and min(q['first_rise_range'][0],q['second_rise_range'][0])>0.
    assert max(q['first_rise_range'][1],q['second_rise_range'][1])<.179
    assert q["new_overlap_min"]>.012
    return q
