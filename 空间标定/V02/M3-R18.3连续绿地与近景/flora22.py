import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from finish22 import *
from mathutils import Vector
from math import sin,cos,pi,tau
import random
def shrub(ob,k,var):
 old=ob.data
 rng=random.Random(314675+int(k)*43+var)
 r=rng.uniform;v=[];fs=[];mi=[];uv=[]
 Z=Vector((0,0,1))
 def xy(a):return Vector((cos(a),sin(a),0.))
 def stem(curve,w,end):
    a=curve[1]-curve[0]
    x=a.orthogonal().normalized()
    for j,p in enumerate(curve):
        b=(curve[min(j+1,len(curve)-1)]-curve[max(j-1,0)]).normalized()
        x=(x-b*b.dot(x)).normalized();y=b.cross(x)
        base=len(v)
        rad=w+(end-w)*(j/(len(curve)-1))
        for l in range(5):
            al=tau*l/5;v.append(p+rad*(x*cos(al)+y*sin(al)));uv.append((0.,0.,0.))
        if j:
            for h in range(5):
                u=(h+1)%5;fs.append([base-5+h,base-5+u,base+u,base+h]);mi.append(8)
        else:fs.append([base+i for i in reversed(range(5))]);mi.append(8)
    fs.append([base+i for i in range(5)]);mi.append(8)
 def leaf(p,a,L,w,up,fall,m,stages=5):
    curve=r(-.32,.32);twist=r(-.43,.43);fold=r(.12,.29);phase=r(0,1)
    for h in range(stages+1):
        t=h/stages;d=a+curve*t
        q=p+xy(d)*t*L+Z*L*(up*t-fall*t*t)
        width=w*(.015+.985*sin(pi*t**1.18)**.78)
        b=xy(d+pi/2);i=len(v)
        for j in (-1,0,1):
            v.append(q+width*(j*b+Z*(abs(j)*fold+twist*t*j)));uv.append((j,t,phase))
        if h:
            for j in (0,1):fs.append((i+j-3,i+j,i+j+1,i+j-2));mi.append(m)
 # Multiple subdominant forks replace horizontal fans at equal intervals. Crown envelope is constrained below.
 tilt=r(0,tau);grade=r(.78,1.12)
 for j in range([9,7,12,8][k]):
    d=j*2.39996+r(-.55,.55)
    reach=r(.094,.298) if k in [0,2]else r(.13,.247)
    high=[.65,.30,.37,.44][k]*grade*r(.66,1.25)
    if k==2:high=.35+r(-.046,.048)
    skew=r(-.67,.67);foot=xy(d)*r(.012,.069)-Z*.065
    curve=[foot+Z*high*t+xy(d+skew*t)*reach*t**1.72+xy(tilt)*.047*t*t for t in [0,.25,.45,.69,.84,1]]
    stem(curve,.0091,.0018)
    for h in range(2,6):
        head=d+(-1)**h*r(.44,1.66)
        root=curve[h];b=xy(head)*r(.049,.138)+Z*r(.018,.083)
        branch=[root-b*.033,root+b*.54+Z*.013,root+b]
        stem(branch,.0031,.001)
        for l in range(rng.randint(4,7)):
            t=(l+r(.025,.15))/6.2
            p=branch[0].lerp(branch[1],2*t)if t<.5 else branch[1].lerp(branch[2],2*t-1)
            direction=head+(-1)**l*r(.59,1.59)
            shade=rng.choice([[0,1,2,3],[1,2,3,4,9],[0,1,1,2],[2,4,6,9]][k])
            L=r(.043,.099)*(1 if k!=1 else .85)
            leaf(p,direction,L,L*r(.162,.29),r(.29,1.),r(.31,.84),shade)
        if k==3 and rng.random()<.19:
            for h in range(5):leaf(branch[-1],h*tau/5,.018,.007,.54,.23,rng.choice([12,13,14]),3)
 # No shape may extend the old radius beyond the previously cleared pedestrian boundary.
 source=np.array([tuple(q.co)for q in old.vertices]);a=np.array(v,dtype='f')
 oldrad=np.linalg.norm(source[:,:2],axis=1).max()
 a[:,:2]*=min(1.,oldrad*.93/np.linalg.norm(a[:,:2],axis=1).max())
 a[:,2]*=min(1.,source[:,2].max()*.97/a[:,2].max())
 mesh=bpy.data.meshes.new(ob.name+' · 复枝');mesh.from_pydata(a.tolist(),[],fs)
 for m in old.materials:mesh.materials.append(m)
 mesh.polygons.foreach_set('material_index',np.asarray(mi,'i'));mesh.polygons.foreach_set('use_smooth',np.ones(len(fs),bool))
 mesh.attributes.new('r184_leaf','FLOAT_VECTOR','POINT').data.foreach_set('vector',np.asarray(uv,'f').ravel())
 mesh.update();ob.data=mesh
 return (float(oldrad),float(np.linalg.norm(a[:,:2],axis=1).max()),float(source[:,2].max()),float(a[:,2].max()))
