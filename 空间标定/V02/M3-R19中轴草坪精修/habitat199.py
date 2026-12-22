from pathlib import Path
import bpy,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context199 import *
from shader198 import setto,prior
def control_image():
    img=bpy.data.images.load(str(T9/'field.png'),check_existing=False)
    img.name='R199 · 根际磨损、低草生境与枯叶';img.colorspace_settings.name='Non-Color'
    assert img.size[:]==(4096,4096)
    img.pack();img.filepath='//field199.png';return img
class Ops:
 def __init__(self,g,x,y):
    self.g=g;self.i=0;self.x=x;self.y=y
 def put(self,n,v):setto(self.g,n,v)
 def l(self,a,b):self.g.links.new(a,b)
 def n(self,name,title=''):
    q=self.g.nodes.new(name);q.label=title or 'R19.9';q['r199']=True
    q.location=(self.x+(self.i//6)*234,self.y-(self.i%6)*272);self.i+=1
    return q
 def val(self,op,a,b):
    q=self.n('ShaderNodeMath');q.operation=op
    for j,value in enumerate((a,b)):self.put(q.inputs[j],value)
    return q.outputs[0]
 def v(self,op,a,b):
    q=self.n('ShaderNodeVectorMath');q.operation=op;self.put(q.inputs[0],a);self.put(q.inputs[1],b)
    return q.outputs['Value'if op=='DOT_PRODUCT'else'Vector']
 def scale(self,v,t):
    q=self.n('ShaderNodeVectorMath');q.operation='SCALE';self.put(q.inputs['Scale'],t);self.put(q.inputs[0],v);return q.outputs[0]
 def mul(self,a,b):return self.val('MULTIPLY',a,b)
 def add(self,a,b):return self.val('ADD',a,b)
 def sub(self,a,b):return self.val('SUBTRACT',a,b)
 def lim(self,a,l,h,k0,k1,s=False):
    q=self.n('ShaderNodeMapRange');q.clamp=True
    if s:q.interpolation_type='SMOOTHSTEP'
    for j,e in enumerate((a,l,h,k0,k1)):self.put(q.inputs[j],e)
    return q.outputs[0]
 def coords(self,pos,img,geom):
    off=self.v('ADD',pos,(182.,240.,0.));uv=self.v('MULTIPLY',off,(1./480,1./480,0.))
    if geom:
        n=self.n('GeometryNodeImageTexture','同一根际分布 · 草叶端');n.inputs['Image'].default_value=img
    else:
        n=self.n('ShaderNodeTexImage','同一根际分布 · 土层端');n.image=img
    n.extension='EXTEND';n.interpolation='Linear';self.l(uv,n.inputs['Vector'])
    sep=self.n('ShaderNodeSeparateXYZ');self.l(n.outputs['Color'],sep.inputs[0])
    return sep.outputs[:3]
 def noise(self,p,scale,detail=3.):
    q=self.n('ShaderNodeTexNoise');q.inputs['Scale'].default_value=scale;q.inputs['Detail'].default_value=detail
    self.l(p,q.inputs['Vector']);return q.outputs['Fac']
 def mix(self,a,b,f,op='MIX'):
    q=self.n('ShaderNodeMixRGB');q.blend_type=op
    for i,j in enumerate([f,a,b]):self.put(q.inputs[i],j)
    return q.outputs[0]
 def bump(self,normal,height,d,st=.44):
    q=self.n('ShaderNodeBump');q.inputs['Distance'].default_value=d;q.inputs['Strength'].default_value=st
    self.put(q.inputs['Normal'],normal);self.put(q.inputs['Height'],height);return q.outputs['Normal']
 def cut305(self,p):
    f=frames[91];off=self.v('SUBTRACT',p,(*f.o,0))
    x=self.val('ABSOLUTE',self.v('DOT_PRODUCT',off,(*f.a,0)),0)
    y=self.v('DOT_PRODUCT',off,(*f.b,0))
    return self.mul(self.mul(self.val('GREATER_THAN',x,1.958),self.val('LESS_THAN',x,11.646)),self.mul(self.val('GREATER_THAN',y,5.04),self.val('LESS_THAN',y,5.826)))
def soil(img):
    g=bpy.data.node_groups['R183 · 承托土、草毡和腐叶层']
    out=next(n for n in g.nodes if n.type=='GROUP_OUTPUT');b=out.inputs[0].links[0].from_node
    assert b.type=='BSDF_PRINCIPLED'and b.outputs[0].is_linked
    op=Ops(g,1980,1900)
    pos=op.n('ShaderNodeNewGeometry').outputs['Position']
    w,bed,dry=op.coords(pos,img,False)
    grain=op.noise(pos,52.,3.4);spot=op.noise(pos,8.3,3.2)
    uneven=op.add(op.mul(op.sub(spot,.5),.89),op.mul(op.sub(grain,.5),.51))
    wear=op.lim(op.add(w,uneven),.09,.955,0.,1.,True)
    # The same coefficient now controls colour, height, roughness, the blended normals and occlusion.
    c=g.nodes['Math.003'].outputs[0];to=[q.to_socket for q in c.links]
    assert len(to)>=5
    under=op.lim(bed,.655,.931,0.,.225,True)
    cover=op.mul(op.mul(c,op.sub(1.,op.mul(wear,.985))),op.sub(1.,under))
    for socket in to:op.l(cover,socket)
    colour=prior(b.inputs[0]);soil0=g.nodes['Mix (Legacy).001'].outputs[0]
    # An earthy umber in the deepest areas. Vary mineral roughness with the same fine-grain signal.
    blend=op.mix(soil0,(.556,.463,.415),1.,'MULTIPLY')
    blend=op.mix(blend,(.077,.053,.038),.31)
    ground=op.mix(colour,blend,op.mul(wear,.634))
    ground=op.mix(ground,op.lim(dry,0.,1.,.767,1.122),.805,'MULTIPLY')
    ground=op.mix(ground,op.lim(grain,.19,.79,.61,1.245),.702,'MULTIPLY')
    pale=op.mix((.966,1.014,.992),(1.044,1.03,.862),bed)
    op.l(op.mix(ground,pale,.81,'MULTIPLY'),b.inputs[0])
    rough=prior(b.inputs['Roughness'])
    op.l(op.add(op.mul(rough,.696),op.add(op.lim(dry,.17,.91,.131,.245),op.mul(grain,.138))),b.inputs['Roughness'])
    n=op.bump(prior(b.inputs['Normal']),grain,.0036,.52)
    op.l(op.bump(n,spot,.0067,.3),b.inputs['Normal'])
    g['r199']='R19.9 root contact'
    users=[]
    for m in bpy.data.materials:
        if not m.node_tree:continue
        for o in m.node_tree.nodes:
            if o.type=='OUTPUT_MATERIAL' and o.is_active_output and o.inputs['Surface'].is_linked and getattr(o.inputs['Surface'].links[0].from_node,'node_tree',None)==g:users.append(m.name)
    return dict(group=g.name,active_materials=users,orig_outputs=len(to),added=op.i)
def vegetation(s,img):
    summaries=[]
    for r,info in enumerate(read(job/'field.json')):
        ob=s.objects[info['name']];assert np.allclose(np.array(ob.matrix_world),np.eye(4))
        g=next(m.node_group for m in ob.modifiers if m.type=='NODES')
        op=Ops(g,3000,-2450)
        pos=op.n('GeometryNodeInputPosition').outputs[0];w,bed,dry=op.coords(pos,img,True)
        notch=op.sub(1,op.cut305(pos))
        wear=op.lim(w,.055,.889,0.,1.,True)
        seed=op.noise(pos,27.41,1.63)
        pred=op.add(op.mul(seed,.41),op.mul(dry,.59))
        low=op.mul(op.lim(wear,.0,1.,1.,.06),op.lim(bed,.0,1.,.86,1.18))
        tall=op.mul(op.lim(wear,.03,.96,.99,.028),op.lim(bed,.23,.89,.49,1.29))
        dead=op.lim(pred,.21,.91,.37,1.01)
        taps=[]
        for idx,q in enumerate(n for n in list(g.nodes)if n.type=='INSTANCE_ON_POINTS'):
            # Evaluate on scattered points, after the existing spatial exclusions and distance gates.
            leafmul=dead if ((r==0 and idx==2)or(r==1 and idx==4)) else tall if r==1 and idx in (2,3,5,6)else low
            height=op.mul(leafmul,op.lim(dry,.015,.913,.868,1.164))
            prev=prior(q.inputs['Scale'])
            op.l(op.scale(prev,op.lim(height,0,1.32,.27,1.16)),q.inputs['Scale'])
            keep=op.val('GREATER_THAN',op.mul(op.lim(leafmul,.042,1.,.036,1.),notch),op.lim(seed,.232,.76,0.,.977))
            gate=op.n('FunctionNodeBooleanMath','停草边界与原通行遮罩并用');gate.operation='AND'
            op.put(gate.inputs[0],prior(q.inputs['Selection']));op.l(keep,gate.inputs[1]);op.l(gate.outputs[0],q.inputs['Selection'])
            taps.append(q.name)
        assert len(taps)in (3,7)
        summaries.append(dict(mesh=ob.name,group=g.name,layers=taps))
    return summaries
def weather(s):
    info=[]
    # Use the base elevation of each facade to mask splash and sheltered dampness.
    values={81:15.265,91:20.68,89:20.995,115:19.62,124:19.47,80:20.09,4:19.306,129:17.38}
    labels=set()
    for o in s.objects:
        n=pid(o)
        if n not in values or o.type!='MESH'or o.hide_render:continue
        for m in o.data.materials:
            if m and m.get('r198_layer')in ('stone','clay','mortar','step'):
                labels.add((o.name,m.name));o['r199_skirting']=values[n]
    by={v for k,v in labels}
    for name in sorted(by):
        m=bpy.data.materials[name];g=m.node_tree
        for b in list(g.nodes):
            if b.type!='BSDF_PRINCIPLED'or not b.outputs[0].is_linked:continue
            o=Ops(g,-2040,-1950);base=o.n('ShaderNodeAttribute','楼脚标高');base.attribute_type='OBJECT';base.attribute_name='r199_skirting'
            geom=o.n('ShaderNodeNewGeometry');p=geom.outputs['Position']
            z=o.n('ShaderNodeSeparateXYZ');o.l(p,z.inputs[0])
            u=o.v('MULTIPLY',p,(1.,1.,.186))
            rain=o.noise(u,12.84,3.6);wash=o.noise(p,1.52,4.3);micro=o.noise(p,91,2.9)
            height=o.sub(z.outputs[2],base.outputs['Fac'])
            dye=o.add(o.mul(o.sub(wash,.51),1.06),o.mul(o.sub(rain,.48),.36))
            level=o.add(height,dye)
            if '91 · brick' in name:level=o.sub(level,.341)
            outer=o.lim(level,-.097,.648,1.,0.,True)
            below=o.lim(height,-.41,-.12,0.,1.)
            intensity=o.mul(o.mul(outer,below),o.lim(o.add(rain,micro),.45,1.47,.37,1.))
            colour=o.mix(prior(b.inputs[0]),(.351,.379,.292),intensity,'MULTIPLY')
            salt=o.mul(outer,o.lim(o.add(micro,rain),1.185,1.515,0.,.29,True))
            o.l(o.mix(colour,(.442,.375,.291),salt),b.inputs[0])
            o.l(o.mul(prior(b.inputs['Roughness']),o.lim(intensity,0.,1.,1.,.811)),b.inputs['Roughness'])
            o.l(o.bump(prior(b.inputs['Normal']),o.mul(micro,outer),.0024,.414),b.inputs['Normal'])
            info.append(name)
    return dict(materials=info,slots=len(labels),base=values)
def install(s):
    i=control_image();save9('表层生长与墙脚',dict(soil=soil(i),gn=vegetation(s,i),weather=weather(s),grid=sha(T9/'field.png')))
    s.view_layers[0].update()
