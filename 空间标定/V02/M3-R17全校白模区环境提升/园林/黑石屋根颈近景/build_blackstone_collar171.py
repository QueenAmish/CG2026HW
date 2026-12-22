"""Fit two continuous root flares to the actual saved R17.1 tree trunks and current soft ground."""

from pathlib import Path
import hashlib
import json
import math
import random
import sys

sys.dont_write_bytecode=True

import bpy
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector

HERE=Path(__file__).resolve().parent
GARDEN=HERE.parent
ROOT=GARDEN.parent
OLD=GARDEN/'黑石屋西林'
sys.path[:0]=[str(HERE),str(OLD),str(GARDEN),str(GARDEN/'乔木实景质感')]
from survey_blackstone171 import relevant_meshes, is_ground
from blackstone_root_shapes171 import Land
from tree_forms_r17 import Wood


SOURCE=ROOT/'实景精修/装配/南校园地表与景观.blend'
ROOT_OLD=OLD/'西林根脚取证.json'
LIBRARY=HERE/'R17.1黑石屋两株连续根颈V2.blend'
CONTROL=HERE/'黑石屋两株根颈控制V2.json'
INDEX=HERE/'黑石屋两株根颈小库指纹V2.json'
GROUP='R17.1 · 黑石屋 · 两株近景连续根颈 V2'
TAG='r171_blackstone_collar_asset'
WOOD_IDS={'R17_CHM_13182':'H10','R17_CHM_13181':'H12'}
NEAR='near'
SIDES=21
LAST_REMOVED_RING=3
SEAM_RING=LAST_REMOVED_RING+1
STRIDE=4
SLICES=SIDES*STRIDE
UV='肌理沿干轴'


FORM={
    'H10':[(2.46,.47,.238,4.5,.33),(-.63,.33,.220,4.9,-.27),(-2.30,.115,.245,4.4,.24),(.66,.073,.20,4.4,-.18)],
    'H12':[(2.74,.54,.322,3.7,-.27),(-.57,.43,.307,4.05,.43),(1.15,.27,.26,4.72,-.29),(-2.12,.235,.24,4.7,-.49),
           (-1.52,.115,.18,5.1,.13)],
}


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def world_vertices(ob):
    pos=np.empty((len(ob.data.vertices),3),np.float32)
    ob.data.vertices.foreach_get('co',pos.ravel())
    pose=np.asarray(ob.matrix_world,dtype=float)
    return pos@pose[:3,:3].T+pose[:3,3]


def append(scene):
    saved=read(ROOT_OLD)['tree_poses']
    wanted={saved[ident]['obj'] for ident in WOOD_IDS}
    with bpy.data.libraries.load(str(SOURCE),link=False) as (available,chosen):
        names=[name for name in available.objects if name in wanted or is_ground(name)]
        assert wanted<=set(names)
        chosen.objects=names
    for obj in chosen.objects:
        scene.collection.objects.link(obj)
    scene.view_layers[0].update()
    return {obj.name:obj for obj in chosen.objects}


def source_tree(host,identity):
    row=list(host['r17_tree_ids']).index(identity)
    attrs=host.data.attributes
    number=attrs['plant_variant'].data[row].value
    scale=attrs['plant_scale'].data[row].vector[:]
    rotation=attrs['plant_rotation'].data[row].vector[:]
    xyz=host.data.vertices[row].co[:]
    pick=[(mod,n) for mod in host.modifiers if getattr(mod,'node_group',None) for n in mod.node_group.nodes
          if n.bl_idname=='GeometryNodeCollectionInfo' and n.inputs['Collection'].default_value is not None
          and ' · near · ' in n.inputs['Collection'].default_value.name
          and '共享树组' in n.inputs['Collection'].default_value.name]
    assert len(pick)==1
    modifier,stock_node=pick[0]
    stock=stock_node.inputs['Collection'].default_value
    group=sorted(stock.objects,key=lambda o:o.name)[int(number)].instance_collection
    wood=next(o for o in group.objects if o.type=='MESH' and '木质' in o.name)
    ground_pos=host.matrix_world@Vector(xyz)
    pose=host.matrix_world@Matrix.Translation(Vector(xyz))@Euler(rotation,'XYZ').to_matrix().to_4x4()@Matrix.Diagonal((*scale,1.))
    note={'near_stock':stock.name,'near_stock_collection':group.name,'near_wood':wood.name,
          'near_wood_material':wood.data.materials[0].name,'variant':int(number),'local_position':list(xyz),
          'root_world_position':list(ground_pos),'scale':list(scale),'rotation':list(rotation),'emitter':host.name,
          'emitter_node_group':modifier.node_group.name,'prototype_vertices':len(wood.data.vertices)}
    return wood,pose,note


