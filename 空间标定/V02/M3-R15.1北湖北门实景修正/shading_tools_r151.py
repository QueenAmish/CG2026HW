"""Small shader operations and material slot scope for the R15.1 ground overlay."""
import bpy

from project_r151 import HALL, PLAZA

DECK={PLAZA, "R15/NORTH/R07-PAVING-UNITS"}
GROUND={"R15/CONTEXT/GROUND","R15/ROAD/NATIVE-GROUND","SITE-graded-surface"}
CITY={"R15/CITY/GROUND/city_ground","R15/CITY/GROUND/registered_context",
      "R15/CITY/GROUND/withheld_planting","R15/CITY/GROUND/edge_paving"}


def val(tree,socket,value):
    if isinstance(value,bpy.types.NodeSocket):
        tree.links.new(value,socket)
    else:
        socket.default_value=value


def new(tree,kind,values):
    n=tree.nodes.new(kind)
    for name,data in values.items():
        val(tree,n.inputs[name],data)
    return n


def vector_scale(tree,vector,scale):
    node=new(tree,"ShaderNodeVectorMath",{})
    node.operation="MULTIPLY"
    val(tree,node.inputs[0],vector)
    val(tree,node.inputs[1],scale)
    return node.outputs[0]


def masked_preserve(original, paint):
    """Blend only the mapped planting cells into the original soft/civic material."""
    material=original.copy()
    material.name="R15.1 · "+original.name+" · 局部花植"
    tree=material.node_tree
    leaf=next(n for n in tree.nodes if n.type=="OUTPUT_MATERIAL" and n.is_active_output)
    old=leaf.inputs["Surface"].links[0].from_socket
    # Share one master procedural shader and use just the green/soil mask to switch.
    shared=paint.node_tree.nodes.get("R151_GROUND_MASK").image
    group=bpy.data.node_groups.get("R15.1 花植表面")
    if group is None:
        group=bpy.data.node_groups.new("R15.1 花植表面","ShaderNodeTree")
        group.interface.new_socket(name="Surface",in_out="OUTPUT",socket_type="NodeSocketShader")
        group.interface.new_socket(name="Weight",in_out="OUTPUT",socket_type="NodeSocketFloat")
        fill_group(group)
    n=tree.nodes.new("ShaderNodeGroup")
    n.node_tree=group
    swap=new(tree,"ShaderNodeMixShader",{0:n.outputs["Weight"],1:old,2:n.outputs["Surface"]})
    tree.links.new(swap.outputs[0],leaf.inputs["Surface"])
    material["r151_mask_source"]=shared.name
    return material


def fill_group(group):
    # Recreate the simple mask and shared color directly, keeping the original soft layers intact.
    from surface_r151 import mask_inputs, noise, mix, bump, bsdf, opacity_mix
    p=group.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    lawn,soil,_=mask_inputs(group,p)
    field=group.nodes.new("ShaderNodeGroup")
    field.node_tree=bpy.data.materials["松园 · 湖畔草坡"].node_tree.nodes["R13_SHARED_SWATCH"].node_tree
    n=noise(group,p,17.5,3.)
    lo=field.outputs[3]
    amount=new(group,"ShaderNodeMath",{})
    amount.operation="MAXIMUM"
    val(group,amount.inputs[0],lawn)
    val(group,amount.inputs[1],soil)
    relief=bump(group,n,.31,.017)
    grass=bsdf(group,field.outputs[2],.92,relief)
    dark=bsdf(group,mix(group,n,lo,(.105,.089,.053,1.)),.88,relief)
    coloured=opacity_mix(group,soil,grass,dark)
    out=group.nodes.new("NodeGroupOutput")
    group.links.new(coloured,out.inputs["Surface"])
    group.links.new(amount.outputs[0],out.inputs["Weight"])


def attach_shared_ground(scene, make):
    hall=make("学人馆前庭细粒铺面与花床",True)
    plaza=make("牌坊分区石铺面与花植覆盖",False)
    copies={}
    updates=[]
    for o in scene.objects:
        if o.type!="MESH" or o.hide_render or not o.material_slots:
            continue
        key=o.get("component_id","")
        if key!=HALL and key not in DECK|GROUND|CITY:
            continue
        new_slots=[]
        for i,slot in enumerate(o.material_slots):
            m=slot.material
            soft=m and ("湖畔草坡" in m.name or m.name=="ground.001")
            if key==HALL:
                result=hall
            elif key in DECK:
                result=plaza
            elif m is not None and (key in CITY or soft):
                if m.name not in copies:
                    copies[m.name]=masked_preserve(m,plaza)
                result=copies[m.name]
            else:
                continue
            # Object-level override keeps all adjacent components sharing this mesh intact.
            slot.link="OBJECT"
            slot.material=result
            new_slots.append(i)
        if new_slots:
            o["r151_surface_pbr"]="registered shade, lawn and hardscape masks"
            updates.append({"name":o.name,"component_id":key,"slots":new_slots})
    return updates
