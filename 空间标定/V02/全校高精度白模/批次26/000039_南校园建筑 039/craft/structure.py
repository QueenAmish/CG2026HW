"""Independent V01 audit of the saved 340 R17.2 library and real, signed R17 neighbours.
Blender 5.2; execute with --disable-autoexec -t 2. Never writes to the source files.
"""
from pathlib import Path
import sys, math, json, hashlib
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parents[1]
R=HERE.parents[2]/'M3-R17全校白模区环境提升'
SNAP=R/'工作/精修/分栋查地/总装前通路复核'
TARGETS={'000039':(1.021,.913)}
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf8'))
def save(p,q):p.write_text(json.dumps(q,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
def load(path,groups):
    with bpy.data.libraries.load(str(path),link=True) as (src,dst):
        assert set(groups)<=set(src.collections)
        dst.collections=groups
    for g in dst.collections:bpy.context.scene.collection.children.link(g)
    bpy.context.view_layer.update()
    return {o.get('component_id',o.name):o for g in dst.collections for o in g.all_objects if o.type=='MESH'}
def xyz(o):
    x=np.empty((len(o.data.vertices),3),dtype='f');o.data.vertices.foreach_get('co',x.ravel())
    m=np.asarray(o.matrix_world,dtype='d')
    return x@m[:3,:3].T+m[:3,3]
def bvh(group,roles):
    verts=[];faces=[]
    for k,o in group.items():
        if o.get('role') not in roles:continue
        i=len(verts);verts.extend(xyz(o).tolist())
        faces.extend(tuple(j+i for j in f.vertices) for f in o.data.polygons)
    return BVHTree.FromPolygons(verts,faces)
def scene_ground(ctx,box):
    raw=read(SNAP/'场地索引.json');assert raw['parent']==ctx['source']
    tris=[]
    for ik,tag in ctx['source_npz_hash'].items():
        item=raw['objects'][int(ik)];p=SNAP/(item['file']+'.npz')
        assert sha(p)==tag==item['sha']
        with np.load(p) as f:t=f['tri'].astype('d')
        lt=((t[:,:,:2].min(1)<=box[1]+8).all(1)&(t[:,:,:2].max(1)>=box[0]-10).all(1))
        tris.extend(t[lt].tolist())
    return BVHTree.FromPolygons(np.array(tris).reshape(-1,3).tolist(),np.arange(len(tris)*3).reshape(-1,3).tolist(),all_triangles=True)
def hull(coords):
    from mathutils.geometry import convex_hull_2d
    q=np.unique(np.round(coords[:,:2],2),axis=0)
    return q[convex_hull_2d([tuple(v)for v in q])]
def distance(a,b):
    # Conservative separating-axis gap between rounded vertex hulls.
    gap=0
    for p in (a,b):
        for v,w in zip(p,np.roll(p,1,axis=0)):
            n=(v-w)[::-1]*[1,-1];n=n/np.linalg.norm(n)
            qa=a@n;qb=b@n
            gap=max(gap,qa.min()-qb.max(),qb.min()-qa.max())
    return float(gap)
def inspect(code,models,pad):
    path=next(HERE.parent.glob(code+'_*'));g=read(path/'R17原位设计.json');m=read(path/'model.json')
    z=read(path/'骨架.json')
    mesh=np.concatenate([xyz(o) for o in models.values()]);x,y=g['half'];a=np.array(g['basis']);c=np.array(g['center'])
    def world(u,v):return np.array([u,v])@a+c
    def local(xy):return (xy-c)@a.T
    roof=bvh(models,{'roof'})
    walls=bvh(models,{'wall'})
    slab=bvh(models,{'floor'})
    stairs=bvh(models,{'stair'})
    land=scene_ground(g,[mesh[:,:2].min(0),mesh[:,:2].max(0)])
    tests=0;holes=[];deck=[];thick=[];ceiling=z['plate']
    # Do not count tile ridges, gutter or ceiling as a roof-pan hit.
    for u in np.arange(-x-pad[0]+.00931,x+pad[0]-.003,.10417):
        for v in np.arange(-y-pad[1]+.00917,y+pad[1]-.003,.10163):
            xy=world(u,v);hit=roof.ray_cast([*xy,38],[0,0,-1],23)[0]
            tests+=1
            if hit is None:holes.append([u,v]);continue
            low=roof.ray_cast([*xy,15],[0,0,1],23)[0]
            deck.append(float(hit.z));thick.append(hit.z-low.z if low else -1)
    overlap=[]
    for axis,s,limit,half in [(0,-1,x,y),(0,1,x,y),(1,-1,y,x),(1,1,y,x)]:
        for f in np.linspace(-half+.075,half-.075,28):
            xy=world(s*(limit-.014),f) if axis==0 else world(f,s*(limit-.014))
            base=roof.ray_cast([*xy,15],[0,0,1],20)[0]
            wall=walls.ray_cast([*xy,34],[0,0,-1],19)[0]
            if base and wall:overlap.append(wall.z-base.z)
    sill=[];cols=[];base=[]
    for k,o in models.items():
        if o['role']=='column':
            q=xyz(o);feet=q[q[:,2]<q[:,2].min()+.001]
            gaps=[]
            for v in feet:
                hit=stairs.ray_cast(v+[0,0,.062],[0,0,-1],.35)[0];gaps.append(v[2]-hit.z if hit else 999)
            cols.append(dict(id=k,points=len(gaps),max_gap_m=max(map(abs,gaps))))
        if o['role']=='window' and k!='fanlight.rays':
            q=xyz(o)
            if q[:,2].min()>g['edge_minmax_m'][1]+.65:continue
            # Actual lowest corners of the sill, tested against the untouched signed public ground.
            feet=q[q[:,2]<q[:,2].min()+.002];gaps=[]
            for v in feet:
                hit=land.ray_cast([*v[:2],35],[0,0,-1],30)[0];gaps.append(v[2]-hit.z if hit else -999)
            sill.append(dict(id=k,points=len(gaps),clear_m=min(gaps)))
    core=read(path/'地下层墙芯裁地.geojson')['features'][0];limits=core['properties']
    plate=models[limits['source_component']]
    bot=xyz(plate)[:,2].min();top=xyz(plate)[:,2].max()
    assert bot<limits['stop_z_m']<top
    for prev,nextpt in zip(core['geometry']['coordinates'][0],core['geometry']['coordinates'][0][1:]):
        for f in np.linspace(.001,.999,50):
            uv=(1-f)*np.array(prev)+f*np.array(nextpt)
            hit=slab.ray_cast([*uv,top+.075],[0,0,-1],.194)[0]
            base.append(abs(top-hit.z) if hit else 99)
    # Densely compare all stair-foot vertices on their very first outward face to the
    # original active surface, separately from the white-model terrain reference.
    first=xyz(models['lecture.step.1']);lp=local(first[:,:2])
    lowedge=lp[:,1][abs(lp[:,1]-g['entry_local_end'])<.001]
    assert len(lowedge)>1
    dx=z['entrance']['stair_width']/2-.004;mid=z['entrance']['axis'];values=[]
    first_tree=bvh({'entrance':models['lecture.step.1']},{'stair'})
    for u in np.linspace(mid-dx,mid+dx,33):
        pos=world(u,g['entry_local_end']+.004)
        origin=[*pos,top+8.]
        ground=land.ray_cast(origin,[0,0,-1],14)[0]
        toe=first_tree.ray_cast(origin,[0,0,-1],14)[0]
        bottom=first_tree.ray_cast([*pos,ground.z-.18],[0,0,1],.36)[0]
        values.append([float(toe.z-ground.z),float(bottom.z-ground.z)])
    # Nine upper lights pierced through the actual wall panels. Below them three vaulted
    # through-openings and four real, grounded legs on the front line.
    shell=bvh(models,{'wall','return','arch','brick','pier','voussoirs','partition'})
    lane=np.r_[a[1],0.0]
    opening_tests=0;blocked=[];vault_height=[]
    for index,(l,r) in enumerate([(-.685,.716),(1.12,5.999),(6.405,7.97)]):
        for u in np.linspace(l+.07,r-.07,17):
            for zt in [21.18,21.88,22.25]:
                p=[*world(u,-4.11),zt]
                blocked.extend([(index,float(u),zt)] if shell.ray_cast(p,lane,1.049)[0] else [])
                opening_tests+=1
            hit=shell.ray_cast([*world(u,-3.554),21.15],[0,0,1],3)[0]
            if not hit:blocked.append((index,float(u),'no arch'))
            else:vault_height.append(hit.z-19.908)
    for u in z['facades']['south']:
        for delta in [-.218,0,.218]:
            hit=shell.ray_cast([*world(u+delta,-4.08),24.91],lane,1.035)[0]
            if hit:blocked.append([u,delta,24.91])
            opening_tests+=1
    bearings=[]
    for j,u in enumerate([-.902,.918,6.202,8.19]):
        pier=xyz(models['S.arch_leg.'+str(j)])
        support=slab.ray_cast([*world(u,-3.579),20.006],[0,0,-1],.284)[0]
        bearings.append(float(abs(support.z-pier[:,2].min())) if support else 99.)
    # Entrance 2 descends toward the south from the small west landing.
    west=bvh({'foot':models['west.step.1']},{'stair'})
    web=[]
    for u in np.linspace(-9.751,-8.453,25):
        p=world(u,-.424);surface=land.ray_cast([*p,25],[0,0,-1],10)[0]
        toe=west.ray_cast([*p,25],[0,0,-1],10)[0]
        ground=west.ray_cast([*p,18.61],[0,0,1],.54)[0]
        web.append([float(toe.z-surface.z),float(ground.z-surface.z)])
    # Check the real feet of both planting borders. Lower faces meet the terrain.
    beds={}
    for key in ['bed.0','bed.1']:
        foot=bvh({key:models[key]},{'planter'})
        pts=xyz(models[key]);uv=local(pts[:,:2]);val=[]
        for u in np.linspace(uv[:,0].min()+.07,uv[:,0].max()-.07,51):
            for v in [-4.424,-4.069,-3.816]:
                p=world(u,v);landhit=land.ray_cast([*p,25],[0,0,-1],10)[0]
                bt=foot.ray_cast([*p,landhit.z-.211],[0,0,1],.331)[0]
                val.append(float(bt.z-landhit.z) if bt else 99.)
        beds[key]=[min(val),max(val)]
    view=read(path/'visual/回读视图.json')
    files={k:sha(path/k) for k in ['model.blend','scene.blend']}
    match=all(sha(path/'visual'/(key+'.png'))==it['png_sha256'] and files[it['source']]==it['model_sha256'] for key,it in view.items())
    cp=[]
    for row in m['control_points']:
        v=xyz(models[row['component_id']])[row['vertex_index']]
        cp.append(float(np.linalg.norm(v-row['expected_xyz'])))
    report=dict(code=code,files=files,world_vertex_errors_m=cp,passes_view_fingerprints=match,checked_views=len(view),
        coordinates='V01 / EPSG:32649 translated, metres',roof_tests=tests,
        missed_roof_pan=holes[:20],roof_pan_z_range=[min(deck),max(deck)],min_pan_thickness_m=min(thick),
        roof_wall_overlap_range_m=[min(overlap),max(overlap)],wall_test_count=len(overlap),porch_columns=cols,
        low_window_sills=sill,wall_core_stop_inside_slab=[float(bot),limits['stop_z_m'],float(top)],
        B1_boundary_tests=len(base),max_base_discontinuity_m=max(base),
        first_step_across_m=[min(x[0] for x in values),max(x[0] for x in values)],
        first_step_bearing_range_m=[min(x[1] for x in values),max(x[1] for x in values)])
    print(code,tests,'holes',len(holes),'thickness',min(thick),'roof_wall min',min(overlap),
          'base',max(base),'sill',min((q['clear_m']for q in sill),default=20),
          'step',report['first_step_across_m'],'columns',cols,'fingerprints',match,flush=True)
    report.update(arcade_upper_rays=opening_tests,arch_soffit_range_m=[min(vault_height),max(vault_height)],
                  arch_or_upper_obstructions=blocked,arcade_pier_foot_errors_m=bearings,
                  second_entry_step_and_bearing=web,planter_foot_ranges_m=beds)
    print('pier seats',bearings,'planter footing',beds,'arcade',blocked[:8], 'west',np.array(web).min(0),np.array(web).max(0))
    report['passed']=bool(not blocked and max(bearings)<.005 and max(np.abs(list(beds.values())).ravel())<.005
            and all(abs(s[1])<.005 and s[0]>.055 for s in web)
            and not holes and min(thick)>.083 and min(overlap)>.001 and all(q['max_gap_m']<.003 for q in cols)
            and all(q['clear_m']>.002 for q in sill) and match and max(cp)<.01 and max(base)<.008
            and all(abs(q[1])<.005 and q[0]>.04 for q in values))
    return report,hull(mesh)
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system='METRIC'
    shape={};out={}
    for code,pad in TARGETS.items():
        path=next(HERE.parent.glob(code+'_*'))
        group=load(path/'scene.blend',['R172_'+scope+'_'+code for scope in ('Out','In')])
        r,h=inspect(code,group,pad)
        shape[code]=h;out[code]=r
    for code in ['000052','000288']:
        path=R/'实景精修/装配/实网格'/(code+'.blend')
        assert sha(path)==read(HERE/'既有邻栋实网与色谱.json')[code]['sha256']
        g=load(path,['R17_Out_'+code])
        # Existing merged meshes can use repeated source IDs. Read every visible object once.
        sel=[o for o in bpy.data.collections['R17_Out_'+code].all_objects if o.type=='MESH' and not o.hide_render]
        shape[code]=hull(np.concatenate([xyz(o) for o in sel]))
    dis={k:{n:round(distance(shape[k],shape[n]),4)for n in shape if k!=n} for k in out}
    print('gaps',dis)
    save(HERE/'340双入口与相邻实网专项.json',dict(passed=all(k['passed'] for k in out.values()) and all(min(x.values())>.5 for x in dis.values()),
        measures=out,
        hull_gap_m=dis,
        note='连接 340 双集合与 341、335 真实外网，取顶点 XY 四舍五入至厘米后的凸包分离轴间距，供碰撞初筛。首级与低窗均比对 R17 场地索引指向的原始三角面。柱脚由石台实际网格复核。公共面新接路由总图另验。'))
if __name__=='__main__':main()
