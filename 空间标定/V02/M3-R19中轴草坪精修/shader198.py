"""Layered surface treatments, with reuse of the original packed PBR image data."""
from pathlib import Path
import sys,bpy,math,numpy as np,collections
sys.path.insert(0,str(Path(__file__).resolve().parent))
from map198 import *
from base19 import key,note
groups8={}
def setto(g,i,value):
 if hasattr(value,'is_output'):g.links.new(value,i)
 else:
    if i.type=='RGBA'and len(value)==3:value=(*value,1)
    i.default_value=value
class Weave:
 def __init__(self,label):
    self.group=g=bpy.data.node_groups.new('R198 · '+label,'ShaderNodeTree')
    self.name=label;self.level={};self.seen={};self.images=[]
    for way in ['INPUT','OUTPUT']:
        for tag,kind in [('固有色','Color'),('粗糙度','Float'),('法线','Vector')]:
            g.interface.new_socket(name=tag,in_out=way,socket_type='NodeSocket'+kind)
    self.inp=g.nodes.new('NodeGroupInput');self.out=g.nodes.new('NodeGroupOutput')
    self.inp.location=(-1150,560)
    self.col,self.rough,self.normal=self.inp.outputs[:3]
    self.pos=self.n('NewGeometry','场景坐标').outputs['Position']
    self.lcl=self.n('TexCoord','局部方位').outputs['Object']
 def n(self,k,name=''):
    q=self.group.nodes.new('ShaderNode'+k)
    if name:q.label=name
    return q
 def val(self,k,a,b):
    q=self.n('Math');q.operation=k;setto(self.group,q.inputs[0],a);setto(self.group,q.inputs[1],b);return q.outputs[0]
 def mul(self,a,b):return self.val('MULTIPLY',a,b)
 def sub(self,a,b):return self.val('SUBTRACT',a,b)
 def add(self,a,b):return self.val('ADD',a,b)
 def map(self,a,lo,hi,x,y,smooth=False):
    q=self.n('MapRange');q.clamp=True
    if smooth:q.interpolation_type='SMOOTHSTEP'
    for i,v in enumerate([a,lo,hi,x,y]):setto(self.group,q.inputs[i],v)
    return q.outputs[0]
 def vec(self,v,k):
    q=self.n('VectorMath');q.operation='MULTIPLY';setto(self.group,q.inputs[0],v);q.inputs[1].default_value=k if isinstance(k,tuple)else(k,k,k)
    return q.outputs[0]
 def split(self,v):
    q=self.n('SeparateXYZ');setto(self.group,q.inputs[0],v);return q.outputs[:3]
 def attr(self,name,mode='GEOMETRY'):
    q=self.n('Attribute');q.attribute_type=mode;q.attribute_name=name;return q.outputs
 def tex(self,file,mode,vec,box=False):
    name=file+'-'+{'c':'Diffuse','r':'Rough','h':'Displacement','n':'nor_gl'}[mode]+'.jpg';q=self.n('TexImage',name)
    q.image=bpy.data.images[name];q.interpolation='Linear';self.images.append(name)
    assert q.image.packed_file and q.image.colorspace_settings.name==('sRGB'if mode=='c'else 'Non-Color'),name
    if box:q.projection='BOX';q.projection_blend=.16
    setto(self.group,q.inputs[0],vec);return q.outputs[0]
 def uv(self):
    q=self.n('UVMap','按实物尺度拆分');q.uv_map='R198_detail';return q.outputs[0]
 def gray(self,a):
    q=self.n('RGBToBW');setto(self.group,q.inputs[0],a);return q.outputs[0]
 def mix(self,a,b,t,mode='MIX'):
    q=self.n('MixRGB');q.blend_type=mode
    for j,value in enumerate([t,a,b]):setto(self.group,q.inputs[j],value)
    return q.outputs[0]
 def mod(self,k,t=1.):self.col=self.mix(self.col,k,t,'MULTIPLY')
 def noise(self,p,size,detail=3,dist=0,rough=.65):
    q=self.n('TexNoise');setto(self.group,q.inputs[0],p)
    q.inputs['Scale'].default_value=size;q.inputs['Roughness'].default_value=rough;q.inputs['Detail'].default_value=detail;q.inputs['Distortion'].default_value=dist
    return q.outputs[0]
 def bump(self,h,mm,strength):
    q=self.n('Bump','细部高差 · '+str(mm)+' mm');q.inputs['Strength'].default_value=strength;q.inputs['Distance'].default_value=mm*.001
    setto(self.group,q.inputs['Normal'],self.normal);setto(self.group,q.inputs['Height'],h);self.normal=q.outputs[0]
 def tangent(self,n,w):
    q=self.n('NormalMap','切线空间 · OpenGL');q.uv_map='R198_detail';setto(self.group,q.inputs['Color'],n);q.inputs['Strength'].default_value=w
    self.normal=q.outputs[0]
 def finish(self):
    for i,v in enumerate([self.col,self.rough,self.normal]):setto(self.group,self.out.inputs[i],v)
    levels=collections.defaultdict(int)
    def order(q):
        if q in self.seen:return self.seen[q]
        x=1+max([order(j.links[0].from_node)for j in q.inputs if j.is_linked]or [-1])
        self.seen[q]=x
        q.location=(x*264,640-levels[x]);levels[x]+=403 if q.type not in ('MATH','MIX_RGB','VECT_MATH','SEPARATE_XYZ')else 204
        return x
    order(self.out)
    for n in list(self.group.nodes):
        if n not in self.seen:self.group.nodes.remove(n)
    self.group['textures']=' / '.join(self.images)
 def timber(self):
    uv=self.uv();f='wood_table_001'
    c=self.gray(self.tex(f,'c',uv));r=self.gray(self.tex(f,'r',uv));h=self.gray(self.tex(f,'h',uv))
    self.tangent(self.tex(f,'n',uv),1.63)
    pat=self.noise(self.vec(uv,(7.,.91,1.)),4.2,3,.194)
    grain=self.map(c,.005,.044,.46,1.54)
    self.mod(grain,.87);self.mod(self.map(pat,.26,.72,.78,1.21))
    wash=self.map(self.add(pat,self.mul(r,.61)),.685,.909,0,.26,True)
    self.col=self.mix(self.col,(.34,.241,.141),wash)
    self.rough=self.map(r,.117,.346,.377,.702)
    self.bump(h,3.5,.43)
 def casewood(self):
    uv=self.uv();f='rosewood_veneer1'
    amt=self.map(self.gray(self.tex(f,'c',uv)),.026,.093,.521,1.217)
    self.mod(amt,.742)
    self.tangent(self.tex(f,'n',uv),1.21)
    self.bump(self.gray(self.tex(f,'h',uv)),2.48,.333)
    self.rough=self.add(self.mul(self.rough,.71),self.map(amt,.521,1.217,.244,.078))
 def textile(self):
    uv=self.uv();f='denim_fabric_03'
    c=self.gray(self.tex(f,'c',uv));r=self.gray(self.tex(f,'r',uv));h=self.gray(self.tex(f,'h',uv))
    self.tangent(self.tex(f,'n',uv),1.26)
    self.mod(self.map(c,.06,.171,.69,1.36),.82)
    self.mod(self.map(self.noise(self.lcl,10.,4.37),.25,.7,.77,1.21))
    self.bump(h,.94,.388);self.rough=self.map(r,.61,.796,.603,.9)
 def leather(self):
    uv=self.uv();q=self.n('TexVoronoi','皮面细纹');q.feature='DISTANCE_TO_EDGE';q.voronoi_dimensions='2D';q.inputs['Scale'].default_value=105;setto(self.group,q.inputs[0],uv)
    pressed=self.map(q.outputs['Distance'],.004,.145,0,1,True)
    pits=self.noise(self.lcl,388,3.4,.3)
    self.mod(self.map(pits,.22,.763,.69,1.28));self.mod(self.map(pressed,0,1,.72,1.04))
    self.rough=self.map(pits,.25,.69,.59,.368)
    self.bump(pressed,.179,.34);self.bump(pits,.19,.26)
 def paper(self):
    a=self.noise(self.lcl,644.,2.3)
    self.mod(self.map(a,.225,.768,.78,1.16),.78);self.rough=self.map(a,.25,.749,.622,.851);self.bump(a,.073,.22)
 def metal(self):
    m=self.noise(self.vec(self.lcl,(.09,1,1)),280,3.1,.063)
    p=self.noise(self.lcl,38,2.15,.148)
    self.mod(self.map(m,.26,.71,.69,1.29))
    self.rough=self.add(self.mul(self.rough,.748),self.map(self.add(m,p),.64,1.32,.027,.242))
    self.bump(m,.096,.22)
 def rubber(self):
    q=self.noise(self.lcl,518.,3);dust=self.noise(self.lcl,25.,3)
    self.mod(self.map(q,.25,.71,.64,1.342))
    fade=self.map(dust,.54,.79,.0,.115)
    self.col=self.mix(self.col,(.19,.154,.11),fade)
    self.rough=self.map(q,.25,.73,.49,.806);self.bump(q,.337,.29)
 def enamel(self):
    q=self.noise(self.lcl,106,3.6)
    v=self.noise(self.lcl,6.5,3)
    fleck=self.map(self.add(self.mul(v,.44),q),.98,1.063,0,.48,True)
    self.mod(self.map(v,.243,.702,.82,1.16))
    self.col=self.mix(self.col,(.118,.106,.096),fleck)
    self.rough=self.add(self.mul(.812,self.rough),self.map(v,.25,.77,-.015,.145))
    self.bump(q,.135,.21)
 def glass(self):
    # Imperfect reflections, no opacity, IOR or transmission override.
    stain=self.noise(self.vec(self.pos,(1.,1.,.12)),9.,3.4,.11)
    self.rough=self.add(self.mul(self.rough,.75),self.map(stain,.26,.75,-.027,.104))
    self.bump(self.noise(self.pos,1.706,2.),.77,.44)
 def glaze(self):
    # Low-frequency hand glazing and fine crazing, following the existing roof tiles.
    a=self.noise(self.vec(self.pos,(1.,1.,.6)),3.7,3.25,.149)
    q=self.noise(self.pos,134.,2.87)
    self.mod(self.mix((.736,.767,.749),(1.23,1.123,1.159),self.map(a,.248,.729,0.,1.)))
    self.mod(self.map(q,.28,.72,.796,1.142),.66)
    self.rough=self.add(self.mul(.681,self.rough),self.map(self.add(q,a),.611,1.42,.017,.218))
    self.bump(q,.293,.24)
 def lime(self):
    v=self.vec(self.pos,.997)
    p=self.gray(self.tex('white_stucco_02','c',v,True))
    wear=self.noise(self.vec(self.pos,(1.,1.,.27)),3.33,3.15)
    self.mod(self.map(p,.318,.487,.821,1.05))
    self.mod(self.map(wear,.18,.74,.821,1.06),.735)
    self.rough=self.map(p,.342,.51,.861,.664);self.bump(self.gray(self.tex('white_stucco_02','h',v,True)),.977,.383)
 def interior(self):
    q=self.vec(self.pos,.678)
    p=self.gray(self.tex('smooth_concrete_floor','c',q,True))
    self.mod(self.map(p,.127,.433,.857,1.122))
    self.rough=self.map(self.gray(self.tex('smooth_concrete_floor','r',q,True)),.31,.779,.314,.624)
    self.bump(self.gray(self.tex('smooth_concrete_floor','h',q,True)),.994,.32)
 def mark(self):
    n=self.noise(self.pos,42.,3.7)
    self.mod(self.map(n,.23,.7,.71,1.285))
    self.col=self.mix(self.col,(.17,.156,.14),self.map(n,.674,.795,0.,.851))
    self.rough=self.map(n,.28,.74,.535,.864);self.bump(n,1.42,.277)
 def lawn(self):
    a=self.noise(self.pos,3.46,3.37)
    self.mod(self.mix((.713,.733,.626),(1.26,1.182,1.104),self.map(a,.23,.73,0,1)))
    self.rough=self.add(self.mul(self.rough,.788),self.map(a,.26,.73,.099,.202))
 def clay(self):
    a=self.attr('R198_unit')
    u,v,r=self.split(a['Vector']);mask=a['Alpha']
    old=self.col
    # Existing laid bricks retain their actual edges. A local sample uses only the fired face of the scan.
    uv=self.uv();f='red_brick_03'
    tile=self.tex(f,'c',uv);lum=self.gray(tile)
    rough=self.gray(self.tex(f,'r',uv));h=self.gray(self.tex(f,'h',uv))
    x=self.val('MINIMUM',u,self.sub(1.,u));y=self.val('MINIMUM',v,self.sub(1.,v))
    near=self.val('MINIMUM',self.mul(x,2.78),y)
    pin=self.noise(self.pos,86.,3.2,.172)
    chipped=self.map(self.add(near,self.mul(self.sub(pin,.5),.082)),.005,.059,1.,0.,True)
    tex=self.map(lum,.027,.16,.66,1.38)
    tint=self.mix((.671,.593,.542),(1.358,1.483,1.562),r)
    unit=self.mix(self.mix(old,tex,.88,'MULTIPLY'),tint,.88,'MULTIPLY')
    # A light, variable rim at actual unit boundaries gives the masonry its bedding colour.
    unit=self.mix(unit,(.401,.317,.224),self.mul(chipped,.68))
    self.col=self.mix(old,unit,mask)
    haze=self.noise(self.vec(self.pos,(1,1,.427)),1.78,4.0,.1)
    self.mod(self.map(haze,.23,.72,.74,1.183))
    self.mod(self.map(pin,.256,.725,.77,1.188))
    salts=self.map(self.add(haze,self.mul(pin,.535)),.918,1.111,.0,.39,True)
    self.col=self.mix(self.col,(.494,.399,.285),salts)
    self.rough=self.add(self.mul(self.rough,.53),self.add(self.map(pin,.231,.757,.232,.464),self.mul(mask,self.map(rough,.409,.654,-.061,.074))))
    self.bump(self.mul(mask,self.sub(h,self.mul(chipped,.51))),3.65,.586)
    self.bump(pin,1.57,.395)
 def mortar(self):
    self.col=self.mix(self.col,(.368,.31,.231),.68);n=self.noise(self.pos,112.,3.2)
    self.rough=self.map(n,.25,.75,.74,.93);self.bump(n,1.24,.4)
 def grit(self,name):
    sidewalk=name in ('paving','joint')
    # Two independent metric layers, fine mica and sand, then larger patches of mineral wear.
    pos=self.vec(self.pos,1.31 if sidewalk else 1.66)
    f='granular_concrete';c=self.gray(self.tex(f,'c',pos,True));r=self.gray(self.tex(f,'r',pos,True));h=self.gray(self.tex(f,'h',pos,True))
    wearpos=self.vec(self.pos,.31);f2='concrete_floor_worn_001'
    cloudy=self.gray(self.tex(f2,'c',wearpos,True));pits=self.gray(self.tex(f2,'h',wearpos,True))
    self.mod(self.map(c,.080,.184,.47,1.445),.884)
    self.mod(self.map(cloudy,.073,.108,.603,1.14),.806)
    stain=self.noise(self.vec(self.pos,(1,1,.25)),1.47,3.8,.328)
    self.mod(self.map(stain,.256,.715,.75,1.153))
    self.col=self.mix(self.col,(.092,.072,.047),self.map(self.add(stain,self.mul(c,1.37)),.875,1.1,0.,.38,True))
    self.rough=self.add(self.mul(self.rough,.56),self.add(self.map(r,.736,.773,.223,.412),self.map(stain,.314,.723,-.093,.065)))
    self.bump(h,3.08,.416);self.bump(pits,4.2,.376)
    if name=='step':
        xyz=self.n('NewGeometry').outputs['Normal'];_,_,z=self.split(xyz)
        self.mod(self.map(z,.1,.974,.971,1.228));self.rough=self.mul(self.rough,self.map(z,.3,.814,1,.776))
        curve=self.n('Bevel','阶鼻与踏面 · 毫米级柔化');curve.samples=3;curve.inputs['Radius'].default_value=.0037
        setto(self.group,curve.inputs['Normal'],self.normal);self.normal=curve.outputs[0]
 def leaf(self):
    n=self.noise(self.pos,76.,2.74,.209)
    mid=self.noise(self.pos,5.2,3.4)
    self.mod(self.map(n,.24,.75,.74,1.216));self.mod(self.mix((.836,.782,.687),(1.112,1.265,1.045),mid))
    self.rough=self.map(n,.21,.695,.498,.741);self.bump(n,.382,.21)
 def bark(self):
    # Preserve existing scans. Separate the soil contact, sheltered ridges and lichen.
    n=self.noise(self.vec(self.pos,(1.,1.,.287)),39.,4.4,.39)
    small=self.noise(self.pos,141.,2.8)
    mask=self.noise(self.vec(self.pos,(1,1,.65)),3.81,3.26,.353)
    turf=self.map(self.add(mask,self.mul(n,.586)),.903,1.083,0.,.74,True)
    self.mod(self.map(n,.24,.718,.685,1.161))
    self.mod(self.mix((1.,1.,1.),(.52,.753,.297),turf))
    self.mod(self.map(mask,.231,.763,.732,1.186))
    root=self.attr('r198_foot','OBJECT')['Fac'];z=self.split(self.pos)[2]
    wet=self.map(self.add(self.sub(z,root),self.mul(self.sub(mask,.51),.635)),.008,.478,1.,0.,True)
    self.mod(self.mix((1.,1.,1.),(.565,.531,.449),wet))
    self.rough=self.add(self.mul(self.rough,.706),self.map(small,.25,.75,.114,.316));self.bump(n,2.67,.37);self.bump(small,.931,.32)
 def soil(self):
    n=self.noise(self.pos,119.,3.6);mid=self.noise(self.pos,14.3,4.17)
    self.mod(self.map(n,.23,.74,.656,1.182));self.mod(self.map(mid,.267,.708,.778,1.08))
    self.rough=self.add(self.mul(self.rough,.772),self.map(mid,.22,.752,.078,.253));self.bump(n,1.73,.366)
