"""Re-open the complete staged release, then export only actual evaluated contact meshes.
No generation modules, design surfaces or proposed z values are substituted for geometry."""
import bpy,sys,numpy as np,time,hashlib,gc,json
from pathlib import Path
from collections import Counter,defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parent))
from library172 import *
from north_io17 import get_xyz
from ground17 import pull
from metrics17 import mem
from intake172 import COORDS,PLANIN
OUTPUT=TEMP/'总图签名复读'
OUTPUT.mkdir(exist_ok=True,parents=True)
BASEFIELD=TEMP/'分栋查地/总装前通路复核/场地索引.json'
def faces(o,up=False):
    geo=o.data;geo.calc_loop_triangles()
    ii=pull(geo.loop_triangles,'vertices','i',3)
    owner=pull(geo.loop_triangles,'polygon_index','i')
    pos=get_xyz(o)[ii].astype('f')
    n=np.cross(pos[:,1]-pos[:,0],pos[:,2]-pos[:,0])
    use=(n[:,2]>1.e-7) if up else np.linalg.norm(n,axis=1)>1.e-8
    return pos[use],owner[use]
def mask(o):
    hidden=np.zeros(len(o.data.vertices),'?')
    for m in o.modifiers:
        if m.type!='NODES'or not m.show_render or not m.node_group:continue
        for n in m.node_group.nodes:
            if n.bl_idname!='GeometryNodeDeleteGeometry' or n.domain!='POINT' or len(n.inputs['Selection'].links)!=1:continue
            label=n.inputs['Selection'].links[0].from_node
            if label.bl_idname!='GeometryNodeInputNamedAttribute' or label.data_type!='BOOLEAN':continue
            attr=o.data.attributes.get(label.inputs['Name'].default_value)
            if attr and attr.domain=='POINT':hidden|=pull(attr.data,'value','?')
    return hidden
