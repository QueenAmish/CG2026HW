"""Irregular near-surface stolons across the saved graded R13 turf, clipped to actual supports."""
from project162 import *
from earth162 import *
from site_support import world_vertices,triangles
from mathutils import Vector,Euler
from mathutils.bvhtree import BVHTree
import duff162
from tree_geometry import Geometry,shoots_on_points,horizontal
from hedge_369 import group_tree
import random,math
def kernel(i,palette):
    g=Geometry();rng=random.Random(1612490+i*78);Z=Vector((0,0,1))
    for j in range(23+i%4):
        p=horizontal(rng.random()*math.tau)*(.084*rng.random()**.59)
        phase=j*.652+12*i
        for b in range(2+rng.randrange(2)):
            t=phase+b*2.26+rng.random()*1.9
            u=horizontal(t);v=u.cross(Z);L=rng.uniform(.014,.034)
            long=rng.uniform(.012,.033);tip=rng.uniform(.47,.84)
            width=rng.uniform(.001,.0025);bend=rng.uniform(-.66,.67)
            prev=None
            for k in range(7):
                f=k/6;ctr=p+Z*(L*(1.47*f-tip*f*f-.114*f**3)-.0012)+u*long*f**1.68+v*.006*bend*f
                r=width*(.43+.60*math.sin(f*math.pi))*(1.-.86*f**5)
                row=[g.vertex(ctr+v*r*sign+Z*r*(sign*bend*f+.34*abs(sign))) for sign in (-1,0,1)]
                if prev:
                    for pos in range(2):g.face([prev[pos],row[pos],row[pos+1],prev[pos+1]],i%len(palette),smooth=True)
                prev=row
    name="坡面回青 "+str(i)
    me=g.mesh(name,palette)
    v=np.tile(np.repeat(np.linspace(.18,.87,7),3),len(me.vertices)//21).astype('f')
    me.attributes.new("blade_colour","FLOAT","POINT").data.foreach_set("value",v)
    me.attributes.new("blade_dry","FLOAT","POINT").data.foreach_set("value",np.where(v>.72,.048,.01).astype('f'))
    return me
def apply(s):
    d=[bpy.data.materials["R162 · 短草 / "+n] for n in ('修剪窄叶','开敞阔叶','林下伏叶')]
    lib=bpy.data.collections.new("R162 · 坡缘近地匍匐层")
    for i in range(9):lib.objects.link(bpy.data.objects.new("坡缘回青%02d"%i,kernel(i,d)))
    g=group_tree("有坡草面的短茬补层",lib)
    inst=next(q for q in g.nodes if q.type=="INSTANCE_ON_POINTS")
    cam=create(g,'GeometryNodeObjectInfo');assign(g,cam.inputs[0],create(g,'GeometryNodeInputActiveCamera').outputs[0])
    dist=vector(g,'DISTANCE',cam.outputs['Location'],create(g,'GeometryNodeInputPosition').outputs[0])
    assign(g,inst.inputs['Selection'],scalar(g,"LESS_THAN",dist,20.5))
    original=inst.inputs['Scale'].links[0].from_socket
    vec=create(g,"ShaderNodeCombineXYZ");vec.inputs[0].default_value=1.;vec.inputs[1].default_value=1.
    assign(g,vec.inputs[2],inv(g,fade(g,dist,12.8,20.5)));assign(g,inst.inputs['Scale'],vector(g,'MULTIPLY',original,vec.outputs[0]))
    tidy(g)
    by={key(o):o for o in s.objects if o.type=='MESH' and not o.hide_render}
    o=by["R11/SITE/GROUND/359-BASEMENT-CLIP"];v=world_vertices(o);f=triangles(o);t=v[f]
    idx=np.array([p.material_index for p in o.data.loop_triangles])
    n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);area=np.linalg.norm(n,axis=-1)*.5
    n/=np.maximum(1.e-9,area[:,None]*2)
    valid=np.isin(idx,[4,6])&(np.abs(n[:,2])>.865)&(np.abs(n[:,2])<.9954)
    print('candidate slopes',valid.sum(),round(float(area[valid].sum())),flush=True)
    t=t[valid];area=area[valid]
    # Restrict to surfaces already occupied by the old, individually clipped grass field.
    from mathutils.kdtree import KDTree
    prev=np.concatenate([world_vertices(o) for k,o in by.items() if k.startswith('R13/TURF/')])
    kd=KDTree(len(prev))
    for j,p in enumerate(prev):kd.insert(p,j)
    kd.balance()
    T=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
    extra=[q for k,q in by.items() if k.startswith(("松园路 · 石板","R10.GARDEN.road.","R10.GARDEN.shore.north.retaining_tread","R162/SONGYUAN/"))]
    deps=bpy.context.evaluated_depsgraph_get()
    arr=np.concatenate([world_vertices(q.evaluated_get(deps))[triangles(q.evaluated_get(deps))] for q in extra]).reshape(-1,3)
    A=BVHTree.FromPolygons(arr.tolist(),np.arange(len(arr)).reshape(-1,3).tolist(),all_triangles=True)
    _,hard=duff162.grounds(s)
    count=int(min(area.sum()*11.85,225000))
    rng=np.random.default_rng(659904)
    xy=np.einsum('ijk,ij->ik',t[rng.choice(len(t),count,p=area/area.sum())],rng.dirichlet([1,1,1],size=count))
    seed=rng.random((count,4));rng2=random.Random(1625603)
    points=[];excluded=0
    for p,rand in zip(xy,seed):
        x,y,z=p
        if kd.find(p)[2]>.425:continue
        density=math.sin(x*1.666+.59*math.cos(y*1.73))+.44*math.sin(x*5.-y*2.46)
        if rand[0]>.817+.141*density:continue
        hit,n,j,_=T.ray_cast((x,y,z+.041),(0.,0.,-1.),.11)
        if not hit or abs(hit.z-z)>.0028:continue
        if n.z<0:n=-n
        sz=.68+.57*rand[1]
        r=.107*sz;valid=True
        for a,b in [(0.,0.),(r,0.),(-r,0.),(0.,r),(0.,-r)]:
            pt=x+a,y+b,z+.15
            hh,nn,j,_=T.ray_cast(pt,(0.,0.,-1.),.31)
            if hh is None or idx[j] not in (4,6) or abs(hh.z-z+(a*n.x+b*n.y)/n.z)>.0045 or A.ray_cast(pt,(0.,0.,-1.),.31)[0] or hard.ray_cast(pt,(0.,0.,-1.),.31)[0]:
                valid=False;break
        if not valid:excluded+=1;continue
        e=(n.to_track_quat('Z','Y')@Euler((0.,0.,rand[2]*math.tau)).to_quaternion()).to_euler()
        points.append(((x,y,z-.00075),rng2.randrange(9),(sz,sz,sz*(.8+rand[3]*.34)),e))
    ob=shoots_on_points("坡面 · 贴地茎叶",points,g);s.collection.objects.link(ob)
    ob["component_id"]="R162/MICRO/SLOPE";ob['entity_id']='SYSU-SC-ENV-CAMPUS';ob["role"]="turf_slope"
    ob["source_record_id"]="R13 substrate groups / evaluated R10 and R11 hard surface setback"
    ob["evidence_state"]="inferred";ob["geometry_revision"]="R162-SLOPE-02"
    return dict(candidates=count,rooted=len(points),edges_excluded=excluded,area=area.sum())
