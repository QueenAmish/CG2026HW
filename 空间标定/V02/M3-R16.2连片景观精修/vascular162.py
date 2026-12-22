"""Anatomy pass for the 6-ring legacy shade shoots seen in J04.
Preserve individual leaf attachment, curvature, tip and clump orientation."""
from project162 import *
from earth162 import *
import bpy,random,numpy as np,math
from tree_geometry import Geometry,leaf_material,horizontal,shoots_on_points
from hedge_369 import group_tree
from mathutils import Vector,Euler
from math import pi,tau,sin,cos
import duff162,herb162,lamina162
def material():
    m=bpy.data.materials.new("R16.2 · 林下线叶 / 附着叶脉与干缘")
    m.diffuse_color=(.089,.194,.051,1.);m.use_nodes=True
    t=m.node_tree;t.nodes.clear()
    g=create(t,"ShaderNodeNewGeometry");p=g.outputs["Position"]
    attr=create(t,"ShaderNodeAttribute","叶脉沿叶长");attr.attribute_name="strand_162"
    sep=create(t,"ShaderNodeSeparateXYZ");assign(t,sep.inputs[0],attr.outputs['Vector'])
    u,v,mature=sep.outputs[:3];a=scalar(t,'ABSOLUTE',u)
    seed=create(t,"ShaderNodeAttribute","丛叶发育状态与枯度");seed.attribute_name="strand_seed"
    spec=create(t,"ShaderNodeSeparateXYZ");assign(t,spec.inputs[0],seed.outputs['Vector'])
    age,heel,sen=spec.outputs[:3]
    # Independent greening, tissue thickness, pores, longitudinal nerves, and rubbed tips.
    along=create(t,"ShaderNodeCombineXYZ");assign(t,along.inputs[0],rv(t,u,8.21));assign(t,along.inputs[1],rv(t,v,3.2));assign(t,along.inputs[2],rv(t,age,32.))
    fibre=noise(t,along.outputs[0],1.,2.12)
    pin=noise(t,p,415.,2.3);local=noise(t,p,13.67,4.)
    main=inv(t,fade(t,a,.021,.094))
    phase=plus(t,rv(t,u,32.),plus(t,rv(t,fibre,.67),rv(t,v,.49)))
    side=fade(t,scalar(t,"SINE",phase),.64,.985)
    folded=plus(t,rv(t,main,.56),rv(t,side,.18))
    back=g.outputs["Backfacing"]
    rim=fade(t,a,.8,1.)
    fresh=mix(t,age,(.018,.059,.015,1.),(.126,.199,.043,1.))
    fresh=mix(t,rv(t,fibre,.55,-.050),fresh,tint(t,fresh,(1.62,1.27,.78)))
    fresh=mix(t,rv(t,back,.51),fresh,tint(t,fresh,(1.37,1.22,1.52)))
    lit=scale(t,fresh,plus(t,rv(t,fade(t,v,.03,.48),.65,.26),plus(t,rv(t,local,.39,-.16),rv(t,pin,.32,-.08))))
    lit=mix(t,folded,lit,tint(t,lit,(2.18,1.71,1.02)))
    freckle=times(t,fade(t,local,.44,.63),fade(t,pin,.57,.736))
    dapple=times(t,fade(t,local,.48,.65),rv(t,freckle,.86,.07))
    tip=fade(t,plus(t,plus(t,v,rv(t,fibre,.10,-.05)),rv(t,sen,.106)),.927,1.025)
    spent=clamp(t,plus(t,times(t,fade(t,sen,.78,.96),fade(t,v,.12,.66)),times(t,rv(t,rim,.35,.45),plus(t,tip,dapple))))
    tone=mix(t,spent,lit,mix(t,fibre,(.064,.030,.011,1.),(.252,.157,.045,1.)))
    bump=create(t,'ShaderNodeBump','纵脉脊与磨损')
    bump.inputs["Strength"].default_value=.27;bump.inputs['Distance'].default_value=.000107
    assign(t,bump.inputs["Height"],plus(t,folded,plus(t,rv(t,pin,.095),rv(t,fibre,.28))))
    rough=clamp(t,plus(t,rv(t,spent,.081,.612),plus(t,rv(t,back,.059),rv(t,pin,.211,-.073))))
    b=bsdf(t,tone,rough,bump.outputs[0]);b.inputs["Specular IOR Level"].default_value=.158
    b.inputs["Coat Weight"].default_value=0.;b.inputs['IOR'].default_value=1.409
    trans=create(t,'ShaderNodeBsdfTranslucent');assign(t,trans.inputs[0],tint(t,tone,(1.31,1.44,.97)))
    assign(t,trans.inputs['Normal'],bump.outputs[0]);shader=create(t,'ShaderNodeMixShader')
    assign(t,shader.inputs[0],clamp(t,plus(t,rv(t,back,.112,.24),plus(t,rv(t,mature,.039),rv(t,spent,-.124)))))
    assign(t,shader.inputs[1],b.outputs[0]);assign(t,shader.inputs[2],trans.outputs[0])
    assign(t,create(t,'ShaderNodeOutputMaterial').inputs[0],shader.outputs[0]);tidy(t);return m

