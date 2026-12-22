import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from seat29 import *
from facade23 import finish,make,feed,mix,scale,maprange,matnoise,colarr
from mathutils import Vector
import random
sys.path.insert(0,str(r17/'园林'))
import tree_forms_r17 as tf
def stone():
 mats=[]
 for key,h in [('灰缝','675f55'),('石英砂','b8ac95'),('窄边石','978c7a'),('浅米骨料','c2b9a8'),('洗石','b3aa99'),('雨线','afa593')]:
    m=finish('granite',h);m.name='松园西 · '+key;del m['r185_basis']
    g=m.node_tree;bs=g.nodes.get('Principled BSDF')
    pos=make(g,'NewGeometry',-1631,1558).outputs['Position']
    patch=matnoise(g,pos,.591,-1350,1471,'滞水及轻微褪色')
    var=maprange(g,patch,.24,.79,.74,1.14,-910,1423)
    a=mix(g,.72,bs.inputs[0].links[0].from_socket,var,-666,995,'MULTIPLY')
    feed(g,bs.inputs[0],a);m['trace']='两食堂之间的暖灰色石板，材料、铺设日期及规格推定'
    mats.append(m)
 return mats
def ground(o,hist):
 # Preserve the actual terrain and shading underneath. A distance mask varies both surface normals and colour at the new root flare.
 for idx in (0,5,10):
    p=o.data.materials[idx];m=p.copy();m.name='松园交口 · 落叶土边 '+str(idx)
    print('edge',idx,p.name,flush=True)
    if not m.use_nodes:m.use_nodes=True
    g=m.node_tree;out=next(n for n in g.nodes if n.type=='OUTPUT_MATERIAL'and n.is_active_output);socket=out.inputs['Surface']
    prior=socket.links[0].from_socket
    pos=make(g,'NewGeometry',-3840,-4570).outputs['Position']
    pp=scale(g,pos,(1.,1.,0.),-3570,-4365);nearest=None
    for i,b in enumerate(hist):
        xx,yy,zz=b['at']
        n=make(g,'VectorMath',-3225,-3450-219*i);n.operation='DISTANCE';feed(g,n.inputs[0],pp);n.inputs[1].default_value=(xx,yy,0.)
        v=make(g,'Math',-3010,-3450-i*219);v.operation='DIVIDE';feed(g,v.inputs[0],n.outputs['Value']);v.inputs[1].default_value=2.28*b['dbh'];d=v.outputs[0]
        if nearest is not None:
            m0=make(g,'Math',-2631+i*145,-4213-65*i);m0.operation='MINIMUM'
            feed(g,m0.inputs[0],nearest);feed(g,m0.inputs[1],d);nearest=m0.outputs[0]
        else:nearest=d
    wear=matnoise(g,pos,4.6,-1552,-4755,'树下落叶土')
    fine=matnoise(g,pos,142.,-1562,-5214,'微砂与腐殖质颗粒')
    rim=maprange(g,wear,.13,.88,-.48,.56,-1280,-4650)
    b=make(g,'Math',-1010,-4200);b.operation='ADD';feed(g,b.inputs[0],nearest);feed(g,b.inputs[1],rim)
    mask=maprange(g,b.outputs[0],.51,1.58,1.,0.,-755,-4287)
    tint=mix(g,wear,colarr('54402d'),colarr('836e49'),-804,-4912)
    grain=maprange(g,fine,.17,.73,.37,1.31,-964,-5278)
    hue=mix(g,.87,tint,grain,-568,-4900,'MULTIPLY')
    damp=maprange(g,wear,.22,.77,.57,.91,-604,-5173)
    bump=make(g,'Bump',-302,-5077);bump.inputs['Strength'].default_value=.43;bump.inputs['Distance'].default_value=.0035;feed(g,bump.inputs['Height'],fine)
    bs=make(g,'BsdfPrincipled',55,-4811);feed(g,bs.inputs[0],hue);feed(g,bs.inputs['Roughness'],damp);feed(g,bs.inputs['Normal'],bump.outputs[0]);bs.inputs['Specular IOR Level'].default_value=.2
    f=make(g,'MixShader',480,-3911)
    for j,pin in enumerate([mask,prior,bs.outputs[0]]):feed(g,f.inputs[j],pin)
    feed(g,socket,f.outputs[0]);o.data.materials[idx]=m
    m['r1810_soil']='落叶和裸土过渡跟随根颈，半径依冠径推定'
