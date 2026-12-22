import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scope19 import *
from finish18 import feed,make
MAP=OUT19/'装配/建筑饰面R181.blend'
def group(k,r):
 g=bpy.data.node_groups.new('R181 · '+k,'ShaderNodeTree');g.use_fake_user=True
 g['scan']=r['slug'];g['metres']=float(r['size_mm'][0])*.001
 for direction,names in [('INPUT','底色 原面 法线 粗度 纹理 浮雕 频率 轴向 旧化 近地 变体'),('OUTPUT','显色 反射粗度 微法线')]:
    for name in names.split():
        t='Color'if name in ['底色','原面','显色']else 'Vector'if '法线'in name else'Float'
        a=g.interface.new_socket(name=name,in_out=direction,socket_type='NodeSocket'+t)
        if t=='Float':a.default_value=1
 ent=g.nodes.new('NodeGroupInput');ent.location=(-2920,800)
 dest=g.nodes.new('NodeGroupOutput');dest.location=(2120,380)
 e=ent.outputs
 def put(n,*args):
    for j,a in enumerate(args):
        if a is not None:feed(g,n.inputs[j],a)
    return n.outputs[0]
 def op(m,a,b,x,y):
    n=make(g,'Math',x,y);n.operation=m
    return put(n,a,b)
 def vec(m,a,b,x,y):
    n=make(g,'VectorMath',x,y);n.operation=m
    feed(g,n.inputs[0],a)
    if b is not None:feed(g,n.inputs[3 if m=='SCALE'else 1],b)
    return n.outputs[1 if m=='DOT_PRODUCT'else 0]
 def mix(f,a,b,x,y,mode='MIX'):
    n=make(g,'MixRGB',x,y);n.blend_type=mode;return put(n,f,a,b)
 def rng(v,a,b,c,d,x,y):
    n=make(g,'MapRange',x,y);n.clamp=True;return put(n,v,a,b,c,d)
 def rot(v,x,y,invert=False):
    n=make(g,'VectorRotate',x,y);n.rotation_type='Z_AXIS';n.invert=invert
    feed(g,n.inputs['Angle'],e['轴向']);feed(g,n.inputs[0],v);return n.outputs[0]
 def noise(v,s,x,y,label,detail=4.):
    n=make(g,'TexNoise',x,y,label);n.inputs['Detail'].default_value=detail;n.inputs['Scale'].default_value=s;n.inputs['Roughness'].default_value=.59
    feed(g,n.inputs['Vector'],v);return n.outputs[0]
 geo=make(g,'NewGeometry',-2920,100)
 pos=geo.outputs['Position'];true=geo.outputs['True Normal']
 p=rot(pos,-2660,130,True);nor=rot(true,-2660,-230,True)
 z=(0.,0.,1.)
 # Major facade U follows the signed local horizontal axis. UV does not depend on individual triangle bounds.
 ax=vec('ABSOLUTE',nor,None,-2460,-130)
 sp=make(g,'SeparateXYZ',-2260,-110);put(sp,ax)
 u=op('GREATER_THAN',sp.outputs[0],sp.outputs[1],-2060,-120)
 h=op('GREATER_THAN',sp.outputs[2],.68,-2060,-330)
 up=vec('ADD',vec('SCALE',(0.,1.,0.),h,-1860,-400),vec('SCALE',z,op('SUBTRACT',1.,h,-1850,-590),-1640,-570),-1430,-450)
 tangent=vec('NORMALIZE',vec('CROSS_PRODUCT',up,nor,-1220,-510),None,-1010,-520)
 t=rot(tangent,-799,-510);b=vec('CROSS_PRODUCT',true,t,-570,-520)
 # Dominant projections prevent drifting pattern seams across a series of coplanar returns.
 spp=make(g,'SeparateXYZ',-2310,400);put(spp,p)
 X,Y,Z=spp.outputs
 def lerp(t,a,b,x,y):
    return op('ADD',a,op('MULTIPLY',t,op('SUBTRACT',b,a,x-370,y),x-180,y),x,y)
 m=op('MULTIPLY',u,op('SUBTRACT',1.,h,-1870,-15),-1660,10)
 A=lerp(m,X,Y,-1040,270);B=lerp(h,Z,Y,-1050,60)
 uv0=put(make(g,'CombineXYZ',-830,230),A,B,e['变体'])
 scale=op('DIVIDE',e['频率'],g['metres'],-814,487)
 uv=vec('SCALE',uv0,scale,-595,311)
 tex={}
 for j,tag in enumerate(['Diffuse','Rough','Displacement','nor_gl']):
    data=r['maps'][tag];p0=DATA/'scans'/data['file'];assert digest(p0)==data['sha256']
    im=bpy.data.images.load(str(p0))
    im.colorspace_settings.name='sRGB' if tag=='Diffuse'else 'Non-Color';im.pack();im.filepath='//扫描/'+p0.name
    n=make(g,'TexImage',-380,708-320*j,r['slug']+' · '+tag);n.image=im
    tex[tag]=put(n,uv)
 base=np.array(r['maps']['Diffuse']['mean'])
 # Chromatic response of weathered lime / aged clay independent of the colour cast of a scan.
 rel=vec('DIVIDE',tex['Diffuse'],tuple(np.maximum(.012,base)),-65,700)
 cl=vec('MINIMUM',rel,(2.3,2.3,2.3),140,700)
 color=mix(.038,e['底色'],e['原面'],145,960)
 dye=mix(e['纹理'],color,cl,339,750,'MULTIPLY')
 # Weathering at building and centimetre scales. Coulour, microsurface and roughness co-vary.
 broad=noise(pos,.147,-1680,1170,'修缮面差',3.6)
 rain=noise(vec('MULTIPLY',p,(1.9,1.9,.096),-1870,815),1.34,-1630,791,'垂向水痕',4.6)
 patches=rng(broad,.32,.74,1.11,.84,-1350,1170)
 falls=rng(rain,.53,.72,1.,.82,-1350,873)
 stain=op('MULTIPLY',patches,falls,-1110,1120)
 humid=rng(op('SUBTRACT',Z,e['近地'],-1060,1460),0.,1.42,.77,1.,-824,1450)
 field=op('MULTIPLY',stain,humid,-548,1130)
 d=lerp(e['旧化'],1.,field,328,1280)
 final=vec('SCALE',dye,d,639,725)
 dr=op('SUBTRACT',tex['Rough'],float(np.mean(r['maps']['Rough']['mean'])),0,414)
 damp=op('MULTIPLY',op('SUBTRACT',1.,d,480,1100),.11,701,1140)
 rough=op('ADD',op('ADD',e['粗度'],op('MULTIPLY',dr,.56,280,475),475,490),damp,740,453)
 rough.node.use_clamp=True
 sign=op('SIGN',vec('DOT_PRODUCT',tangent,(1.,1.,0.),-407,-742),0.,-204,-750)
 dot=make(g,'SeparateXYZ',-38,-284);put(dot,tex['nor_gl'])
 nx=op('MULTIPLY',sign,op('SUBTRACT',dot.outputs[0],.5,172,-410),381,-409)
 ny=op('SUBTRACT',dot.outputs[1],.5,172,-655)
 axis=vec('ADD',vec('SCALE',t,nx,622,-359),vec('SCALE',b,ny,622,-640),850,-502)
 norm=vec('NORMALIZE',vec('ADD',e['法线'],vec('SCALE',axis,e['浮雕'],1063,-495),1276,-472),None,1488,-474)
 n=make(g,'Bump',1810,-180,'高度和 OpenGL 法线');n.inputs['Distance'].default_value={'deck':.006,'clay':.011,'strips':.009,'facade':.004,'tile':.014,'granite':.003,'trowel':.003}.get(k,.0014)
 feed(g,n.inputs['Normal'],norm);feed(g,n.inputs['Height'],tex['Displacement'])
 feed(g,n.inputs['Strength'],op('MULTIPLY',e['浮雕'],.48,1480,110))
 for a1,b1 in zip(dest.inputs,(final,rough,n.outputs[0])):feed(g,a1,b1)
def bind(p):
 with bpy.data.libraries.load(str(MAP),link=True)as (a,b):b.node_groups=list(a.node_groups)
 vals=b.node_groups;vals[0].library.filepath='//'+os.path.relpath(MAP,p.parent).replace(os.sep,'/')
 return {n.name.split(' · ')[-1]:n for n in vals}
if __name__=='__main__':
 bpy.ops.wm.read_factory_settings(use_empty=True)
 for k,v in read(QA19/'扫描清单R181.json').items():group(k,v)
 save19(MAP)