def rebuild(g,mat,j,detail):
    # Preserve the six real sections, and weave in intermediate sections with nonuniform
    # Hermite interpolation. Never smooth across individual blade tips or clump junctions.
    old=g.data;assert len(old.vertices)%18==0 and len(old.polygons)==len(old.vertices)//18*10
    raw=np.zeros(len(old.vertices)*3,'f');old.vertices.foreach_get('co',raw)
    original=raw.reshape(-1,6,3,3);n=len(original)
    slots=np.zeros(len(old.polygons),'i');old.polygons.foreach_get('material_index',slots)
    dry=slots.reshape(n,-1)[:,0]==3
    rng=np.random.default_rng(161172+j*257)
    age=rng.uniform(.09,.94,n);seed=rng.random(n);sen=rng.uniform(.043,.83,n)
    sen[dry]=rng.uniform(.928,1.,int(sum(dry)))
    key=np.array([0.,.19,.40,.63,.83,1.])
    d=np.gradient(original,key,axis=1)
    T=np.linspace(0.,1.,26 if detail else 11)
    out=[]
    for s in T:
        ix=int(np.clip(np.searchsorted(key,s)-1,0,4));h=key[ix+1]-key[ix];w=(s-key[ix])/h
        a=original[:,ix];b=original[:,ix+1]
        out.append(a*(1.-w*w*(3-2*w))+b*(3-2*w)*w*w+h*(w*(1.-w)**2*d[:,ix]+w*w*(w-1.)*d[:,ix+1]))
    x=np.stack(out,axis=1)
    center=.5*(x[:,:,2]+x[:,:,0])
    stripe=.5*(x[:,:,2]-x[:,:,0]);width=np.linalg.norm(stripe,axis=2,keepdims=True)
    ray=np.gradient(center,axis=1)
    normal=np.cross(ray,stripe);normal/=np.maximum(np.linalg.norm(normal,axis=2,keepdims=True),1.e-7)
    T=T[None,:,None]
    long=width*(.025*np.sin(2*tau*T+seed[:,None,None]*7)+.121)
    tip=normal*width*(.142+sen[:,None,None]*.070)
    cols=np.array([-1.,-.77,-.33,-.08,0.,.08,.33,.77,1.]) if detail else np.array([-1.,0.,1.])
    rings=[];attrs=[];ids=[]
    for xindex,u in enumerate(cols):
        # Natural side-to-side tilt and irregular edge wear, strongest in the last third.
        noise=(np.sin(seed[:,None,None]*37.+T*14.16)*.038+np.cos(T*8.035+j)*.031)
        loss=np.maximum(0.,np.sin(41.*T+seed[:,None,None]*34.1)-.83)*sen[:,None,None]**2
        flare=1.-loss*abs(u)**4
        lateral=stripe*u*flare*.91
        sag=(.45*np.sin(age[:,None,None]*5.+T*4.52)+.11)
        section=normal*(width*(.21*u*u+.084*np.exp(-u*u*112.)+u*noise+u*sag*T))
        mid=center+normal*long+lateral+section+tip*(u**4)
        mid[:,:,2]-=(T[:,:,0]**3)*sen[:,None]*.017
        rings.append(mid)
        attrs.append(np.stack([np.broadcast_to(u,(n,T.shape[1])),np.broadcast_to(T[:,:,0],(n,T.shape[1])),np.broadcast_to(age[:,None],(n,T.shape[1]))],axis=-1))
    v=np.stack(rings,axis=2)
    r,c=v.shape[1:3]
    normals=np.cross(np.gradient(v,axis=1),np.gradient(v,axis=2))
    normals/=np.maximum(np.linalg.norm(normals,axis=3,keepdims=True),1.e-9)
    uv=np.stack(attrs,axis=2)
    codes=np.repeat(np.stack([age,seed,sen],axis=-1),r*c,axis=0)
    ids=np.arange(n*r*c,dtype='i').reshape(n,r,c)
    f=np.stack([ids[:,:-1,:-1],ids[:,1:,:-1],ids[:,1:,1:],ids[:,:-1,1:]],-1).reshape(-1,4)
    if detail:
        # A real closed rim of 0.10–0.22 mm before clump scaling.
        half=(.000052+.000058*seed[:,None,None,None])*(1.-.54*T[:,:,None,:])
        v=np.concatenate([(v+normals*half).reshape(-1,3),(v-normals*half).reshape(-1,3)])
        shift=n*r*c
        boundary=np.concatenate([ids[:,:-1,0],ids[:,-1,:-1],ids[:,:0:-1,-1],ids[:,0,:0:-1]],1)
        nxt=np.roll(boundary,-1,axis=1)
        sides=np.stack([boundary,boundary+shift,nxt+shift,nxt],axis=2).reshape(-1,4)
        f=np.vstack([f,f[:,::-1]+shift,sides]);codes=np.vstack([codes,codes]);uv=np.vstack([uv.reshape(-1,3)]*2)
    me=bpy.data.meshes.new("沿叶展脉·%d号·%s"%(j,'近' if detail else '中'))
    me.vertices.add(v.size//3);me.vertices.foreach_set('co',np.ascontiguousarray(v,'f').ravel())
    me.loops.add(f.size);me.loops.foreach_set('vertex_index',np.ascontiguousarray(f,'i').ravel())
    me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,f.size,4,dtype='i'))
    me.polygons.foreach_set('use_smooth',np.ones(len(f),'?'))
    me.materials.append(mat)
    for key,vectors in [('strand_162',uv),('strand_seed',codes)]:
        me.attributes.new(key,'FLOAT_VECTOR','POINT').data.foreach_set('vector',np.ascontiguousarray(vectors,'f').ravel())
    me.update()
    return me,n
