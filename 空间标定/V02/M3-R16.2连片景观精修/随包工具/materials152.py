"""Extracted project helpers. See 同源工具.json for the originating file and checksum."""
import bpy

def create(tree,kind,label=""):
    node=tree.nodes.new(kind)
    if label: node.label=label
    return node

def assign(tree,socket,value):
    if isinstance(value,bpy.types.NodeSocket):
        tree.links.new(value,socket)
    else:
        socket.default_value=value

def mix(tree,fac,a,b,mode="MIX"):
    m=create(tree,"ShaderNodeMixRGB")
    m.blend_type=mode
    for i,v in enumerate((fac,a,b)):
        assign(tree,m.inputs[i],v)
    return m.outputs["Color"]

def bsdf(tree,color,rough,normal=None):
    node=create(tree,"ShaderNodeBsdfPrincipled")
    for name,value in (("Base Color",color),("Roughness",rough),("Normal",normal)):
        if value is not None: assign(tree,node.inputs[name],value)
    node.inputs["Specular IOR Level"].default_value=.29
    return node

def noise(tree,p,scale,detail=3):
    n=create(tree,"ShaderNodeTexNoise")
    assign(tree,n.inputs["Vector"],p)
    n.inputs["Scale"].default_value=scale
    n.inputs["Detail"].default_value=detail
    n.inputs["Roughness"].default_value=.64
    return n.outputs["Fac"]

def mathnode(tree,op,a,b=None,c=None):
    node=create(tree,"ShaderNodeMath")
    node.operation=op
    for socket,value in zip(node.inputs,(a,b,c)):
        if value is not None: assign(tree,socket,value)
    return node.outputs[0]

def vector(tree,op,a,b=None):
    node=create(tree,"ShaderNodeVectorMath")
    node.operation=op
    assign(tree,node.inputs[0],a)
    if b is not None:
        assign(tree,node.inputs["Scale"] if op=="SCALE" else node.inputs[1],b)
    return node.outputs["Value" if op in ("DOT_PRODUCT","DISTANCE","LENGTH") else "Vector"]
