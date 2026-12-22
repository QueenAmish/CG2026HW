"""Low-amplitude shoot flexion. Rotation at the twig attachment, no translation of roots or trunks."""
from project162 import *
import bpy,math
from earth162 import create,assign,scalar,vector,times,rv,plus,tidy
from hashlib import sha256
PROP="R16.2 · 林风"
def apply(s):
    s[PROP]=.66;s.id_properties_ui(PROP).update(min=0.,max=1.,default=.66,description="只动真实叶丛的叶柄，不移动树干。0 为静风")
    banks={}
    n=0
    for o in list(s.objects):
        if o.type!='MESH' or o.hide_render or len(o.data.polygons) or "shoot_angles" not in o.data.attributes:continue
        k=key(o)
        if not (k.upper().endswith(("SHOOTS","LEAVES","CROWN")) or o.get('role')=='crown'):continue
        for mod in o.modifiers:
            if mod.type!='NODES' or not mod.node_group:continue
            base=mod.node_group
            if base.name not in banks:
                t=base.copy();t.name="R162 风 · "+base.name
                inst=next((m for m in t.nodes if m.type=='INSTANCE_ON_POINTS'),None)
                if not inst or not inst.inputs['Rotation'].is_linked:continue
                a=inst.inputs['Rotation'].links[0].from_node
                if a.type not in ('EULER_TO_ROTATION','ROTATION_TO_EULER') or not a.inputs[0].is_linked:
                    if a.bl_idname!='FunctionNodeEulerToRotation':continue
                if a.bl_idname!='FunctionNodeEulerToRotation':continue
                raw=a.inputs[0].links[0].from_socket
                control=create(t,"ShaderNodeValue",'轻风幅值')
                curve=control.outputs[0].driver_add('default_value')
                d=curve.driver;v=d.variables.new();v.name="wind";v.type="SINGLE_PROP"
                z=v.targets[0];z.id_type='SCENE';z.id=s;z.data_path=f'["{PROP}"]';d.expression="wind"
                tm=create(t,'GeometryNodeInputSceneTime').outputs['Seconds']
                p=create(t,"GeometryNodeInputPosition").outputs[0]
                stem=create(t,"GeometryNodeSelfObject");origin=create(t,"GeometryNodeObjectInfo")
                assign(t,origin.inputs[0],stem.outputs[0])
                # Field varies across the local crown and between the keyed tree instances.
                q=vector(t,'DOT_PRODUCT',p,(.818,-.47,.65))
                q2=vector(t,'DOT_PRODUCT',origin.outputs['Location'],(.119,-.194,.15))
                t0=plus(t,times(t,tm,1.829),q2)
                sway=scalar(t,'SINE',plus(t,t0,rv(t,q,1.089)))
                flutter=scalar(t,'SINE',plus(t,rv(t,t0,2.217),rv(t,q,4.919)))
                amp=times(t,control.outputs[0],plus(t,rv(t,sway,.046),rv(t,flutter,.017)))
                rv3=create(t,'ShaderNodeCombineXYZ');assign(t,rv3.inputs[0],amp)
                assign(t,rv3.inputs[1],times(t,rv(t,sway,.020),control.outputs[0]))
                assign(t,rv3.inputs[2],times(t,rv(t,flutter,-.016),control.outputs[0]))
                assign(t,a.inputs[0],vector(t,"ADD",raw,rv3.outputs[0]));tidy(t)
                banks[base.name]=t
            mod.node_group=banks[base.name];n+=1
    print("wind groups",len(banks),n,flush=True)
    return {"assemblies":n,"variants":len(banks),"source_groups":list(banks),"pivot":"shoot origin in the existing instancer","max_euler_component_rad_at_1":.063}
