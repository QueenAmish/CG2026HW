import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from land20 import *
from math import sin,cos,pi,tau
from mathutils import Vector as Vec
from mathutils.noise import noise
import random
import garden_instances_r17 as gi
from tree_forms_r17 import prototype
from grove18 import leaf_mat
Z=Vec((0,0,1))
def xy(a):return Vec((cos(a),sin(a),0))
def surface(h):
 m=bpy.data.materials.new('草木 · '+h);m.use_nodes=True;m.diffuse_color=colarr(h);p=m.node_tree.nodes['Principled BSDF']
 p.inputs[0].default_value=colarr(h);p.inputs['Specular IOR Level'].default_value=.14;p.inputs['Roughness'].default_value=.74
 return m
def botanical(k,variant,mats):
 rng=random.Random(265731+k*2103+variant*433)
 u=rng.uniform;ch=rng.choice
 v=[];f=[];mi=[]
 def add(face,col):f.append(face);mi.append(col)
 def twig(path,radius,end,color=8):
    p=len(v);N=5
    for i,x in enumerate(path):
        z=(path[min(i+1,len(path)-1)]-path[max(i-1,0)]).normalized()
        a=z.orthogonal().normalized()if not i else (a-z*z.dot(a)).normalized()
        b=z.cross(a).normalized();r=radius+(end-radius)*(i/(len(path)-1))
        j=len(v)
        for t in range(N):v.append(x+r*(a*cos(t*tau/N)+b*sin(t*tau/N)))
        if i:
            for t in range(N):add([j-N+t,j-N+(t+1)%N,j+(t+1)%N,j+t],color)
        else:add([j+t for t in reversed(range(N))],color)
    add([j+t for t in range(N)],color)
 def leaf(a,d,L,w,pitch,droop,color,strap=False,detail=6):
    F=xy(d);B=xy(d+pi/2)
    roll=u(-.45,.45);twist=u(-.42,.42);bow=u(-.18,.18);curl=u(-.14,.13)
    for j in range(detail+1):
        t=j/detail;s=len(v)
        height=L*(t*pitch-t*t*droop)
        stem=a+F*(t**(1.5 if strap else 1.055)*L)+Z*height+B*(bow*t*t*L)
        width=w*max(.016,(1-t**4)*(.65+.35*sin(pi*t)) if strap else sin(pi*t)**.76)
        ang=roll+twist*t+.056*sin(t*11);axis=cos(ang)*B+sin(ang)*Z
        cu=Z*width*(.18+.13*sin(t*pi)+curl)
        v.extend([stem-axis*width+cu,stem,stem+axis*width+cu])
        if j:
            add([s-3,s,s+1,s-2],color)
            add([s-2,s+1,s+2,s-1],color if color>=7 else color+1)
 if k in (0,1,2,3):
    # Broad evergreen clumps. Twig terminals are shared by the leaf bases.
    for j in range([10,8,13,11][k]):
        d=j*2.39996+u(-.19,.19);F=xy(d);rise=u(.42,.90) if k==0 else u(.27,.49) if k==1 else u(.39,.52)
        reach=u(.21,.42) if k<2 else u(.17,.32);o=F*.024-Z*.084
        pts=[o+Z*(rise*t)+F*reach*t**1.63+xy(d+1.57)*sin(t*pi)*.027 for t in (0,.18,.41,.64,.81,1)]
        twig(pts,.009,.0018)
        for i in range(2,6):
            heading=d+(-1)**i*u(.52,1.16)
            tip=pts[i]+xy(heading)*u(.065,.14)+Z*u(.028,.089)
            twig([pts[i],tip],.0034,.0014)
            for j2 in range(7):
                prog=j2*.147
                c=ch([0,1,1,2,3]if k==0 else [2,3,4,9]if k==1 else [0,1,2,2,3,4]if k==2 else [3,4,5,6,9])
                leaf(pts[i].lerp(tip,prog),heading+(-1)**j2*u(.58,1.34),u(.072,.127),u(.012,.028),u(.43,1.03),u(.28,.71),c,detail=4)
            if k==3 and rng.random()<.21:
                for j2 in range(5):
                    head=d+j2*tau/5;leaf(tip,head,.021,.011,.51,.31,ch([12,13,14]),detail=3)
 elif k==4:
    for i in range(9):
        d=i*2.4+u(-.3,.3);s=xy(d);base=xy(d)*.048-Z*.051
        width=u(.19,.36);pitch=u(.34,.68)
        path=[base+s*width*t**1.4+Z*pitch*(1.26*t-.98*t*t)for t in np.linspace(0,1,18)]
        twig(path,.0037,.0009,7)
        for j in range(3,18):
            length=.019+.095*sin(pi*(j-2)/16.)
            for turn in [-1,1]:
                leaf(path[j],d+turn*u(.93,1.19),length,.012,.36,.28,ch([2,3,4,5,9]),detail=3)
 elif k in (5,6,7,8):
    for j in range([0,0,0,0,0,46,36,22,26][k]):
        d=j*2.4+u(-.57,.57)
        t=u(.54,1.)
        if k in (5,6):leaf(xy(d)*u(.02,.065)-Z*.048,d,u(.14,.33)*t,u(.004,.009),u(1.54,2.72),u(1.14,1.67),ch([1,2,3,4,5,7,9,10]),True,8)
        elif k==7:leaf(xy(d)*u(.015,.044)-Z*.061,d,u(.09,.338),u(.024,.052),u(.93,1.8),u(.50,1.08),ch([1,2,3,4,9,10]),False,7)
        else:leaf(xy(d)*u(.01,.048)-Z*.048,d,u(.16,.39)*t,u(.007,.019),u(.7,1.4),u(.47,1.11),ch([3,5,6,7,9,10]),True,6)
 elif k==9:
    for j in range(15):
        d=j*2.4+u(-.2,.2)
        b=xy(d)*.014-Z*.043;tip=b+xy(d)*u(.035,.148)+Z*u(.056,.133)
        twig([b,tip],.002,.001,8)
        for i in range(3):leaf(tip,d+(i-1)*.88,u(.032,.084),u(.014,.026),.37,.50,ch([2,4,5,9,10]),detail=4)
 elif k in (10,11):
    # Low, mixed blades. Root positions differ within a patch, old blades turn outward.
    for j in range(62 if k==10 else 86):
        a=u(0,tau);d=xy(a);reach=u(.015,.16)
        base=d*reach-Z*(.039+reach*.08)
        height=u(.069,.18) if k==10 else u(.047,.116)
        for h in range(2):
            L=u(.029,.096);pitch=(height+.044)/L;drop=u(.018,.081)/L
            col=ch([1,2,3,4,5,6,7,9,10])
            leaf(base,a+u(-1.3,1.3),L,u(.0016,.0049 if k==10 else .0033),pitch,drop,col,True,4)
 me=bpy.data.meshes.new('R182 · 叶轴与活叶 %02d-%d'%(k,variant));me.from_pydata(v,[],f)
 for a in mats:me.materials.append(a)
 me.polygons.foreach_set('material_index',np.asarray(mi,'i'));me.polygons.foreach_set('use_smooth',np.ones(len(mi),'?'))
 me.update()
 return bpy.data.objects.new(me.name,me)
