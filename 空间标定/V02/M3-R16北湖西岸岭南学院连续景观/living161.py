"""West grove meshes. Curved taper, fluted root collars and continuous grain in metres."""
import sys,bpy,random,math
import numpy as np
from mathutils import Vector,Euler
from math import cos,sin,pi,tau
from project_r16 import *
import canopy16 as ca
from tree_geometry import shoots_on_points,leaf_material,Geometry,horizontal
from plants_geometry import instance_family
from materials152 import create,bsdf,mix,assign,noise,vector,mathnode
from base161 import S,D,OUT,key
Z=Vector((0,0,1))
BARK="肌理沿干轴"
HEROES={
 "JT-SW-ISLAND-02":(1.35,.205,1.28,-.79,4,1.04),
 "FS-C-WALK-11":(1.26,.275,.90,-.36,4,.97),
 "JT-SW-ISLAND-01":(1.13,.214,-1.56,.81,5,1.11),
 "FS-C-WALK-12":(.93,.348,.43,.45,3,.94),
 "T-JT-SW-01":(1.25,.184,1.56,-1.26,5,1.04),
 "FS-C-WALK-09":(1.23,.286,-.89,-.49,4,1.05),
 "FS-C-WALK-07":(1.05,.32,.69,.27,3,1.01),
 "T-LN-NW-01":(1.19,.246,1.30,-.45,5,1.08),
 "LN-GATE-TREES-01":(1.20,.254,.90,-.63,4,1.05),
 "LN-GATE-TREES-02":(1.22,.275,-1.18,.42,4,1.08),
}
def bark_material(which,scale=1.):
    tag="R16.1 · 树皮扫描 · "+which
    if bpy.data.materials.get(tag):return bpy.data.materials[tag]
    name="bark_willow_02" if which in ("light","silver") else "bark_brown_02"
    entry=next(q for q in read(ROOT/"材质/树皮纹理与许可.json") if q["name"]==name)
    tint={"old":(.75,.76,.65),"brown":(.94,.85,.76),"light":(.73,.76,.71),
          "silver":(.90,.93,.8),"hollow":(.19,.16,.15)}[which]
    mat=bpy.data.materials.new(tag);mat.use_nodes=True;mat.diffuse_color=(.112,.087,.054,1.)
    mat["asset"]=name;mat["source"]=entry["source"];mat["license"]="CC0"
    nt=mat.node_tree;nt.nodes.clear()
    uv=create(nt,"ShaderNodeUVMap","按轴向弧长与周长展开");uv.uv_map=BARK
    coords=uv.outputs[0]
    tex={}
    for q in entry["files"]:
        path=ROOT/"材质/树皮"/q["local"]
        assert digest(path)==q["sha256"]
        data=bpy.data.images.get(q["local"]) or bpy.data.images.load(str(path),check_existing=True)
        data.colorspace_settings.name='sRGB' if q["map"]=="diff" else 'Non-Color'
        if not data.packed_file:data.pack()
        data["r161_source_sha256"]=q["sha256"]
        n=create(nt,"ShaderNodeTexImage",q["map"]);n.image=data
        nt.links.new(coords,n.inputs[0]);tex[q["map"]]=n.outputs[0]
    geo=create(nt,"ShaderNodeNewGeometry")
    p=geo.outputs["Position"]
    obj=create(nt,"ShaderNodeObjectInfo")
    height=create(nt,"ShaderNodeSeparateXYZ");assign(nt,height.inputs[0],vector(nt,"SUBTRACT",p,obj.outputs["Location"]))
    m=noise(nt,p,1.87,4.3)
    fine=noise(nt,p,13.8,3.8)
    humid=mathnode(nt,"MULTIPLY_ADD",height.outputs[2],-.30,1.12)
    spot=mathnode(nt,"MULTIPLY_ADD",mathnode(nt,"ADD",m,mathnode(nt,"MULTIPLY",fine,.51)),3.1,-2.13)
    variation=mathnode(nt,"MULTIPLY_ADD",obj.outputs["Random"],.42,.79)
    dry=vector(nt,"SCALE",vector(nt,"MULTIPLY",tex["diff"],tint),variation)
    sat=mix(nt,mathnode(nt,"MULTIPLY",humid,spot),dry,vector(nt,"MULTIPLY",dry,(.60,.87,.42)))
    nrm=create(nt,"ShaderNodeNormalMap","干皮细裂");nrm.uv_map=BARK
    nrm.inputs["Strength"].default_value=.88
    assign(nt,nrm.inputs["Color"],tex["nor_gl"])
    bump=create(nt,"ShaderNodeBump","维管裂隙")
    bump.inputs["Distance"].default_value=.008 if which=="old" else .004
    bump.inputs["Strength"].default_value=.37
    nt.links.new(nrm.outputs[0],bump.inputs["Normal"]);assign(nt,bump.inputs["Height"],tex["disp"])
    surf=bsdf(nt,sat,mathnode(nt,"MULTIPLY_ADD",tex["rough"],.55,.34),bump.outputs[0])
    surf.inputs["Specular IOR Level"].default_value=.29
    nt.links.new(surf.outputs[0],create(nt,"ShaderNodeOutputMaterial").inputs["Surface"])
    for i,n in enumerate(nt.nodes):n.location=((i%6)*242,(i//6)*-400)
    return mat

def unit(v):
    return v.normalized() if v.length>.00001 else Z.copy()

def curve(knots,div=4):
    result=[];src=[knots[0]]+list(knots)+[knots[-1]]
    for i in range(1,len(src)-2):
        a,b,c,d=src[i-1:i+3]
        for j in range(div):
            t=j/div
            result.append((b*2+(c-a)*t+(a*2-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)*.5)
    return result+[knots[-1]]

def sample(path,t):
    f=max(0.,min(1.,t))*(len(path)-1)
    j=min(len(path)-2,int(f))
    return path[j].lerp(path[j+1],f-j)

class Timber:
    def __init__(self,rng,palette):
        self.rng=rng;self.palette=palette
        self.verts=[];self.faces=[];self.uv=[];self.mat=[];self.smooth=[]
        self.n=0
    def face(self,f,uv,mat,smooth=True):
        self.faces.append(f);self.uv.extend(uv);self.mat.append(mat);self.smooth.append(smooth)
    def tube(self,path,radii,sides,flute=.08,mat=0,aspect=1.,grain=1.5,compression=.0):
        rng=self.rng
        initial=rng.uniform(0.,tau);phase=rng.uniform(-pi,pi);spin=rng.uniform(-.28,.24)
        arc=rng.random()*1.65;prev=None;axis=None
        span=max(.09,math.pi*2*max(radii)*.70/grain)
        span=max(1.,round(span)) if max(radii)>.22 else span
        offset=rng.random();side=range(sides)
        for j,(p,rad) in enumerate(zip(path,radii)):
            v=unit(path[min(j+1,len(path)-1)]-path[max(0,j-1)])
            if axis is None:axis=unit(v.cross(Z if abs(v.z)<.83 else Vector((0,1,0))))
            else:axis=unit(axis-v*axis.dot(v))
            other=v.cross(axis)
            t=j/(len(path)-1)
            ring=[]
            for b in side:
                a=tau*b/sides+initial+spin*t
                ridge=math.cos(5*a+phase+1.25*t)+.44*cos(8*a-phase-2.9*t)+.20*cos(15*a+t)
                r=rad*(1.+flute*(.38*math.sin(3*a+phase+t)+.60*ridge)+compression*(1.-t)**7*max(0.,cos(6*a+phase))**3)
                loc=p+axis*(r*cos(a))+other*(r*sin(a)*aspect)
                ring.append(len(self.verts));self.verts.append(tuple(loc))
            if prev is None:
                self.face(list(reversed(ring)),[(.3+.25*cos(tau*b/sides),.3+.25*sin(tau*b/sides)) for b in reversed(range(sides))],mat,False)
            else:
                end=arc+(path[j]-path[j-1]).length/grain
                for b in side:
                    u=offset+span*b/sides;u2=offset+span*(b+1)/sides
                    k=(b+1)%sides
                    self.face((prev[b],prev[k],ring[k],ring[b]),[(u,arc),(u2,arc),(u2,end),(u,end)],mat)
                arc=end
            prev=ring
        self.face(ring,[(.3+.25*cos(tau*b/sides),.3+.25*sin(tau*b/sides)) for b in side],mat,False)
        self.n+=1
    def finish(self,name):
        me=bpy.data.meshes.new(name)
        me.from_pydata(self.verts,[],self.faces)
        me.update()
        for m in self.palette:me.materials.append(m)
        me.polygons.foreach_set("use_smooth",np.asarray(self.smooth,'?'))
        me.polygons.foreach_set("material_index",np.asarray(self.mat,'i'))
        uv=me.uv_layers.new(name=BARK)
        uv.data.foreach_set("uv",np.asarray(self.uv,"f").ravel())
        me["r161_branch_chains"]=self.n
        return me

def shoot(obj,items):
    assert len(items)>0,obj.name
    me=bpy.data.meshes.new(obj.data.name+" · 更新")
    me.from_pydata([tuple(q[0]) for q in items],[],[])
    for k,t,i in (("shoot_variant","INT",1),("shoot_scale","FLOAT_VECTOR",2),("shoot_angles","FLOAT_VECTOR",3)):
        me.attributes.new(k,t,"POINT").data.foreach_set("value" if i==1 else "vector",
            np.asarray([q[i] if i==1 else tuple(q[i]) for q in items],dtype="i" if i==1 else "f").ravel())
    me.update();obj.data=me;obj["instance_count"]=len(items)

def roughness(q,number):
    return q*(.87+.11*math.sin(number*4.427))

def blend_axis(path,n):
    return [sample(path,j/(n-1)) for j in range(n)]

def hero_bark(row,rng):
    if row["habit"]=="fig":return "old"
    if row["habit"]=="airy":return "silver" if rng.random()<.55 else "light"
    return rng.choice(["brown","brown","old","light"])

def crown_safe(clear,path,pad):
    # Test the bough after rotating the local stem into the actual campus map.
    return clear.points_clear(np.asarray([tuple(p) for p in path]),pad)

def build_tree(row,site,objects,patch,ctrl):
    ident=row["id"];suffix=ident.split('/')[-1]
    rng=random.Random(row["seed"]+731+int(patch or 0)*1229)
    root=objects[ident]
    west=row["zone"] in ("FS-C-WALK","FS-EDGE","JT-SW-ISLAND","FS-N-CANOPY","LN-GATE-TREES")
    big=suffix in HEROES or row["feature_tree"]
    clear=ca.Clearance(site,row)
    h=row["height_m"];dbh=row["dbh_m"]
    rx,ry=row["crown_radii_m"]
    d0,t0,tilt,side_sway,forks,span=HEROES.get(suffix,(
        1.14 if row["feature_tree"] else rng.uniform(.91,1.18),
        rng.uniform(.225,.32) if west else rng.uniform(.24,.409),
        rng.choice([-1.,1.])*rng.uniform(.30,1.12),rng.uniform(-.65,.68),
        rng.choice((3,4,5)) if west else rng.choice((3,3,4)),rng.uniform(.88,1.06)))
    radius=.5*dbh*d0*(.94 if patch else 1.)
    if big:radius=min(.47,radius)
    else:radius=min(.36,radius)
    rz=h*t0
    axis=horizontal(rng.uniform(-pi,pi))
    if suffix in HEROES:axis=horizontal(math.radians(186.-row['crown_bearing_deg'])+rng.uniform(-.30,.34))
    cross=Z.cross(axis)
    bend=axis*tilt+cross*side_sway
    bark=hero_bark(row,rng)
    wood=Timber(rng,[bark_material(bark),bark_material("old"),bark_material("hollow")])
    base=Vector((0,0,-.139))
    def point(s,lateral,wave):
        return bend*lateral+cross*wave+Z*s
    mid=point(rz,.32,rng.uniform(-.135,.135))
    high=point(.60*h,.69,rng.uniform(-.19,.23))
    trunk=curve([base,Z*.095,point(rz*.27,.067,-.023),point(rz*.62,.176,rng.uniform(-.11,.10)),
                 mid,point(rz+(.60*h-rz)*.48,.57,rng.uniform(-.18,.13)),high,
                 point(h*.83,.84,.34),point(h*.962,.96,.20)],5 if big else 3)
    extent=[.0,.125,.25,.375,.5,.625,.75,.875,1.]
    sizes=np.array([1.86,1.62,1.21,1.03,.99,.75,.45,.18,.048])*radius
    wood.tube(trunk,np.interp(np.linspace(0,1,len(trunk)),extent,sizes),
              44 if big else (25 if west else 17),flute=.095 if big else .069,
              aspect=rng.uniform(.88,1.04),grain=rng.uniform(1.15,1.79),compression=.18)
    emitted=0;branch_count=0;root_ends=[]
    # Flared roots start inside the base and diminish into the sampled surface.
    for i in range(10 if big else (8 if west else 6)):
        d=horizontal(i*2.39996+rng.uniform(-.28,.28))
        sep=Z.cross(d)
        reach=min(2.18,radius*rng.uniform(3.2,6.7) if big else radius*rng.uniform(2.75,5.1))
        if patch:reach=min(reach,max(.6,row["root_to_keepout_distance_m"]-.28))
        width=radius*rng.uniform(.34,.72)
        attach=sample(trunk,rng.uniform(.185,.38))
        path=[attach+d*radius*.48]
        rr=[width*.19]
        phase=rng.uniform(0,tau)
        for j in range(12):
            t=j/11
            p=d*(radius*.64+(reach-radius*.64)*t)+sep*(math.sin(t*7+phase)*reach*.066*t)
            z=clear.ground_z(p.x,p.y)
            if z is None or abs(z)>.46:break
            b=width*(1.-t)**1.27
            path.append(p+Z*(z+width*.94*(1.-t)**4-.022-.052*t**5))
            rr.append(.011+b)
        if len(path)<6:continue
        path=curve(path,2)
        sizes=np.interp(np.linspace(0,len(rr)-1,len(path)),np.arange(len(rr)),rr)
        wood.tube(path,sizes,13 if big else 8,.163,aspect=1.19,grain=1.15)
        root_ends.append(path[-1]);emitted+=1
        if (big or west) and i%2==0:
            start=sample(path,.47);end=path[-1]+sep*rng.uniform(.23,.54)-d*.14
            height=clear.ground_z(end.x,end.y)
            if height is not None and abs(height)<.33:
                end.z=height-.043
                trace=[start]
                for j in range(1,7):
                    p=start.lerp(end,j/6)+sep*(.043*sin(j*1.5))
                    z=clear.ground_z(p.x,p.y)
                    if z is None:break
                    p.z=z-.04*(j/6)**5;trace.append(p)
                if len(trace)>4:wood.tube(trace,np.linspace(width*.48,.008,len(trace)),8,.072,mat=1)
    # Uneven secondary leaders break up the long central pole.
    main=[];turn=rng.uniform(-pi,pi)
    if suffix in HEROES:turn=math.radians(178.-row["crown_bearing_deg"])+rng.uniform(-.38,.38)
    # The lateral leaders come off the parent at unequal levels. Closely spaced,
    # symmetric crotches read as standard Y-shaped street furniture in the B12 view.
    joints={"JT-SW-ISLAND-02":(.421,.674,.531,.729),
            "FS-C-WALK-11":(.532,.437,.737,.633),
            "JT-SW-ISLAND-01":(.467,.373,.571,.628,.74),
            "T-JT-SW-01":(.396,.573,.51,.646,.72)}
    onset=joints.get(suffix)
    if onset is None:
        growth=random.Random(562+row["seed"])
        lo=growth.uniform(.352,.488)
        onset=[lo+(i/(forks-1))*(.729-lo)+growth.uniform(-.02,.019) for i in range(forks)]
        growth.shuffle(onset)
    for i in range(forks):
        a=turn+i*tau/forks+rng.uniform(-.31,.32)
        flat=horizontal(a);lateral=Z.cross(flat)
        ratio=min(1.,rng.uniform(.78,1.02)*span)
        arc=Vector((flat.x*rx,flat.y*ry,0.))*ratio
        ankle=sample(trunk,onset[i])
        high_end=h*(.664+.59*(onset[i]-.35)+rng.uniform(-.040,.042))
        spread=arc*.81+Z*high_end
        bend_phase=sin(.836*row["seed"]+i*3.34)
        pos=ankle+flat*rng.uniform(.25,.65)+Z*(.076*h)+lateral*(.17*bend_phase)
        elbow=ankle+arc*rng.uniform(.33,.58)+Z*max(.115*h,(high_end-ankle.z)*(.38+.145*bend_phase))+lateral*rng.uniform(-.58,.55)
        curve2=ankle.lerp(spread,.72)+lateral*rng.uniform(-.67,.61)+Z*rng.uniform(-.4,.57)
        knots=[ankle,pos,elbow,curve2,spread]
        limb=curve(knots,5 if big else 3)
        for trial in range(5):
            if crown_safe(clear,limb[1:],.112):break
            limb=[Vector((p.x*.85,p.y*.85,p.z)) for p in limb]
            limb[0]=ankle
        else:continue
        base_r=radius*rng.uniform(.44,.68)
        ts=np.linspace(0,1,len(limb))
        profile=np.interp(ts,[0,.08,.13,.24,.47,.71,.90,1.],[1.18,1.09,.93,.89,.62,.38,.16,.063])*base_r
        wood.tube(limb,profile,22 if big else (14 if west else 10),.094,aspect=.94,grain=1.57,compression=.08)
        main.append((limb,base_r,flat))
        if big:
            # Raised lips in the crotches run down the main stem. No exposed cylinder caps.
            for flip in (-1,1):
                v=lateral*(flip*base_r*.62)
                seam=curve([sample(trunk,onset[i]-.04)+flat*radius*.65,
                            ankle+flat*radius*.75+v*.91,
                            sample(limb,.16)+v*1.17,
                            sample(limb,.31)+v*.49],4)
                wood.tube(seam,np.interp(np.linspace(0,1,len(seam)),[0,.37,.72,1.],[.013,.076,.052,.01]),9,.16,1)
            # Local woody folds merge into the trunk and taper below the fork.
            if i in (0,1,3):
                start=sample(trunk,.16)+flat*radius*.6
                fold=curve([start,sample(trunk,onset[i]*.53)+flat*radius*1.01,
                            sample(trunk,onset[i]*.78)+flat*radius*.87,ankle+flat*radius*.83,
                            sample(limb,.28)+flat*base_r*.5],3)
                wood.tube(fold,np.linspace(radius*.32,.015,len(fold)),10,.14,1)
    main.append((trunk[int(.55*len(trunk)):],radius*.54,bend.normalized()))
    leaves=objects[ident+'/LEAF-SHOOTS'];lobes=objects[ident+'/CROWN']
    small=ca.make_bank(leaves.modifiers[0].node_group)
    dense=ca.make_bank(lobes.modifiers[0].node_group)
    fine=[];clusters=[]
    def group(p,d,bank,dest,scale):
        v=rng.randrange(len(bank.extents))
        r=unit(d).to_track_quat("X","Z").to_euler()
        rand=scale*rng.uniform(.78,1.16)
        for clip in (1.,.74):
            s=rand*clip
            item=(p,v,(s,s*rng.uniform(.84,1.13),s*rng.uniform(.84,1.12)),r)
            if clear.points_clear(ca.transformed_extents(item,bank)):
                dest.append(item);return True
        return False
    for j,(limb,thickness,flat) in enumerate(main):
        count=8 if big else (7 if west else 6)
        for k in range(count):
            # Lower limbs extend sideways before rising, higher branches seek light.
            t=min(.98,.345+.655*(k+.35)/count)
            attach=sample(limb,t)
            ang=math.atan2(flat.y,flat.x)+(1 if k%2 else -1)*rng.uniform(.48,1.32)
            if k==count-1:ang=math.atan2(flat.y,flat.x)+rng.uniform(-.53,.53)
            d=horizontal(ang);lat=Z.cross(d)
            size=min(rx,ry)*rng.uniform(.35,.78)*(1.-t*.20)
            target=attach+d*size+Z*min(h*.97-attach.z,rng.uniform(.08,.29)*h*(1.05-t*.38))
            stretch=math.hypot(target.x/rx,target.y/ry)
            if stretch>.96:target.x*=.96/stretch;target.y*=.96/stretch
            anchor=attach.lerp(target,.34)+lat*rng.uniform(-.24,.24)-Z*rng.uniform(.04,.22)
            mid=attach.lerp(target,.75)+lat*rng.uniform(-.26,.24)+Z*rng.uniform(-.14,.38)
            line=curve([attach,anchor,mid,target],3 if big else 2)
            if not crown_safe(clear,line,.055):continue
            r0=max(.014,thickness*(.43-.32*t))
            wood.tube(line,np.linspace(r0,.005,len(line)),10 if big else 6,.08,grain=1.31)
            branch_count+=1
            for u in range(4 if big or west else 3):
                tip=sample(line,.32+.663*(u+.75)/(4 if big or west else 3))
                aim=unit(d+lat*((-1)**u)*rng.uniform(.52,1.27)+Z*rng.uniform(-.72,.80))
                q=tip+aim*min(size*.47,rng.uniform(.45,1.55))
                secondary=curve([tip,tip.lerp(q,.5)+lat*rng.uniform(-.15,.14),q],2)
                if not crown_safe(clear,secondary,.035):continue
                wood.tube(secondary,np.linspace(r0*.46,.003,len(secondary)),6 if big else 5,.06)
                for s in range(3):
                    start=sample(secondary,.38+.30*s)
                    direction=unit(aim+lat*(.55 if s%2 else -.57)+Z*rng.uniform(-.36,.69))
                    factor=min(1.23,.63+min(rx,ry)/9.)
                    group(start,direction,small,fine,factor)
                    if s>0 or (big and k%2):
                        group(start,unit(direction+lat*rng.uniform(-.38,.38)),dense,clusters,factor*(1.04 if big or west else .93))
            group(target,unit(d+Z*.44),dense,clusters,1.06)
        if big:
            # Short pendulous aerial root fans, restricted to the verges.
            p=sample(limb,.54)
            if clear.ground_z(p.x,p.y)!=None and j%2==0:
                for j0 in range(rng.randrange(3,8)):
                    a=sample(limb,.49+j0*.021)
                    end=a-Z*min(rng.uniform(.45,2.35),a.z-1.7)+horizontal(rng.random()*tau)*.19
                    hang=curve([a,a.lerp(end,.39)+horizontal(j0)*.057,end],3)
                    if crown_safe(clear,hang,.028):
                        wood.tube(hang,np.linspace(rng.uniform(.008,.019),.0024,len(hang)),6,.07,mat=1)
    if len(fine)<10 or len(clusters)<7 or emitted<3:return None
    # Check all low woody vertices including roots before switching the live instance.
    verts=np.array(wood.verts)
    near=verts[verts[:,2]<2.20]
    if np.any(site.clearance.distance("root",clear.to_world(near)[:,:2])<=0.) or near[:,2].min()<-.72:return None
    obj=objects[ident+"/WOOD"]
    obj.data=wood.finish("R16.1 · "+suffix+" 分干与伏根")
    shoot(leaves,fine);shoot(lobes,clusters)
    for ob in (obj,leaves,lobes,root):ob["r161_habit_revision"]="crotch / radial taper / rooted 01"
    for o,points in ((leaves,fine),(lobes,clusters)):o["instance_count"]=len(points)
    root["r161_forks"]=len(main)-1;root["r161_root_spurs"]=emitted
    root["r161_split_height_m"]=min(sample(trunk,t).z for t in onset);root["r161_display_diameter_m"]=2.*radius
    root["r161_photo_scope"]="Western court group alignment. Individual growth form inferred."
    ca._tree_stats(root,clear,obj,np.concatenate([ca.bbox_from_shoots(fine,small),ca.bbox_from_shoots(clusters,dense)]))
    if big:ctrl.append((root,trunk,radius,row))
    return {"id":ident,"close":big,"caliper":2.*radius,"forks":len(main)-1,"spur_count":emitted,
            "secondary":branch_count,"limbs":wood.n,"shoots":len(fine),"clusters":len(clusters),"faces":len(obj.data.polygons),"bark":bark}

def apply(scene):
    objects=ca._object_ids(scene);site=ca.Site()
    info=[];kept=[];ctrl=[]
    trees=read(ca.PLACEMENT)["trees"]
    for i,t in enumerate(trees):
        if t["habit"]=="palm":continue
        q=build_tree(t,site,objects,None,ctrl)
        if not q:q=build_tree(t,site,objects,1,ctrl)
        if not q:q=build_tree(t,site,objects,2,ctrl)
        if q:info.append(q)
        else:kept.append(t["id"])
        if i%15==1:print("Revision tree",i,len(info),flush=True)
    print("Revised",len(info),"Retained prior",kept,flush=True)
    from floorlife161 import ground_cover
    cover=ground_cover(scene,site,objects,trees,ctrl)
    bpy.context.view_layer.update()
    bpy.data.orphans_purge(do_recursive=True)
    record={"trees":info,"retained":kept,"cover":cover}
    write(OUT/"枝干与根脚.json",record)
    return record
