"""Consolidate the independently accepted street/trees/garden corrections into a single environment."""
from pathlib import Path
import sys,bpy,numpy as np,time,gc,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from metrics17 import mem
from ground17 import pull
sys.path[:0]=[str(p)for p in [ROOT/'园林/乔木实景质感',ROOT/'建筑/岭南堂环境接回',ROOT/'道路/校道实景层次']]
import tree_quality171 as trees,lingnan171 as ln,road_detail171 as roads
import world171,sports17,edition171,north_landmarks_r17
LAND=TEMP/'联合景观.blend'
EXTRA=[('运动场',sports17.review),('岭南堂与超泉',ln.review),('四道细部',roads.review),('乔木复核',trees.review)]
def fountain(s):
    # The parent scene is linked into 9 entry points, so drive the relevant visibility
    # switches from the ACTUAL active scene rather than another scene ID in a library.
    for x in list(s.objects):
        if not x.get('component_id','').startswith(ln.PREFIX)or not x.animation_data:continue
        for f in x.animation_data.drivers:
            for v in f.driver.variables:
                if v.type!='SINGLE_PROP':continue
                key=v.targets[0].data_path
                if '超泉' not in key:continue
                v.type='CONTEXT_PROP';t=v.targets[0];t.context_property='ACTIVE_SCENE';t.data_path=key
                t.use_fallback_value=True;t.fallback_value=1. if '显示静水' in key else 0.
def ready(s):
    s[ln.WATER_PROP]=True;s[ln.JETS_PROP]=False
    s.id_properties_ui(ln.WATER_PROP).update(description='超泉静水属于原场景显示值，实际水位未知')
    s.id_properties_ui(ln.JETS_PROP).update(description='喷泉水柱只合成演示，日常默认为关闭')
MASK='r171_lnt_floor_omit'
NATIVE='R17.1 岭南堂 · 保留地被原行号'
def exclude(obj,ids):
    assert obj.type=='MESH' and not obj.data.polygons
    a=obj.data.attributes.new(MASK,'BOOLEAN','POINT')
    flags=np.zeros(len(obj.data.vertices),bool);flags[ids]=True
    a.data.foreach_set('value',flags)
    g=bpy.data.node_groups.get(NATIVE)
    if g is None:
        g=bpy.data.node_groups.new(NATIVE,'GeometryNodeTree')
        for direc in ('INPUT','OUTPUT'):g.interface.new_socket(name='Geometry',in_out=direc,socket_type='NodeSocketGeometry')
        src=g.nodes.new('NodeGroupInput');finish=g.nodes.new('NodeGroupOutput')
        n=g.nodes.new('GeometryNodeDeleteGeometry');n.domain='POINT'
        fl=g.nodes.new('GeometryNodeInputNamedAttribute');fl.data_type='BOOLEAN';fl.inputs['Name'].default_value=MASK
        g.links.new(src.outputs[0],n.inputs[0]);g.links.new(fl.outputs[0],n.inputs[1]);g.links.new(n.outputs[0],finish.inputs[0])
        src.location=(-365.,80.);fl.location=(-365.,-122.);n.location=(-104.,90.);finish.location=(115.,90.)
    mod=obj.modifiers.new('岭南堂现有硬铺及池沿','NODES');mod.node_group=g;obj.modifiers.move(len(obj.modifiers)-1,0)
def install_lingnan(scene):
    # The small isolated phase removed vertices. On the combined map these share an index
    # namespace with the lake and arena tests. Evaluate the original operation on local copies
    # and encode the identical exclusion by stable source index on the assembled carriers.
    original_reset=ln.reset_roots
    def retain_indices(s,controls,ground,paving):
        originals={}
        for key,val in controls.items():
            if val['role']!='ground_point_instances':continue
            ob=s.objects[key];src=ob.data
            ob.data=src.copy()
            keying=ob.data.attributes.new('r171_presplice','INT','POINT')
            keying.data.foreach_set('value',np.arange(len(src.vertices),dtype='i'))
            originals[key]=src
        result=original_reset(s,controls,ground,paving)
        packet={}
        for key,source in originals.items():
            obj=s.objects[key];tested=obj.data
            stable=pull(tested.attributes['r171_presplice'].data,'value','i')
            assert len(set(stable))==len(stable) and stable.min()>=0 and stable.max()<len(source.vertices)
            accepted=pull(tested.vertices,'co','f',3)
            obj.data=source;updated=pull(source.vertices,'co','f',3)
            assert np.array_equal(updated[stable,:2],accepted[:,:2])
            updated[stable]=accepted
            obj.data.vertices.foreach_set('co',updated.ravel());obj.data.update()
            hidden=np.setdiff1d(np.arange(len(updated)),stable)
            if len(hidden):exclude(obj,hidden)
            packet[key]=dict(before=len(updated),after=len(stable),excluded=hidden)
        write(VER/'岭南与松园共用点索引.json',packet)
        return result
    ln.reset_roots=retain_indices
    try:return ln.apply(scene)
    finally:ln.reset_roots=original_reset
def check_mask(scene):
    rows=read(VER/'岭南与松园共用点索引.json')
    failures=[];hidden=0
    for name,info in rows.items():
        obj=scene.objects.get(name)
        if not obj or len(obj.data.vertices)!=info['before']:failures.append([name,'count']);continue
        if not info['excluded']:continue
        if not north_landmarks_r17.mask_before_instances(obj,NATIVE):failures.append([name,'modifier chain'])
        real=np.flatnonzero(pull(obj.data.attributes[MASK].data,'value',bool))
        if not np.array_equal(real,info['excluded']):failures.append([name,'ids'])
        hidden+=len(real)
    return dict(passed=not failures and hidden>0,hidden=int(hidden),errors=failures)
EXTRA.append(('岭南与松园点身份',check_mask))
def assemble():
    proof=read(edition171.ENV_LOG)
    assert proof['passed'] and digest(edition171.ENV_R1)==proof['sha256']
    bpy.ops.wm.open_mainfile(filepath=str(edition171.ENV_R1),load_ui=False,use_scripts=False)
    s=bpy.context.scene;world171.work(s)
    notes={'source':proof['sha256']}
    for tag,func in [('岭南堂',install_lingnan),('校道',roads.apply),('冠层',trees.apply)]:
        world171.apply_and_record(s,tag,func,notes)
    ready(s);fountain(s)
    s.name='R17.1 校园共用环境 · 乔木与校道'
    bpy.context.preferences.filepaths.save_version=0
    s['r171_root_binding']='current surface'
    bpy.data.orphans_purge(do_recursive=True);world171.work(s)
    write(VER/'公共环境合并记录.json',notes)
    bpy.ops.wm.save_as_mainfile(filepath=str(LAND),compress=True)
def validate():
    info=world171.reopen(LAND,'联合景观',EXTRA)
    print('check',info['passed'],str(info['route_amenities'])[:294],flush=True)
    assert info['passed']
if __name__=='__main__':
    if 'verify'not in sys.argv:assemble()
    validate()
