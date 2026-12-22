"""Living ground at the four buildings. All roots are in local metres."""
from collections import defaultdict
from math import cos,sin,tau,pi
import math, random,sys
import bpy
import numpy as np
from mathutils import Vector,Euler
from project_r16 import *
sys.path[:0]=[str(R14/"植被"),str(R12/"植被"),str(R152)]
from check_region_r16 import mesh_tree,surface_key,key,object_xyz
from plants_geometry import instance_family,shoots_on_points
from tree_geometry import Geometry,horizontal,leaf_material
from hedge_369 import group_tree,plant_asset,material_wood,closed_plant
from materials152 import detail_stone
from ground_finish16 import metal
from turf152 import kernel,instance_nodes
G=ROOT/"园林"
UP=Vector((0,0,1))
PREFIX="R16/PLANTING/"
RANGES=(("平地",.465),("近边",.122),("细边",.069))

def mark(o,cid,role,source="五期同址航片与楼堂同向照片"):
    o["component_id"]=PREFIX+cid
    o["entity_id"]="R16-LINGNAN-GARDEN"
    o["geometry_revision"]="R16-PLANTING-02"
    o["source_record_id"]=source
    o["evidence_state"]="inferred"
    o["role"]=role
    return o

def item(group,cid,mesh,role):
    o=bpy.data.objects.new("R16 · "+cid,mesh)
    group.objects.link(o)
    return mark(o,cid,role)

class Floor:
    def __init__(self,scene):
        t=[o for o in scene.objects if surface_key(o) or key(o) in ("R16/WEST/SHOULDER","R16/JOIN/EAST-GRADE")]
        self.bvh,self.keys=mesh_tree(t,top=True)
        self.paths,_=mesh_tree([o for o in scene.objects if key(o).startswith(("R16/WALK/","R16/ROAD/PAVING/")) or
                 (key(o).startswith("R16/JOIN/EAST-") and not key(o).endswith("GRADE"))],top=True)
    def sample(self,x,y):
        p,n,i,d=self.bvh.ray_cast((x,y,44.),(0,0,-1),67.)
        if p is None:return None
        return (p.z,n if n.z>=0 else -n,self.keys[i])
    def blocked(self,x,y):
        return self.paths.ray_cast((x,y,44.),(0,0,-1),67.)[0] is not None

def trim_inherited(scene):
    claim=np.load(G/"接边根域.npz")["claim"]
    results={}
    for o in scene.objects:
        if not key(o).startswith("R152/TURF/"):continue
        pos=object_xyz(o)
        xx=np.floor((pos[:,0]+50)*20).astype(int);yy=np.floor((517-pos[:,1])*20).astype(int)
        ok=(xx>=0)&(yy>=0)&(xx<claim.shape[1])&(yy<claim.shape[0])
        keep=np.ones(len(pos),bool);keep[ok]=claim[yy[ok],xx[ok]]==0
        results[key(o)]=int((~keep).sum())
        if keep.all():continue
        original=o.data
        m=bpy.data.meshes.new("R16 接界移交 · "+o.data.name)
        m.vertices.add(int(keep.sum()))
        coords=np.empty((len(pos),3),'f');original.vertices.foreach_get("co",coords.ravel())
        m.vertices.foreach_set("co",coords[keep].ravel())
        for name,dtype,prop in (("patch_rpy","FLOAT_VECTOR","vector"),("patch_scale","FLOAT_VECTOR","vector"),
                                  ("patch_index","INT","value"),("lod_seed","FLOAT","value")):
            data=np.empty((len(pos),3 if prop=="vector" else 1),dtype="i" if dtype=="INT" else "f")
            original.attributes[name].data.foreach_get(prop,data.ravel())
            m.attributes.new(name,dtype,"POINT").data.foreach_set(prop,data[keep].ravel())
        m.update();o.data=m;o["r16_retired_patch_count"]=results[key(o)]
    return results

