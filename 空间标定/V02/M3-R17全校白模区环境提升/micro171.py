"""Near-ground transitions in physical coordinates using checked CC0 scans and native Blender materials."""
from pathlib import Path
import sys,bpy,math,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from surface171 import e
import world171,landscape_join171 as combined,shore171,sward171
sys.path.insert(0,str(ROOT/'园林/西区餐厅林缘'))
import west_dining_site171 as canteen
HOME=ROOT/'材质/地表补查'
REG=HOME/'来源与校验.json'
OUT=TEMP/'根土和花境.blend'
LOG=VER/'根土和花境装配记录.json'
TAG='r171_patch_lawn'
IM='R17.1 局地扫描 / '
NAME='R17.1 · 低茬、碎腐叶与压实土'
def texture(g,region,scale,angle,offset,mp):
    ims={}
    tex=e.create(g,'ShaderNodeVectorRotate','米制方向 '+region['name'])
    tex.rotation_type='Z_AXIS';e.assign(g,tex.inputs[0],mp)
    tex.inputs['Angle'].default_value=angle
    mat=e.vector(g,'ADD',e.scale(g,tex.outputs[0],scale),(*offset,0.))
    for q in region['channels']:
        file=HOME/q['filename'];assert digest(file)==q['sha256']
        key=IM+q['filename']
        im=bpy.data.images.get(key)
        if im is None:
            im=bpy.data.images.load(str(file),check_existing=False)
            im.name=key;im.colorspace_settings.name='sRGB' if q['channel']=='Diffuse'else 'Non-Color'
            im.pack();im['cc0_sha256']=q['sha256'];im['license']=region['license'];im['origin']=region['page']
        n=e.create(g,'ShaderNodeTexImage',q['channel']+' '+region['name'])
        n.image=im;n.interpolation='Linear';n.extension='REPEAT'
        e.assign(g,n.inputs[0],mat);ims[q['channel']]=n.outputs['Color']
    normal=e.create(g,'ShaderNodeNormalMap','扫描法线与世界轴对齐');normal.space='WORLD'
    normal.inputs['Strength'].default_value=.64;e.assign(g,normal.inputs['Color'],ims['nor_gl'])
    rot=e.create(g,'ShaderNodeVectorRotate');rot.rotation_type='Z_AXIS'
    rot.inputs['Angle'].default_value=-angle;e.assign(g,rot.inputs['Vector'],normal.outputs[0])
    ims['Normal']=rot.outputs[0]
    lum=e.create(g,'ShaderNodeRGBToBW','消除来源季节偏色，保留叶脉细节');e.assign(g,lum.inputs[0],ims['Diffuse'])
    ims['luminance']=lum.outputs[0]
    return ims
def layer():
    if x:=bpy.data.node_groups.get(NAME):return x
    scans=read(REG)
    inputs=[('土草底色','NodeSocketColor'),('毛糙','NodeSocketFloat'),('原法线','NodeSocketVector'),('叶片色场','NodeSocketColor'),
      ('裸土','NodeSocketFloat'),('水分','NodeSocketFloat'),('树荫','NodeSocketFloat'),('草缘','NodeSocketFloat'),('长势','NodeSocketFloat')]
    g=e.group(NAME,[('草土表色','NodeSocketColor'),('局地粗糙','NodeSocketFloat'),('表面起伏','NodeSocketVector')],inputs)
    n=e.create(g,'NodeGroupInput')
    base,rough,origin,tint,bare,moist,shade,edge,growth=n.outputs[:9]
    world=e.pos(g)
    drift=e.create(g,'ShaderNodeTexNoise','跨地块不重复的平滑扰动')
    e.assign(g,drift.inputs[0],world);drift.inputs['Scale'].default_value=.47;drift.inputs['Detail'].default_value=2.
    coord=e.vector(g,'ADD',world,e.scale(g,drift.outputs['Color'],.137))
    values={}
    for q,control in zip(scans,[(.476,.54,(.178,.278)),(.639,-.33,(.617,.197)),(.397,.99,(.326,.781))]):
        values[q['name']]=texture(g,q,*control,coord)
    sparse,leaf,path=[values[k]for k in ['sparse_grass','leafy_grass','park_dirt']]
    earth=e.noise(g,world,3.71,4.1);fine=e.noise(g,world,30.4,3.)
    edge_break=e.plus(g,e.rv(g,earth,.85,-.425),e.rv(g,fine,.45,-.225))
    grub=e.fade(g,e.plus(g,e.plus(g,edge_break,bare),e.rv(g,edge,.18)),.115,.923)
    exposed=e.clamp(g,e.plus(g,e.rv(g,grub,.91,.018),e.rv(g,edge,.117)))
    broad=e.fade(g,e.plus(g,e.plus(g,e.rv(g,shade,.44),e.rv(g,moist,.33)),e.rv(g,earth,.65)),.20,.895)
    def blendQ(item):
        return e.mix(g,exposed,e.mix(g,broad,sparse[item],leaf[item]),path[item])
    straw=e.plus(g,e.rv(g,leaf['luminance'],2.82,.282),e.rv(g,fine,.19,-.095))
    clips=e.scalar(g,'MINIMUM',2.21,e.rv(g,sparse['luminance'],10.,.432))
    fibre=e.clamp(g,e.plus(g,e.times(g,broad,e.rv(g,straw,.62)),e.times(g,e.inv(g,broad),e.rv(g,clips,.62))))
    t=e.scale(g,tint,e.rv(g,fibre,1.38,.136))
    # A muted thread of tan litter, pale clippings and humid soil, not the source scan's site colour.
    senescent=e.times(g,e.inv(g,exposed),e.times(g,e.fade(g,leaf['luminance'],.305,.57),e.rv(g,shade,.16,.12)))
    turf=e.mix(g,senescent,t,e.tint(g,leaf['Diffuse'],(.75,.71,.57)))
    clay=e.scale(g,e.tint(g,path['Diffuse'],(.71,.722,.687)),e.rv(g,moist,-.28,1.))
    crease=e.mix(g,exposed,turf,clay)
    ao=e.rv(g,blendQ('AO'),.61,.541)
    colour=e.mix(g,.599,base,e.scale(g,crease,ao))
    # Mix world-space mapped normals before a sub-centimetre, continuous height term.
    low=e.vector(g,'NORMALIZE',e.vector(g,'ADD',e.scale(g,origin,.83),blendQ('Normal')))
    bb=e.create(g,'ShaderNodeBump','0.8–4mm 叶筋和土壤孔隙')
    bb.inputs['Distance'].default_value=.0057;bb.inputs['Strength'].default_value=.435
    e.assign(g,bb.inputs['Normal'],low)
    e.assign(g,bb.inputs['Height'],e.plus(g,blendQ('Displacement'),e.rv(g,fine,.13)))
    gloss=e.clamp(g,e.plus(g,e.rv(g,rough,.50),e.rv(g,blendQ('Rough'),.47)))
    output=e.create(g,'NodeGroupOutput')
    for inp,v in zip(output.inputs,[colour,gloss,bb.outputs[0]]):e.assign(g,inp,v)
    g[TAG]='summer/mown inferred';e.tidy(g)
    return g
