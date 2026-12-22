"""Use perspective rays to examine three black pixels on the lawn, and the stair landings."""
import bpy,sys
from pathlib import Path
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from site_io import BASE,ROOT,write

def look(sc):
    samples=[]
    graph=bpy.context.evaluated_depsgraph_get()
    for key,size,points in (("16",1344,[(816,322),(813,322),(812,321),(820,322),(816,324)]),
                            ("61",1088,[(227,505),(218,493),(248,528),(227,497),(224,503),(161,402),(228,515),(154,405)])):
        c=next(o for o in sc.objects if o.type=="CAMERA" and o.name.startswith(key+"_"))
        fr=sorted(c.data.view_frame(scene=sc),key=lambda p:p.y)
        u,v=sorted(fr[:2],key=lambda p:p.x)
        l,r=sorted(fr[2:],key=lambda p:p.x)
        for x,y in points:
            z=l.lerp(r,(x+.5)/size).lerp(u.lerp(v,(x+.5)/size),(y+.5)/(.625*size))
            ray=(c.matrix_world.to_3x3()@z).normalized()
            hit,loc,n,i,o,_=sc.ray_cast(graph,c.matrix_world.translation,ray,distance=300)
            if not hit:continue
            m=o.data
            f=m.polygons[i]
            a={"camera":key,"pixel":[x,y],"hit":o.get("component_id",o.name),"world":list(loc),
               "face":i,"normal":list(n),"mat":o.material_slots[f.material_index].name if o.material_slots else "-",
               "smooth":f.use_smooth,"vertex_normals":[list(m.vertices[j].normal) for j in f.vertices],
               "coordinates":[list(m.vertices[j].co) for j in f.vertices]}
            print(key,x,y,a['hit'],a['mat'],i,tuple(round(k,4) for k in loc),round(n.z,3),a['smooth'],[round(v[2],2) for v in a['vertex_normals']])
            samples.append(a)
    return samples

def main():
    bpy.ops.wm.open_mainfile(filepath=str(BASE),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    geo=look(sc)
    g=next(o for o in sc.objects if o.get("component_id")=="R11/SITE/GROUND/359-BASEMENT-CLIP")
    m=g.data
    print("MESH",len(m.vertices),len(m.polygons),m.has_custom_normals,m.uv_layers.keys())
    p=np.asarray([v.co[:] for v in m.vertices])
    t=np.asarray([v.vertices[:] for v in m.polygons])
    n=np.asarray([v.normal[:] for v in m.polygons])
    d=m.attributes['source_surface_code']
    print("INVERTED",sum(n[:,2]<0),sum(n[:,2]<.2))
    np.savez_compressed(ROOT/"工作/保存地表.npz",v=p,t=t,n=n,code=[c.value for c in d.data])
    for x,y in [(438.45,342.56),(441.18,342.56),(438.6,336.33),(441.1,336.33),(438.7,339.1),(441.,339.1)]:
        src=Vector((x,y,7.5));rows=[]
        for _ in range(48):
            hit,pt,n,index,o,_=sc.ray_cast(bpy.context.evaluated_depsgraph_get(),src,Vector((0,0,1)),distance=28)
            if not hit or pt.z>34:break
            rows.append((round(pt.z,3),o.get("component_id",o.name)))
            src=pt+Vector((0,0,.007))
        print("STAIR",x,y,rows)
    write(ROOT/"复核/原三角物证.json",geo)
if __name__=="__main__":main()
