"""East Lake field corrections for real-world angular banks. Keep all sealed water coordinates."""
import math,sys,bpy,bmesh,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from ground17 import pull
from north_io17 import get_xyz
import world171,landscape_join171 as combined,surface171
import east_lake17 as lake
W=16.060470581054688
BASE='CAMPUS/R17/EXTRA/E03-E04/SOFT-BANK'
INK='R171/WET-EAST/'
OUT=TEMP/'园东湿岸.blend'
NOTES=VER/'园东湿岸与石脚.json'
PEBBLES=ROOT/'道路/园东湖东岸/工作/园东湖局部接合数据.json'
SOURCE=PLAN/'园东湖近处碰撞.npz'
WATERS={'CAMPUS/TERRAIN/1/-1/2','CAMPUS/TERRAIN/2/-1/2','SYSU-SC/B3A-01/EASTBANK-R02/water','SYSU-SC/B3A-01/EASTBANK-R02/retained-surface-3'}
def bvh(p):
    return BVHTree.FromPolygons(p.reshape(-1,3),np.arange(p.size//3).reshape(-1,3),all_triangles=True)
def touch(tree,x,y,z=21.,bottom=False):
    q=tree.ray_cast((float(x),float(y),z),(0,0,1 if bottom else -1),8.)
    return None if q[0]is None else float(q[0].z)
def rejoin(o):
    # The dry rim of the previous narrow embankment stood above its own supporting triangles.
    # Tuck the outside skin into that support. Preserve every wet boundary and interior station.
    q=np.load(SOURCE);land=bvh(np.concatenate([q['q3'],q['q5']]))
    m=o.data;o.data=m.copy();m=o.data
    xyz=get_xyz(o);original=xyz.copy()
    m.calc_loop_triangles();faces=pull(m.loop_triangles,'vertices','i',3)
    p=xyz[faces]
    n=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    upper=faces[n[:,2]>1.e-9]
    # The original tile is a closed body. Match XY vertices of the cap to its vertical return.
    border=np.unique(faces[abs(n[:,2])<1e-10].ravel())
    hi=np.intersect1d(border,np.unique(upper.ravel()))
    changed=[];buried=0
    for j in hi:
        x,y,z=xyz[j]
        support=touch(land,x,y)
        if support is None or support<W+.0002:continue
        if z-support<.0001:continue
        target=max(z-.043,support-.0037)
        if target<z:
            xyz[j,2]=target
            changed.append((int(j),[x,y,z],support,target))
            buried+=int(target<=support+.0001)
    assert len(changed)>10 and buried>0
    inv=np.asarray(o.matrix_world.inverted(),dtype=float)
    m.vertices.foreach_set('co',np.ascontiguousarray(xyz@inv[:3,:3].T+inv[:3,3],dtype='f').ravel())
    m.update()
    o['r171_earthen_margins']='由近水旧面上缘收低至承托以下3.7毫米。原地面与水节点不改。'
    o['r171_parent_signature']=read(VER/'联合景观合并复验.json')['sha256']
    o['r171_shore_shift_count']=len(changed)
    return dict(changed=changed,actual_embed=buried,overlap_raw=len(hi),peak_drop_m=float(np.max(original[:,2]-xyz[:,2])),guard=float(np.max(abs(get_xyz(o)[:,:2]-original[:,:2]))))
def fix_material(o,field):
    # The bank is just soil at a different moisture level. Reuse the local ecological shader.
    m=o.material_slots[0].material.copy();m.name='园东湖 · 土岸同源表土和毛管水线';o.material_slots[0].material=m
    top=m.node_tree;target=surface171.inputs(top)
    old_sh=target.links[0].from_node
    assert old_sh.type=='GROUP' and '土、腐叶与草底' in old_sh.node_tree.name and '土、腐叶与草底' in field.name
    t=bpy.data.node_groups.new('R17.1 · 园东湖水线和表土','ShaderNodeTree')
    t.interface.new_socket(name='软岸与草土',in_out='OUTPUT',socket_type='NodeSocketShader')
    end=t.nodes.new('NodeGroupOutput').inputs[0]
    cover=t.nodes.new('ShaderNodeGroup');cover.node_tree=old_sh.node_tree;cover.label='原始湿岸生境'
    old=cover.outputs[0]
    m['r171_wet_edge']=True
    dry=t.nodes.new('ShaderNodeGroup');dry.node_tree=field;dry.label='岸上承托的色场与叶底'
    g=t.nodes.new('ShaderNodeNewGeometry');g.location=(0,-440)
    xyz=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(g.outputs['Position'],xyz.inputs[0]);xyz.location=(285,-440)
    patch=lake.noise(t,g.outputs['Position'],5.6,5.2)
    wet=lake.scalar(t,patch,(.12,.88,-.018,.018),'地表润湿和干土斑')
    add=t.nodes.new('ShaderNodeMath');add.operation='ADD'
    t.links.new(xyz.outputs[2],add.inputs[0]);t.links.new(wet,add.inputs[1]);add.location=(635,-220)
    fac=lake.scalar(t,add.outputs[0],(W+.0002,W+.019,.065,.985),'近水旧砾与根际过渡')
    mix=t.nodes.new('ShaderNodeMixShader')
    t.links.new(fac,mix.inputs[0]);t.links.new(old,mix.inputs[1]);t.links.new(dry.outputs[0],mix.inputs[2]);t.links.new(mix.outputs[0],end)
    surface171.e.tidy(t)
    new=top.nodes.new('ShaderNodeGroup');new.node_tree=t;new.location=(target.node.location.x-210,target.node.location.y-95)
    top.links.new(new.outputs[0],target)
def stone_geometry(src,obj):
    # Keep the 159 signed locations, broad outlines, exposed heights and embedment. Replace flat planes
    # by smoothly varying cross sections. Every sampled profile is drawn from its own previous solid.
    V=[];F=[];M=[];records=[]
    start=0;startf=0
    rng=np.random.default_rng(78339+len(src['old']))
    for i,root in enumerate(src['old']):
        n=len(src['f'][startf]);assert 7<=n<=11
        raw=np.array(src['v'][start:start+3*n]).reshape(3,n,3);topmat=src['m'][startf+1+2*n]
        m=src['m'][startf];start+=3*n;startf+=2+2*n
        center=np.array(root['xy']);r=raw[1,:,:2]-center
        angles=np.arctan2(r[:,1],r[:,0]);radii=np.linalg.norm(r,axis=1)
        order=np.argsort(angles);angles=angles[order];radii=radii[order]
        lo=root['subgrade_z_m'];hi=root['head_z_m']
        foot=root['local_support_z_m'];d=hi-lo
        N=32 if d>.095 else 24;K=15 if d>.095 else 12
        # Fit an asymmetric weathered profile on a radial grid. All rings share a seam-free phase.
        ang=np.arange(N)*math.tau/N+rng.uniform(0,math.tau)
        radial=np.interp(ang,angles,radii,period=math.tau)
        radial=(np.roll(radial,1)+3*radial+np.roll(radial,-1))*.20
        a,b,c=rng.uniform(-math.pi,math.pi,3)
        radial*=.944+.048*np.sin(5*ang+c)+.016*np.sin(9*ang+b)
        uv=np.c_[np.cos(ang),np.sin(ang)]
        offset=(raw[2,:,:2].mean(0)-center)*.53
        j0=len(V)
        V.append([*center,lo]);rings=[]
        def face(seq,col):
            F.append(seq);M.append(int(col))
        pow1=rng.uniform(.60,.92)
        for j in range(1,K):
            phi=math.pi*j/K
            zz=(1.-np.sign(np.cos(phi))*abs(np.cos(phi))**.86)*.5
            rise=np.sin(phi)**pow1
            rad=rise*(.96+.10*zz)*(1.+.021*np.sin(ang*4.3+phi*4+a)*np.sin(ang*2+c)+.043*np.sin(3*ang+phi*2+b))
            vec=center+uv*(rad*radial)[:,None]+offset*zz
            z=lo+d*(zz+rise*(.045*np.sin(ang+a)+.021*np.cos(3.*ang+b)+.016*np.sin(7*ang+c+3*phi)))
            q=len(V);rings.append(q);V.extend(np.c_[vec,z].tolist())
            if j==1:
                for k in range(N):face((j0,q+(k+1)%N,q+k),m)
            else:
                for k in range(N):
                    k1=(k+1)%N
                    face((q-N+k,q-N+k1,q+k1,q+k),m if j/K<.79 else topmat)
        p=len(V);V.append([*(center+offset),hi])
        for k in range(N):face((p,q+k,q+(k+1)%N),topmat)
        records.append([i,j0,len(V),*center,lo,hi,foot])
    assert start==len(src['v'])and startf==len(src['f'])
    center=np.array(obj.matrix_world.translation)
    before=lake.stamp(obj);mesh=bpy.data.meshes.new(obj.data.name+' · 河砾磨圆')
    coords=np.array(V)-center
    mesh.from_pydata(coords.tolist(),[],F);mesh.update()
    for slot in obj.material_slots:mesh.materials.append(slot.material)
    mesh.polygons.foreach_set('material_index',np.array(M,dtype='i'))
    mesh.polygons.foreach_set('use_smooth',np.ones(len(F),bool))
    bm=bmesh.new();bm.from_mesh(mesh)
    assert all(ed.is_manifold for ed in bm.edges)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(mesh);bm.free();mesh.update()
    obj.data=mesh
    obj['r171_parent_geometry']=before;obj['r171_exposed_rocks']=len(records)
    obj['display_revision']='R17.1 / 东湖湿脚 · 石体近景推定'
    return dict(before=before,after=lake.stamp(obj),rocks=records,new_faces=len(F))
def optics(s):
    # Gentle capillary chop and a longer, irregular wind train. Only the water shader is edited.
    mats={slot.material for o in s.objects if cid(o)in WATERS for slot in o.material_slots if slot.material and '园东湖' in slot.material.name}
    controls=[]
    for mat in mats:
        t=mat.node_tree;p=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED');e=surface171.e
        xyz=e.pos(t);normal=p.inputs['Normal']
        bump0=normal.links[0].from_socket if normal.is_linked else None
        vec=e.vector(t,'MULTIPLY',xyz,(.78,.33,.08))
        l=e.noise(t,vec,2.25,3.8)
        small=e.noise(t,e.vector(t,'MULTIPLY',xyz,(.23,1.,.06)),17.7,3.6)
        mode=e.plus(t,e.rv(t,l,1.13),e.rv(t,small,.38))
        b=t.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.56
        b.inputs['Distance'].default_value=.014;b.label='湖面疏密毛细波 · 风场试显'
        if bump0:t.links.new(bump0,b.inputs['Normal'])
        t.links.new(mode,b.inputs['Height']);t.links.new(b.outputs[0],normal)
        surface171.e.assign(t,p.inputs['Roughness'],e.rv(t,l,.087,.026))
        p.inputs['Coat Weight'].default_value=.055
        old=p.inputs['Base Color'].links[0].from_socket
        surface171.e.assign(t,p.inputs['Base Color'],e.mix(t,.45,old,(.04,.093,.047,1.)))
        p.inputs['Transmission Weight'].default_value=.14
        p.inputs['IOR'].default_value=1.333
        mat['r171_water_response']='水面高程不变，弥散和风纹结合2014、2026校方景象推定。'
        controls.append(mat.name)
        e.tidy(t)
    return sorted(controls)
def base():
    bpy.ops.wm.open_mainfile(filepath=str(combined.LAND),load_ui=False,use_scripts=False)
    s=bpy.context.scene;world171.work(s)
    objs={cid(o):o for o in s.objects if o.type=='MESH'}
    b=objs[BASE]
    info=dict(bank= rejoin(b),anchors={})
    field=next(m for m in bpy.data.materials if m.get('r17_soft_surface_source','').endswith('背景地表')and m.get('r171_surface')=='verified_soft')
    shp=next(nd for nd in field.node_tree.nodes if nd.type=='OUTPUT_MATERIAL'and nd.is_active_output)
    fix_material(b,shp.inputs[0].links[0].from_node.node_tree)
    for row in read(PEBBLES):
        if row['type']=='stone':
            info['anchors'][row['component_id']]=stone_geometry(row,objs[row['component_id']])
    info['water_materials']=optics(s);assert info['water_materials']
    world171.work(s)
    info['bank_flag']=lake.stamp(b);info['baseline']=digest(combined.LAND)
    info['source_shore_sha']=digest(PEBBLES)
    write(NOTES,info)
    print('edge',len(info['bank']['changed']),info['bank']['actual_embed'],info['water_materials'],flush=True)
    return s
def inspect(s):
    info=read(NOTES);o={cid(x):x for x in s.objects if x.type=='MESH'}
    w=read(VER/'联合景观合并复验.json')['assessments']['园东湖']
    water=all(lake.stamp(o[k])==v for k,v in w['water_geometry_stamp'].items())
    shoreline=surface171.active(o[BASE].material_slots[0].material)
    graph=shoreline.node_tree
    blend=next(n for n in graph.nodes if n.type=='GROUP_OUTPUT').inputs[0].links[0].from_node
    valid_soil=blend.type=='MIX_SHADER' and all(pin.is_linked and pin.links[0].from_node.type=='GROUP' and
       '土、腐叶与草底' in pin.links[0].from_node.node_tree.name for pin in blend.inputs[1:]) and blend.inputs[0].is_linked
    exact=lake.stamp(o[BASE])==info['bank_flag'] and valid_soil
    v=get_xyz(o[BASE]);error=max(abs(v[j,2]-dest)for j,pt,land,dest in info['bank']['changed'])
    fails=[];heights=[]
    for k,u in info['anchors'].items():
        assert lake.stamp(o[k])==u['after']
        row=lake.tree([o[k]]);grade=lake.tree([o[k.rsplit('/',1)[0]+'/BANK']])
        for i,j,end,x,y,lo,hi,g in u['rocks']:
            top=touch(row,x,y);bottom=touch(row,x,y,14.,True);bank=touch(grade,x,y)
            if top is None or bottom is None or bank is None or bottom>=bank or top<W-.004:
                fails.append((k,i,[x,y],top,bottom,bank))
            else:heights.append((bank-bottom,top-W))
    return dict(passed=water and exact and error<.00012 and not fails,failed= fails[:16],failed_count=len(fails),
         controls=len(heights),exact_water=water,unmoved_water_count=len(w['water_geometry_stamp']),bank_rechecked=exact,
         cap_drop_count=len(info['bank']['changed']),max_error_m=error,minima_m=np.min(heights,axis=0) if heights else None)
def save(s):
    s.name='R17.1 · 园东湖水岸接回'
    bpy.context.preferences.filepaths.save_version=0;bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT),compress=True)
def main():
    s=base()
    probe=inspect(s);print('probe',probe,flush=True)
    assert probe['passed']
    if probe['passed']:
        save(s)
        final=world171.reopen(OUT,'园东岸二次',combined.EXTRA+[('园东石脚',inspect)])
        assert final['passed']
if __name__=='__main__':main()