def group(k,mats):
 col=bpy.data.collections.new('R182 · 混生原型 %02d'%k)
 for j in range(3):
    if k==25:
        o=bpy.data.objects.new('园东高干 · '+str(j),None);o.instance_type='COLLECTION'
        o.instance_collection=prototype('palm_upright','near',220+j,size=(12.35+.9*j,3.03,.32,.76))
    else:o=botanical(k,j,mats)
    col.objects.link(o)
 g=bpy.data.node_groups.new('R182 · 植丛 %02d'%k,'GeometryNodeTree')
 for direction in ('INPUT','OUTPUT'):g.interface.new_socket(name='Geometry',socket_type='NodeSocketGeometry',in_out=direction)
 def new(b,x,y):
    n=g.nodes.new(b);n.location=x,y;return n
 l=g.links.new;start=new('NodeGroupInput',-630,340);end=new('NodeGroupOutput',440,270)
 ptr=new('GeometryNodeInstanceOnPoints',162,269);ptr.inputs['Pick Instance'].default_value=True
 lib=new('GeometryNodeCollectionInfo',-290,480);lib.inputs['Collection'].default_value=col;lib.inputs['Separate Children'].default_value=True
 l(lib.outputs[0],ptr.inputs['Instance']);l(start.outputs[0],ptr.inputs[0]);l(ptr.outputs[0],end.inputs[0])
 for nm,typ,s in [('plant_variant','INT','Instance Index'),('plant_rotation','FLOAT_VECTOR','Rotation'),('plant_scale','FLOAT_VECTOR','Scale')]:gi.link_attribute(g,nm,typ,[ptr.inputs[s]])
 if k>=4 and k<20:
    pos=new('GeometryNodeInputPosition',-810,-120);cam=new('GeometryNodeInputActiveCamera',-1020,-310);campos=new('GeometryNodeObjectInfo',-810,-315)
    l(cam.outputs[0],campos.inputs[0]);dist=new('ShaderNodeVectorMath',-532,-165);dist.operation='DISTANCE'
    l(pos.outputs[0],dist.inputs[0]);l(campos.outputs['Location'],dist.inputs[1]);cut=new('ShaderNodeMath',-276,-163);cut.operation='LESS_THAN';cut.inputs[1].default_value=54 if k in (10,11) else 98 if k in (6,8,9)else 135
    l(dist.outputs['Value'],cut.inputs[0]);l(cut.outputs[0],ptr.inputs['Selection'])
 return g
