"""An entrance crossing is not a steep continuation of the lane on both sides."""
import bpy,numpy as np,bmesh,sys,math
from pathlib import Path
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from north_io17 import get_xyz
from ground17 import pull
from surface171 import e
import micro171
SOIL='CAMPUS/TERRAIN/2/1/0'
KEY='R171/161/COURT/'
KIT=TEMP/'161入口随坡石材.blend'
DATA=PLAN/'161门前路面实铺.npz'
LAY='R17.1 · 161 原坡道 · 分板和边条'
LOG=VER/'161坡面实网格重开.json'
MARK='r171_161_pier'
def tstone(i):
    a=['风化浅灰','灰蓝','花白','暖灰','旧补','路面压边','坡外立缘','潮润底缝'][i]
    m=bpy.data.materials.new('161 南门外 · '+a);m.use_nodes=True
    t=m.node_tree;t.nodes.clear()
    p=e.pos(t)
    speck=e.noise(t,p,228.,2.73);band=e.noise(t,p,5.34,4.22);grit=e.noise(t,p,50.,3.27)
    q=e.plus(t,e.plus(t,e.rv(t,speck,1.24,-.62),e.rv(t,grit,.54,-.27)),e.rv(t,band,.59,.785))
    value=[(.289,.276,.248),(.227,.248,.248),(.304,.302,.288),(.273,.26,.237),(.245,.242,.226),(.35,.32,.281),(.231,.215,.21),(.078,.079,.064)][i]
    xyz=e.create(t,'ShaderNodeVectorRotate');xyz.rotation_type='Z_AXIS';xyz.inputs['Angle'].default_value=(i-3)*.383
    e.assign(t,xyz.inputs[0],e.scale(t,p,.56))
    source=bpy.data.images.get('R17.1 · concrete_floor_03 / diff')
    if source:
        n=e.create(t,'ShaderNodeTexImage','石料尺度 · CC0 基层')
        e.assign(t,n.inputs['Vector'],xyz.outputs[0]);n.image=source
        q=e.plus(t,q,e.rv(t,n.outputs[0],.66,-.118))
    tone=e.scale(t,value,q)
    bump=e.create(t,'ShaderNodeBump','细錾表层');e.assign(t,bump.inputs['Height'],e.plus(t,speck,e.rv(t,grit,.38)))
    bump.inputs['Distance'].default_value=.00275;bump.inputs['Strength'].default_value=.336
    d=e.bsdf(t,tone,e.rv(t,grit,.223,.589),bump.outputs[0]);d.inputs['Specular IOR Level'].default_value=.233
    e.assign(t,e.create(t,'ShaderNodeOutputMaterial').inputs[0],d.outputs[0]);e.tidy(t)
    m.diffuse_color=(*value,1.)
    return m
def paver(s):
    info=read(VER/'161坡面方案.json')
    assert info['plan_sha']==digest(DATA)
    kit=np.load(DATA);mesh=bpy.data.meshes.new('161 门前 · 逐面顺原坡')
    v=kit['v'];center=np.round(v.mean(0));tri=kit['f'];side=kit['skirts']
    mesh.from_pydata((v-center).tolist(),[],np.r_[tri,side].tolist())
    for j in range(8):mesh.materials.append(tstone(j))
    mesh.polygons.foreach_set('material_index',np.r_[kit['t'],np.full(len(side),7)].astype('i'));mesh.update()
    shell=bmesh.new();shell.from_mesh(mesh)
    assert not any(not e0.is_manifold for e0 in shell.edges)
    bmesh.ops.recalc_face_normals(shell,faces=list(shell.faces))
    # Bevel only exposed longitudinal arrises of the raised outer kerbs, never the slope triangulation.
    turned=[ed for ed in shell.edges if ed.calc_face_angle(0)>.66 and any(f.material_index==6 for f in ed.link_faces)]
    bmesh.ops.bevel(shell,geom=turned,offset=.0016,segments=2,profile=.5,clamp_overlap=True,affect='EDGES')
    if any(not ed.is_manifold for ed in shell.edges):raise ValueError('open mitre at 161')
    shell.to_mesh(mesh);shell.free();mesh.update()
    o=bpy.data.objects.new('161·外坡石板、路边石和窄立缘',mesh);o.location=center
    o['component_id']=KEY+'SURFACE';o['geometry_revision']='D06-ENTRY-02';o['role']='entrance_crossing'
    o['part_id']='SYSU-SC-DRAFT-PART-000283';o['entity_id']='SYSU-SC-DISPLAY-161-COURT'
    o['source_record_id']='S161-plan S161-fit / frozen terraced entrance display triangles'
    o['evidence_state']='inferred';o['r171_161_slab_count']=info['element_count']
    col=bpy.data.collections.new(LAY);s.collection.children.link(col);col.objects.link(o)
    s.view_layers[0].update()
    return col
def locate(s):
    return next(o for o in s.objects if cid(o)==SOIL)
