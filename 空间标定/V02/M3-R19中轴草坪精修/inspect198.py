import bpy,numpy as np,collections,json,sys,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context198 import *
from origin196 import camlog
from probe19 import xyz,groups
def geom(s,restore=None):
 res={};counts=collections.Counter();seen={}
 for o in s.objects:
    if o.type!='MESH':continue
    m=o.data
    if m not in seen:
        h=hashlib.sha256()
        for a,p,t,n in [(m.vertices,'co','f',3),(m.loops,'vertex_index','i',1),(m.polygons,'loop_start','i',1),(m.polygons,'material_index','i',1)]:
            buf=np.empty(len(a)*n,t);a.foreach_get(p,buf)
            if p=='co' and restore and o.name in restore:buf=restore[o.name].ravel()
            h.update(buf)
        seen[m]=h.hexdigest()
    counts['mesh_instances']+=1;counts['faces']+=len(m.polygons)
    res[o.name]=[key(o),seen[m],np.array(o.matrix_world).tolist()]
 a=json.dumps(res,sort_keys=True).encode()
 return dict(digest=hashlib.sha256(a).hexdigest(),unique=len(seen),**counts)
def info(m):
 if not m.node_tree:return None
 g=m.node_tree;bs=[n for n in g.nodes if n.type=='BSDF_PRINCIPLED']
 def val(i):
    if i.is_linked:return [i.links[0].from_node.type,i.links[0].from_socket.name]
    d=i.default_value
    return list(d)if type(d)!=float else round(d,4)
 return dict(nodes=dict(collections.Counter(n.type for n in g.nodes)),bs=[{k:val(b.inputs[k])for k in ('Base Color','Normal','Roughness','Metallic','Alpha','Transmission Weight','Emission Strength','Specular IOR Level')}for b in bs],images=[n.image.name for n in g.nodes if n.type=='TEX_IMAGE' and n.image],groups=[n.node_tree.name for n in g.nodes if n.type=='GROUP'and n.node_tree])
def run():
 assert sha(target197)==s197==load197('细部实面复核')['sha']==load197('启动面板联测')['sha']==load197('总图独立回读')['sha']
 s=openfile(target197);a=camlog(s);fingerprint=geom(s);note('geo',fingerprint)
 h=load197('细部实面复核')
 assert not h['intersections'] and all(not q[2]for q in h['roads']+h['paving'])
 assert not any(r['fail'] for r in load197('室内漫游核验')['trips']) and all(q['best'][0]<.03 for q in h['contacts'])
 record('基线与几何',dict(sha=s197,cameras=a['collections'],geometry=fingerprint,routes=len(h['roads']),touch=len(h['contacts']),base=load197('交付统计')))
 G=groups(s);bank={};places={};total=collections.Counter();used=collections.defaultdict(list)
 for m in bpy.data.materials:bank[m.name]=info(m)
 for o in s.objects:
    if o.type!='MESH'or o.hide_render:continue
    m=o.data;ms=[v.name if v else '-'for v in m.materials];b=bounds(o)
    ix=np.empty(len(m.polygons),'i');m.polygons.foreach_get('material_index',ix);freq=np.bincount(ix,minlength=len(ms))
    places[o.name]=[pid(o),G.get(o,''),key(o),b,list(zip(ms,freq.tolist())),list(m.attributes.keys()),list(m.uv_layers.keys())]
    for t,n in zip(ms,freq):
        if n:total[t]+=int(n);used[t].append((int(n),o.name))
 dump(T8/'mat.json',bank);dump(T8/'objs.json',places);dump(T8/'freq.json',dict(total))
 dump(T8/'examples.json',{k:sorted(v,reverse=True)[:8]for k,v in used.items()})
 dump(T8/'images.json',{i.name:[i.filepath,tuple(i.size),i.colorspace_settings.name]for i in bpy.data.images})
 note('totals',len(bank),len(total),len(places))
if __name__=='__main__':run()
