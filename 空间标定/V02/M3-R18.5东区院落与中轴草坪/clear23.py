import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base23 import *
def mask(g,new):
 safe=[]
 for k in range(2 if new else 1):
    d=np.load(WORK/f'exclude{k}.npz')
    me=bpy.data.meshes.new('R185 新铺装避让%d'%k);me.from_pydata(d['v'].tolist(),[],d['f'].tolist());me.update()
    obj=bpy.data.objects.new(me.name,me);obj.hide_render=True;obj.hide_select=True;obj.display_type='WIRE'
    obj['component_id']='R185/MASK/'+('new/' if new else 'short/')+str(k)
    o=g.nodes.new('GeometryNodeObjectInfo');o.transform_space='RELATIVE';o.location=(-2620,-12340-790*k);o.inputs['Object'].default_value=obj
    p=g.nodes.new('GeometryNodeInputPosition');p.location=(-2610,o.location.y-419)
    r=g.nodes.new('GeometryNodeRaycast');r.location=(-2310,o.location.y)
    g.links.new(o.outputs['Geometry'],r.inputs['Target Geometry']);g.links.new(p.outputs[0],r.inputs['Source Position'])
    r.inputs['Ray Direction'].default_value=(0,0,-1);r.inputs['Ray Length'].default_value=150.
    m=g.nodes.new('FunctionNodeBooleanMath');m.operation='NOT';m.location=(-2070,r.location.y);g.links.new(r.outputs['Is Hit'],m.inputs[0]);safe.append(m.outputs[0])
 nodes=[q for q in g.nodes if q.bl_idname=='GeometryNodeInstanceOnPoints']
 for j,n in enumerate(nodes):
    s=n.inputs['Selection'];prior=s.links[0].from_socket
    m=g.nodes.new('FunctionNodeBooleanMath');m.operation='AND';m.location=(-1790,-12476-210*j)
    m.label='北阶前场与宿舍支径 '+str(j)
    g.links.new(prior,m.inputs[0]);g.links.new(safe[int(new and j in (2,3,5,6))],m.inputs[1]);g.links.new(m.outputs[0],s)
 g['r185_avoid']=len(nodes)
def carrier():
 s=op(was(GROUNDCOVER));o=next(q for q in s.objects if cid(q)=='R183/TURF')
 m=o.data;d=np.load(WORK/'addbeds.npz')['t']
 orig=len(m.polygons)
 vv,ff=np.unique(d.reshape(-1,3),axis=0,return_inverse=True)
 first=len(m.vertices);loop=len(m.loops)
 a=np.empty((first,3),'f');m.vertices.foreach_get('co',a.ravel())
 f=np.empty((orig,3),'i');m.loops.foreach_get('vertex_index',f.ravel())
 assert loop==orig*3
 rad=np.empty(orig,'f');b=np.empty(orig,'f')
 m.attributes['r183_radius'].data.foreach_get('value',rad);m.attributes['r183_bed'].data.foreach_get('value',b)
 ng=bpy.data.meshes.new('R185 · 原位种植面')
 vs=np.vstack([a,vv]).astype('f');fs=np.vstack([f,ff.reshape(-1,3)+first]).astype('i')
 ng.vertices.add(len(vs));ng.vertices.foreach_set('co',vs.ravel());ng.loops.add(fs.size);ng.loops.foreach_set('vertex_index',fs.ravel())
 ng.polygons.add(len(fs));ng.polygons.foreach_set('loop_start',np.arange(0,fs.size,3,dtype='i'));ng.update(calc_edges=True)
 addition=np.linalg.norm(d-d.mean(1)[:,None,:],axis=2).max(1)
 for key,val in [('r183_radius',np.r_[rad,addition]),('r183_bed',np.r_[b,np.ones(len(d),'f')])]:
    ng.attributes.new(key,'FLOAT','FACE').data.foreach_set('value',val.astype('f'))
 o.data=ng;mask(o.modifiers[0].node_group,True)
 write(QA/'追加生长面.json',dict(source=orig,added=len(d),final=len(fs)))
 save23(GROUNDCOVER)