def grass(scene,floor,group):
    mats=[]
    shared=bpy.data.node_groups["R16 · 共用草叶与根层环境"]
    for label in ("日晒草叶","背阴草叶","陈叶与茎鞘"):
        m=bpy.data.materials["R15.2 · "+label].copy()
        m.name="R16 · "+label
        n=next(n for n in m.node_tree.nodes if n.type=="GROUP" and n.node_tree.name=="R15.2 · 草叶草底湿度与斑块")
        n.node_tree=shared;mats.append(m)
    with np.load(G/"短草连续分布.npz") as d:a={k:d[k] for k in d.files}
    placed={}
    rad=a["radius"]
    for (style,reference),mask in zip(RANGES,(rad>=.18,(rad>=.10)&(rad<.18),rad<.10)):
        libs=[];source=[]
        for lod,density in enumerate((3750.,540.)):
            lib=bpy.data.collections.new(f"R16 · {style} · 叶束 {lod}")
            libs.append(lib)
            for i in range(12):
                name=f"R16_{style}_{lod}_{i:02d}"
                me=kernel(name,reference,i//4,i%4,density,mats)
                ob=bpy.data.objects.new(name,me);ob["profile_index"]=i
                lib.objects.link(ob)
                if lod==0:source.append(int(me["blades"]))
        nodes=instance_nodes("R16 · "+style+" · 随眼距切换实体草密度",libs)
        xyz=[];scale=[];rpy=[];ix=[];lod=[]
        for j in np.flatnonzero(mask):
            x,y=map(float,a["xy"][j]);r=float(rad[j])
            sample=floor.sample(x,y)
            if not sample or sample[1].z<.61 or floor.blocked(x,y):continue
            z,n,owner=sample
            valid=False
            for attempt in range(4):
                valid=True
                for u,v in ((r,0.),(-r,0.),(0.,r),(0.,-r),(.707*r,.707*r),(-.707*r,-.707*r),(.707*r,-.707*r),(-.707*r,.707*r)):
                    s=floor.sample(x+u,y+v)
                    if not s or abs(s[0]-(z-(n.x*u+n.y*v)/n.z))>.012 or floor.blocked(x+u,y+v):
                        valid=False;break
                if valid:break
                r*=.65
            if not valid or r<.032:continue
            rot=n.to_track_quat("Z","Y")@Euler((0,0,float(a["orientation"][j]))).to_quaternion()
            xyz.append((x,y,z-.0035));rpy.append(list(rot.to_euler()))
            scale.append((r/reference,r/reference,float(a["height"][j])))
            ix.append(int(a["index"][j]));lod.append(float(a["seed"][j]))
        me=bpy.data.meshes.new("R16 · 实体短草 "+style)
        me.vertices.add(len(xyz));me.vertices.foreach_set("co",np.ascontiguousarray(xyz,"f").ravel())
        for name,t,p,v in (("patch_rpy","FLOAT_VECTOR","vector",rpy),("patch_scale","FLOAT_VECTOR","vector",scale),
                            ("patch_index","INT","value",ix),("lod_seed","FLOAT","value",lod)):
            me.attributes.new(name,t,"POINT").data.foreach_set(p,np.ascontiguousarray(v,"i" if t=="INT" else "f").ravel())
        me.update()
        o=item(group,"TURF/"+style,me,"folded_blade_centres")
        o.modifiers.new("十一至十九米近叶过渡，四十至六十三米转共用草底","NODES").node_group=nodes
        placed[style]={"roots":len(xyz),"rejected":int(mask.sum())-len(xyz),"near_blades_per_patch":source}
        print("R16 turf",style,len(xyz),flush=True)
    return placed

def petal_family():
    lib=bpy.data.collections.new("R16 · 超泉留花低篱")
    leaf=(.085,.213,.027)
    materials=[material_wood(),leaf_material("花丛叶正",leaf),leaf_material("花丛叶背",leaf,underside=True)]
    for j,col in enumerate(((.71,.08,.093),(.96,.47,.055),(.863,.649,.563),(.65,.14,.213))):
        m=metal("花瓣 "+str(j),col,.0)
        bs=m.node_tree.nodes.get("Principled BSDF")
        bs.inputs["Roughness"].default_value=.64
        bs.inputs["Subsurface Weight"].default_value=.12
        materials.append(m)
    for j in range(6):
        rng=random.Random(1611431+873*j)
        g=closed_plant(rng,j)
        for k in range(16):
            axis=horizontal(k*2.4+rng.uniform(-.4,.4))
            center=UP*((.36,.43,.46,.40,.49,.42)[j]*rng.uniform(.89,1.09))+axis*rng.uniform(.02,.215)
            g.tube([center*.53,center*.80-axis*.015,center],[.0024,.0019,.00155],5,rng)
            for count in range(rng.randint(5,9)):
                angle=count*2.41
                mid=center+.009*math.sqrt(count)*horizontal(angle)+UP*(.020-.0028*count)
                g.tube([center-UP*.007,mid],[.0014,.0021],4,rng,slot=4)
                tone=(3,6,3,5,6,3)[j]
                for n in range(5):
                    d=horizontal(n*tau/5+angle)
                    g.blade(mid,(d+UP*rng.uniform(.19,.43)).normalized(),.012,.010,rng,.5,tone,tone,.25)
        obj=bpy.data.objects.new("R16 · 花簇 "+str(j),g.mesh("花、萼、木枝与双面叶 "+str(j),materials,True))
        lib.objects.link(obj)
    return group_tree("CHAO",lib)

def underplants(group,floor):
    rows=read(G/"低植布置.json")["rows"]
    kinds=defaultdict(list);rejected=[]
    for i,(x,y,k,s,a,ix,zone) in enumerate(rows):
        q=floor.sample(x,y)
        if not q or q[1].z<.65 or floor.blocked(x,y):
            rejected.append(i);continue
        z,n,_=q
        orient=n.to_track_quat("Z","Y") if k in ("litter","twig","fern","sedge","broad") else UP.to_track_quat("Z","Y")
        rot=(orient@Euler((0.,0.,a)).to_quaternion()).to_euler()
        kinds[k].append(((x,y,z-(.001 if k in ("litter","twig") else .008)),ix,(s,s,s),rot,i))
    for k,pts in kinds.items():
        if k in ("hedge","wine","lime"):
            nodes=plant_asset(dict(hedge="green",wine="wine",lime="lit")[k])[0]
        elif k=="flower":nodes=petal_family()
        else:nodes=instance_family(k).group
        nodes.name="R16 · 林下叶组 "+k
        ob=shoots_on_points("R16 · 低植 "+k,[r[:4] for r in pts],nodes)
        group.objects.link(ob);mark(ob,"LOW/"+k,"garden_layer")
        ob.data.attributes.new("survey_row","INT","POINT").data.foreach_set("value",[r[4] for r in pts])
    return {"planted":{k:len(v) for k,v in kinds.items()},"rejected":rejected}

def stone_course(group,floor):
    data=read(G/"岭南堂北阶东石花池.json")
    pts=[Vector(q) for q in data["xy"]]
    geo=Geometry()
    z=[floor.sample(*p)[0] for p in pts]
    facade=detail_stone("北庭花池细凿面",(.28,.24,.19),(.42,.37,.318),True)
    cap=detail_stone("北庭花池压顶",(.43,.39,.315),(.59,.54,.47),True)
    cross=[(-.052,-.054),(.052,-.054),(.052,.107),(.073,.107),(.073,.151),(.064,.163),
           (-.064,.163),(-.073,.151),(-.073,.107),(-.052,.107)]
    rings=[]
    for a,p,b,h in zip(pts[-1:]+pts[:-1],pts,pts[1:]+pts[:1],z):
        u=(p-a).normalized();v=(b-p).normalized()
        direction=(u+v).normalized()
        vec=Vector((direction.y,-direction.x))/max(.35,direction.dot(u))
        rings.append([Vector((*(p+vec*s),h+t)) for s,t in cross])
    for a,b in zip(rings,rings[1:]+rings[:1]):
        start=[geo.vertex(p.lerp(q,.003)) for p,q in zip(a,b)]
        end=[geo.vertex(q.lerp(p,.003)) for p,q in zip(a,b)]
        for j in range(len(a)):
            k=(j+1)%len(a)
            geo.face([start[j],start[k],end[k],end[j]],int(2<=j<=8),smooth=False)
        geo.face(start[::-1],smooth=False);geo.face(end,smooth=False)
    item(group,"BED/038-E",geo.mesh("北庭双重石作",[facade,cap]),"raised_stone_trim")
    return len(z)

def dimmed(obj,name,scene,watt):
    dr=obj.driver_add(name).driver;var=dr.variables.new();var.name="phase"
    var.targets[0].id_type="SCENE";var.targets[0].id=scene;var.targets[0].data_path='["照明 · 00 时段"]'
    dr.expression="0.0 if phase<0.5 else ("+str(watt)+" if phase<1.5 else "+str(watt*.64)+")"

def lamp_pair(scene,group):
    metalwork=metal("林间黑铁与青铜脚座",(.037,.047,.044),.72)
    trim=metal("灯座细箍",(.168,.121,.066),.69)
    glass=metal("乳白球灯",(.670,.682,.64),.01)
    bs=glass.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Emission Color"].default_value=(1.,.723,.394,1.)
    dimmed(bs.inputs["Emission Strength"],"default_value",scene,3.25)
    rng=random.Random(3731);g=Geometry()
    def turn(x,y,z,profile,slot,steps=24):
        rows=[]
        for h,r in profile:
            rows.append([g.vertex((x+cos(j*tau/steps)*r,y+sin(j*tau/steps)*r,z+h)) for j in range(steps)])
        for a,b in zip(rows,rows[1:]):
            for j in range(steps):
                k=(j+1)%steps
                g.face([a[j],a[k],b[k],b[j]],slot)
        g.face(rows[0][::-1],slot,smooth=False);g.face(rows[-1],slot,smooth=False)
    turn(0,0,0,[(-.07,.189),(.038,.189),(.058,.178),(.066,.135),(.20,.115),(.48,.091),
                (.52,.103),(.55,.081),(.60,.058),(2.64,.044),(2.68,.071),(2.71,.071),(2.78,.044),(3.17,.04)],0)
    for h,r in ((.059,.165),(.523,.104),(2.69,.073),(3.119,.063)):
        turn(0,0,h,[(0,r),(.017,r+.002),(.032,r)],1)
    for i in range(5):
        p=horizontal(i*pi/2)*(.31 if i<4 else 0.)
        top=3.013 if i<4 else 3.30
        if i<4:g.tube([UP*2.77,UP*2.78+p*.65,UP*2.83+p*.94,UP*2.895+p],[.035,.026,.023,.026],12,rng,ridges=0.)
        turn(p.x,p.y,top,[(-.151,.038),(-.128,.065),(-.098,.078),(-.091,.067)],0)
        turn(p.x,p.y,top,[(.137*sin(a),.137*cos(a)) for a in np.linspace(-1.53,1.53,20)],2,32)
    body=g.mesh("丰盛堂 · 五球灯座与托臂",[metalwork,trim,glass])
    floor=Floor(scene);coords=[]
    for i,pos in enumerate(read(REVIEW/"林下与草皮布置.json")["lamp_centres"]):
        z=floor.sample(*pos)[0]
        assert not floor.blocked(*pos)
        o=item(group,"FITTING/"+str(i),body,"garden_lantern")
        coord=(*pos,z);o.location=coord;coords.append(coord)
        light=bpy.data.lights.new("R16 · 丰盛堂庭灯","POINT")
        light.energy=0.;light.shadow_soft_size=.38;light.color=(1.,.721,.464)
        dimmed(light,"energy",scene,48.)
        obj=bpy.data.objects.new(light.name,light)
        group.objects.link(obj);mark(obj,"LAMP/"+str(i),"scheduled_light")
        obj.location=Vector(coord)+UP*3.095
        # Avoid blocking the light with the milk glass at the centre of the cluster.
        obj.location.x+=.21;obj.location.y+=.20
    return coords

def apply(scene):
    group=bpy.data.collections.new("R16 · 超泉花植、北庭石作与修剪草皮")
    scene.collection.children.link(group)
    floor=Floor(scene)
    info={"old_trim":trim_inherited(scene)}
    print("Retired inherited grass",info,flush=True)
    info["grass"]=grass(scene,floor,group)
    info["understory"]=underplants(group,floor)
    info["rim_blocks"]=stone_course(group,floor)
    info["garden_lights"]=lamp_pair(scene,group)
    scene["r16_garden_phase"]="day off, dusk full, night partial"
    return info

def review(scene):
    floor=Floor(scene)
    rows={};problems=[];counts=defaultdict(int)
    for o in scene.objects:
        cid=key(o)
        if not cid.startswith(PREFIX):continue
        role=o["role"]
        if role=="garden_lantern":
            x,y,z=o.matrix_world.translation
            if abs(z-floor.sample(x,y)[0])>.01 or floor.blocked(x,y):problems.append(cid)
        if role not in ("folded_blade_centres","garden_layer"):continue
        centres=object_xyz(o)
        misses=blocked=0;worst=0.
        for x,y,z in centres:
            r=floor.sample(x,y)
            if not r:misses+=1;continue
            blocked+=int(floor.blocked(x,y))
            worst=max(worst,abs(r[0]-z))
        rows[cid]={"count":len(centres),"no_ground":misses,"paving_centres":blocked,"max_abs_dz_m":float(worst)}
        counts[role]+=len(centres)
        if misses or blocked or worst>.021:problems.append(cid)
    common=bpy.data.node_groups["R16 · 共用草叶与根层环境"]
    for name in ("日晒草叶","背阴草叶","陈叶与茎鞘"):
        if not any(n.type=="GROUP" and n.node_tree==common for n in bpy.data.materials["R16 · "+name].node_tree.nodes):problems.append(name)
    if not any(n.type=="GROUP" and n.node_tree==common for n in bpy.data.node_groups["R16 · 四栋短草根层"].nodes):problems.append("soil")
    lamps=[o for o in scene.objects if key(o).startswith(PREFIX+"LAMP/")]
    states=[];prev=scene["照明 · 00 时段"]
    for p in (0,1,2,prev):
        scene["照明 · 00 时段"]=p;scene.update_tag();scene.frame_set(1);scene.view_layers[0].update()
        states.append([o.data.energy for o in lamps])
    return {"passed":not problems and counts["folded_blade_centres"]>90000 and counts["garden_layer"]>1500 and len(lamps)==2 and sum(states[0])==0 and sum(states[1])>sum(states[2])>0,
            "counts":dict(counts),"problems":problems,"by_emitter":rows,"lamps_w":states[:3]}
