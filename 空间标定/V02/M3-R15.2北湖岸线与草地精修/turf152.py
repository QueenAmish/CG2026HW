"""Fine, folded turf shoots with an irregular feathered boundary and physical LOD."""
import math
import numpy as np
import bpy
from mathutils import Euler, Vector

from site152 import CHECK, DATA, OLD_GRASS, SOURCE, write
from terrain152 import collection, stamp
from materials152 import grass_leaf_set


def kernel(name,radius,style,variant,density,materials):
    seed=610257+variant*5519+style*1061+int(radius*1e5)+int(density)
    rng=np.random.default_rng(seed)
    n=int(max(16,math.pi*radius*radius*density*(1.08,.58,.79)[style]))
    angle=rng.uniform(0,math.tau,n)
    distance=radius*np.sqrt(rng.random(n))
    # A soft probability envelope avoids a visible disk at each instancing boundary.
    use=rng.random(n)<np.clip((radius-distance)/(.31*radius),0,1)
    angle,distance=angle[use],distance[use]
    root=np.column_stack([np.cos(angle)*distance,np.sin(angle)*distance])
    n=len(root)
    grassdir=rng.normal(.11,.92,n)+.53*np.sin(root[:,0]*9.+root[:,1]*2.3+variant)
    grassdir+=np.where(rng.random(n)<.23,math.pi,0.)
    axis=np.column_stack([np.cos(grassdir),np.sin(grassdir)])
    side=np.column_stack([-axis[:,1],axis[:,0]])
    spent=rng.random(n)<(.09,.14,.22)[style]
    laid=spent|(rng.random(n)<(.30,.43,.35)[style])
    height=np.clip(rng.normal((.032,.040,.031)[style],.008,n),.016,.061)*np.where(laid,.73,1.)
    length=rng.uniform(.011,.034,n)*np.where(laid,1.43,1.)
    width=np.clip(rng.normal(.00345,.00078,n),.0020,.0054)
    twist=rng.uniform(-1.05,1.05,n)
    tone=rng.uniform(-.15,.19,n)
    tip=np.where(rng.random(n)<.55,rng.uniform(.20,.56,n),rng.uniform(.014,.18,n))
    vertices=np.empty((n,4,3,3),np.float32)
    color=np.empty((n,4,3),np.float32)
    r0=rng.uniform(-.0015,.0005,n)
    for j,t in enumerate((0.,.34,.71,1.)):
        # Curvature gradually increases outwards. The blade end may incline back toward the soil.
        mid=root+axis*(length*(.22*t+.78*t*t))[:,None]+side*(.002*twist*t*t)[:,None]
        z=r0+height*(1.39*t-.39*t*t)+laid*height*.51*t*(1-t)
        w=(width*.5)*([.40,1.,.76,tip][j])
        rot=twist*t
        across=side*np.cos(rot)[:,None]+axis*np.sin(rot)[:,None]
        for k,(f,rib) in enumerate(((-1.,0.),(1.,0.),(0.,.43))):
            vertices[:,j,k,:2]=mid+across*(w*f)[:,None]-axis*(w*rib)[:,None]
            vertices[:,j,k,2]=z+w*(rib+f*.20*np.sin(rot))
            color[:,j,k]=np.clip((.20,.48,.68,.76)[j]+tone+rib*.075,0,1)
    base=np.arange(n,dtype=np.int32)*12
    q=np.array([(j*3+k,j*3+(k+1)%3,(j+1)*3+(k+1)%3,(j+1)*3+k) for j in range(3) for k in range(3)],np.int32)
    quads=(q[None,:,:]+base[:,None,None]).reshape(-1,4)
    caps=(np.array([[2,1,0],[9,10,11]],np.int32)[None,:,:]+base[:,None,None]).reshape(-1,3)
    m=bpy.data.meshes.new(name)
    m.vertices.add(n*12);m.vertices.foreach_set("co",vertices.ravel())
    corners=np.r_[quads.ravel(),caps.ravel()]
    starts=np.r_[np.arange(0,quads.size,4),quads.size+np.arange(0,caps.size,3)].astype("i")
    m.loops.add(len(corners));m.loops.foreach_set("vertex_index",corners)
    m.polygons.add(len(starts));m.polygons.foreach_set("loop_start",starts)
    for mat in materials: m.materials.append(mat)
    slots=np.where(spent,2,np.where(rng.random(n)<(.21,.72,.25)[style],1,0))
    m.polygons.foreach_set("material_index",np.r_[np.repeat(slots,9),np.repeat(slots,2)].astype("i"))
    m.update(calc_edges=True)
    attr=m.attributes.new("blade_colour","FLOAT","POINT")
    attr.data.foreach_set("value",color.ravel())
    m["blades"]=n;m["kernel_radius_m"]=radius
    m["r152_tips_mm_p05_p95"]=np.percentile(height,[5,95]).tolist()
    m["r152_autumn_leaf_share"]=float(spent.mean())
    return m


