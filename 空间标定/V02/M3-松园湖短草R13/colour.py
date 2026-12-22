"""One world-XY colour field for living blades, cut thatch and the visible lawn underneath."""
import bpy
from mathutils import Vector

TITLE="R13 · 草叶与草底共用的色场"
TINT="草坪 · 01 叶色"
AGING="草坪 · 02 枯黄比例"
LIGHT="草坪 · 03 草面明度"
LIVE=(.157,.249,.045)
DEFAULT=.151


def node(tree,kind,title,x,y):
    n=tree.nodes.new(kind);n.label=title;n.location=(x,y)
    return n


def driver(socket,sc,name,index=-1):
    curve=socket.driver_add("default_value",index) if index>=0 else socket.driver_add("default_value")
    d=curve.driver;d.type='SCRIPTED'
    v=d.variables.new();v.name="q";v.type="SINGLE_PROP"
    v.targets[0].id_type='SCENE';v.targets[0].id=sc
    v.targets[0].data_path=f'["{name}"]'+(f"[{index}]" if index>=0 else "")
    d.expression='q'
    if not d.is_simple_expression:raise ValueError("草色控制必须允许关闭自动脚本")
    return curve.data_path


def scalar(tree,op,title,a,b,x,y,clamp=False,third=None):
    n=node(tree,"ShaderNodeMath",title,x,y);n.operation=op;n.use_clamp=clamp
    for j,v in enumerate((a,b,third)):
        if v is None:continue
        if isinstance(v,(float,int)):n.inputs[j].default_value=float(v)
        else:tree.links.new(v,n.inputs[j])
    return n.outputs[0]


def multiply(tree,base,level,x,y,label):
    n=node(tree,"ShaderNodeVectorMath",label,x,y);n.operation='SCALE'
    tree.links.new(base,n.inputs[0])
    if isinstance(level,(float,int)): n.inputs["Scale"].default_value=level
    else:tree.links.new(level,n.inputs["Scale"])
    return n.outputs[0]


def blend(tree,a,b,f,x,y,label):
    n=node(tree,'ShaderNodeMixRGB',label,x,y)
    for i,v in enumerate((f,a,b)):
        if isinstance(v,(tuple,float,int)):n.inputs[i].default_value=v
        else:tree.links.new(v,n.inputs[i])
    return n.outputs[0]


def make_field(sc):
    sc[TINT]=list(LIVE)
    sc.id_properties_ui(TINT).update(subtype='COLOR',min=0.,max=1.,default=list(LIVE),
       description="联动活叶、陈叶与草底。湿岸泥土、路面和独立阔叶不随动。")
    sc[AGING]=DEFAULT
    sc.id_properties_ui(AGING).update(min=0.,max=1.,default=DEFAULT,description="从青绿到晚季草黄，叶层与草坪基色同时改变。")
    sc[LIGHT]=1.
    sc.id_properties_ui(LIGHT).update(min=.48,max=1.65,default=1.,description="同一片草叶与根层的共同明度系数。")
    graph=bpy.data.node_groups.new(TITLE,'ShaderNodeTree')
    for label in ("常态叶色","陈叶","根层草毡","阴地草毡"):
        graph.interface.new_socket(name=label,in_out='OUTPUT',socket_type='NodeSocketColor')
    o=node(graph,"NodeGroupOutput","四种材料响应",1080,190)
    swatch=node(graph,'ShaderNodeRGB','场景 · 活草色',-480,440)
    swatch.name='草色';swatch.outputs[0].default_value=(*LIVE,1.)
    fade=node(graph,'ShaderNodeValue','场景 · 枯黄比例',-872,-138)
    fade.name="枯黄比例";fade.outputs[0].default_value=DEFAULT
    value=node(graph,'ShaderNodeValue','场景 · 明度',-199,-259)
    value.name="明度";value.outputs[0].default_value=1.
    paths=[driver(swatch.outputs[0],sc,TINT,i) for i in range(3)]
    paths.extend((driver(fade.outputs[0],sc,AGING),driver(value.outputs[0],sc,LIGHT)))
    geometry=node(graph,"ShaderNodeNewGeometry","表面真实世界位置",-1710,200)
    xy=node(graph,"ShaderNodeVectorMath","保持各高度同色 · 只读 XY",-1475,209)
    xy.operation="MULTIPLY";xy.inputs[1].default_value=(1.,1.,0.)
    graph.links.new(geometry.outputs["Position"],xy.inputs[0])
    noises=[]
    for j,(freq,label) in enumerate(((.42,"成片湿干变化"),(3.68,"局部剪草与树荫"),(39.,"细叶斑驳"))):
        n=node(graph,"ShaderNodeTexNoise",label,-1250,480-j*350)
        n.inputs["Scale"].default_value=freq
        n.inputs["Detail"].default_value=2.7 if j<2 else 1.6
        n.inputs["Roughness"].default_value=.61
        graph.links.new(xy.outputs[0],n.inputs["Vector"])
        noises.append(n.outputs[0])
    macro=scalar(graph,'MULTIPLY_ADD','干湿倾向',noises[0],.85,-988,375,third=-.425)
    med=scalar(graph,'MULTIPLY_ADD','散斑',noises[1],.37,-998,143,third=macro)
    detail=scalar(graph,'MULTIPLY_ADD','叶幅级扰动',noises[2],.16,-982,-371,third=-.265)
    wet=scalar(graph,'ADD','随地变化的草龄',med,detail,-742,207)
    age=scalar(graph,'ADD','共享草色权重',wet,fade.outputs[0],-536,135,True)
    warm=(.366,.266,.081,1)
    live=blend(graph,swatch.outputs[0],warm,age,-211,358,"青绿 · 赭黄")
    lit=scalar(graph,'MULTIPLY_ADD','局地明暗',noises[1],.435,-391,-41,third=.7825)
    lit=scalar(graph,'MULTIPLY','共同亮度',lit,value.outputs[0],-69,-74)
    leaf=multiply(graph,live,lit,111,210,'阳光区草叶')
    aged=blend(graph,leaf,(.32,.238,.096,1.),.57,351,309,"伏地陈叶")
    root=blend(graph,leaf,(.083,.055,.026,1.),.155,375,78,"草根与细茎基调")
    shade=blend(graph,leaf,(.061,.041,.019,1.),.294,374,-146,"林下腐殖质")
    voices=[leaf,aged,multiply(graph,root,.715,659,45,"根部收暗"),
            multiply(graph,shade,.593,669,-162,"树下加深")]
    for j,wire in enumerate(voices):graph.links.new(wire,o.inputs[j])
    return graph,paths