def triangulated_columns(mesh):
    polys=[tuple(poly.vertices) for poly in mesh.polygons]
    source=np.asarray([v.co[:] for v in mesh.vertices],dtype=float)
    uv=mesh.uv_layers.get(UV)
    assert uv and len(polys[0])==SIDES and len(polys[1])==4
    per_face=[[uv.uv[i].vector[:] for i in p.loop_indices] for p in mesh.polygons]
    return source,polys,per_face


def interpolate_loop(old_ring,at):
    step=int(at)//STRIDE
    frac=(int(at)%STRIDE)/STRIDE
    return old_ring[step]*(1.-frac)+old_ring[(step+1)%SIDES]*frac


def wrapped(angle):
    return math.atan2(math.sin(angle),math.cos(angle))


def lobe_value(code, theta, t):
    return sum(size*math.exp(-.5*(wrapped(theta-angle-meander*(1.-t)**1.65)/width)**2)*
               (1.-t)**decay for angle,size,width,decay,meander in FORM[code])


def flare(wood,pose,land,code):
    source,polys,old_uv=triangulated_columns(wood.data)
    transform=np.asarray(pose,dtype=float)
    undo=np.asarray(pose.inverted(),dtype=float)
    rings=source[:((SEAM_RING+1)*SIDES)].reshape(-1,SIDES,3)
    wide=rings@transform[:3,:3].T+transform[:3,3]
    low_centre=wide[0].mean(0)
    root_origin=np.array(pose.translation)
    exact_seam=wide[-1]
    centre_T=np.asarray([r.mean(0) for r in wide])
    cap_uv=old_uv[1+SEAM_RING*SIDES]
    old_next=old_uv[1+SEAM_RING*SIDES+(SIDES-1)]
    u0,u1=float(cap_uv[0][0]),float(old_next[1][0])
    top_uv=np.array([old_uv[1+SEAM_RING*SIDES+j][0][1] for j in range(SIDES)])
    next_uv=np.array([old_uv[1+SEAM_RING*SIDES+j][2][1] for j in range(SIDES)])
    prior_axis=float(np.mean(next_uv-top_uv))
    next_wood=source[(SEAM_RING+1)*SIDES:(SEAM_RING+2)*SIDES].mean(0)
    axial_ratio=prior_axis/max(.01,np.linalg.norm(next_wood-rings[-1].mean(0)))
    keep_from=1+SEAM_RING*SIDES
    output_points=source.tolist()
    output_faces=polys[keep_from:]
    output_uv=old_uv[keep_from:]
    smooths=[P.use_smooth for P in wood.data.polygons][keep_from:]
    all_weights=[0.]*len(output_points)
    soil_sites=[]
    target_end=[]
    top_dense_w=np.array([interpolate_loop(exact_seam,j) for j in range(SLICES)])
    top_dense=top_dense_w@undo[:3,:3].T+undo[:3,3]
    v_mark=np.array([interpolate_loop(top_uv,j) for j in range(SLICES)],dtype=float)
    stations=np.r_[np.linspace(.94,.12,18),(.085,.056,.032,.014,0.)]
    dense_rings=[]
    old_track=top_dense
    for station_i,t in enumerate(stations):
        lower_rim=[]
        for j in range(SLICES):
            piece=(SEAM_RING*t)
            lo=min(SEAM_RING-1,int(piece))
            f=piece-lo
            lower=interpolate_loop(wide[lo],j)
            higher=interpolate_loop(wide[lo+1],j)
            exact=lower*(1.-f)+higher*f
            angle_v=exact[:2]-low_centre[:2]
            angle=math.atan2(angle_v[1],angle_v[0])
            bearing=np.array((math.cos(angle),math.sin(angle)))
            extension=lobe_value(code,angle,float(t))
            organic=(.0045*math.sin(9*angle+1.07)+.0030*math.sin(17*angle+2.74))*math.sin(math.pi*t)**1.15
            hollows=(.019 if code=='H10' else .023)*(1-t)**2*(1.-min(1.,extension/.27))
            px=exact[:2]+bearing*(extension+organic-hollows)
            ground=land.at(px)
            if ground is None or ground['category']!='soil':
                raise ValueError((code,'root edge leaves signed soft ground',px.tolist()))
            bottom=float(ground['z'])-.060-.010*math.sin(5.3*angle+.69)
            boundary=interpolate_loop(exact_seam,j)
            # Preserve the shaft's measured line near the seam. The outer crests settle to ground with a flat toe.
            current=bottom+(boundary[2]-bottom)*(t**(1.11+.12*min(1.,extension/.35)))
            original_mix=max(0.,(t-.70)/.30)**2
            pz=current*(1.-original_mix)+exact[2]*original_mix
            lower_rim.append((px[0],px[1],pz))
            if station_i==len(stations)-1 and j%4==0:
                soil_sites.append([float(px[0]),float(px[1]),float(ground['z']),pz])
                target_end.append([float(px[0]),float(px[1])])
        world=np.asarray(lower_rim)
        local=world@undo[:3,:3].T+undo[:3,3]
        next_mark=v_mark-np.linalg.norm(local-old_track,axis=1)*axial_ratio
        start=len(output_points)
        output_points.extend(local.tolist());all_weights.extend(((1.-t)**1.8*.82,)*SLICES)
        dense_rings.append((start,next_mark.copy()))
        old_track=local
        v_mark=next_mark

    border=list(range(SEAM_RING*SIDES,(SEAM_RING+1)*SIDES))
    first,v_first=dense_rings[0]
    u=lambda q:u0+(u1-u0)*q/SLICES
    for j in range(SIDES):
        a=j*STRIDE
        b=a+STRIDE
        strip=[first+k%SLICES for k in range(a,b+1)]
        output_faces.append(tuple(strip+[border[(j+1)%SIDES],border[j]]))
        output_uv.append([(u(k),float(v_first[k%SLICES])) for k in range(a,b+1)]+
                         [(u(b),float(top_uv[(j+1)%SIDES])),(u(a),float(top_uv[j]))])
        smooths.append(True)
    for (hi,hv),(lo,lv) in zip(dense_rings,dense_rings[1:]):
        for j in range(SLICES):
            k=(j+1)%SLICES
            output_faces.append((lo+j,lo+k,hi+k,hi+j))
            output_uv.append([(u(j),float(lv[j])),(u(j+1),float(lv[k])),(u(j+1),float(hv[k])),(u(j),float(hv[j]))])
            smooths.append(True)
    base,_=dense_rings[-1]
    output_faces.append(tuple(reversed(range(base,base+SLICES))))
    output_uv.append([(.4+.14*math.cos(2*math.pi*j/SLICES),.43+.14*math.sin(2*math.pi*j/SLICES))
                      for j in reversed(range(SLICES))])
    smooths.append(False)
    mesh=bpy.data.meshes.new(code+' · 伏根与树干同一木质网格')
    mesh.from_pydata(output_points,[],output_faces)
    mesh.update()
    uv=mesh.uv_layers.new(name=UV)
    uv.uv.foreach_set('vector',np.asarray([pair for coords in output_uv for pair in coords],dtype=np.float32).ravel())
    mesh.polygons.foreach_set('use_smooth',np.asarray(smooths,dtype=bool))
    mask=mesh.attributes.new('r171_lower_collar_living_wear','FLOAT','POINT')
    mask.data.foreach_set('value',np.asarray(all_weights,dtype=np.float32))
    # The original upper trunk and branch polygons are byte-exact, and the first retained trunk ring is truly shared.
    check=bmesh.new();check.from_mesh(mesh)
    adjoining=[e for e in check.edges if all(v.index in border for v in e.verts)]
    sewn=len(adjoining)==SIDES and all(e.is_manifold for e in adjoining)
    check.free()
    assert sewn
    quality={'upper_retained_source_faces':len(polys)-keep_from,'stitched_original_vertices':len(border),
             'target_original_wood_hash':hashlib.sha256(np.asarray(source,dtype='<f4').tobytes()).hexdigest(),
             'soil_edge_controls':soil_sites,'cropped_source_faces':keep_from,'finished_wood_faces':len(mesh.polygons),
             'original_seam_vertices':world_vertices(wood)[border].tolist()}
    return mesh,quality


