"""Surface-specific close details for the three high-traffic interiors revisited during review."""
from project162 import *
from earth162 import *
from tree_geometry import Geometry,horizontal,leaf_material
from prop_mesh162 import Mesh
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from site_support import world_vertices,triangles
import math,random
from math import tau,pi
import porch162,herb162,lamina162,duff162
def reading(s,by):
    floor=by['L1/structural_slab/white'];me=floor.data;t=floor.material_slots[0].material.node_tree
    # A mesh-only face attribute isolates the actual occupied upper floor. It is absent
    # from every ceiling, beam and trim that shares the original material.
    tag="r162_576_walking";p=np.empty(len(me.polygons)*3,'f');me.polygons.foreach_get('normal',p)
    up=(p.reshape(-1,3)[:,2]>.88).astype('f')
    assert up.sum()>0
    me.attributes.new(tag,'FLOAT','FACE').data.foreach_set('value',up)
    expr=create(t,'ShaderNodeAttribute','仅 576 首层楼板的步行面');expr.attribute_name=tag
    xyz=pos(t);vec=vector(t,'SUBTRACT',xyz,(74.053,371.182,12.099))
    x=vector(t,'DOT_PRODUCT',vec,(.98055,-.19629,.0));y=vector(t,'DOT_PRODUCT',vec,(.19629,.98055,0.))
    pattern=plus(t,rv(t,scalar(t,'FLOOR',rv(t,x,1.25,.5)),.795),rv(t,scalar(t,'FLOOR',rv(t,y,1.25,.5)),.234))
    var=scalar(t,'FRACT',rv(t,scalar(t,'SINE',pattern),3183.))
    def joint(d):
        f=scalar(t,'FRACT',rv(t,d,1.25,.5))
        return scalar(t,'MINIMUM',f,inv(t,f))
    d=scalar(t,'MINIMUM',joint(x),joint(y));gap=inv(t,fade(t,d,.0012,.00395))
    noise1=noise(t,xyz,1.8,4.);noise2=noise(t,xyz,312.,2.8)
    chips=times(t,fade(t,noise2,.49,.76),fade(t,noise1,.36,.70))
    tile=mix(t,rv(t,var,.59,.14),(.333,.317,.257,1.),(.507,.476,.38,1.))
    tile=scale(t,tile,plus(t,rv(t,noise1,.24,.776),rv(t,noise2,.244,-.021)))
    face=mix(t,rv(t,chips,.41),tile,(.197,.182,.137,1.))
    face=mix(t,rv(t,gap,.74),face,(.161,.15,.127,1.))
    wear=inv(t,fade(t,scalar(t,"ABSOLUTE",y),.55,3.3))
    rough=plus(t,rv(t,noise1,.20,.298),plus(t,rv(t,wear,-.076),rv(t,gap,.261)))
    bump=create(t,"ShaderNodeBump","拼缝磨圆与水磨石骨料");bump.inputs['Distance'].default_value=.00123
    bump.inputs["Strength"].default_value=.36;assign(t,bump.inputs['Height'],plus(t,inv(t,gap),rv(t,noise2,.116)))
    # Keep the opaque material opaque. The receiving surface stays a single Principled BSDF.
    end=next(v for v in t.nodes if v.type=="OUTPUT_MATERIAL" and v.is_active_output)
    surf=end.inputs['Surface'].links[0].from_node
    assert surf.type=='BSDF_PRINCIPLED',surf.type
    fac=expr.outputs['Fac']
    base=surf.inputs['Base Color'];old=base.links[0].from_socket if base.is_linked else tuple(base.default_value)
    assign(t,base,mix(t,fac,old,face))
    slot=surf.inputs['Roughness'];prior=slot.links[0].from_socket if slot.is_linked else slot.default_value
    assign(t,slot,plus(t,times(t,fac,rough),times(t,inv(t,fac),prior)))
    slot=surf.inputs['Normal'];prior=slot.links[0].from_socket if slot.is_linked else create(t,'ShaderNodeNewGeometry').outputs['Normal']
    assign(t,slot,vector(t,'NORMALIZE',vector(t,'ADD',scale(t,bump.outputs[0],fac),scale(t,prior,inv(t,fac)))))
    tidy(t)
    return dict(face_mask=tag,edited_top_faces=int(sum(up)),nonwalking=int(len(up)-sum(up)),assumption="0.8 m polished interior stone units, reading circulation")
