import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from finish22 import *
from form22 import mat,obj
import math
def sheet(c,key,items,ms):
 v=[];f=[];mi=[]
 for j,d,a in items:
    n=len(a);start=len(v)
    v.extend(a);v.extend((x,y,z-d)for x,y,z in a)
    f.append([start+i for i in range(n)]);mi.append(j)
    for h in range(n):
        l=(h+1)%n;f.append([start+h,start+n+h,start+n+l,start+l]);mi.append(j)
    f.append(list(reversed(range(start+n,start+n*2))));mi.append(5)
 me=bpy.data.meshes.new('场界 · '+key);me.from_pydata(v,[],f);me.update()
 me.polygons.foreach_set('material_index',np.array(mi,'i'))
 return obj(c,me,ms,'EDGE/'+key)
def socket(c):
 ms=[mat('细洗石'+str(i),col,.76) for i,col in enumerate(['9a9685','a39f91','999486','aeac9e','b7b3a6','504c41'])]
 for m in ms:pathmat(m,False)
 for h in read(WD/'cage.json')['courts']:
    sheet(c,h['base'],read(WD/('edge'+h['base']+'.json.gz')),ms)
def woodroot(c):
 mats=[]
 for kind,shade in enumerate(['514334','483d30','635341']):
    m=mat('近地树根'+str(kind),shade,.77)
    g=m.node_tree;bs=g.nodes['Principled BSDF']
    uv=make(g,'UVMap',-2245,188).outputs[0]
    src='bark_brown_02'if kind!=2 else 'bark_willow_02'
    diff,rgh,no,dsp=[tex(g,BARK/(src+'_'+key+'.jpg'),uv,-1930,874-j*381)for j,key in enumerate(['diff','rough','nor_gl','disp'])]
    nr=make(g,'NormalMap',-1370,0);feed(g,nr.inputs['Color'],no);nr.inputs[0].default_value=.94
    b=make(g,'Bump',-860,-77);b.inputs['Distance'].default_value=.006;b.inputs['Strength'].default_value=.32
    feed(g,b.inputs['Normal'],nr.outputs[0]);feed(g,b.inputs['Height'],dsp)
    feed(g,bs.inputs['Normal'],b.outputs[0]);feed(g,bs.inputs[0],mix(g,.28,diff,colarr(shade),-917,715))
    feed(g,bs.inputs['Roughness'],maprange(g,rgh,.04,.91,.60,.85,-598,364))
    mats.append(m)
 rows=read(WD/'newroot.json.gz')
 buckets={}
 for row in rows:buckets.setdefault(tuple(math.floor(x/110.)for x in row['base'][:2]),[]).append(row)
 facts=[]
 for key,ls in buckets.items():
    v=[];fs=[];uv=[];mi=[];N=12
    for row in ls:
        for var,line in enumerate(row['branches']):
            m=2 if 'pale'in row['source']else var%2
            a=np.array(line);j0=len(v)
            tangent=np.gradient(a[:,:2],axis=0);tangent/=np.linalg.norm(tangent,axis=1)[:,None]
            norm=tangent[:,::-1]*[-1,1];ds=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(a[:,:3],axis=0),axis=1))]
            for j,(x,y,z,r,h) in enumerate(a):
                k=len(v)
                for l in range(N):
                    phi=l*math.tau/N
                    q=[x,y]+norm[j]*r*math.cos(phi)
                    top=math.sin(phi)
                    hc=min(-.016,h-r*.56)
                    hh=z+hc+top*(h-hc if top>=0 else r*.69)
                    v.append((*q,hh))
                if j:
                    for l in range(N):
                        nxt=(l+1)%N
                        fs.append((k-N+l,k-N+nxt,k+nxt,k+l));mi.append(m)
                        uv.extend([(var*.429+.41*u/N,ds[ix]/.79+.23*var)for u,ix in ((l,j-1),(l+1,j-1),(l+1,j),(l,j))])
            for first in (True,False):
                fs.append(tuple(j0+N-1-i if first else k+i for i in range(N)));mi.append(m)
                uv.extend([(.35+.21*math.cos(i*math.tau/N),.5+.21*math.sin(i*math.tau/N))for i in range(N)])
            facts.append(dict(bucket=list(key),base=row['base'],start=j0,end=k,tip=a[-1,:3].tolist(),source=row['source']))
    me=bpy.data.meshes.new('伏根 · %d.%d'%key)
    me.from_pydata(v,[],fs);me.update()
    me.polygons.foreach_set('material_index',np.asarray(mi,'i'))
    me.polygons.foreach_set('use_smooth',np.ones(len(fs),bool))
    assert len(uv)==len(me.loops)
    me.uv_layers.new(name='跟随伏根的树皮').data.foreach_set('uv',np.array(uv,'f').ravel())
    obj(c,me,mats,'ROOT/%d/%d'%key)
 write(NOTES/'实根.json.gz',facts);print('root',len(rows),len(facts),len(buckets),flush=True)