def make(t):
 if t in groups8:return groups8[t]
 a=Weave(t)
 if t in ('paving','joint','stone','step'):a.grit(t)
 else:getattr(a,t)()
 a.rough=a.map(a.rough,.045,.965,.045,.965)
 a.finish();groups8[t]=a.group;return a.group
def prior(i):
 if i.is_linked:return i.links[0].from_socket
 t=i.default_value
 return tuple(t)if i.type in ['RGBA','VECTOR']else t
def apply(s):
 report=[];skipped=[];used=set()
 # The tree crown and meadow prototypes are instantiated by the original geometry nodes.
 for o in list(s.objects)+[None]:
    if o and (o.type!='MESH'or o.hide_render):continue
    for m in (o.data.materials if o else [a for a in bpy.data.materials if a.users and family(a.name) in ('leaf','lawn')]):
        if o and m and '连续树皮'in m.name and '主干'in o.name:
            o['r198_foot']=float(bounds(o)[2]+.177)
        if not m or m in used:continue
        used.add(m)
        t=family(m.name)
        if not t or not m.node_tree:continue
        g=m.node_tree
        bs=[b for b in g.nodes if b.type=='BSDF_PRINCIPLED'and b.outputs[0].is_linked]
        if not bs:
            skipped.append([m.name,t]);continue
        for b in bs:
            node=g.nodes.new('ShaderNodeGroup');node.node_tree=make(t);node.location=(b.location.x-345,b.location.y+472);node.width=248
            node.label='R19.8 / '+t
            for j,tag in enumerate(['Base Color','Roughness','Normal']):
                i=b.inputs[tag];v=prior(i)
                if tag=='Normal'and not i.is_linked:
                    norm=g.nodes.new('ShaderNodeNewGeometry');norm.location=(node.location.x-254,node.location.y+70);v=norm.outputs['Normal']
                setto(g,node.inputs[j],v);g.links.new(node.outputs[j],i)
            if t=='metal' and 'Anisotropic'in b.inputs:b.inputs['Anisotropic'].default_value=.284
            if t in ('leaf','bark','rubber','textile','timber','leather','paper'):
                b.inputs['Specular IOR Level'].default_value={'leaf':.189,'bark':.244,'rubber':.285,'textile':.242,'timber':.335,'leather':.349,'paper':.192}[t]
            if t=='textile':b.inputs['Sheen Weight'].default_value=.29
        m['r198_layer']=t;report.append([m.name,t,len(bs)])
 return dict(entries=report,unused=skipped,maps={k:v['textures']for k,v in groups8.items()},families=dict(collections.Counter(i[1]for i in report)))