def instance_nodes(name,sizes):
    nt=bpy.data.node_groups.new(name,"GeometryNodeTree")
    nt.interface.new_socket(name="Geometry",in_out="INPUT",socket_type="NodeSocketGeometry")
    nt.interface.new_socket(name="Geometry",in_out="OUTPUT",socket_type="NodeSocketGeometry")
    n=nt.nodes
    link=nt.links.new
    src=n.new("NodeGroupInput");dst=n.new("NodeGroupOutput")
    join=n.new("GeometryNodeJoinGeometry")
    pos=n.new("GeometryNodeInputPosition")
    cam=n.new("GeometryNodeInputActiveCamera")
    camdata=n.new("GeometryNodeObjectInfo");link(cam.outputs[0],camdata.inputs["Object"])
    distance=n.new("ShaderNodeVectorMath");distance.operation="DISTANCE"
    link(pos.outputs[0],distance.inputs[0]);link(camdata.outputs["Location"],distance.inputs[1])
    attrs={}
    for key,dtype in (("patch_index","INT"),("patch_rpy","FLOAT_VECTOR"),("patch_scale","FLOAT_VECTOR"),("lod_seed","FLOAT")):
        nn=n.new("GeometryNodeInputNamedAttribute");nn.data_type=dtype;nn.inputs["Name"].default_value=key
        attrs[key]=nn.outputs["Attribute"]
    def op(kind,x,y,z=None):
        nn=n.new("ShaderNodeMath");nn.operation=kind
        for socket,value in zip(nn.inputs,[x,y,z]):
            if value is None: continue
            if isinstance(value,bpy.types.NodeSocket): link(value,socket)
            else: socket.default_value=value
        return nn.outputs[0]
    near=op("MULTIPLY_ADD",attrs["lod_seed"],8.5,11.)
    far=op("MULTIPLY_ADD",attrs["lod_seed"],23.,40.)
    normal=n.new("FunctionNodeEulerToRotation");link(attrs["patch_rpy"],normal.inputs[0])
    limits=[op("LESS_THAN",distance.outputs["Value"],near),
            op("MULTIPLY",op("GREATER_THAN",distance.outputs["Value"],near),op("LESS_THAN",distance.outputs["Value"],far))]
    for coll,visible in zip(sizes,limits):
        lib=n.new("GeometryNodeCollectionInfo");lib.inputs["Collection"].default_value=coll
        lib.inputs["Separate Children"].default_value=True;lib.inputs["Reset Children"].default_value=True
        layer=n.new("GeometryNodeInstanceOnPoints");layer.inputs["Pick Instance"].default_value=True
        for socket,wire in (("Points",src.outputs[0]),("Selection",visible),("Instance",lib.outputs[0]),
                            ("Instance Index",attrs["patch_index"]),("Rotation",normal.outputs[0]),("Scale",attrs["patch_scale"])):
            link(wire,layer.inputs[socket])
        link(layer.outputs[0],join.inputs[0])
    link(join.outputs[0],dst.inputs[0])
    return nt