def orchard(s,g,labels):
 by={str(cid(o)):o for o in s.objects}
 trees=read(IN/'actual_trees.json');ground(by['CAMPUS/TERRAIN/1/1/0'],trees)
 data=[]
 for q in trees:
    j=q['which'];seed=random.Random(72011+j*91)
    key=q['species'];a=Vector(q['at'])
    scales=[seed.uniform(.85,1.10)for _ in range(12)]
    # The crown emerges over the paths, with a relatively clear stem over the two approaches.
    collection=tf.prototype(key,'near' if j in [1,2,5,6]else 'middle',9064+j,size=(q['H'],q['R'],q['dbh'],q['limb']),sector_scales=scales,lean=q['lean'])
    trunk=next(o for o in collection.objects if '干枝木质'in o.name)
    v=xyz(trunk);sleeve=tf.Wood();refs=[]
    for branch in q['roots']:
        path=[Vector(w)for w in branch['path']];r=branch['r']
        sleeve.tube(path,[r*k for k in [.98,1.21,1.0,.82,.5,.22]],12,seed,ridges=.166)
        u=path[-1]-path[-2];side=Vector((u.y,-u.x,.0)).normalized()*r
        branch0=[path[2],path[3]+side*1.45,path[4]+side*1.78-Vector((0,0,.04)),path[-1]+side*1.26-Vector((0,0,.037))]
        sleeve.tube(branch0,[.42*r,.39*r,.23*r,.09*r],7,seed,ridges=.146)
    root=sleeve.bark_mesh('西口 · 延伸根 %02d'%j,[trunk.data.materials[0]])
    holder=bpy.data.objects.new(root.name,root);collection.objects.link(holder)
    for k,o in enumerate(collection.objects):
        o.location=a
        labels(o,'tree/%02d/%02d'%(j,k))
        if o==trunk:o['r1810_stem']=j+1
        if o==holder:o['r1810_root']=j+1
        o['r1810_source']='双园 · 2021 航拍和校内公共面，逐株位置及类型为推定'
        g.objects.link(o)
    data.append(dict(tree=j,root_control=holder.name,stem=trunk.name,leaves=sum(len(t.data.vertices)for t in collection.objects if t.modifiers),height=float(v[:,2].max()),width=float(np.ptp(v[:,0])),base=float(min(v[:,2]))))
 p=np.load(IN/'plants.npz')['p']
 reg=[]
 for k in sorted(set(p[:,3].astype(int))):
    proto=by['R182/PLANT/%02d'%k]
    ids=np.flatnonzero(p[:,3]==k);q=p[ids];w=q[:,4]*q[:,5];n=len(q)
    me=bpy.data.meshes.new('林下 · %02d'%k);me.from_pydata(q[:,:3].tolist(),[],[])
    def setv(name,typ,subkey,vals):me.attributes.new(name,typ,'POINT').data.foreach_set(subkey,vals.ravel())
    rng=np.random.default_rng(44771+k)
    setv('plant_scale','FLOAT_VECTOR','vector',np.c_[w,w*rng.uniform(.81,1.09,n),q[:,4]].astype('f'))
    setv('plant_rotation','FLOAT_VECTOR','vector',np.c_[rng.uniform(-.042,.042,(n,2)),q[:,6]].astype('f'))
    setv('plant_variant','INT','value',rng.integers(0,3,n,dtype='i'));setv('r1810_record','INT','value',ids.astype('i'))
    me.update();o=proto.copy();o.data=me
    for m in list(o.modifiers)[:-1]:o.modifiers.remove(m)
    for prop in list(o.keys()):
        if prop.startswith(('r185','r186','r187','r188','r189')):del o[prop]
    labels(o,'under/%02d'%k);o.name='松园 · 西口地被 %02d'%k;o['source']='基于林下实际空间的群落推定'
    g.objects.link(o);reg.append([str(cid(o)),n])
 for im in bpy.data.images:
    if not im.library and im.source=='FILE' and im.users>0 and not im.packed_file:im.pack()
 write(OUT/'树群入图.json',dict(wood=data,under=reg))
 print('sprigs',len(data),sum(n for k,n in reg),flush=True)
