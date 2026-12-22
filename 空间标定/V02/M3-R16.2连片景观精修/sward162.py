"""Real ribbed, arched leaves in six growth habits, with a tapered two-scale instance field."""
import bpy,numpy as np,math
from mathutils import Vector
from project162 import *
from earth162 import *
from capture162 import fields,attr
TYPES=[
    ("修剪窄叶",.029,.0033,.013,5350,.46,.14,(.85,1.04,.90)),
    ("开敞阔叶",.042,.0053,.029,3390,.71,.18,(1.07,1.05,.76)),
    ("林下伏叶",.047,.0074,.041,2180,.50,.21,(.81,.92,.88)),
    ("亲水长叶",.084,.0043,.031,3920,.42,.12,(.93,1.09,.845)),
    ("路边斜叶",.021,.0041,.026,2180,.79,.45,(1.17,1.02,.72)),
    ("裸土疏草",.023,.0036,.021,690,.73,.53,(1.08,.95,.70))]
SPEC={"p01":("S",.60),"p02":("S",.30),"p03":("S",.15),"p04":("S",.075),"p05":("D",.465),
     "p06":("D",.069),"p07":("D",.122),"p08":("D",.465),"p09":("D",.069),"p10":("D",.122)}
def grass_material(i):
    mat=bpy.data.materials.new("R162 · 短草 / "+TYPES[i][0]);mat.use_nodes=True
    mat.diffuse_color=(*[v*f for v,f in zip((.125,.23,.039),TYPES[i][-1])],1.)
    t=mat.node_tree;t.nodes.clear()
    env=ecology(t)
    grain=create(t,"ShaderNodeAttribute","叶根至尖端");grain.attribute_name="blade_colour"
    value=grain.outputs['Fac']
    par=create(t,"ShaderNodeAttribute","老叶与秋梢");par.attribute_name="blade_dry"
    dry=par.outputs['Fac']
    var=create(t,"ShaderNodeObjectInfo","叶丛差异").outputs["Random"]
    coeff=plus(t,rv(t,value,1.21,.155),rv(t,var,.24,-.12))
    living=scale(t,tint(t,env[0],TYPES[i][-1]),coeff)
    straw=mix(t,value,(.078,.032,.013,1.),(.41,.275,.105,1.))
    color=mix(t,clamp(t,plus(t,times(t,dry,rv(t,value,.48,.58)),times(t,env[1],.117))),living,straw)
    op=bsdf(t,color,rv(t,env[2],-.145,.705))
    op.inputs["Specular IOR Level"].default_value=.202;op.inputs["Sheen Weight"].default_value=.014
    thin=create(t,"ShaderNodeBsdfTranslucent");assign(t,thin.inputs[0],tint(t,color,(1.13,1.23,.84)))
    blend=create(t,"ShaderNodeMixShader")
    assign(t,blend.inputs[0],rv(t,value,.120,.116));t.links.new(op.outputs[0],blend.inputs[1]);t.links.new(thin.outputs[0],blend.inputs[2])
    t.links.new(blend.outputs[0],create(t,"ShaderNodeOutputMaterial").inputs["Surface"])
    mat["r162_habit"]=TYPES[i][0];tidy(t);return mat

