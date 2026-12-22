"""Extracted project helpers. See 同源工具.json for the originating file and checksum."""
import bpy

def material_wood():
    label = "R14 · 369 南阶低篱木枝"
    found = bpy.data.materials.get(label)
    if found is not None:
        return found
    found = bpy.data.materials.new(label)
    found.diffuse_color=(.102,.071,.041,1)
    found.use_nodes=True
    ns=found.node_tree.nodes
    principled=ns.get("Principled BSDF")
    principled.inputs["Base Color"].default_value=found.diffuse_color
    principled.inputs["Roughness"].default_value=.76
    return found

def group_tree(key,plants):
    g = bpy.data.node_groups.new(f"R14 · 369 南阶低篱 · {key}","GeometryNodeTree")
    g.interface.new_socket(name="Geometry",in_out="INPUT",socket_type="NodeSocketGeometry")
    g.interface.new_socket(name="Geometry",in_out="OUTPUT",socket_type="NodeSocketGeometry")
    n,l=g.nodes,g.links.new
    start,end,inst=n.new("NodeGroupInput"),n.new("NodeGroupOutput"),n.new("GeometryNodeInstanceOnPoints")
    coll=n.new("GeometryNodeCollectionInfo")
    coll.inputs["Collection"].default_value=plants
    coll.inputs["Separate Children"].default_value=True
    coll.inputs["Reset Children"].default_value=True
    inst.inputs["Pick Instance"].default_value=True
    start.location=(-580,260);end.location=(210,260)
    coll.location=(-580,65);inst.location=(-30,260)
    l(start.outputs["Geometry"],inst.inputs["Points"])
    l(coll.outputs["Instances"],inst.inputs["Instance"])
    for i,(name,data_type,port) in enumerate((
            ("shoot_variant","INT","Instance Index"),
            ("shoot_scale","FLOAT_VECTOR","Scale"),
            ("shoot_angles","FLOAT_VECTOR","Rotation"))):
        field=n.new("GeometryNodeInputNamedAttribute")
        field.data_type=data_type
        field.inputs["Name"].default_value=name
        field.location=(-580,-140-i*145)
        result=field.outputs["Attribute"]
        if port=="Rotation":
            rotation=n.new("FunctionNodeEulerToRotation")
            rotation.location=(-310,-430)
            l(result,rotation.inputs[0])
            result=rotation.outputs[0]
        l(result,inst.inputs[port])
    l(inst.outputs["Instances"],end.inputs["Geometry"])
    return g
