import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scope19 import *
from assets18 import active, geometry
from mathutils import Vector
from shader_walk171 import colors
def rays(scene,code):
 dg=bpy.context.evaluated_depsgraph_get()
 allv=[]
 for o in scene.objects:
    if o.type!='MESH' or o.hide_render or not len(o.data.polygons):continue
    corners=np.array([o.matrix_world@Vector(l)for l in o.bound_box])
    allv.extend(corners)
 if not allv:return {}
 lo=np.min(allv,0);hi=np.max(allv,0)
 if code.isdigit():
    p=FOOT[code];lo[:2]=np.min(p,0)[:2]-4;hi[:2]=np.max(p,0)[:2]+4
 centre=(lo+hi)*.5;extent=hi-lo
 rows=collections.defaultdict(lambda:np.zeros(5))
 for i,dir in enumerate([[0,0,-1],[0,1,0],[-1,0,0],[0,-1,0],[1,0,0]]):
    ax=np.flatnonzero(np.abs(dir)<.5);e=extent[ax]
    side=np.clip(np.ceil(e/.89).astype(int),18,119)
    step=e/side;unit=float(step.prod())
    x=lo[ax[0]]+(np.arange(side[0])+.5)*step[0];y=lo[ax[1]]+(np.arange(side[1])+.5)*step[1]
    grid=np.zeros((len(x)*len(y),3));grid[:,ax]=np.stack(np.meshgrid(x,y),2).reshape(-1,2)
    grid[:,3-sum(ax)]=centre[3-sum(ax)]-dir[3-sum(ax)]*(extent[3-sum(ax)]*.5+5.)
    for pt in grid:
        yes,loc,n,f,o,_=scene.ray_cast(dg,pt,dir,distance=extent[3-sum(ax)]+15)
        if yes and o.type=='MESH'and 0<=f<len(o.data.polygons):
            mid=o.data.polygons[f].material_index
            if mid<len(o.material_slots) and (m:=o.material_slots[mid].material):rows[m.name][i]+=unit
 return dict(bounds=[lo,hi],samples={k:v.round(2)for k,v in rows.items()})
def scan(f):
 s=op(OLD/f)
 code=Path(f).stem
 geo=geometry()
 materials={}
 for m in bpy.data.materials:
    z=m.get('r17_source_surface');src=getattr(z,'name',m.name)
    if m.library:continue
    groups=[(n.node_tree.name,[(i.name,i.default_value[:3]if i.type=='RGBA'else i.default_value)for i in n.inputs if i.name in ['Color Target','Color Mix','Original Color','Source Color','色阶','纹理强度']])for n in m.node_tree.nodes if n.type=='GROUP'and n.node_tree] if m.node_tree else []
    materials[m.name]=dict(color=colorstr(m.diffuse_color),src=src,image=active(m),group=groups,output=colors(m),tag=m.get('r18_image_response'))
 y=rays(s,code) if f!=MASS else {}
 z={'file':f,'materials':materials,'mesh_hash':geo,'seen':y}
 write(DATA/'survey'/(code+'.json.gz'),z)
 print(code,len(geo),len(y.get('samples',[])),flush=True)
if __name__=='__main__':
 for p in BFILES+[MASS]:scan(p)
