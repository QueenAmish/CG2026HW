from pathlib import Path
import sys,bpy
sys.path.insert(0,str(Path(__file__).parent))
from base18 import *
from shader_walk171 import colors
def survey(path,tag):
 s=op(path)
 mats={};obj=[];records={}
 print('ready',tag,len(s.objects),len(bpy.data.materials),flush=True)
 def mat(m):
    if not m:return -1
    k=m.as_pointer()
    if k not in mats:
        groups=[];tex=[];bs=[]
        if m.node_tree:
            for n in m.node_tree.nodes:
                if n.type=='GROUP' and n.node_tree:groups.append([n.node_tree.name,[(i.name,tuple(i.default_value) if i.type in ('RGBA','VECTOR') else i.default_value) for i in n.inputs if i.type in ('RGBA','VALUE') and not i.is_linked][:12]])
                if n.type=='TEX_IMAGE' and n.image:tex.append(n.image.name)
                if n.type=='BSDF_PRINCIPLED':bs.append(n.name)
        mats[k]=len(mats)
        records[mats[k]]=[m.name,m.library.filepath if m.library else '',list(m.diffuse_color),groups,tex,bs,colors(m),list(m.keys())]
    return mats[k]
 for o in s.objects:
    if o.type!='MESH':continue
    me=o.data
    idx=np.empty(len(me.polygons),np.int32)
    me.polygons.foreach_get('material_index',idx)
    hist=np.bincount(idx)
    obj.append([o.name,code(o),cid(o),o.library.filepath if o.library else '',len(me.vertices),len(me.polygons),[mat(x.material) for x in o.material_slots],hist.tolist(),len(me.uv_layers),[m.name for m in o.modifiers],o.hide_render])
 write(D/(tag+'.json.gz'),dict(libs=[l.filepath for l in bpy.data.libraries],objects=obj,mats=list(records.values()),groups=[[c.name,c.library.filepath if c.library else '',len(c.objects)] for c in bpy.data.collections],images=[[i.name,bool(i.packed_file),i.filepath] for i in bpy.data.images]))
 print(tag,len(records),len(obj),flush=True)
if __name__=='__main__':
 survey(TRACK,'track')
 survey(MAST,'before')