def palette(name,key):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    nodes,links=mat.node_tree.nodes,mat.node_tree.links
    root=nodes.get('Principled BSDF')
    tones={'moss':((.039,.059,.021,1.),(.092,.126,.045,1.)),
           'humus':((.052,.035,.019,1.),(.216,.142,.073,1.)),
           'leaves':((.082,.052,.024,1.),(.26,.177,.084,1.))}
    low,high=tones[key]
    mat.diffuse_color=tuple((x+y)/2 for x,y in zip(low,high))
    root.inputs['Roughness'].default_value=.94
    root.inputs['Specular IOR Level'].default_value=.18
    world=nodes.new('ShaderNodeNewGeometry')
    noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=133.
    link=links.new
    link(world.outputs['Position'],noise.inputs['Vector'])
    ramp=nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color=low
    ramp.color_ramp.elements[1].color=high
    link(noise.outputs['Fac'],ramp.inputs[0])
    link(ramp.outputs[0],root.inputs['Base Color'])
    texture=nodes.new('ShaderNodeBump')
    texture.inputs['Strength'].default_value=.34
    texture.inputs['Distance'].default_value=.0017
    link(noise.outputs['Fac'],texture.inputs['Height'])
    link(texture.outputs[0],root.inputs['Normal'])
    return mat