def cover(m):
 g=m.node_tree;bs=next(t for t in g.nodes if t.type=='BSDF_PRINCIPLED');t=make(g,'Attribute',-1661,-945);t.attribute_name='r184_leaf'
 sep=make(g,'SeparateXYZ',-1415,-946);feed(g,sep.inputs[0],t.outputs['Vector'])
 # The midrib follows the leaf in both windings, shared by front and back.
 side=op2(g,'ABSOLUTE',sep.outputs[0],0.,-1163,-957)
 axis=fade(g,side,0.,.089,-927,-931,.29,0.)
 direction=add(g,sep.outputs[1],mul(g,side,-.26,-928,-1197),-693,-1214)
 vein=make(g,'Math',-302,-1325);vein.operation='SINE';feed(g,vein.inputs[0],mul(g,direction,54.,-469,-1327))
 streak=fade(g,vein.outputs[0],.69,.996,-61,-1261,.0,.105)
 flow=add(g,axis,streak,137,-1028)
 ground=make(g,'NewGeometry',-1351,-1589)
 pores=matnoise(g,ground.outputs['Position'],162.,-951,-1579,'叶面细纹')
 active=fade(g,sep.outputs[2],.0,.013,-728,-1753)
 relief=add(g,pores,mul(g,flow,active,320,-1185),503,-1298)
 bump=make(g,'Bump',750,-1306);bump.inputs['Distance'].default_value=.00045;bump.inputs['Strength'].default_value=.35
 feed(g,bump.inputs['Height'],relief)
 if bs.inputs['Normal'].is_linked:feed(g,bump.inputs['Normal'],plug(bs.inputs['Normal']))
 rough=fade(g,pores,.23,.78,284,-1690,.49,.84)
 plugmat(g,bs,fade(g,relief,.13,.98,836,-1707,.72,1.36),.68,rough,bump.outputs[0])
 bs.inputs['Specular IOR Level'].default_value=.132
 m['r184_leaf']='rib, vein pairs and rough cuticle'
