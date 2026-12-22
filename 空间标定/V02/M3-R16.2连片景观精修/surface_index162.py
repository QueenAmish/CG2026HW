"""Read the actual instanced leaf and terrain shaders and uncluttered culling ranges."""
from pathlib import Path
import sys,bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
from capture162 import role
def summary(m):
    if not m or not m.use_nodes:return {}
    nodes=m.node_tree.nodes
    return {"name":m.name,"nodes":len(nodes),"principled":sum(n.type=="BSDF_PRINCIPLED" for n in nodes),"groups":[n.node_tree.name for n in nodes if n.type=="GROUP"],
            "attrs":[n.attribute_name for n in nodes if n.type=="ATTRIBUTE"],"link":[(i.from_node.type,i.to_node.type) for i in m.node_tree.links if i.to_node.type=="OUTPUT_MATERIAL"]}
bpy.ops.wm.open_mainfile(filepath=str(BASE),load_ui=False,use_scripts=False)
s=bpy.context.scene
materials={}
for o in bpy.data.objects:
    if o.type!="MESH":continue
    if role(o) or "leaf_tone" in o.data.attributes or "blade_colour" in o.data.attributes or any(v in o.name for v in ("palm","棕榈","叶柄","羽状","树冠")):
        for slot in o.material_slots:
            if slot.material:materials[slot.material.name]=summary(slot.material)
lights=[{"name":o.name,"power":o.data.energy,"euler":list(o.rotation_euler),"color":list(o.data.color),"angle":o.data.angle} for o in s.objects if o.type=="LIGHT" and o.data.type=="SUN"]
world=s.world.node_tree
drivers=[(fc.data_path,fc.driver.expression) for fc in world.animation_data.drivers] if world.animation_data else []
cameras={o.name:{"mat":[*sum([list(v) for v in o.matrix_world],[])],"lens":o.data.lens,"angles":list(o.rotation_euler)}for o in s.objects if o.type=="CAMERA"}
write(WORK/"日照与着色器回读.json",{"mats":materials,"sun":lights,"lights":{k:s[k] for k in s.keys() if k.startswith('照明') and isinstance(s[k],(int,float))},
    "world":[[n.name,n.type,n.label]for n in world.nodes],"world_drivers":drivers,"cameras":cameras})
print(len(materials),lights,drivers,flush=True)
