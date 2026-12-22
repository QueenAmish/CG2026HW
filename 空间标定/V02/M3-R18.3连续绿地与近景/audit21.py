import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from grass21 import *
from shader_walk171 import colors
def lib(d):
 return d.library.filepath if d and d.library else 'local'
def snap(p,tag,dump=False):
 s=op(p)
 s.view_layers[0].update();dg=bpy.context.evaluated_depsgraph_get()
 cache={};rows=[];groups={};pose=[]
 def see(m):
    if not m:return None
    i=m.as_pointer()
    if i not in cache:
        t=m.node_tree
        cache[i]=dict(name=m.name,lib=lib(m),diff=colorstr(m.diffuse_color),rgb=list(m.diffuse_color)[:3],out=colors(m),props=list(m.keys()),groups=[n.node_tree.name for n in t.nodes if n.type=='GROUP'and n.node_tree]if t else [],images=[n.image.name for n in t.nodes if n.type=='TEX_IMAGE'and n.image]if t else [])
    return cache[i]
 for ob in s.objects:
    k=str(cid(ob))
    if ob.type!='MESH' or ob.hide_render:continue
    if k=='R171/TURF/DISPERSION':
        for md in ob.modifiers:
            if md.type=='NODES':
                for n in md.node_group.nodes:
                    if n.bl_idname in ('GeometryNodeImageTexture','GeometryNodeDistributePointsOnFaces','GeometryNodeCollectionInfo','GeometryNodeInstanceOnPoints'):pose.append([n.name,n.label,n.bl_idname,str(n.inputs[0].default_value) if hasattr(n.inputs[0],'default_value')else '-'])
    if not (k.startswith(('CAMPUS/TERRAIN/', 'R182/FLAGS/caps','R182/BEDS','R15/CITY/GROUND/','R171/162','R17/NORTH/','CAMPUS/R17/EXTRA/','R171/609','CAMPUS/R05','R171/ROAD')) or any(u in ob.name for u in ('草坡','场地缓','林下土'))):continue
    ev=ob.evaluated_get(dg);m=ev.data
    if not m or not len(m.polygons):continue
    row=dict(key=k,ob=ob.name,local=lib(ob),data=lib(ob.data),ids=[[j,sl.link,see(sl.material)]for j,sl in enumerate(ob.material_slots)],actual=[see(q)for q in m.materials],mod=[mod.name for mod in ob.modifiers],part=code(ob))
    m.calc_loop_triangles()
    v=xyz(ev);f=np.empty((len(m.loop_triangles),3),'i');mi=np.empty(len(f),'i')
    m.loop_triangles.foreach_get('vertices',f.ravel());m.loop_triangles.foreach_get('material_index',mi)
    row.update(lo=np.min(v,0),hi=np.max(v,0),counts=np.bincount(mi),number=len(rows))
    if dump:np.savez(WORK21/('base%03d.npz'%len(rows)),v=v,f=f,m=mi)
    rows.append(row)
 for nt in bpy.data.node_groups:
    if nt.type=='SHADER' and any(x in nt.name for x in ['草','植','实土','地表','生境','土壤']):
        groups[nt.name]=dict(lib=lib(nt),images=[n.image.name for n in nt.nodes if n.type=='TEX_IMAGE'and n.image],inputs=[k.name for k in nt.interface.items_tree])
 write(WORK21/(tag+'.json.gz'),dict(land=rows,collections=groups,camera=pose,materials=list(cache.values()),master=digest(p)))
 print(len(rows),len(cache),len(groups))
if __name__=='__main__':snap(MASTER20,'before',True)