def run():
    t=time.monotonic()
    stage=digest(MASTER);assert read(RECEIPT)['sha256']==stage
    bpy.ops.wm.open_mainfile(filepath=str(MASTER),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.view_layers[0].update()
    dg=bpy.context.evaluated_depsgraph_get()
    arch=read(PLANIN)['placements']
    reg=read(BASEFIELD);roots={};trunk_array=[];unk=[];excluded=[]
    ground={q['key']:n for n,q in enumerate(reg['objects'])}
    saved=defaultdict(list);surfaces=[];gaps=[];nodes=[];contacts=[];trees=Counter();pairs=Counter()
    cameras={}
    for o in s.objects:
        if o.type=='CAMERA' and o.get('r17_anchor'):
            cameras[o['r17_anchor']]=dict(eye=list(o.matrix_world.translation),transform=[list(x)for x in o.matrix_world],lens=float(o.data.lens))
        if o.hide_render:continue
        if o.type=='EMPTY'and o.get('r17_tree_id'):
            roots[o['r17_tree_id']]=dict(point=list(o.matrix_world.translation),form='individual',group=o.name)
        if o.type!='MESH':continue
        ids=list(o.get('r17_tree_ids',[])or o.get('r17_north_ids',[]))
        if ids:
            xyz=get_xyz(o)
            if len(ids)==len(xyz):
                no=mask(o)
                for t0,p,h in zip(ids,xyz,no):
                    if h:excluded.append(t0);continue
                    if t0 in roots:unk.append(t0)
                    roots[t0]=dict(point=p,form=o.get('r17_tree_form','north'),group=o.name);trees[o.get('r17_tree_form','north')]+=1
        if o.get('r17_garden_role')=='hero_tree_instance':continue
        tag=cid(o)
        if tag in ground or tag.startswith('R172/APPROACH/') or tag.startswith('R172/ROOT/SOIL/'):
            r=o.evaluated_get(dg)if o.modifiers else o
            tri,own=faces(r,True)
            if not len(tri):continue
            m=r.data;mat=pull(m.polygons,'material_index','i')[own]
            slots=[p.name if p else ''for p in (u.material for u in r.material_slots)]
            extra={}
            for k in ['source_surface_code','r172_paver_id','r172_below_floor','r172_origin_face','r172_surface_parent']:
                a=m.attributes.get(k)
                if a and a.domain=='FACE':extra[k]=pull(a.data,'value','i')[own]
            path=OUTPUT/('地面%04d.npz'%len(surfaces));np.savez_compressed(path,tri=tri,face=own,mat=mat,**extra)
            surf=dict(key=tag,file=path.name,sha=digest(path),source_index=ground.get(tag),faces=len(own),slots=slots,
                lo=np.min(tri,axis=(0,1)),hi=np.max(tri,axis=(0,1)),remapped=o.get('r172_region_new',''))
            surfaces.append(surf)
            continue
        if o.get('role')=='unmeasured_terrain_contact_preview' or (code(o)=='000117'and o.get('role')=='visual_massing_unapproved'):
            tr,_=faces(o);file=OUTPUT/('117-'+o['role']+'.npz')
            np.savez_compressed(file,tri=tr);gaps.append(dict(file=file.name,sha=digest(file),role=o['role']))
        if o.get('role')=='landscape_clump':
            data=get_xyz(o)
            plant=o.get('controls','unknown')
            sz=pull(o.data.attributes['r172_size'].data,'vector','f',3)
            nodes.append(dict(control=plant,n=len(data),verts=data,scale=sz))
        if o.get('role')=='r17_area_lamp':continue
        k=code(o)
        if k in arch and o.get('component_id')and o.get('part_id')==arch[k]['part_id']:
            saved[k].append(o)
    print('world',len(surfaces),'roots',len(roots),'unknown',len(unk),'hidden',len(excluded),mem(),flush=True)
    missing=sorted(set(ground)-{x['key'] for x in surfaces})
    bodies={}
    for k in sorted(arch):
        q=read(COORDS/(k+'.json.gz'))['model']
        level=next((x['floor_z_m']for x in q['levels']if str(x['id']).lower()in ['1','l1','f1','01','1f']),None)
        if level is None:level=min(x['floor_z_m']for x in q['levels']if x['floor_z_m']>0.)
        objects=saved[k];end=level+2.65
        parts=[];vectors=[];owners=[];roles=Counter()
        for o in objects:
            role=o.get('role','')
            roles[role]+=1
            if not len(o.data.polygons):continue
            v=get_xyz(o);lo=v.min(0);hi=v.max(0)
            if lo[2]>end and role not in ('floor','slab','roof','wall','landing','stair','column'):continue
            if role in ('tile','roof_tile','ridge','shingle','rafter','roof_tiling','mullion','brick')and lo[2]>level+.88:continue
            r=o.evaluated_get(dg) if o.modifiers else o
            tri,_=faces(r)
            if not len(tri):continue
            if role in ('furniture','fixture','seat','book','equipment','exhibit','light','tree','plant','text'):
                tri=tri[tri[:,:,2].min(1)<level+.19]
            if not len(tri):continue
            owners.append(np.full(len(tri),len(parts),'i'));vectors.append(tri)
            parts.append(dict(id=cid(o),role=role,lo=lo,hi=hi,level=o.get('level_id',''),room=o.get('room_id','')))
        assert len(objects)>25 and vectors,(k,len(objects))
        f=OUTPUT/(k+'.npz')
        np.savez_compressed(f,tri=np.concatenate(vectors),owner=np.concatenate(owners))
        bodies[k]=dict(sha=digest(f),file=f.name,part_id=q['part_id'],geometry=q['geometry_revision'],level=level,
                anchor=arch[k]['library_sha'],surveyed_instances=len(objects),item=parts,all_roles=roles)
        del parts,owners,vectors
        gc.collect()
    assert not missing,missing
    assert len(gaps)==2 and set(arch)==set(bodies)
    assert stage==digest(MASTER)
    write(OUTPUT/'各栋接点.json.gz',bodies)
    write(OUTPUT/'植物实位.json.gz',dict(roots=roots,excluded=excluded,duplicate=unk,forms=trees,low_growth=nodes))
    manifest=dict(scene=stage,primary_mesh_digest=digest(PLANIN),terrain=BASE_SHA172,blender=bpy.app.version_string,fields=surfaces,
         extra117=gaps,buildings=digest(OUTPUT/'各栋接点.json.gz'),plants=digest(OUTPUT/'植物实位.json.gz'),new_count=len(bodies),
         cameras=cameras,elapsed=round(time.monotonic()-t,2))
    write(OUTPUT/'受检场景.json',manifest)
    print('exported',len(bodies),len(surfaces),len(roots),manifest['elapsed'],flush=True)
if __name__=='__main__':run()