def wood(m):
 g=m.node_tree;bs=next((t for t in g.nodes if t.type=='BSDF_PRINCIPLED' and t.outputs[0].is_linked),None)
 if not bs:return
 ref=next((n for n in g.nodes if n.type=='NORMAL_MAP' and n.inputs['Color'].is_linked),None)
 p=make(g,'NewGeometry',-3020,-1912).outputs['Position']
 root='伏根'in m.name or '根颈'in m.name
 prior=plug(bs.inputs['Normal']) if bs.inputs['Normal'].is_linked else p.node.outputs['Normal']
 if ref:
    # Scans already have bark UV. Keep the measured tangent direction and avoid a second normal map.
    source='prior_uv'
 else:
    source='box'
    # Local triplanar projection for old limbs without tangent UVs. Three signed gradients
    # perturb height in a common frame. Height bump uses the projected displacement map.
    tx=make(g,'TexCoord',-3400,-2410)
    uv=scale(g,tx.outputs['Object'],(.91,.91,.67),-3137,-2412)
    def scan(tag,y):
        a=tex(g,BARK/('bark_brown_02_'+tag+'.jpg'),uv,-2826,y)
        a.node.projection='BOX';a.node.projection_blend=.36;return a
    disp=scan('disp',-2321);rough=scan('rough',-2686)
    bump=make(g,'Bump',-2420,-2308);bump.inputs['Strength'].default_value=.48;bump.inputs['Distance'].default_value=.012
    feed(g,bump.inputs['Normal'],prior);feed(g,bump.inputs['Height'],disp)
    prior=bump.outputs[0]
    if 'palm' in m.name:
        coord=make(g,'UVMap',-2516,-3019)
        nor=tex(g,BARK/'bark_willow_02_nor_gl.jpg',coord.outputs[0],-2191,-3000)
        t=make(g,'NormalMap',-1884,-2938);feed(g,t.inputs['Color'],nor);t.inputs[0].default_value=.42
        delta=vec(g,'SUBTRACT',t.outputs['Normal'],p.node.outputs['Normal'],-1608,-2807)
        prior=vec(g,'NORMALIZE',vec(g,'ADD',prior,delta,-1388,-2522),None,-1174,-2525)
        source='palm_uv'
    feed(g,bs.inputs['Roughness'],maprange(g,rough,.2,.95,.53,.89,-2051,-2678))
 micro=matnoise(g,scale(g,p,(1.,1.,.47),-2789,-1813),78.,-2519,-1827,'木栓层粒理')
 grain=make(g,'Bump',-1405,-1944);grain.inputs['Distance'].default_value=.0026 if root else .00161;grain.inputs['Strength'].default_value=.37
 feed(g,grain.inputs['Height'],micro);feed(g,grain.inputs['Normal'],prior)
 factor=fade(g,micro,.17,.8,-2021,-1820,.62,1.23)
 val=fade(g,micro,.20,.81,-1730,-1760,.58 if root else .66,.86)
 plugmat(g,bs,factor,.49,val,grain.outputs[0])
 m['r184_bark']=source
 return source
def process(mode):
 path=FOREST21 if mode=='forest' else ENV21
 s=base.op(path);records={};barks={};count=Counter()
 if mode=='forest':
    for o in list(bpy.data.objects):
        if o.library or not o.name.startswith('R182 · 叶轴与活叶 '):continue
        key=o.name.split()[-1].split('-');kind,variant=map(int,key)
        if kind<4:records[o.name]=shrub(o,kind,variant)
        elif kind in (5,6,7,8,9):
            mesh=o.data
            a=np.empty((len(mesh.vertices),3),'f');mesh.vertices.foreach_get('co',a.ravel())
            factor=(.71,.64,.67,.78,.82)[kind-5]
            a[:,:2]*=.86;a[:,2]=np.where(a[:,2]>.0,a[:,2]*factor,a[:,2])
            mesh.vertices.foreach_set('co',a.ravel());mesh.update()
            count['ground']+=1
    assert len(records)==12
 for m in list(bpy.data.materials):
    if m.library or not m.node_tree:continue
    if any(t in m.name for t in ['树皮','R10 · bark',' · 伏根',' · 干枝','肩枝及根颈']):
        source=wood(m)
        if source:barks[m.name]=source
    if m.name.startswith('林下层 · '):cover(m);count['leaf']+=1
    if mode=='env' and 'r17_road_family'in m and any(q in m.name for q in ['车道','支路与步行硬地','步行道','主步道','大板花岗','广场硬地']):
        if pathmat(m,'车道'in m.name):count['path']+=1
 write(NOTES/(mode+'.json'),dict(shape=records,bark=barks,counts=dict(count)))
 print(mode,len(records),Counter(barks.values()),count,flush=True)
 save(target(path))
if __name__=='__main__':
 for mode in sys.argv[sys.argv.index('--')+1:]:process(mode)