def mask(g,which):
 # Separate geometry, never displayed. Both prior and additional banks use the same new clearance map.
 d=np.load(WD/('lane%d.npz'%which))
 mesh=bpy.data.meshes.new('新增退让 '+str(which));mesh.from_pydata(d['v'].tolist(),[],d['f'].tolist());mesh.update()
 obj=bpy.data.objects.new('新增避让 '+str(which),mesh);obj.hide_render=True;obj.display_type='WIRE';obj.hide_select=True
 obj['component_id']='R184/MASK/'+str(which)
 b=g.nodes.new('GeometryNodeObjectInfo');b.location=(-2850,-9400-780*which);b.transform_space='RELATIVE';b.inputs['Object'].default_value=obj
 ray=g.nodes.new('GeometryNodeRaycast');ray.location=(-2590,b.location.y)
 g.links.new(b.outputs['Geometry'],ray.inputs['Target Geometry'])
 p=g.nodes.new('GeometryNodeInputPosition');p.location=(-2860,b.location.y-435);g.links.new(p.outputs[0],ray.inputs['Source Position'])
 ray.inputs['Ray Direction'].default_value=(0.,0.,-1.);ray.inputs['Ray Length'].default_value=178.
 yes=g.nodes.new('FunctionNodeBooleanMath');yes.operation='NOT';yes.location=(-2280,b.location.y)
 g.links.new(ray.outputs['Is Hit'],yes.inputs[0]);return yes.outputs[0]
def block(g,new):
 safe=[mask(g,0)]
 if new:safe.append(mask(g,1))
 shots=[n for n in g.nodes if n.bl_idname=='GeometryNodeInstanceOnPoints']
 for j,nd in enumerate(shots):
    inp=nd.inputs['Selection'];pr=inp.links[0].from_socket
    gate=g.nodes.new('FunctionNodeBooleanMath');gate.operation='AND';gate.location=(-1870,-9350-218*j);gate.label='场地开口与过渡 '+str(j)
    g.links.new(pr,gate.inputs[0]);g.links.new(safe[int(new and j in [2,3,5,6])],gate.inputs[1]);g.links.new(gate.outputs[0],inp)
 g['r184_hard_clear']=len(shots)
def substrate():
 base.op(target(BUNDLE))
 g=bpy.data.node_groups[ZONE]
 out=next(n for n in g.nodes if n.type=='GROUP_OUTPUT')
 geom=next(n for n in g.nodes if n.type=='NEW_GEOMETRY')
 pos=geom.outputs['Position'];prior=plug(out.inputs['覆盖']);acc=0.
 for j,key in enumerate(read(WD/'relief.json')):
    d=np.load(WD/('contact'+key+'.npz'));z,w=d['data'].shape
    im=bpy.data.images.new('R184 · 潮土'+key,width=w,height=z,alpha=False,is_data=True)
    im.colorspace_settings.name='Non-Color'
    pix=np.ones((z,w,4),'f');pix[:,:,:3]=d['data'][:,:,None]/255.
    im.pixels.foreach_set(pix.ravel());im.update()
    im.filepath_raw=str(WD/(key+'.png'));im.file_format='PNG';im.save();im.pack();im.filepath='//生态场/接触带'+key+'.png'
    y=-1340-382*j
    uv=scale(g,vec(g,'SUBTRACT',pos,(*d['lo'],0.),-1865,y),(1./d['sz'][0],1./d['sz'][1],0.),-1634,y)
    t=make(g,'TexImage',-1401,y,'边界衰减');t.image=im;t.extension='CLIP';feed(g,t.inputs[0],uv)
    acc=op2(g,'MAXIMUM',acc,t.outputs[0],-981+j*178,y)
 subtle=matnoise(g,pos,11.5,482,-1530,'草根与磨蚀')
 broken=mul(g,acc,fade(g,subtle,.21,.79,728,-1587,.27,.91),955,-1672)
 feed(g,out.inputs['覆盖'],mul(g,prior,sub(g,1.,broken,1167,-1490),1380,-1225))
 puddle=add(g,plug(out.inputs['湿度']),mul(g,broken,.34,1122,-1930),1381,-1684);puddle.node.use_clamp=True;feed(g,out.inputs['湿度'],puddle)
 host=next(o for o in bpy.data.objects if cid(o)=='R183/TURF')
 block(host.modifiers[0].node_group,True)
 save(target(BUNDLE))
def low():
 base.op(target(FOREST21));used=np.load(WD/'suppressed.npy')
 n=0
 for o in bpy.context.scene.objects:
    if not str(cid(o)).startswith('R182/PLANT/'):continue
    me=o.data;ids=np.empty(len(me.vertices),'i');me.attributes['r182_id'].data.foreach_get('value',ids)
    affected=np.isin(ids,used)
    if not affected.any():continue
    attr=me.attributes['plant_scale'];sc=np.empty((len(ids),3),'f');attr.data.foreach_get('vector',sc.ravel());sc[affected]=0.;attr.data.foreach_set('vector',sc.ravel());me.update()
    n+=int(sum(affected))
 assert n==len(used)
 write(NOTES/'接触带避让.json',dict(controls=n,ids=used.tolist()))
 save(target(FOREST21))
def environment():
 base.op(target(ENV21));x=0
 for m in bpy.data.materials:
    if m.get('r17_sport_atlas_extent_xy')and not m.library:
        x+=int(pathmat(m,True))
 assert x>=1
 save(target(ENV21))
def terrain():
 base.op(target(ROADS21))
 c=bpy.data.collections.new('R18.4 · 草土接触带')
 bpy.data.collections['R18_Road'].children.link(c)
 socket(c);woodroot(c)
 n=len(bpy.data.collections['R18_Road'].all_objects)
 write(NOTES/'道路库规模.json',dict(objects=n))
 save(target(ROADS21))
if __name__=='__main__':
 for key in sys.argv[sys.argv.index('--')+1:]:{'road':terrain,'mask':substrate,'low':low,'env':environment}[key]()