def habitat_binding():
    groups=[]
    for g in bpy.data.node_groups:
        if g.bl_idname!='ShaderNodeTree' or 'CC0 土、腐叶与草底' not in g.name:continue
        if g.users<1:continue
        hub=next((n for n in g.nodes if n.type=='GROUP' and '林荫土壤与草叶'in n.node_tree.name),None)
        if not hub:continue
        surf=next(n for n in g.nodes if n.type=='GROUP_OUTPUT').inputs[0].links[0].from_node
        if surf.type=='BSDF_PRINCIPLED':groups.append((g,surf,hub))
    return groups
def bind(s):
    shared=layer()
    controls=[]
    for t,target,hub in habitat_binding():
        if t.get(TAG):continue
        node=e.create(t,'ShaderNodeGroup','已复验 · 草土共用色和生境');node.node_tree=shared
        names=('Base Color','Roughness','Normal')
        for i,key in enumerate(names):
            old=target.inputs[key].links[0].from_socket
            e.assign(t,node.inputs[i],old)
        for i,j in enumerate([0,1,2,3,5,6],3):e.assign(t,node.inputs[i],hub.outputs[j])
        for i,key in enumerate(names):e.assign(t,target.inputs[key],node.outputs[i])
        t[TAG]=shared.name;controls.append(t.name)
        e.tidy(t)
    assert controls
    s[TAG]=len(controls)
    return {'passed':True,'groups':controls,'samples':read(REG)}
def review(s):
    groups=habitat_binding()
    simple=read(LOG)['同一土草层'];missing=[]
    for g,bsdf,hub in groups:
        for k in ['Base Color','Roughness','Normal']:
            socket=bsdf.inputs[k]
            if not socket.is_linked or socket.links[0].from_node.type!='GROUP' or socket.links[0].from_node.node_tree.name!=NAME:missing.append(g.name+'/'+k)
    images=read(REG)
    checked=[]
    for source in images:
        for row in source['channels']:
            im=next((i for i in bpy.data.images if i.name==IM+row['filename']),None)
            if im is None or not im.packed_file or im.get('cc0_sha256')!=row['sha256'] or im.users==0:missing.append(row['filename'])
            else:
                import hashlib
                if hashlib.sha256(im.packed_file.data).hexdigest()!=row['sha256']:missing.append('packed hash '+row['filename'])
                checked.append(row['filename'])
    return dict(passed=not missing and len(checked)==15 and sorted(simple['groups'])==sorted(g.name for g,bs,h in groups),
        missing=missing,checked_textures=checked,shader_bindings=[x[0].name for x in groups])
EXTRA=combined.EXTRA+[('园东石脚',shore171.inspect),('树荫与草土',review),('餐厅湖侧冠缘',canteen.review)]
def build():
    proof=read(VER/'园东岸二次合并复验.json')
    assert proof['passed']and proof['sha256']==digest(shore171.OUT)
    bpy.ops.wm.open_mainfile(filepath=str(shore171.OUT),load_ui=False,use_scripts=False)
    s=bpy.context.scene;world171.work(s);notes={'source':proof['sha256']}
    world171.apply_and_record(s,'同一土草层',bind,notes)
    world171.apply_and_record(s,'小西湖林缘',canteen.apply,notes)
    s.name='R17.1 · 低茬与树下接地复核'
    write(LOG,notes)
    bpy.context.preferences.filepaths.save_version=0;bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT),compress=True)
if __name__=='__main__':
    if 'verify' not in sys.argv:build()
    report=world171.reopen(OUT,'草土层',EXTRA)
    assert report['passed']