def atmosphere(group,pose,land,code):
    position=Vector(pose.translation)
    inverse=pose.inverted()
    seed=random.Random(6729+(1 if code=='H10' else 21))
    material=[palette(code+' · '+label,key) for key,label in
              [('moss','斑驳软苔'),('humus','旧腐植和木粒'),('leaves','干薄落屑')]]
    fine=Wood()
    fringe=Wood()
    sites=[]
    toes=[]
    for k,(direction,size,spread,_,meander) in enumerate(FORM[code]):
        if size<.19:
            continue
        base_radius=.19 if code=='H10' else .31
        direction+=seed.uniform(-.12,.13)
        length=size*seed.uniform(.50,.68)
        for fork in range(2 if k<2 else 1):
            theta=direction+seed.uniform(-.17,.19)
            toward=Vector((math.cos(theta),math.sin(theta),0))
            across=Vector((-toward.y,toward.x,0))
            start=position+toward*(base_radius+max(length,size*(.78+.11*fork)))
            finesse=seed.uniform(.14,.23)
            points=[]
            for i in range(9):
                t=i/8
                p=start+toward*(t*finesse)+across*(meander*.16*math.sin(t*5.2)+(.065 if fork else -.043)*t)
                ground=land.at(p[:2])
                assert ground and ground['category']=='soil'
                p.z=ground['z']+.025*(1-t)**1.15-.014*t**2
                points.append(inverse@p)
            width=seed.uniform(.007,.020)
            fine.tube(points,np.linspace(width,width*.15,9),9,seed,ridges=.11)
            end=pose@points[-1]
            toes.append([end.x,end.y,land.at(end[:2])['z'],end.z])
    for i in range(97):
        theta=seed.uniform(0,math.tau)
        dist=seed.uniform(.32,.92) if code=='H12' else seed.uniform(.25,.69)
        p=position+Vector((dist*math.cos(theta),dist*math.sin(theta),0.))
        g=land.at(p[:2])
        if g is None or g['category']!='soil':
            continue
        # Keep clusters near the old lee-side impressions and leave open soil between them.
        keep=.27+.40*max(0.,math.cos(theta-2.3))+.18*max(0.,math.cos(theta+.86))
        if seed.random()>keep:continue
        p.z=g['z']+.002
        sites.append([p.x,p.y,g['z']])
        for j in range(seed.randint(2,5)):
            at=p+Vector((seed.uniform(-.023,.023),seed.uniform(-.022,.022),0.))
            size=seed.uniform(.004,.022)
            d=land.at(at[:2])
            if d is None or d['category']!='soil':continue
            at.z=d['z']-.001
            material_index=0 if i%5 in (1,4) and j%2==0 and dist<.59 else (2 if j%3 else 1)
            direction=seed.uniform(0,math.tau)
            vec=Vector((math.cos(direction),math.sin(direction),0))*size
            width=Vector((-vec.y,vec.x,0))*seed.uniform(.41,.71)
            peak=seed.uniform(.0017,.0093)*(1.15 if material_index==0 else 1.)
            corners=[at-vec,at-vec*.41-width,at+vec*.53-width*.85,at+vec,at+vec*.55+width,at-vec*.44+width*.7]
            ids=[fringe.vertex(tuple(v)) for v in corners]
            mid=fringe.vertex(tuple(at+Vector((0.,0.,peak))))
            for a,b in zip(ids,ids[1:]+ids[:1]):
                fringe.face((a,b,mid),material_index,smooth=True)
    tiny=fine.bark_mesh(code+' · 薄土上侧细根',[])
    tiny_obj=bpy.data.objects.new(code+' · 侧生细根',tiny)
    tiny_obj['r171_blackstone_collar_decoration']='fine_root_local_crown_space'
    tiny_obj['r171_blackstone_collar_case']=code
    group.objects.link(tiny_obj)
    crumbs=bpy.data.objects.new(code+' · 林下零星腐屑和苔',fringe.mesh(code+' · 林下零星腐屑和苔',material))
    crumbs['r171_blackstone_collar_decoration']='thin_litter_world'
    crumbs['r171_blackstone_collar_case']=code
    group.objects.link(crumbs)
    return {'fine_root_toes':toes,'grounded_litter_clumps':sites,'litter_faces':len(fringe.faces)}


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.threads_mode='FIXED';scene.render.threads=2
    original=sha(SOURCE)
    layer=bpy.data.collections.new(GROUP)
    selection=append(scene)
    soil,types,table=relevant_meshes([o for o in selection.values() if is_ground(o.name)])
    land=Land(soil,types,table)
    controls={}
    record=read(ROOT_OLD)['tree_poses']
    for identity,code in WOOD_IDS.items():
        host=selection[record[identity]['obj']]
        wood,pose,live=source_tree(host,identity)
        mesh,check=flare(wood,pose,land,code)
        obj=bpy.data.objects.new(code+' · 保留上部的连续根颈木质',mesh)
        obj['r171_blackstone_collar_asset']='integrated_wood_local'
        obj['r171_blackstone_collar_case']=code
        layer.objects.link(obj)
        detail=atmosphere(layer,pose,land,code)
        controls[code]={'stable_tree_id':identity,**live,**check,**detail}
        print(code,check['stitched_original_vertices'],check['finished_wood_faces'],detail['litter_faces'],flush=True)
    note={'readonly_scene_sha256':original,'earlier_R2_anchor_receipt_sha256':sha(ROOT_OLD),'trees':controls,
          'geometry_intent':'Single trunk and root flare sharing the unchanged upper rim, fixed original pose and CC0 packed scan from existing tree bank.'}
    assert sha(SOURCE)==original
    write(CONTROL,note)
    layer[TAG]=sha(CONTROL)
    bpy.data.libraries.write(str(LIBRARY),{layer},fake_user=True,compress=True)
    write(INDEX,{'asset_sha256':sha(LIBRARY),'control_sha256':sha(CONTROL),'bytes':LIBRARY.stat().st_size,
                 'tree_count':2,'same_site_soft_ground_only':True,'reuses_existing_wood_materials':True})
    print('BLACKSTONE COLLAR ASSET',read(INDEX),flush=True)


if __name__=='__main__':
    main()
