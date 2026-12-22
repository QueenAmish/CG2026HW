import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from soil21 import *
bpy.ops.wm.read_factory_settings(use_empty=True)
ims,low,size=packed()
zone=vegetation(ims,low,size)
group=soil(zone)
m=[blade(zone,i)for i in range(9)]
print(len(group.nodes),len(zone.nodes))
g=bpy.data.node_groups.new('gn','GeometryNodeTree')
n=g.nodes.new('FunctionNodeRandomValue');n.data_type='FLOAT'
print([(i,x.type,x.is_unavailable)for i,x in enumerate(n.inputs)],[(i,x.type,x.is_unavailable)for i,x in enumerate(n.outputs)])
