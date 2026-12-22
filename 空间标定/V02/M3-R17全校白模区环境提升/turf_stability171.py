"""Compare geometry evaluation tactics on the same signed geometry; never animate a camera to produce output."""
import sys,bpy,time,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sward171 import *
from views17 import steps as raw_views
from eyes171 import field
def steps():return field(raw_views())
def experiment(flavour):
    bpy.ops.wm.open_mainfile(filepath=str(TEMP/'草皮地被测量.blend'),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    o=next(x for x in s.objects if x.get('component_id')==PREFIX+'DISPERSION')
    g=o.modifiers[0].node_group
    cut=next((q for q in g.nodes if q.bl_idname=='GeometryNodeDeleteGeometry'),None)
    if flavour=='keep':
        print([r.identifier for r in cut.bl_rna.properties['mode'].enum_items])
        cut.mode='ONLY_FACE'
    if flavour=='full' and cut is not None:
        src=cut.inputs[0].links[0].from_socket
        for n in list(g.nodes):
            if n.bl_idname=='GeometryNodeDistributePointsOnFaces':
                g.links.new(src,n.inputs[0])
    s.view_layers[0].update()
    summary={}
    for k in ['E07','W01','L02','H04','C01']:
        origin=Vector(steps()[k]['eye'])
        def get(delta):
            s.camera.location=origin+Vector((delta,0.,0.));s.view_layers[0].update()
            points=[]
            for a in bpy.context.evaluated_depsgraph_get().object_instances:
                if a.is_instance and a.parent and a.parent.original==o and (a.matrix_world.translation-origin).length<5.5:
                    axis=a.matrix_world.to_quaternion()
                    points.append((a.object.original.name,tuple(round(t,5)for t in a.matrix_world.translation),tuple(round(t,4)for t in axis)))
            return set(points)
        start=time.monotonic();P=get(0.);Q=get(.12);R=get(1.1)
        assert len(P)>0
        summary[k]={'pos':len(P),'change_12cm':len(P^Q),'change_110cm':len(P^R),'seconds':round(time.monotonic()-start,2)}
        print(flavour,k,summary[k],mem(),flush=True)
    write(TEMP/('草地小幅视角差异_'+flavour+'.json'),summary)
if __name__=='__main__':
    experiment(sys.argv[-1])