def main():
 s=op(OUT19/'装配/岭南林下.blend')
 host=bpy.data.collections['R18_Grove'];col=bpy.data.collections.new('R18.2 · 八片林荫与地被');host.children.link(col)
 # The campus canopy banks are linked as geometry-node dependencies. Keep the component sources and native LOD.
 bank={o['r17_tree_form']:o.modifiers[-1].node_group for o in host.objects if o.get('r17_tree_form')}
 mats=[leaf_mat(i)for i in range(11)]+[surface(h)for h in ['573c30','b6716e','eb9470','cbbc86']]
 v=np.load(TMP/'plantfinal.npz')['v'];north=np.load(TMP/'northpoints.npy')
 extra=np.load(TMP/'sweep.npz')['v']
 t=np.vstack((v,extra,np.load(TMP/'lingnan.npy'),north));rng=np.random.default_rng(9862)
 kinds=['开枝阔叶','疏生矮灌','修剪深绿篱','嫩叶花灌','羽叶蕨','拱生麦冬','细叶沿阶草','阔叶层','疏丛老叶','匍匐地被','荫生碎草','矮生混合草']
 data=[]
 for k in sorted(set(t[:,3].astype(int))):
    j=np.where(t[:,3]==k)[0];a=t[j];typ=int(k)
    if 20<=k<25:
        form=['rounded_broadleaf','tall_broadleaf','open_canopy','rounded_broadleaf','small_dappled'][k-20]
        G=bank[form];tag='林缘乔木 · '+form
        scales=np.array([(1.12,1.02,1.41),(.82,.83,1.37),(.91,.92,1.0),(.73,.74,.79),(.59,.61,.62)][k-20])
    else:
        G=group(typ,mats);tag='园东高干棕榈' if k==25 else kinds[k];scales=np.ones(3)
    title='林荫 %02d · '%k+tag+' · '+str(len(a))
    me=bpy.data.meshes.new(title);me.from_pydata(a[:,:3].tolist(),[],[])
    def attr(n,d,v):
        info=me.attributes.new(n,d,'POINT');info.data.foreach_set('vector'if d=='FLOAT_VECTOR'else 'value',np.asarray(v,'i'if d=='INT'else'f').ravel())
    scale=scales*a[:,4,None];scale[:,0]*=rng.uniform(.89,1.08,len(a));scale[:,1]*=rng.uniform(.87,1.11,len(a))
    angle=np.c_[np.zeros((len(a),2)),a[:,5]]
    if k<20:
        angle[:,:2]=rng.uniform(-.072,.072,(len(a),2))
    attr('plant_variant','INT',rng.integers(0,4 if 20<=k<25 else 3,len(a)))
    attr('plant_scale','FLOAT_VECTOR',scale);attr('plant_rotation','FLOAT_VECTOR',angle)
    attr('plant_lod_bias','FLOAT',rng.uniform(-5.,5.,len(j)));attr('r182_id','INT',j);attr('r182_native','INT',a[:,6])
    me.update();o=bpy.data.objects.new(title,me);col.objects.link(o);o.modifiers.new('保留分枝与近距离实叶','NODES').node_group=G
    o['component_id']='R182/PLANT/%02d'%k;o['evidence']='inferred';o['source']='R18.1 / CHM / WC / R15.1';o['r17_garden_role']='tree_point_instances'if k>=20 else 'ground_point_instances'
    data.append([typ,tag,len(a)])
 for m in bpy.data.materials:
    if m.library or not m.node_tree or not m.name.startswith('R17 · 叶'):continue
    for n in m.node_tree.nodes:
        if n.type=='BSDF_PRINCIPLED':
            n.inputs['Coat Weight'].default_value=.025;n.inputs['Roughness'].default_value=.585;n.inputs['Specular IOR Level'].default_value=.22
 write(QC/'植被分组.json',data)
 save20(GROVE20);print(len(col.objects),len(t),flush=True)
if __name__=='__main__':main()