def apply(sc):
    ng,paths=make_field(sc)
    bound=[]
    for i,title in enumerate(("R13 · 日晒草叶","R13 · 背阴草叶","R13 · 陈叶与茎鞘",
                             "松园 · 湖畔草坡","松园 · 林下落叶土")):
        mat=bpy.data.materials[title]
        nt=mat.node_tree
        bs=next(n for n in nt.nodes if n.type=="BSDF_PRINCIPLED")
        target=bs.inputs["Base Color"]
        source=target.links[0].from_socket
        group=node(nt,"ShaderNodeGroup","全片共享色调 · 世界 XY",-940,836)
        group.node_tree=ng
        group.name="R13_SHARED_SWATCH"
        if i<3:
            attr=next(n for n in nt.nodes if n.type=="ATTRIBUTE" and n.attribute_name=="blade_colour")
            intensity=scalar(nt,"MULTIPLY_ADD","叶根至剪口明度",attr.outputs["Fac"],1.14,-611,622,third=.383)
            if i==1:intensity=scalar(nt,'MULTIPLY','阴叶深度',intensity,.801,-390,622)
            colour=multiply(nt,group.outputs[1 if i==2 else 0],intensity,-192,699,"独立叶片浓淡")
            # Preserve a small contribution from each blade's independent grain.
            colour=blend(nt,colour,source,.11,36,592,"自然色差")
            back=next(n for n in nt.nodes if n.type=="BSDF_TRANSLUCENT")
            nt.links.new(colour,back.inputs['Color'])
        else:
            # The former terrain is only a luminance modulation. No old green remains in its hue.
            mono=node(nt,"ShaderNodeRGBToBW","保留旧地面的亮暗细节",-695,480)
            nt.links.new(source,mono.inputs[0])
            variation=scalar(nt,"MULTIPLY_ADD","低幅土层差异",mono.outputs[0],1.08,-454,562,third=.876)
            colour=multiply(nt,group.outputs[i-1],variation,-109,699,"与生长层同一色场")
        nt.links.new(colour,target)
        mat["r13_palette"]=TITLE
        mat["r13_mixture"]="shared world-XY / responsive to seasonal tint"
        bound.append(title)
    sc.update_tag();sc.frame_set(1);bpy.context.view_layer.update()
    return {"materials":bound,"name":TITLE,"controls":[TINT,AGING,LIGHT],"paths":paths,"leaf_default":list(LIVE),"aging_default":DEFAULT}
