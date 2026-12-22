"""Matter layers at true metric scale. World position drives an explicit right-handed tangent frame."""
import sys,bpy,re,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from base18 import *
ATLAS=R18LIB/'纹理与法线.blend'
SLUG=dict(rubber='rubberized_track',pavement='clean_asphalt',wall='white_plaster_02',washed='concrete_wall_004',ceramic='clay_plaster',timber='rosewood_veneer1',masonry='red_brick_03',stone='smooth_concrete_floor',pitch='grass_ground',oldbrick='brick_wall_11')
def rgb(h):
 return tuple((k/255.)**2.2 for k in bytes.fromhex(h))+(1.,)
def make(g,kind,x,y,label=''):
 n=g.nodes.new('ShaderNode'+kind);n.location=(x,y);n.label=label
 return n
def feed(g,b,a):
 if isinstance(a,bpy.types.NodeSocket):g.links.new(a,b)
 else:b.default_value=a
def scans():
 bpy.ops.wm.read_factory_settings(use_empty=True)
 for key,slug in SLUG.items():
    d=read(E/'扫描'/(slug+'.json'))
    g=bpy.data.node_groups.new('R18 / '+key,'ShaderNodeTree');g.use_fake_user=True
    g['slug']=slug;g['evidence']='inferred';g['scale_m']=float(d['size_mm'][0])/1000
    for direction,names in [('INPUT','底材 粗糙度 原法线 色阶 纹理强度 浮雕 频率'),('OUTPUT','色彩 反射粗度 法线')]:
        for t in names.split():
            typ='Color' if t in ['底材','色彩'] else 'Vector' if '法线' in t else 'Float'
            i=g.interface.new_socket(name=t,in_out=direction,socket_type='NodeSocket'+typ)
            if typ=='Float':i.default_value=1
    src=make(g,'GroupInput' if False else 'NewGeometry',-1950,350)
    ent=g.nodes.new('NodeGroupInput');ent.location=(-800,780)
    dest=g.nodes.new('NodeGroupOutput');dest.location=(1240,60)
    def vec(op,a,b,x,y):
        n=make(g,'VectorMath',x,y);n.operation=op;feed(g,n.inputs[0],a)
        if b is not None:feed(g,n.inputs[3 if op=='SCALE' else 1],b)
        return n.outputs[1 if op=='DOT_PRODUCT'else 0]
    def mathn(op,a,b,x,y):
        n=make(g,'Math',x,y);n.operation=op;feed(g,n.inputs[0],a);feed(g,n.inputs[1],b)
        return n.outputs[0]
    def mix(f,a,b,x,y,mode='MIX'):
        n=make(g,'MixRGB',x,y);n.blend_type=mode
        for i,val in enumerate([f,a,b]):feed(g,n.inputs[i],val)
        return n.outputs[0]
    # Stable world planar coordinates on parapets and treads. For walls, each pixel uses its major signed axis.
    z=src.outputs['True Normal'];pos=src.outputs['Position']
    up=(0.,0.,1.)
    flat=mathn('GREATER_THAN',mathn('ABSOLUTE',vec('DOT_PRODUCT',z,up,-1750,0),0.,-1550,0),.70,-1350,0)
    side=vec('CROSS_PRODUCT',up,z,-1750,-245)
    # horizontal T is orthogonalised against N, wall T follows the actual return
    f=vec('CROSS_PRODUCT',(0.,1.,0.),z,-1750,-485)
    T=vec('NORMALIZE',vec('ADD',side,vec('SCALE',vec('SUBTRACT',f,side,-1540,-469),flat,-1340,-410),-1140,-460),None,-930,-460)
    B=vec('CROSS_PRODUCT',z,T,-720,-520)
    # Continuous world coordinates on floors including slopes. Major axes on curved returns avoid projection at infinity.
    a=vec('ABSOLUTE',z,None,-1550,475)
    isx=mathn('GREATER_THAN',vec('DOT_PRODUCT',a,(1.,0.,0.),-1350,585),vec('DOT_PRODUCT',a,(0.,1.,0.),-1350,340),-1150,445)
    u=make(g,'SeparateXYZ',-1675,780);feed(g,u.inputs[0],pos)
    def lerp(k,a,b,x,y):
        return mathn('ADD',a,mathn('MULTIPLY',k,mathn('SUBTRACT',b,a,x-370,y),x-185,y),x,y)
    x=lerp(flat,lerp(isx,u.outputs[0],u.outputs[1],-600,360),u.outputs[0],-60,365)
    y=lerp(flat,u.outputs[2],u.outputs[1],-510,70)
    xy=make(g,'CombineXYZ',150,175)
    feed(g,xy.inputs[0],x);feed(g,xy.inputs[1],y)
    gain=mathn('DIVIDE',ent.outputs['频率'],g['scale_m'],-30,600)
    uv=vec('SCALE',xy.outputs[0],gain,365,160)
    tex={}
    for j,what in enumerate(('Diffuse','Rough','Displacement','nor_gl')):
        rec=d['maps'][what]
        p=E/'扫描'/rec['file'];assert digest(p)==rec['sha256']
        im=bpy.data.images.load(str(p))
        im.colorspace_settings.name='sRGB' if what=='Diffuse'else 'Non-Color'
        im.pack();im.filepath='//扫描/'+p.name
        n=make(g,'TexImage',600,780-j*365,slug+' / '+what)
        n.image=im;feed(g,n.inputs[0],uv)
        tex[what]=n.outputs[0]
    avg=np.array(d['maps']['Diffuse']['mean'])
    rel=vec('DIVIDE',tex['Diffuse'],tuple(np.maximum(.018,avg)),910,820)
    rel=vec('MINIMUM',rel,(2.0,2.0,2.0),1100,820)
    dye=vec('SCALE',ent.outputs[0],ent.outputs[3],1110,1080)
    c=mix(ent.outputs[4],dye,rel,1310,850,'MULTIPLY')
    # Keep the measured fine roughness distribution centred around the previous authored response.
    diff=mathn('SUBTRACT',tex['Rough'],float(d['maps']['Rough']['mean'][0]),910,460)
    r=mathn('ADD',ent.outputs[1],mathn('MULTIPLY',diff,.63,1110,460),1300,460);r.node.use_clamp=True
    # Geometry-normal sign for mirrored U. GL high frequencies + millimetric displacement from the same survey.
    sign=mathn('SIGN',vec('DOT_PRODUCT',T,(1.,1.,0.),940,-975),0.,1140,-940)
    nm=make(g,'SeparateXYZ',895,-420);feed(g,nm.inputs[0],tex['nor_gl'])
    nx=mathn('MULTIPLY',sign,mathn('SUBTRACT',nm.outputs[0],.5,1090,-370),1290,-410)
    ny=mathn('SUBTRACT',nm.outputs[1],.5,1090,-620)
    axes=vec('ADD',vec('SCALE',T,nx,1500,-385),vec('SCALE',B,ny,1500,-620),1710,-470)
    fine=vec('SCALE',axes,ent.outputs[5],1910,-500)
    n0=vec('NORMALIZE',vec('ADD',fine,ent.outputs['原法线'],2100,-490),None,2290,-460)
    bump=make(g,'Bump',2490,-65,'连续高度与方向微法线');bump.inputs['Strength'].default_value=.28
    bump.inputs['Distance'].default_value={'masonry':.009,'oldbrick':.014,'pavement':.004,'pitch':.011,'rubber':.002}.get(key,.0014)
    feed(g,bump.inputs['Height'],tex['Displacement']);feed(g,bump.inputs['Normal'],n0)
    dest.location=(2740,520)
    for i,out in enumerate((c,r,bump.outputs[0])):feed(g,dest.inputs[i],out)
 save(ATLAS)
def linked(outfile):
 with bpy.data.libraries.load(str(ATLAS),link=True)as (a,b):b.node_groups=list(a.node_groups)
 atlas={g.name.split(' / ')[-1]:g for g in b.node_groups}
 lib=b.node_groups[0].library;lib.filepath='//'+os.path.relpath(ATLAS,outfile.parent).replace(os.sep,'/')
 return atlas
if __name__=='__main__':scans()