def shoots(s):
    o=next(o for o in s.objects if key(o)=='R161/HABITAT/tuft')
    old=o.modifiers[0].node_group
    original=next(v.inputs['Collection'].default_value for v in old.nodes if v.type=='COLLECTION_INFO')
    mat=material();t=old.copy();t.name="R16.2 · 林下曲叶 / 两级实体"
    inst=next(n for n in t.nodes if n.type=='INSTANCE_ON_POINTS');outputs=next(n for n in t.nodes if n.type=='GROUP_OUTPUT')
    join=create(t,'GeometryNodeJoinGeometry')
    active=create(t,'GeometryNodeInputActiveCamera')
    cam=create(t,'GeometryNodeObjectInfo');assign(t,cam.inputs[0],active.outputs[0])
    dist=vector(t,'DISTANCE',cam.outputs['Location'],create(t,'GeometryNodeInputPosition').outputs[0])
    near=scalar(t,"LESS_THAN",dist,5.2)
    metrics=[]
    for code in [0,1]:
        col=bpy.data.collections.new('R162 线叶 · '+('叶片正背与实缘' if code else '中景卷叶'))
        for j,g in enumerate(original.objects):
            mesh,n=rebuild(g,mat,j,code)
            ob=bpy.data.objects.new('实缘叶丛%02d_%d'%(j,code),mesh);col.objects.link(ob)
            metrics.append(dict(lod=code,prototype=j,blades=n,triangles=2*len(mesh.polygons)))
        lib=create(t,'GeometryNodeCollectionInfo');lib.inputs['Collection'].default_value=col
        lib.inputs['Separate Children'].default_value=True;lib.inputs['Reset Children'].default_value=True
        new=create(t,'GeometryNodeInstanceOnPoints');new.inputs['Pick Instance'].default_value=True
        for k in ('Points','Instance Index','Rotation','Scale'):
            assign(t,new.inputs[k],inst.inputs[k].links[0].from_socket)
        assign(t,new.inputs['Selection'],near if code else inv(t,near))
        assign(t,new.inputs['Instance'],lib.outputs['Instances']);t.links.new(new.outputs['Instances'],join.inputs[0])
    assign(t,outputs.inputs[0],join.outputs[0]);t.nodes.remove(inst);tidy(t);o.modifiers[0].node_group=t
    return metrics