def mesh_kernel(style,size,k,var,detail,mats):
    label,high,wide,laid,rate,bend,old,_=TYPES[k]
    disc=style=="D"
    area=(math.pi if disc else 1.)*size*size
    # Base layer stays present through the transition. Fine layer fades out independently.
    rng=np.random.default_rng(31016000+int(1000*size)+k*7310+var*668+detail*296)
    count=max(3,round(area*rate*(.158 if not detail else .842)*rng.uniform(.86,1.20)))
    if disc:
        a=rng.uniform(0,math.tau,count);rho=np.sqrt(rng.random(count))
        keep=rng.random(count)<np.clip((1.-rho)*3.4,0,1)
        if sum(keep)<2:keep[:2]=True
        root=np.column_stack((np.cos(a),np.sin(a)))[keep]*rho[keep,None]*size
    else:
        root=(rng.random((count,2))-.5)*size
    n=len(root)
    tend=rng.random()*math.tau
    noise=np.sin(root[:,0]*31+var)*.55+np.cos(root[:,1]*58+k)*.46
    direction=rng.uniform(-math.pi,math.pi,n) if k==0 else rng.normal(tend,1 if k in (3,4) else 1.43,n)
    direction+=noise*.42
    if k in (2,5) and n>18:
        # Loose asymmetric groups mixed with individual survivors. Never a common radial centre.
        rr=root.copy()
        ix=rng.integers(0,n,n);use=rng.random(n)<.35
        root[use]=.84*root[ix[use]]+.16*rr[use]
    d=np.c_[np.cos(direction),np.sin(direction)];side=np.c_[-d[:,1],d[:,0]]
    H=np.clip(rng.lognormal(-.019,.243,n),.45,1.66)*high
    H*=1.+noise*.09
    placed=rng.uniform(.50,1.57,n)*laid
    if size<.16 or not disc and size<.3:
        H*=.83;placed*=.77
    R=wide*rng.uniform(.69,1.41,n)*.5*(1. if detail else 1.52)
    trunk=rng.uniform(-.79,1.02,n)
    fall=rng.uniform(.67,1.27,n)*bend
    dryness=(rng.random(n)<old)*rng.uniform(.45,1.,n)
    brown_tip=(rng.random(n)<old*1.65)*rng.uniform(.15,.66,n)
    tone=rng.uniform(-.117,.143,n)
    twist=rng.uniform(-1.07,1.37,n)
    if detail:sections=[0,.32,.64,.87,1.]
    else:sections=[0,.54,1.]
    points=np.empty((n,len(sections),3,3),'f')
    lum=np.empty((n,len(sections),3),'f');dry=lum.copy()
    root_z=rng.uniform(-.0019,.0001,n)
    for j,f in enumerate(sections):
        z=root_z+H*((1.+fall*.64)*f-fall*.70*f**2-fall*.285*f**3)
        path=root+d*(placed*(.27*f+.73*f**2))[:,None]+side*(trunk*placed*.117*f*f)[:,None]
        # Distinct clipped, tapering, lanceolate and broad shade forms.
        width=np.array([[.39,.95,.85,.74,.26],[.38,.88,1,.77,.11],[.22,.78,1,.61,.017],
                        [.36,1,.83,.44,.045],[.43,.88,.91,.78,.38],[.40,1,.71,.49,.095]])[k][j if detail else j*2]
        across=side*np.cos(twist*f)[:,None]+d*np.sin(twist*f)[:,None]
        for i,sgn in enumerate((1.,0.,-1.)):
            r=R*width
            points[:,j,i,:2]=path+across*(r*sgn)[:,None]
            points[:,j,i,2]=z+r*(.31*(1.-abs(sgn))+.303*sgn*np.sin(twist*f))
            lum[:,j,i]=np.clip(.18+.61*f+tone+.098*(1-abs(sgn)),.03,.96)
            dry[:,j,i]=np.clip(dryness+brown_tip*max(0,(f-.72)/.28),0,1)
    # Curved strips with a folded midrib, two-sided tissue, no alpha planes.
    base=np.arange(n,dtype=np.int32)*3*len(sections)
    quads=np.array([(j*3+a,j*3+a+1,j*3+a+4,j*3+a+3) for j in range(len(sections)-1) for a in (0,1)],np.int32)
    faces=(base[:,None,None]+quads[None,:,:]).reshape(-1,4)
    me=bpy.data.meshes.new(f"草叶 {style} {size:.3f} · {label} {var}-{detail}")
    me.vertices.add(points.size//3);me.vertices.foreach_set("co",points.ravel())
    me.loops.add(faces.size);me.loops.foreach_set("vertex_index",faces.ravel())
    me.polygons.add(len(faces));me.polygons.foreach_set("loop_start",np.arange(0,faces.size,4,dtype=np.int32))
    me.polygons.foreach_set("use_smooth",np.ones(len(faces),dtype=bool))
    me.materials.append(mats[k]);me.update(calc_edges=True)
    for name,array in (("blade_colour",lum),("blade_dry",dry)):
        me.attributes.new(name,"FLOAT","POINT").data.foreach_set("value",array.ravel())
    me["blades"]=n;me["root_sites"]=n;me["habit"]=label;me["leaf_width_mean_mm"]=float(2e3*R.mean())
    me["tip_z_p50_mm"]=float(np.median(points[:,-1,:,2])*1e3)
    return me

def make_field(spec,sets,mats):
    if spec in sets:return sets[spec]
    shape,size=spec
    name="R16.2 · %s%03d"%(shape,round(size*1000))
    g=bpy.data.node_groups.new(name+" 连续地被","GeometryNodeTree")
    for io in ("INPUT","OUTPUT"):g.interface.new_socket(name="Geometry",in_out=io,socket_type="NodeSocketGeometry")
    src=create(g,"NodeGroupInput");dst=create(g,"NodeGroupOutput");join=create(g,"GeometryNodeJoinGeometry")
    def named(n,t):
        a=create(g,"GeometryNodeInputNamedAttribute");a.data_type=t;a.inputs["Name"].default_value=n;return a.outputs["Attribute"]
    camera=create(g,"GeometryNodeInputActiveCamera");where=create(g,"GeometryNodeObjectInfo")
    assign(g,where.inputs["Object"],camera.outputs[0])
    dist=vector(g,"DISTANCE",create(g,"GeometryNodeInputPosition").outputs[0],where.outputs["Location"])
    rotation=create(g,"FunctionNodeEulerToRotation");assign(g,rotation.inputs[0],named("patch_rpy","FLOAT_VECTOR"))
    id=named("r162_variant","INT");growth=named("r162_growth","FLOAT");xy=named("patch_scale","FLOAT_VECTOR")
    for detail in (0,1):
        library=bpy.data.collections.new(name+(" 主茬" if not detail else " 密叶"))
        for k in range(6):
            for v in range(4):
                m=mesh_kernel(shape,size,k,v,detail,mats)
                proto=bpy.data.objects.new(f"{k*4+v:02d} · "+m.name,m);library.objects.link(proto)
        ref=create(g,"GeometryNodeCollectionInfo")
        ref.inputs["Collection"].default_value=library;ref.inputs["Separate Children"].default_value=True
        ref.inputs["Reset Children"].default_value=True
        geo=create(g,"GeometryNodeInstanceOnPoints")
        geo.inputs["Pick Instance"].default_value=True
        near,far=((8.5,17.8) if detail else (27.,48.)) if size>.1 else ((6.4,14.5) if detail else (19.,32.))
        fac=inv(g,fade(g,dist,near,far))
        just=scalar(g,"LESS_THAN",dist,far)
        xyz=create(g,"ShaderNodeCombineXYZ")
        a=plus(g,rv(g,fac,.41,.59),.0)
        assign(g,xyz.inputs[0],a);assign(g,xyz.inputs[1],a);assign(g,xyz.inputs[2],times(g,growth,fac))
        sz=vector(g,"MULTIPLY",xy,xyz.outputs[0])
        for n,socket in (("Points",src.outputs[0]),("Instance",ref.outputs["Instances"]),("Rotation",rotation.outputs[0]),("Instance Index",id),
                         ("Scale",sz),("Selection",just)):assign(g,geo.inputs[n],socket)
        g.links.new(geo.outputs[0],join.inputs[0])
    g.links.new(join.outputs[0],dst.inputs[0]);tidy(g)
    sets[spec]=g
    return g

def apply(scene,floor):
    a=np.load(DATA/"草地分组.npz")
    blocks=read(WORK/"草簇索引.json");objects={key(o):o for o in fields(scene)}
    assert len(blocks)==len(objects)==11
    sets={};records=[]
    mats=[grass_material(i) for i in range(6)]
    for spec in blocks:
        k=spec["token"];o=objects[spec["key"]];me=o.data;assert len(me.vertices)==spec["count"]
        grades=a[k+"_growth"];idx=a[k+"_variant"]
        shifted=0
        coords=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get("co",coords)
        coord=coords.reshape(-1,3)
        assert np.allclose(np.asarray(o.matrix_world),np.eye(4),atol=.0001)
        near=(coord[:,0]>122)&(coord[:,0]<142)&(coord[:,1]>485)&(coord[:,1]<514)
        tilt=attr(o,"patch_rpy")
        for i in np.where(near)[0]:
            x,y,z=coord[i]
            v=floor(float(x),float(y))
            if v and abs(v[0]-z)>.008:
                from mathutils import Euler
                n=v[1]
                angle=Euler(tuple(tilt[i])).to_matrix()
                forward=angle@Vector((1.,0.,0.))
                forward=(forward-n*n.dot(forward)).normalized()
                from mathutils import Matrix
                tilt[i]=list(Matrix([forward,n.cross(forward),n]).transposed().to_euler())
                coord[i,2]=v[0]-.0035;shifted+=1
        if shifted:
            me.vertices.foreach_set("co",coords);me.attributes["patch_rpy"].data.foreach_set("vector",tilt.ravel())
        for label,t,data in (("r162_habit","INT",a[k+"_kind"]),("r162_variant","INT",idx),("r162_growth","FLOAT",grades)):
            me.attributes.new(label,t,"POINT").data.foreach_set("value",np.ascontiguousarray(data,'i' if t=="INT" else 'f'))
        if k in SPEC:
            o.modifiers[0].node_group=make_field(SPEC[k],sets,mats)
        else:
            # Preserve the measured subcell cut mask right by paving rather than replacing this narrow fringe with a square.
            scale=attr(o,"patch_scale").reshape(-1,3);scale[:,2]*=grades
            me.attributes["patch_scale"].data.foreach_set("vector",scale.ravel())
            for n in o.modifiers[0].node_group.nodes:
                if n.type=="COLLECTION_INFO":
                    for obj in n.inputs["Collection"].default_value.objects:
                        for slot in obj.material_slots:
                            slot.link="OBJECT";slot.material=mats[4]
        me.update()
        o["r162_habitat"]="six forms, world space light, wear and soil exposure"
        records.append({"key":key(o),"count":len(grades),"ground_changes":shifted,"cell_type":str(SPEC.get(k,"clipped subcells"))})
        print('field',k,len(grades),shifted,flush=True)
    return records
