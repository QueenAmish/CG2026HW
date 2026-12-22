"""Local lamp and surface corrections. Use the campus diurnal controller for the four lanterns."""
from context1910 import *
import bpy,math,numpy as np
from mathutils import Vector
from kit197 import Kit,Ground,curve,matbank,palette
from under1910 import mark
from habitat199 import Ops
from shader198 import prior
from math import pi,cos,sin,tau
from types import SimpleNamespace
from base19 import note,key,pid
def drive(socket,attr,evening,late):
 d=socket.driver_add(attr).driver;d.type='SCRIPTED'
 for name,p,default in [('p','照明 · 00 时段',0.),('on','照明 · 园路与校道',1.)]:
    v=d.variables.new();v.name=name;v.type='CONTEXT_PROP';q=v.targets[0];q.context_property='ACTIVE_SCENE'
    q.data_path='["'+p+'"]';q.use_fallback_value=True;q.fallback_value=default
 d.expression=f'on*(0 if p<0.5 else ({evening} if p<1.5 else {late}))'
def lamp(s,h,col):
    # Retain the archived left-side inference in the data for comparison. A photo shows a branched lamp across the junction.
    old=s.objects['八棱园灯 · 逸仙路 9482-037']
    previous=[]
    for q in s.objects:
        if q==old or q.type=='LIGHT'and (q.matrix_world.translation-Vector((62.236,-66.509,21.21))).length<.69:
            previous.append(q.name);q.hide_render=True;q.hide_viewport=True
    x,y=66.927,-70.262;z,k,*_=h.hit(x,y,20.,17.);assert k=='soil',k
    env=SimpleNamespace(groups={'灯具':col},items=[],g=Ground(s))
    for k,c,r,m in [('铸青','253733',.36,.59),('收边','596153',.419,.56),('磨砂','cecaba',.386,.0),('基石','908c81',.791,.0),('铜钉','887a55',.376,.72)]:
        palette[k]=[c,r,m]
    K=Kit(env,'A37','逸仙路 · 四灯庭灯','axis',x,y,-.17,'灯具','axisN',z)
    l=K.lathe;t=K.tube;R=K.rod
    m='铸青';b='收边';w='磨砂'
    l((0,0,0),[(-.122,.217),(.024,.217),(.054,.197),(.059,.171)],'基石',16)
    l((0,0,0),[(.057,.168),(.078,.168),(.086,.152),(.095,.124),(.137,.112),(.149,.123),(.168,.123),(.18,.109),(.46,.082),(.483,.098),(.51,.098),(.539,.073),(.79,.055),(2.77,.048),(2.79,.061),(2.831,.061),(2.869,.047),(3.202,.051),(3.236,.065),(3.266,.065),(3.31,.039),(3.641,.035)],m)
    for a in np.arange(12)*tau/12:
        c,d=cos(a),sin(a)
        t([(.106*c,.106*d,.182),(.083*c,.083*d,.45),(.079*c,.079*d,.477)],.006,b,7)
        if round(a*12/tau)%3==0:l((c*.136,d*.136,0),[(.082,.012),(.103,.012)],'铜钉',6)
    for h0,r in [(.114,.12),(.503,.097),(2.796,.06),(3.245,.064),(3.582,.048)]:K.ring((0,0,h0),r,.0058,b)
    def head(P,scale):
        orient=Vector((0,0,1))
        def p(z):return P+orient*(z*scale)
        def loft(vals,style,n=12):l(P,[(a*scale,r*scale)for a,r in vals],style,n)
        loft([(-.041,.031),(.003,.044),(.036,.072),(.047,.067),(.079,.093),(.091,.09)],m)
        loft([(.086,.083),(.12,.106),(.36,.149),(.389,.149)],w,8)
        for a in range(8):
            e=Vector((cos(tau*a/8),sin(tau*a/8),0));R(p(.074)+e*.083*scale,p(.4)+e*.151*scale,.0064*scale,m,8)
        loft([(.382,.152),(.403,.157),(.418,.185),(.43,.191),(.438,.181),(.461,.137),(.527,.045),(.535,.039),(.553,.023),(.592,.012),(.614,.001)],m,8)
        loft([(.399,.157),(.404,.16),(.411,.158)],b,8)
    for i in range(3):
        a=tau*i/3+.32;N=Vector((cos(a),sin(a),0));Z=Vector((0,0,1))
        def p(u,v):return N*u+Z*v
        t(curve(p(.027,2.817),p(.155,2.829),p(.401,2.98),p(.401,3.313),22),.023,m,13)
        t(curve(p(.028,3.245),p(.142,3.242),p(.275,3.163),p(.401,3.285),17),.014,m,12)
        t([p(.167+.108*cos(v),3.074+.098*sin(v)) for v in np.arange(32)*tau/32],.0116,m,9,True)
        R(p(.04,3.063),p(.074,3.063),.015,m)
        R(p(.233,3.015),p(.301,2.978),.014,m)
        head(p(.401,3.318),.864)
    head(Vector((0,0,3.624)),1.)
    obj=K.end('铸件与玻璃');mark(obj,'Lane/37','axisN')
    glass=matbank[w];node=glass.node_tree.nodes.get('Principled BSDF');node.inputs['Emission Color'].default_value=(1.,.704,.408,1.)
    drive(node.inputs['Emission Strength'],'default_value',4.76,2.81)
    area=bpy.data.lights.new('逸仙路 · 灯下暖光','SPOT');area.color=(1.,.785,.542);area.spot_size=2.41;area.spot_blend=.78;area.shadow_soft_size=.363
    drive(area,'energy',81.,43.)
    light=bpy.data.objects.new('逸仙路 · 多头灯照明',area);col.objects.link(light);light.location=(x,y,z+3.273);mark(light,'Lane/bank','axisN')
    keep10('路灯',dict(mesh=obj.name,foot=[x,y,z],hide=previous,lamp=light.name,shade=glass.name,source='axisN',heads=4))