def roots(s,scattered=True):
    # Low rosettes and fallen material concentrate at shaded roots. Centre and several rim rays must
    # agree with the local support before a clump is instanced, and the school path remains clear.
    floor,hard=duff162.grounds(s)
    col=bpy.data.collections.new("R16.2 · 腐殖层与零星酢浆草状近叶");s.collection.children.link(col)
    lib=bpy.data.collections.new("R16.2 · 低矮根际微生境")
    pal=duff162.palette();fresh=leaf_material("小叶层",(.063,.153,.029));back=leaf_material("小叶层",(.115,.205,.039),True)
    pal.extend([fresh,back]);meshes=[]
    for j in range(14):
        rng=random.Random(1219+j*473)
        g=Geometry()
        for i in range(rng.randint(7,23)):
            p=horizontal(rng.random()*tau)*rng.uniform(0.,.094)
            r=rng.uniform(.0017,.012)
            duff162.mud_clod(g,rng,p,r,r*rng.uniform(.52,1.1),r*rng.uniform(.45,.86),rng.choice([3,3,3,3,4]))
        for i in range(1+j%3 if j<8 else j%2):
            duff162.dry_leaf(g,rng,horizontal(rng.random()*tau)*rng.uniform(0.,.032),horizontal(rng.random()*tau),rng.choice([5,5,6]))
        if j>=6 or j%2:
            for i in range(3+j%5):
                a=horizontal(rng.random()*tau)
                base=a*rng.uniform(.007,.04)-Z*.0019
                tip=base+a*rng.uniform(.0,.019)+Z*rng.uniform(.014,.052)
                g.tube([base,base.lerp(tip,.65)+a*.0027,tip],[.00051,.00047,.00039],5,rng,0)
                for d in range(3):
                    side=horizontal(d*tau/3+j*1.6+i*.65)
                    length=rng.uniform(.008,.019)
                    g.blade(tip,side+Z*rng.uniform(.015,.62),length,length*rng.uniform(.74,1.01),rng,rng.random(),9,10,.39)
        obj=bpy.data.objects.new("根缘匍叶%02d"%j,g.mesh("暖地团粒%02d"%j,pal,True))
        lib.objects.link(obj);meshes.append(obj.data)
    lamina162.apply(s,{m.name for m in meshes})
    for m in meshes:herb162.fold(m)
    nodes=group_tree('曲根边沿',lib)
    inst=next(n for n in nodes.nodes if n.type=='INSTANCE_ON_POINTS');active=create(nodes,'GeometryNodeInputActiveCamera')
    cam=create(nodes,'GeometryNodeObjectInfo');assign(nodes,cam.inputs[0],active.outputs[0])
    dist=vector(nodes,'DISTANCE',cam.outputs['Location'],create(nodes,'GeometryNodeInputPosition').outputs[0])
    assign(nodes,inst.inputs['Selection'],scalar(nodes,"LESS_THAN",dist,24.));tidy(nodes)
    origins=read(DATA/'乔木环境输入.json');points=[];cover=[];reject=0
    rng=random.Random(12678279)
    for t in origins:
        x,y,z,rx,ry,h,dbh,kind,name=t
        if dbh<.22 or h<3.:continue
        phase=rng.random()*tau
        for j in range(rng.randint(3,8)):
            ang=phase+j*2.43+rng.uniform(-.45,.48)
            r=rng.uniform(max(.19,dbh*.57),max(1.1,dbh*1.87));p1=x+cos(ang)*r;p2=y+sin(ang)*r
            for i in range(rng.randint(2,7)):
                xx=p1+rng.gauss(0.,.161);yy=p2+rng.gauss(0.,.129)
                sz=rng.uniform(.55,1.33)
                hit=duff162.sample(floor,xx,yy)
                if not hit or hit[1].z<.87 or duff162.sample(hard,xx,yy):continue
                if (xx-x)**2+(yy-y)**2<(.59*dbh)**2 or abs(hit[0]-z)>.6:continue
                a,n=hit;rr=sz*.101;valid=True
                for dx,dy in [(rr,0),(-rr,0),(0,rr),(0,-rr)]:
                    g=duff162.sample(floor,xx+dx,yy+dy)
                    if not g or abs(g[0]-a+(dx*n.x+dy*n.y)/n.z)>.004 or duff162.sample(hard,xx+dx,yy+dy):
                        valid=False;break
                if not valid:reject+=1;continue
                rot=(n.to_track_quat("Z","Y")@Euler((0.,0.,rng.random()*tau)).to_quaternion()).to_euler()
                points.append(((xx,yy,a-.00116),rng.randrange(len(meshes)),(sz,sz,sz),rot))
                cover.append(name)
    obj=shoots_on_points("根下 · 落叶和细砾",points,nodes);col.objects.link(obj)
    obj['component_id']='R162/MICRO/ROOT-HUMUS';obj['entity_id']='SYSU-SC-ENV-CAMPUS';obj['source_record_id']='H371-ACT / inferred contact at tree anchors'
    obj['geometry_revision']='R162-ROOT-05';obj['evidence_state']='inferred'
    return {"points":len(points),"trees":len(set(cover)),"footprint_exclusions":reject}
Z=Vector((0.,0.,1.))
def apply(s):
    a=shoots(s);b=roots(s)
    print("closer surface",b,flush=True)
    return dict(graminoids=a,humus=b)
