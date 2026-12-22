"""Collect ground, route and skyline controls from the saved build, including materials in use."""
import bpy, sys, numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
from site_support import world_vertices,triangles
from mathutils.bvhtree import BVHTree
from mathutils import Vector
def pack(n):
    def scalar(v):
        try:return list(v)
        except TypeError:return v if isinstance(v,(str,float,int,bool)) else ''
    return dict(name=n.name,kind=n.type,
                inputs={k.name: (k.links[0].from_node.name+'/'+k.links[0].from_socket.name if k.is_linked else scalar(getattr(k,'default_value',None))) for k in n.inputs if not k.hide},
                default=n.outputs[0].default_value if n.type=='VALUE' else None)
def go(s):
    w=s.world
    world=dict(nodes=[pack(n) for n in w.node_tree.nodes],
      sun=[dict(key=key(o),pos=list(o.rotation_euler),color=list(o.data.color),power=o.data.energy,angle=o.data.angle,drivers=[(f.data_path,f.driver.expression) for f in o.data.animation_data.drivers] if o.data.animation_data else None) for o in s.objects if o.type=='LIGHT' and o.data.type=='SUN'],
      eevee={p.identifier:str(getattr(s.eevee,p.identifier)) for p in s.eevee.bl_rna.properties if p.type not in ('POINTER','COLLECTION')},
      active={k:str(v)[:64] for k,v in s.items() if "照明" in k or 'R16.2' in k},
      mat=[m.name for m in bpy.data.materials if any(z in m.name for z in ('树皮','躯干','树身','老干'))],
      world_extension=[(t.name,list(t.rotation)) for t in bpy.data.objects if t.type=='SUN'])
    write(WORK/"气象.json",world)
    s.frame_set(1);bpy.context.view_layer.update()
    z={};meshes={};counts={};wood={}
    for o in s.objects:
        if o.hide_render or o.type!='MESH' or not o.data.vertices:continue
        k=key(o);m=o.data
        if 'WOOD' in k.upper() or 'TRUNK' in k.upper():
            if not o.parent:continue
            j=k.split('/')[0].split('-')[0]
            j=j+str(o.get("role",""))+str([a.name if a else "" for a in m.materials][:2])
            if j not in wood:
                wood[j]=dict(name=k,vertices=len(m.vertices),polys=len(m.polygons),attrs=[i.name for i in m.attributes],faces=[list(f.vertices) for f in m.polygons[:7]],parent=key(o.parent),o_scale=list(o.scale),count=0)
            wood[j]["count"]+=1
        if not m.polygons:continue
        a,b=np.asarray([o.matrix_world@Vector(o.bound_box[i]) for i in (0,6)]);r=np.linalg.norm(b-a)*.5;c=(a+b)*.5
        x,y,h=c
        if h-r>16 or h+r<1:continue
        iswater=np.linalg.norm(c[:2]-[298,370])<r+6
        ispath=np.linalg.norm(c[:2]-[117,473])<r+40.
        if not (iswater or ispath):continue
        xyz=world_vertices(o);mx=xyz.max(0);mn=xyz.min(0)
        near90=mx[0]>291 and mn[0]<305 and mx[1]>363 and mn[1]<377 and mn[2]<10.5
        route=mx[0]>82 and mn[0]<150 and mx[1]>452 and mn[1]<495 and mn[2]<14
        if not near90 and not route:continue
        idx=triangles(o)
        if len(idx)==0:continue
        co=xyz[idx].astype('f')
        lo=co.min(1);hi=co.max(1)
        keep=((((hi[:,0]>=291)&(lo[:,0]<305)&(hi[:,1]>=363)&(lo[:,1]<=377)&(lo[:,2]<10.5))|
               ((hi[:,0]>=82)&(lo[:,0]<150)&(hi[:,1]>=452)&(lo[:,1]<=495)&(lo[:,2]<=14))) & (hi[:,2]>=1))
        if not keep.any():continue
        ix="n%04d"%len(z);z[ix]=co[keep]
        meshes[ix]=[k,o.name,len(z[ix]),o.get("role",""),o.get("part_id",""),[v.name if v else "" for v in m.materials][:4]]
    np.savez_compressed(WORK/"步行与踏步.npz",**z);write(WORK/'步行与踏步.json',meshes)
    write(WORK/'近景木组.json',wood)
    print("world, BVH, available woods",len(z),sum(len(k) for k in z.values()),len(wood))
if __name__=="__main__":
    from compose162 import reload,P1
    go(reload(P1,"样板初稿"))
