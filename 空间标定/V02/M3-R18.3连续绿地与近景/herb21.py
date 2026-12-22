import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from soil21 import *
from math import sin,cos,sqrt,pi,exp
import random
from collections import Counter
# Seven superposed populations. Size increases gradually from mown blades to the shaded fringe.
# radius for camera-stable density; independent yaw and stochastic shape within each bank.
BANKS=[
 ('草毡细叶',89.,5.8,9.6,8),('再生芽与短草',21.,11.6,21.6,8),
 ('林隙长叶',14.,15.,28.,10),('匍匐杂叶',6.8,8.5,15.,8),
 ('枯草与落叶',23.,6.7,12.9,10),('细穗与倒伏茎',2.95,7.7,13.7,7),('树下弓叶',7.2,10.5,19.4,8)]
def grow(bank,i,mats):
 rng=random.Random(191412+237*i+9137*bank)
 r=rng.uniform;u=rng.random
 v=[];f=[];idx=[];frame=[];uv=[]
 def leaf(x,y,z,a,L,H,W,bend,mat,age,n=8,broad=False,flat=False,side=0.):
    twist=r(-1.32,1.32);axis=r(-.18,.18);curl=r(-.44,.44)
    cut=r(.12,.31) if u()<.22 else .009
    base=len(v);cols=5 if broad or bank==6 else 3
    # Stable leaf-space coordinates independent of instance yaw.
    phase=(.782417*base)%1.
    for j in range(n+1):
        t=j/n
        # Midrib follows an arc with a second lateral curvature. The leaves never turn to the camera.
        k=a+curl*t+.16*sin(4*t)*side
        s=L*(.2*t+.8*t**1.62) if not broad else L*t
        zc=z+H*t+bend*t*(1.-t)
        taper=(.055+.945*max(0.,sin(t*pi))**.78) if broad else (.56+.54*sin(1.27*pi*t))*(1-.97*t**6)
        if j==n:taper=cut
        phi=axis+twist*t**1.47
        theta=k+pi/2
        X=x+cos(k)*s;Y=y+sin(k)*s
        for b in range(cols):
            q=b*2./(cols-1)-1.
            lateral=W*.5*taper*q
            height=zc+lateral*sin(phi)*(.27 if flat else 1.)+abs(lateral)*(.24+.083*sin(t*5))
            v.append((X+cos(theta)*lateral*cos(phi),Y+sin(theta)*lateral*cos(phi),height))
            dry=min(1.,age+.74*max(0.,(t-.68)*3.1)*min(1.,age*2.1))
            uv.append((q,t,phase))
            frame.append((.13+t*.87 if not flat else .69+.24*t,dry,1.-abs(q)))
            iv=len(v)-1
            if b and j:f.append((iv-cols-1,iv-1,iv,iv-cols));idx.append(mat)
    return v[base+n*cols+cols//2]
 def culm(x,y,z,a,lenh,drift):
    base=len(v);delta=r(-1.1,1.1)
    def at(t):return x+cos(a+delta*t)*drift*t*t,y+sin(a+delta*t)*drift*t*t,z+lenh*t
    for j in range(10):
        t=j/9;cx,cy,cz=at(t)
        for k in range(5):
            s=k*2*pi/5;w=.00062*(1.-.6*t)
            v.append((cx+cos(s)*w,cy+sin(s)*w,cz));frame.append((t,.14,.25));uv.append((.2,t,.5))
            b=base+j*5
            if j:f.append((b+k-5,b+(k+1)%5-5,b+(k+1)%5,b+k));idx.append(4)
    for j in range(12):
        t=.81+.19*j/11;cx,cy,cz=at(t)
        leaf(cx,cy,cz,a+j*2.399,.005+r(0,.006)*(1.-j/12),r(.006,.011),.0013,.003,6,.28,3,True)
 if bank<=2:
    seeds=[15,17,4][bank];angle=r(-pi,pi);drift=r(.26,.84)
    for j in range(seeds):
        rad=sqrt((j+r(.16,.85))/seeds)*[.083,.114,.073][bank]
        d=j*2.39996+r(-.33,.33);x=cos(d)*rad;y=sin(d)*rad
        gain=r(.57,1.3)
        for k in range(rng.randint(2,4) if bank<2 else rng.randint(6,11)):
            a=angle+r(-2.3,2.3)+k*2.63
            dry=u()**8*.33 if u()>.073 else r(.51,.92)
            fall=(dry>.45 and u()<.74)or u()<.09
            size=gain*[.047,.071,.182][bank]*r(.61,1.22)
            p=r(.1,.94)
            H=size*(.17 if fall else 1.-.63*p)
            L=size*(.92 if fall else .16+.96*p)
            width=r(*[(.0015,.0038),(.0023,.0056),(.0033,.0091)][bank])
            leaf(x,y,-.005,a,L,H+.006,width,size*(r(.21,.54) if fall else .25+p*1.09),
                 4 if fall else rng.choice([[0,0,2],[0,1,2],[1,1,2]][bank]),dry,[5,4,10][bank],side=drift)
 elif bank==3:
    for j in range(rng.randint(2,5)):
        x=r(-.045,.045);y=r(-.045,.045);d=r(0,6.28)
        for k in range(4):
            a=d+2.4*k
            length=r(.023,.061)
            tip=leaf(x,y,-.004,a,length*.26,r(.02,.047),.0015,.008,1,.02,4)
            leaf(*tip,a,length,r(.002,.036),length*r(.31,.63),r(.025,.073),3,u()**7*.41,9,True)
 elif bank==4:
    a=r(0,6.28)
    for k in range(rng.randint(3,8)):
        x=r(-.047,.047);y=r(-.047,.047);length=r(.016,.082)
        wide=k==0 and i%3
        leaf(x,y,-.001,a+r(-2.,2.),length,.002,length*r(.22,.49)if wide else r(.0013,.0047),r(.009,.032),rng.choice([5,7,8]),.88,7 if wide else 4,wide,True)
 elif bank==5:
    a=r(0,6.28)
    for j in range(rng.randint(1,3)):
        culm(r(-.014,.014),r(-.014,.014),-.006,a+r(-2,2),r(.12,.254),r(.024,.099))
 if bank==6:
    # Tufts fan out from an embedded crown, with bowed blades, folded longitudinal shoulders and tapering tips.
    lean=r(0.,6.28)
    for j in range(rng.randint(21,32)):
        a=lean+j*2.39996+r(-.35,.35)
        dist=r(.002,.032);level=min(1.,dist/.036+r(-.08,.21))
        droop=r(.75,1.12);height=r(.177,.307)*droop
        spread=height*(.25+1.11*level)
        tip=height*max(.07,.93-level*level*1.29)
        bladeage=u()**6*.38 if j%13 else .74
        leaf(dist*cos(a),dist*sin(a),-.009,a,spread,tip,r(.0077,.014),height*(.67+1.23*level),1 if j%5 else 2,bladeage,18,side=.34)
 key='R183 %d.%02d '%(bank,i)+BANKS[bank][0]
 g=bpy.data.meshes.new(key)
 g.from_pydata(v,[],f);g.update()
 for m in mats:g.materials.append(m)
 g.polygons.foreach_set('material_index',np.asarray(idx,'i'))
 g.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
 g.attributes.new('r183_lamina','FLOAT_VECTOR','POINT').data.foreach_set('vector',np.asarray(frame,'f').ravel())
 g.attributes.new('r183_leafuv','FLOAT_VECTOR','POINT').data.foreach_set('vector',np.asarray(uv,'f').ravel())
 g['r183_bank']=bank;g['zmax']=max(t[2] for t in v)
 ob=bpy.data.objects.new(key,g);ob['component_id']=f'R183/HERB/{bank}/{i}';ob['evidence']='inferred'
 return ob
class Graph:
 def __init__(self,g):
    self.g=g;self.old=set(g.nodes)
 def node(self,t,name=''):
    n=self.g.nodes.new(t);n.label=name;return n
 def pair(self,n,*links):
    for dest,val in links:
        if hasattr(val,'node'):self.g.links.new(val,n.inputs[dest])
        else:n.inputs[dest].default_value=val
    return n
 def math(self,k,a,b):
    n=self.node('ShaderNodeMath');n.operation=k;return self.pair(n,(0,a),(1,b)).outputs[0]
 def mul(self,a,*rest):
    for b in rest:a=self.math('MULTIPLY',a,b)
    return a
 def add(self,a,b):return self.math('ADD',a,b)
 def lt(self,a,b):return self.math('LESS_THAN',a,b)
 def var(self,seed,a=0.,b=1.):
    n=self.node('FunctionNodeRandomValue');n.data_type='FLOAT';return self.pair(n,(0,a),(1,b),('Seed',seed)).outputs[0]
 def vec(self,k,a,b):
    n=self.node('ShaderNodeVectorMath');n.operation=k;return self.pair(n,(0,a),(1,b)).outputs[int(k=='DISTANCE')]
 def triple(self,a,b,c):
    return self.pair(self.node('ShaderNodeCombineXYZ'),(0,a),(1,b),(2,c)).outputs[0]
 def fade(self,a,l,h,c=0.,d=1.):
    n=self.node('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';n.clamp=True
    return self.pair(n,*enumerate((a,l,h,c,d))).outputs[0]
 def attr(self,key):
    n=self.node('GeometryNodeInputNamedAttribute');n.data_type='FLOAT';return self.pair(n,('Name',key)).outputs[0]
 def field(self,ims,lo,sz,p):
    uv=self.vec('MULTIPLY',self.vec('SUBTRACT',p,(*lo,0.)),(1./sz[0],1./sz[1],0.))
    a=[]
    for im in ims:
        n=self.node('GeometryNodeImageTexture','连续地表生境');n.interpolation='Linear';n.extension='EXTEND'
        self.pair(n,('Vector',uv),('Image',im))
        s=self.pair(self.node('ShaderNodeSeparateXYZ'),(0,n.outputs[0]))
        a.extend([*s.outputs,n.outputs[1]])
    # Match the two spatial scales of the soil shader. Noise drives actual leaf thinning.
    def noise(scale):
        n=self.node('ShaderNodeTexNoise');return self.pair(n,('Vector',p),('Scale',scale),('Detail',4.2),('Roughness',.62)).outputs[0]
    fine=self.add(self.mul(noise(1.763),.68),self.mul(noise(7.76),.32))
    delta=self.mul(self.add(fine,-.5),1.25)
    vig=self.fade(self.add(a[0],delta),.12,.915)
    earth=self.fade(self.add(a[5],self.mul(delta,-1.28)),.13,.91)
    a[0]=self.mul(vig,self.add(1.,self.mul(earth,-.87)))
    return a
 def safe(self,p,j):
    key='R183/MASK/'+str(j)
    obj=next((o for o in bpy.data.objects if cid(o)==key),None)
    if obj is None:
        geo=np.load(WORK21/f'mask{j}.npz')
        mesh=bpy.data.meshes.new(key);mesh.from_pydata(geo['v'].tolist(),[],geo['f'].tolist());mesh.update()
        obj=bpy.data.objects.new(key,mesh);obj.hide_render=True;obj.hide_select=True;obj['component_id']=key;obj['evidence']='inferred'
    n=self.node('GeometryNodeObjectInfo');n.transform_space='RELATIVE'
    q=self.pair(n,('Object',obj)).outputs['Geometry']
    ray=self.pair(self.node('GeometryNodeRaycast','硬地与覆面退让'),('Source Position',p),('Target Geometry',q),('Ray Direction',(0.,0.,-1.)),('Ray Length',250.))
    return self.lt(ray.outputs['Is Hit'],.5)
 def layout(self,x=0,y=0):
    depth={};order=Counter()
    def dist(n):
        if n in self.old:return -1
        if n not in depth:depth[n]=max([dist(l.from_node)+1 for i in n.inputs for l in i.links]or [0])
        return depth[n]
    for n in self.g.nodes:
        if n in self.old:continue
        t=dist(n);n.location=(x+t*265,y-order[t]*470);order[t]+=1