def build(scene,floor):
    with np.load(DATA/"短草连续分布.npz") as saved:
        a={name:saved[name] for name in saved.files}
    old={o.get("component_id"):o for o in scene.objects if o.get("component_id") in OLD_GRASS}
    assert len(old)==2
    for o in old.values(): o.hide_render=True;o.hide_viewport=True
    plants=collection(scene,"R15.2 · 连续修剪短草与自然收边")
    mats=grass_leaf_set()
    info=[]
    for typ,mask,reference in (("平地",a["radius"]>=.18,.465),("近边",(a["radius"]>=.10)&(a["radius"]<.18),.122),
                               ("细边",a["radius"]<.10,.069)):
        libs=[]
        blade_count=[]
        for lod,density in enumerate((3500.,480.)):
            lib=bpy.data.collections.new("R15.2 草种源 · "+typ+str(lod))
            libs.append(lib)
            for ix in range(12):
                name=f"R152_TURF_{typ}_{lod}_{ix:02d}"
                mesh=kernel(name,reference,ix//4,ix%4,density,mats)
                ob=bpy.data.objects.new(name,mesh);lib.objects.link(ob)
                ob["profile_index"]=ix
                if lod==0: blade_count.append(mesh["blades"])
        group=instance_nodes("R15.2 草叶几何层级 · "+typ,libs)
        loc=[];angle=[];scale=[];kinds=[];seeds=[]
        clips=0
        for k in np.flatnonzero(mask):
            x,y=map(float,a["xy"][k]);r=float(a["radius"][k])
            result=floor.sample(x,y)
            if result is None or result[1].z<.59: continue
            z,n,owner=result
            if "PEARL" in owner.upper() or owner.endswith("carriageway") or owner.startswith("R15/ROAD/R09-PAVING/"):
                continue
            for attempt in range(3):
                valid=True
                for dx,dy in ((r,0.),(-r,0.),(0.,r),(0.,-r)):
                    s=floor.sample(x+dx,y+dy)
                    onplane=z-(n.x*dx+n.y*dy)/n.z
                    if s is None or abs(s[0]-onplane)>.014:
                        valid=False
                        break
                if valid: break
                r*=.65
            if not valid or r<.034: clips+=1;continue
            rot=n.to_track_quat("Z","Y")@Euler((0.,0.,float(a["orientation"][k]))).to_quaternion()
            loc.append((x,y,z-.0035));angle.append(list(rot.to_euler()))
            scale.append((r/reference,r/reference,float(a["height"][k])))
            kinds.append(int(a["index"][k]));seeds.append(float(a["seed"][k]))
        name="R15.2 · "+typ+"草叶支承"
        mesh=bpy.data.meshes.new(name)
        mesh.vertices.add(len(loc));mesh.vertices.foreach_set("co",np.ascontiguousarray(loc,dtype="f").ravel())
        for key,dt,method,val in (("patch_rpy","FLOAT_VECTOR","vector",angle),("patch_scale","FLOAT_VECTOR","vector",scale),
                 ("patch_index","INT","value",kinds),("lod_seed","FLOAT","value",seeds)):
            attr=mesh.attributes.new(key,dt,"POINT")
            attr.data.foreach_set(method,np.ascontiguousarray(val,dtype="i" if dt=="INT" else "f").ravel())
        mesh.update()
        o=bpy.data.objects.new(name,mesh);plants.objects.link(o)
        stamp(o,"R152/TURF/"+typ)
        o.modifiers.new("近景实体折叶、中景简化叶与远景微法线","NODES").node_group=group
        info.append({"component":o["component_id"],"placed":len(loc),"slope_clips":clips,
                     "prototype_blades_high":blade_count,"near_lod_m":[11,19.5],"far_lod_m":[40,63]})
    return info