def find_side(o):
    src=np.load(DATA)['shoulder']
    base=o.data;base.calc_loop_triangles()
    points=get_xyz(o);tris=pull(base.loop_triangles,'vertices','i',3)
    p=points[tris];mid=p.mean(1)
    center=src.mean(1);dist=np.zeros(len(src))
    roi=np.flatnonzero((mid[:,0]>center[:,0].min()-.05)&(mid[:,0]<center[:,0].max()+.05)&(mid[:,1]>center[:,1].min()-.05)&(mid[:,1]<center[:,1].max()+.05))
    ids=[]
    for i,t in enumerate(center):
        delta=np.linalg.norm(mid[roi]-t,axis=1)
        j=roi[delta.argmin()]
        dist[i]=delta.min()
        if dist[i]>.00025:raise ValueError('161 approach location changed')
        ids.append(base.loop_triangles[j].polygon_index)
    return sorted(set(ids)),float(max(dist))
def revise(s):
    o=locate(s);ids,err=find_side(o)
    if not o.get(MARK):
        assert all(o.data.polygons[i].material_index==6 for i in ids)
        if o.data.users>1:o.data=o.data.copy()
        assert '161 soil' in o.material_slots[5].material.name
        for j in ids:o.data.polygons[j].material_index=5
        o.data.update();o[MARK]=len(ids)
    assert all(o.data.polygons[i].material_index==5 for i in ids)
    s.view_layers[0].update()
    return len(ids)
def btree(ob):
    data=ob.data;data.calc_loop_triangles()
    return BVHTree.FromPolygons(get_xyz(ob),pull(data.loop_triangles,'vertices','i',3),all_triangles=True)
def assay(s):
    o=locate(s)
    ids,err=find_side(o);strip=all(o.data.polygons[i].material_index==5 for i in ids)
    kit=np.load(DATA)
    stone=next(b for b in s.objects if cid(b)==KEY+'SURFACE')
    b=btree(stone);g=btree(o)
    discrepancies=[];fail=[];raised=[]
    for i,(x,y,z,raw) in enumerate(kit['weights']):
        hit=b.ray_cast((x,y,12.),(0,0,-1.),5.)[0]
        src=g.ray_cast((x,y,12.),(0,0,-1.),5.)[0]
        low=b.ray_cast((x,y,7.),(0,0,1.),5.)[0]
        if hit is None or low is None or src is None:fail.append((i,'miss'));continue
        if low.z>src.z+.00025 or hit.z<src.z-.00025:fail.append((i,'open'));continue
        discrepancies.append([abs(src.z-raw),abs(hit.z-z)])
        raised.append(hit.z-src.z)
    # Check the actual 161 central landing separately from the raised kerbs.
    checks=read(VER/'161门廊承托预审.json')
    contact=np.array(checks['axes']);anchor=np.array(checks['origin'])
    gauges=[]
    for j in range(19):
        u=checks['entry']['glazed_door_center_x']+np.interp(j,[0,18],[-3.25,3.25])
        xyz=np.c_[np.full(178,u),np.linspace(-9.21,-4.024,178),np.zeros(178)]@contact+anchor
        zz=[]
        for x,y,_ in xyz:
            top=[h for t in [b,g]if (h:=t.ray_cast((x,y,13.),(0,0,-1.),6.)[0]) is not None]
            zz.append(max(p.z for p in top))
        gauges.append(dict(u=u,step=float(np.max(abs(np.diff(zz)))),top=zz[-1],start=zz[0]))
    emax=np.max(discrepancies,axis=0)
    valid=strip and not fail and emax[0]<.00028 and emax[1]<.004 and max(v['step']for v in gauges)<.023
    return dict(passed=bool(valid),control_points=len(raised),native_and_plate_maximum_m=emax,errors=fail[:5],failed_count=len(fail),
        shoulder_visible=strip,reassigned=len(ids),side_xy_error=err,travel=gauges,offset_range_m=[min(raised),max(raised)])
def apply(s):
    if not s.collection.children.get(LAY):
        revise(s);paver(s)
    return assay(s)
def main():
    proof=read(VER/'草土层合并复验.json')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    host=next(v[1]for v in read(PLAN/'161周边地表.json')['objects'] if v[0]==SOIL)
    with bpy.data.libraries.load(str(micro171.OUT),link=False)as(a,d):
        d.objects=[host]
    s=bpy.context.scene
    for ob in d.objects:s.collection.objects.link(ob)
    s.view_layers[0].update()
    print('found',[(cid(o),o.name)for o in d.objects],flush=True)
    record=apply(s)
    write(LOG,record);print('tile',str(record)[:379],flush=True)
    assert record['passed']
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(KIT),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(KIT),load_ui=False,use_scripts=False)
    actual=assay(bpy.context.scene);actual.update(signature=digest(KIT),from_terrain=proof['sha256'])
    write(LOG,actual);assert actual['passed']
if __name__=='__main__':main()