def dining(s,by,col):
    data=read(DATA/'松涛园花槽位置.json')
    o=by["L4-western-booths"];m=o.data
    face=world_vertices(o)[triangles(o)];ix=np.array([t.material_index for t in m.loop_triangles])
    slots=face[ix==6];assert np.ptp(slots[:,:,2])<.05 and len(slots)==1064
    bed=BVHTree.FromPolygons(slots.reshape(-1,3).tolist(),np.arange(slots.size//3).reshape(-1,3).tolist(),all_triangles=True)
    pal=[duff162.material('花槽叶鞘',(.029,.042,.011),(.073,.105,.036),.66),
         leaf_material("室内花槽 / 矮叶",(.041,.114,.026)),leaf_material("室内花槽 / 矮叶",(.067,.149,.043),True),
         leaf_material("室内花槽 / 斑叶",(.102,.193,.046)),leaf_material("室内花槽 / 斑叶",(.117,.226,.061),True)]
    meshes=[];npoints=0;tops=[]
    for row in data['placements']:
        rng=random.Random(row['id']*613)
        origin=Vector((*row["center"],row["z"]))
        u=Vector((*row["axis"],0.));v=Vector((-u.y,u.x,0));z=Vector((0,0,1.))
        g=Geometry()
        for j in range(15):
            radius=(j-7)*row['length']*.062
            p=u*(radius+rng.uniform(-.025,.025))+v*rng.uniform(-.039,.039)
            hit=bed.ray_cast(p+origin+z*.03,-z,.07)[0];assert hit is not None
            tops.append(list(hit));p.z=hit.z-origin.z-.004
            head=p+z*rng.uniform(.024,.069)
            g.tube([p,head],[.0032,.0019],6,rng)
            tint_idx=1 if rng.random()>.32 else 3
            for k in range(rng.randint(6,11)):
                d=u*math.cos(k*2.4+j)+v*math.sin(k*2.4+j)
                base=p.lerp(head,rng.uniform(.25,1.))
                g.blade(base,d+z*rng.uniform(.10,2.6),rng.uniform(.051,.152),rng.uniform(.011,.033),rng,rng.random(),tint_idx,tint_idx+1,.53)
            npoints+=1
        ob=bpy.data.objects.new('松涛园四层 · 靠背小叶 '+str(row['id']),g.mesh('靠背小叶',pal,True))
        ob.location=origin;col.objects.link(ob);meshes.append(ob.data)
        ob['component_id']='R162/PLANTER/359/'+str(row['id']);ob['room_id']='L4-western-booths';ob['level_id']='L4'
        ob["source_record_id"]="L4-western-booths material slot 6";ob['evidence_state']='inferred'
        ob["entity_id"]="SYSU-SC-ENV-359";ob['geometry_revision']="R162-L4-06";ob["role"]="planter_foliage"
    lamina162.apply(s,{m.name for m in meshes})
    for m in meshes:herb162.fold(m)
    return dict(base_points=tops,beds=len(meshes),root_count=npoints)
def desk(s,col):
    g=Mesh();mat=Matrix.Rotation(pi/2,3,'Z')
    # The blank inventory book has a 0.332 x 0.304 m cover at 9.213 m. No names in its rows.
    g.box((0.,0.,.0004),(.188,.235,.0011),'paper_edge',.0003)
    g.text("访 客 登 记",(-.061,.0,.00128),.009,.077,'ink',mat)
    for i in range(12):g.box((-.046+i*.0104,.0,.00111),(.00049,.199,.00018),'rule',.000058)
    for j in (-.099,-.076,-.024,.015,.077,.099):g.box((.011,j,.00112),(.1146,.00046,.00016),'rule',.00005)
    obj=g.object("伍沾德堂 · 未填写访客登记");col.objects.link(obj)
    obj.location=porch162.loc(-8.699,-3.64,9.213);obj.rotation_euler.z=math.atan2(porch162.U.y,porch162.U.x)
    porch162.identify(obj,"登记内页","blank book surface, no personal data","lobby-fixtures")
    obj["role"]="reception_detail";obj['room_id']='L1-FOYER';obj['level_id']='L1'
    return list(obj.location)
def apply(s):
    c=bpy.data.collections.new('R16.2 · 阅读、就餐与值班细节');s.collection.children.link(c)
    by={key(o):o for o in s.objects}
    return {'reading':reading(s,by),'planters':dining(s,by,c),'sheet':desk(s,c)}