def streets(s):
    # Read the long axis of the actual east walk in metres. Overlay running bond on the face only.
    use=[];glass=[]
    A=np.array([.182,.9833,0]);A/=np.linalg.norm(A);B=np.array([A[1],-A[0],0.])
    for m in bpy.data.materials:
        if not m.node_tree or not m.name.startswith(('东道 · 暖褐主路','东道 · 深灰铺带')):continue
        g=m.node_tree;b=next(t for t in g.nodes if t.type=='BSDF_PRINCIPLED'and t.outputs[0].is_linked)
        op=Ops(g,-1804,-2201);p=op.n('ShaderNodeNewGeometry');v=p.outputs['Position']
        sep=op.n('ShaderNodeCombineXYZ');op.l(op.v('DOT_PRODUCT',v,B),sep.inputs[0]);op.l(op.v('DOT_PRODUCT',v,A),sep.inputs[1])
        tile=op.n('ShaderNodeTexBrick','沿路铺砖 · 实物尺寸推定');tile.offset=.5;tile.offset_frequency=2
        op.l(sep.outputs[0],tile.inputs['Vector'])
        for name,y in [('Scale',1.),('Brick Width',.251),('Row Height',.127),('Mortar Size',.00316),('Mortar Smooth',.0019),('Color1',(.733,.727,.703,1)),('Color2',(1.138,1.098,1.111,1)),('Mortar',(.391,.387,.352,1))]:tile.inputs[name].default_value=y
        op.l(op.mix(prior(b.inputs[0]),tile.outputs[0],.862,'MULTIPLY'),b.inputs[0])
        op.l(op.bump(prior(b.inputs['Normal']),op.sub(1.,tile.outputs['Fac']),.0027,.42),b.inputs['Normal'])
        use.append(m.name)
    for ob in s.objects:
        n=pid(ob)
        if ob.type!='MESH' or n!=81 or not key(ob).startswith('north-') or 'sign'not in ob.get('role',''):continue
        for j,m in enumerate(list(ob.data.materials)):
            if not m or 'indigo'in m.name:continue
            ink='ink'in m.name
            if not ink and 'stone'not in m.name and 'brushed'not in m.name:continue
            cp=m.copy();cp.name='R1910 · 501 牌面 '+('深色刻字'if ink else'暖灰石牌')
            b=next(t for t in cp.node_tree.nodes if t.type=='BSDF_PRINCIPLED'and t.outputs[0].is_linked)
            op=Ops(cp.node_tree,-874,-3182)
            op.l(op.mix(prior(b.inputs[0]),(.009,.012,.011)if ink else(.727,.702,.587),.913 if ink else .812),b.inputs[0])
            for param,v in [('Metallic',.223 if ink else .113),('Roughness',.567 if ink else .472)]:op.l(op.add(op.mul(prior(b.inputs[param]),.179),.821*v),b.inputs[param])
            ob.data.materials[j]=cp;glass.append([ob.name,j,cp.name])
    keep10('砖路与牌面',dict(road=use,plates=glass))
def patina(s):
    seen=set();touched=[]
    for ob in s.objects:
        if ob.type!='MESH'or pid(ob)not in (91,81,124,89,115,80):continue
        for m in ob.data.materials:
            if not m or m in seen or m.get('r198_layer')not in ('clay','stone','mortar')or not m.node_tree:continue
            seen.add(m);g=m.node_tree
            for b in list(g.nodes):
                if b.type!='BSDF_PRINCIPLED' or not b.outputs[0].is_linked:continue
                op=Ops(g,-2475,-4350);p=op.n('ShaderNodeNewGeometry').outputs['Position'];sep=op.n('ShaderNodeSeparateXYZ');op.l(p,sep.inputs[0])
                base=op.n('ShaderNodeAttribute');base.attribute_type='OBJECT';base.attribute_name='r199_skirting'
                h=op.sub(sep.outputs[2],base.outputs['Fac'])
                stain=op.noise(op.v('MULTIPLY',p,(1.,1.,.36)),5.6,3.82);pock=op.noise(p,66.,2.34);wet=op.noise(p,1.26,4.78)
                a=op.lim(op.add(h,op.mul(op.sub(wet,.56),1.15)),.219,1.227,1.,0.,True)
                a=op.mul(a,op.lim(h,-.377,.025,0.,1.,True))
                moss=op.lim(op.add(pock,op.mul(stain,.94)),.948,1.361,0.,.85,True)
                dirt=op.mul(a,moss)
                fade=op.lim(op.add(wet,op.mul(pock,.64)),1.007,1.25,0.,.286)
                colour=op.mix(prior(b.inputs[0]),(.516,.401,.266),fade)
                colour=op.mix(colour,(.245,.315,.187),dirt,'MULTIPLY')
                # Weathered mortar catches a little more light below north-facing shutters.
                if m.name.startswith('R194 · 91 · brick'):
                    for node in g.nodes:
                        if node.type=='TEX_BRICK':
                            node.inputs['Mortar'].default_value=(.529,.443,.35,1);node.inputs['Mortar Size'].default_value=.00439
                op.l(colour,b.inputs[0]);op.l(op.bump(prior(b.inputs['Normal']),dirt,.00185,.36),b.inputs['Normal']);touched.append(m.name)
    keep10('饰面变化',dict(materials=touched))
def run(s,h):
    c=bpy.data.collections.new('R19.10 · 逸仙路口');s.collection.children.link(c)
    lamp(s,h,c);streets(s);patina(s);note('lane finished')
