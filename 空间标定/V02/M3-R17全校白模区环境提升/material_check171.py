"""Replace the two active physically unshaded fallback paths found by traversing every terrain shader."""
from pathlib import Path
import sys,bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
import surface171 as scene_finish,shader_walk171
from surface171 import e
from north_io17 import get_xyz
from ground17 import pull
sys.path.insert(0,str(ROOT/'道路/同舟轩复核运动面'))
import finish371
TAG='R17/WEST/000102/PORTAL/LINER/'
STAMP='r171_real_portal_response'
LOG=VER/'同舟轩与西门底色调整.json'
def fixtures(s):return [o for o in s.objects if cid(o).startswith(TAG) and not o.hide_render]
def signature(ob):
    import hashlib
    return hashlib.sha256(get_xyz(ob).tobytes()+pull(ob.data.loops,'vertex_index','i').tobytes()).hexdigest()
def install(ob):
    mat=ob.material_slots[0].material
    if mat.get(STAMP):return
    assert mat.name.startswith('R17 · 门洞暖灰混凝土显示边壁')
    m=mat.copy();m.name='西门科技园 · 入地口 · 挡墙露面 '+cid(ob).rsplit('/',1)[-1]
    m['r171_prior']=mat;m.use_nodes=True;t=m.node_tree;t.nodes.clear()
    xyz=get_xyz(ob);a=xyz[0]
    k=(xyz-xyz.mean(0))[:,:2]
    d=np.linalg.eigh(k.T@k)[1][:,1];angle=-float(np.arctan2(d[1],d[0]))
    world=e.pos(t)
    vec=e.create(t,'ShaderNodeVectorRotate','由现有挡墙的主长轴取向');vec.rotation_type='Z_AXIS'
    e.assign(t,vec.inputs[0],e.vector(t,'SUBTRACT',world,tuple(a)))
    vec.inputs['Angle'].default_value=angle
    rotated=e.create(t,'ShaderNodeSeparateXYZ');e.assign(t,rotated.inputs[0],vec.outputs[0])
    pair=e.create(t,'ShaderNodeCombineXYZ')
    e.assign(t,pair.inputs[0],e.rv(t,rotated.outputs[0],.525));e.assign(t,pair.inputs[1],e.rv(t,rotated.outputs[2],.525))
    def field(k):
        im=scene_finish.load_scan('concrete_wall_003',k)
        return scene_finish.sample(t,im,pair.outputs[0]).outputs[0]
    grey=e.create(t,'ShaderNodeRGBToBW','保留原暖灰方向');e.assign(t,grey.inputs[0],field('diff'))
    wet=e.noise(t,e.tint(t,world,(6,6,.31)),1.2,4.64)
    top=e.create(t,'ShaderNodeSeparateXYZ');e.assign(t,top.inputs[0],e.create(t,'ShaderNodeTexCoord').outputs['Generated'])
    tide=e.times(t,e.inv(t,e.fade(t,top.outputs[2],.004,.66)),e.fade(t,wet,.29,.771))
    intensity=e.rv(t,grey.outputs[0],.82,.35)
    marked=e.scale(t,(.372,.349,.316),e.times(t,intensity,e.rv(t,tide,-.42,1.)))
    stain=e.mix(t,e.rv(t,tide,.26),marked,(.085,.089,.073,1.))
    pore=e.create(t,'ShaderNodeBump','混凝土石粒与轻度冲刷');pore.inputs['Strength'].default_value=.328;pore.inputs['Distance'].default_value=.004
    e.assign(t,pore.inputs['Height'],e.plus(t,grey.outputs[0],e.rv(t,e.noise(t,world,129.,3.),.25)))
    bs=e.bsdf(t,stain,e.clamp(t,e.plus(t,e.rv(t,field('rough'),.46,.42),e.rv(t,tide,-.17))),pore.outputs[0])
    bs.inputs['Specular IOR Level'].default_value=.235
    e.assign(t,e.create(t,'ShaderNodeOutputMaterial').inputs[0],bs.outputs[0]);e.tidy(t)
    m[STAMP]=True;m['evidence_state']='inferred';m['source_record_id']='628 入口推定混凝土 / CC0 concrete_wall_003，现有门洞骨架不动'
    ob.material_slots[0].link='OBJECT';ob.material_slots[0].material=m
def apply(s):
    swaps=finish371.apply(s)
    assert swaps['passed'],swaps
    prev={cid(o):signature(o)for o in fixtures(s)}
    assert len(prev)==2
    for o in fixtures(s):install(o)
    assert prev=={cid(o):signature(o)for o in fixtures(s)}
    write(LOG,dict(walkway=swaps,sidewalls=prev,public_evidence='371 西向原照，沿道水洗石与两侧草土地分离。628 门洞为试显，灰面微纹来源为 CC0。'))
    return review(s)
def review(s):
    source=read(LOG)
    sidewalls=fixtures(s)
    ok={cid(o):signature(o)for o in sidewalls}==source['sidewalls'] and all(o.material_slots[0].material.get(STAMP)for o in sidewalls)
    local=finish371.review(s)
    survey=shader_walk171.survey(s)
    success=bool(ok and local['passed'] and survey['potential_count']==0)
    return dict(passed=success,sidewalls=ok,walkway=local,graph_probe=survey)
if __name__=='__main__':
    import field_final171
    source=SURF
    assert digest(source)==read(VER/'连续环境重开.json')['sha256']
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.view_layers[0].update()
    q=apply(s)
    print('nested',q['passed'],str(q['graph_probe'])[:464],flush=True)
    assert q['passed']
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(field_final171.OUT),compress=True)