def planting():
 s=op(was(GREEN));disabled=np.load(WORK/'hide23.npy')
 rng=np.random.default_rng(1856);by={str(cid(q)):q for q in s.objects}
 bank=bpy.data.collections.new('R18.5 · 宿舍树群、院间实植和堂前树池');bpy.data.collections['R18_Grove'].children.link(bank)
 x=np.load(WORK/'finalplants.npz')['spawn']
 count=0
 for k in sorted(set(x[:,3].astype(int))):
    source=by['R182/PLANT/%02d'%k]
    subset=x[x[:,3]==k];m=source.data
    c=len(m.vertices);ids=np.empty(c,'i');m.attributes['r182_id'].data.foreach_get('value',ids)
    u=np.isin(ids,disabled)
    if u.any():
        orig=np.empty((c,3),'f');m.attributes['plant_scale'].data.foreach_get('vector',orig.ravel())
        orig[u]=0.;m.attributes['plant_scale'].data.foreach_set('vector',orig.ravel());m.update();count+=int(u.sum())
    me=bpy.data.meshes.new('R185 · 林下位置 %02d'%k);me.from_pydata(subset[:,:3].tolist(),[],[])
    attr=me.attributes.new
    n=len(subset)
    scales={20:[1.04,.94,1.12],21:[.92,.85,1.29],22:[1.14,1.,1.16],23:[.94,.91,1.02],24:[.95,.89,1.06]}.get(k,[1.,1.,1.])
    h=subset[:,4];r=subset[:,5]
    a=np.stack([h*r,h*r*rng.uniform(.88,1.08,n),h],1)*np.array(scales)
    attr('plant_scale','FLOAT_VECTOR','POINT').data.foreach_set('vector',a.astype('f').ravel())
    b=np.c_[rng.uniform(-.025,.025,(n,2)),subset[:,6]]
    attr('plant_rotation','FLOAT_VECTOR','POINT').data.foreach_set('vector',b.astype('f').ravel())
    attr('plant_variant','INT','POINT').data.foreach_set('value',rng.integers(0,4 if k>=20 else 3,n,dtype='i'))
    attr('r185_zone','INT','POINT').data.foreach_set('value',subset[:,7].astype('i'))
    if k>=20:attr('plant_lod_bias','FLOAT','POINT').data.foreach_set('value',rng.uniform(.86,1.16,n).astype('f'))
    me.update();ob=source.copy();ob.data=me;ob.name='R185 · 树群 %02d · %d'%(k,n)
    ob['component_id']='R185/PLANT/%02d'%k;ob['evidence']='inferred';ob['r185_count']=n;bank.objects.link(ob)
 assert count==len(disabled),(count,len(disabled))
 write(QA/'群落装配.json',dict(bank=len(bank.objects),total=len(x),hidden=count,grove=len(bpy.data.collections['R18_Grove'].all_objects)))
 save23(GREEN)
def stone():
 from form22 import mat,obj
 from finish22 import pathmat
 s=op(was(RD))
 c=bpy.data.collections.new('R18.5 · 怀士堂北广场与园东路');bpy.data.collections['R18_Road'].children.link(c)
 rows=[]
 for code,name in [('apron','怀士堂北面弧形广场'),('joins','东区三条短步道')]:
    pieces=read(WORK/(code+'.json.gz'))
    ms=[mat('R185 '+code+str(i),k,.79)for i,k in enumerate((['aba79c','a4a098','aaa89e','a29d92','898782','99968c','494a43']if code=='apron'else ['a39480','a89585','a09281','978775','c4bead','aba295','605b55']))]
    for m in ms:
        if '494a43'in m.name:continue
        pathmat(m,False)
    v=[];f=[];mi=[];tops=[]
    for i,depth,points in pieces:
        n=len(points);start=len(v)
        v.extend(points);v.extend((x,y,z-depth)for x,y,z in points)
        f.append(list(range(start,start+n)));mi.append(i);tops.append(True)
        f.append(list(range(start+2*n-1,start+n-1,-1)));mi.append(6);tops.append(False)
        for a in range(n):
            b=(a+1)%n
            f.append([start+a,start+n+a,start+n+b,start+b]);mi.append(i);tops.append(False)
    me=bpy.data.meshes.new('R185 · '+name);me.from_pydata(v,[],f);me.update()
    ob=obj(c,me,ms,'PLACE/'+code);ob['component_id']='R185/PAVE/'+code;ob['r185_surface']='inferred'
    me.polygons.foreach_set('material_index',np.asarray(mi,'i'))
    me.attributes.new('r185_top','BOOLEAN','FACE').data.foreach_set('value',np.array(tops,'?'))
    rows.append(dict(key=cid(ob),pieces=len(pieces),faces=len(f)))
 write(QA/'铺面装配.json',dict(cover=rows,road=len(bpy.data.collections['R18_Road'].all_objects)))
 save23(RD)
if __name__=='__main__':
 for key in sys.argv[sys.argv.index('--')+1:]:{'grass':carrier,'plants':planting,'stone':stone}[key]()
