"""Under crown succession and the cropped west edge. No off-campus placement."""
import bpy,numpy as np,math,random
from math import sin,cos,pi,tau
from mathutils import Vector,Euler
from base161 import S,OUT,key
from project_r16 import *
from collections import defaultdict
from tree_geometry import Geometry,horizontal,leaf_material,shoots_on_points
from hedge_369 import group_tree,material_wood
from materials152 import create,vector,assign,bsdf,noise,mathnode,mix
from living161 import sample,unit,curve,Z
from low_garden16 import Floor
def organic_soil():
    # Use an analytical collar field around actual stems, with the walk exclusion canal retained.
    nt=bpy.data.node_groups['R16 · 四栋短草根层']
    end=next(n for n in nt.nodes if n.type=="GROUP_OUTPUT")
    old=end.inputs[0].links[0].from_socket
    weight=end.inputs[1].links[0].from_socket
    p=create(nt,"ShaderNodeNewGeometry").outputs["Position"]
    data=bpy.data.images.load(str(S/"根冠与路侧保留域.png"),check_existing=False)
    data.pack();data.colorspace_settings.name="Non-Color"
    map1=create(nt,"ShaderNodeTexImage","树根方位、天然土衔接与步道边界");map1.image=data;map1.extension="CLIP"
    coords=vector(nt,"MULTIPLY",vector(nt,"SUBTRACT",p,(-50,318,0)),(1/215.,1/199.,0))
    assign(nt,map1.inputs[0],coords)
    raw=create(nt,"ShaderNodeSeparateColor");nt.links.new(map1.outputs[0],raw.inputs[0])
    field,color,protect=raw.outputs[0],raw.outputs[1],raw.outputs[2]
    garden=mathnode(nt,"SUBTRACT",1.,protect)
    influence=mathnode(nt,"MINIMUM",1.,mathnode(nt,"MULTIPLY",field,6.9))
    acid=noise(nt,p,3.3,5.)
    wet=noise(nt,p,19.,3.)
    rim=mathnode(nt,"MULTIPLY_ADD",acid,.59,-.30)
    mud=mathnode(nt,"MULTIPLY_ADD",mathnode(nt,"ADD",field,rim),1.56,-.40)
    base=mix(nt,acid,(.044,.020,.008,1),(.148,.10,.058,1))
    rgb=mix(nt,wet,base,(.037,.047,.011,1))
    bump=create(nt,"ShaderNodeBump");bump.inputs["Strength"].default_value=.40
    bump.inputs["Distance"].default_value=.008;assign(nt,bump.inputs["Height"],noise(nt,p,66.,3.2))
    dirt=bsdf(nt,rgb,.875,bump.outputs[0])
    combo=create(nt,"ShaderNodeMixShader","短草、须根和腐殖土的缓变")
    assign(nt,combo.inputs[0],mathnode(nt,"MULTIPLY",influence,mud))
    assign(nt,combo.inputs[1],old);assign(nt,combo.inputs[2],dirt.outputs[0])
    nt.links.new(combo.outputs[0],end.inputs[0])
    nt.links.new(mathnode(nt,"MAXIMUM",weight,mathnode(nt,"MULTIPLY",garden,influence)),end.inputs[1])

def thickets():
    lib=bpy.data.collections.new("R16.1 · 北林缘复干组")
    materials=[material_wood()]
    for label,color in [("嫩梢",(.089,.211,.032)),("老枝叶",(.029,.078,.017)),("厚叶",(.059,.142,.034))]:
        materials.extend([leaf_material("R161 "+label,color),leaf_material("R161 "+label,color,True)])
    for v in range(6):
        rng=random.Random(58876+v*1044);g=Geometry()
        def shootline(path,r):
            g.tube(path,np.linspace(r,.0014,len(path)),6,rng)
        for i in range(10+v%3):
            a=i*2.4+rng.random()*.57
            d=horizontal(a);perp=Z.cross(d)
            p=d*rng.uniform(0,.06)-Z*.06
            h=rng.uniform(.71,1.04);reach=rng.uniform(.21,.48)
            q=d*reach+Z*h
            stem=curve([p,d*.09+Z*.29,d*reach*.81+Z*.65+perp*rng.uniform(-.14,.14),q],3)
            shootline(stem,.016)
            for j in range(8):
                base=sample(stem,.23+j*.097)
                side=perp*((-1.)**j)
                axis=unit(d*.65+side*rng.uniform(.25,1.26)+Z*rng.uniform(.17,.74))
                end=base+axis*rng.uniform(.115,.27)
                twig=curve([base,base.lerp(end,.59)+Z*.038,end],2)
                shootline(twig,.004)
                for k in range(13):
                    x=sample(twig,.12+.872*k/12)
                    angle=axis*.31+Z.cross(axis)*((-1)**k)*.88+Z*rng.uniform(-.52,.70)
                    length=rng.uniform(.042,.092)
                    m=1+(2 if j<2 else 4 if j<6 else rng.choice([0,4]))
                    g.blade(x,unit(angle),length,length*rng.uniform(.35,.60),rng,rng.uniform(.15,.86),m,m+1,.4)
        leaf=bpy.data.objects.new("R16.1 · 复干林下木 %02d"%v,g.mesh("薄叶、木枝、当年新梢",materials,True))
        lib.objects.link(leaf)
    group=group_tree("west",lib);group.name="R16.1 · 北端常绿灌丛"
    return group

def clinging(group,ctrl):
    # Deliberately use the trunk curve to orient the small epiphytic tufts.
    g=Geometry();rng=random.Random(89130)
    for root,path,r,row in ctrl:
        if not (row["feature_tree"] or 50.<row["root_xyz_m"][0]<70.):continue
        for n in range(3 if row["habit"]=="airy" else 7):
            t=rng.uniform(.24,.52)
            mid=sample(path,t)
            pth=unit(sample(path,t+.015)-sample(path,t-.015))
            a=rng.uniform(0,tau)
            radial=horizontal(a)
            tangent=Z.cross(radial)
            radial=unit(radial-pth*radial.dot(pth))
            start=mid+radial*r*(1.08 if t<.32 else .89)
            for i in range(rng.randint(5,13)):
                q=start+tangent*rng.uniform(-.08,.08)+pth*rng.uniform(-.042,.038)
                d=unit(radial*rng.uniform(.21,.85)+tangent*rng.uniform(-1.2,1.2)+Z*rng.uniform(-.05,1.3))
                v=rng.uniform(.10,.35)
                m=root.matrix_world
                axis=m.to_quaternion()@d
                g.blade(m@q,axis,v,rng.uniform(.018,.041),rng,rng.uniform(.2,.83))
                if i==1:
                    g.tube([m@(mid+radial*r*.57),m@q],[.009,.008],5,rng)
    if not g.verts:return 0
    m=[material_wood(),leaf_material("榕干附生蕨",(.10,.21,.033)),leaf_material("榕干附生蕨",(.12,.197,.045),True)]
    o=bpy.data.objects.new("R16.1 · 枝腋叶丛",g.mesh("沿分枝生长的蕨片",m,True))
    group.objects.link(o);stamp(o,"FORK-GARDEN","branch_leaf")
    return len(g.faces)
def stamp(o,cid,role):
    o["component_id"]="R161/HABITAT/"+cid
    o["entity_id"]="R16-LINGNAN-GARDEN";o["geometry_revision"]="R161-UNDERSTOREY"
    o["source_record_id"]="AXIS22, FS-2016, AIR-2017, AIR-2022, AIR-2025"
    o["evidence_state"]="inferred";o["role"]=role
def ground_cover(scene,site,objects,rows,ctrl):
    organic_soil()
    group=bpy.data.collections.new("R16.1 · 西廊复层群落")
    scene.collection.children.link(group)
    floor=Floor(scene)
    active=defaultdict(list);rng=random.Random(612125)
    def scatter(x,y,k,sz,angle,model):
        if floor.blocked(x,y):return
        sample=floor.sample(x,y)
        if not sample or sample[1].z<.72:return
        if site.clearance.distance("root",[(x,y)])[0]<(.15 if k!="tall" else .265):return
        z,n,owner=sample
        if k in ("litter","twig","fern","broad","sedge","tuft"):
            turn=(n.to_track_quat("Z","Y")@Euler((0.,0.,angle)).to_quaternion()).to_euler()
        else:turn=Euler((0.,0.,angle))
        scale=(sz,sz,sz)
        if k=="tall":
            scale=(min(sz,1.93)*rng.uniform(.88,1.16),min(sz,1.92)*rng.uniform(.91,1.16),sz)
        active[k].append(((x,y,z-(.002 if k in ("litter","twig") else .011)),model,scale,tuple(turn)))
    for x,y,h,v,a in read(S/"西廊尽端混合灌丛.json")["shrubs"]:
        scatter(x,y,"tall",h,a,v)
    for t in rows:
        x,y,z=t["root_xyz_m"]
        if t["habit"]=="palm":continue
        prim=t["zone"] in ("JT-SW-ISLAND","FS-C-WALK","LN-GATE-TREES","FS-EDGE")
        for j in range(6 if prim else 3):
            a=rng.random()*tau
            r=t["dbh_m"]*rng.uniform(1.15,2.34)
            size=rng.uniform(.31,.87)
            form=rng.choice(["broad","fern","sedge","broad","fern","litter"])
            for k in range(rng.randint(5,13) if prim else rng.randint(3,7)):
                u=x+r*cos(a)+rng.gauss(0,.28);v=y+r*sin(a)+rng.gauss(0,.20)
                if math.hypot(u-x,v-y)<t["dbh_m"]*.87:continue
                species=form if rng.random()<.46 else rng.choice(["litter","twig","litter","broad","sedge"])
                scatter(u,v,species,size*rng.uniform(.66,1.08),rng.uniform(0,tau),rng.randrange(6))
        if prim:
            # Drifts around a stem leave untouched patches between the individual roots.
            for j in range(rng.randint(15,35)):
                angle=rng.uniform(0,tau)
                r=rng.uniform(.73,2.15);u=x+cos(angle)*r;v=y+sin(angle)*r
                if math.sin(u*.74+v*.54)+.42*math.sin(v*1.24)<.26:continue
                scatter(u,v,rng.choice(["fern","broad","shelter","shrub","broad"]),rng.uniform(.38,.85),angle,rng.randrange(6))
    spread=random.Random(162622)
    for tree in rows:
        x,y,z=tree['root_xyz_m']
        if tree["zone"] not in ("JT-SW-ISLAND","FS-C-WALK","FS-EDGE","LN-GATE-TREES","YARD-ISLAND"):continue
        for patch in range(4):
            theta=spread.random()*tau;radius=spread.uniform(.71,2.85)
            X=x+radius*cos(theta);Y=y+radius*sin(theta)
            for i in range(spread.randrange(10,29)):
                u=X+spread.gauss(0,.55);v=Y+spread.gauss(0,.355)
                if math.hypot(u-x,v-y)<.52 or site.clearance.distance("root",[(u,v)])[0]<.44:continue
                if min(math.hypot(u-l,v-m) for l,m in ((57.65,433.45),(60.2,446.8)))<.59:continue
                scatter(u,v,"tuft",spread.uniform(.46,.86),spread.random()*tau,spread.randrange(6))
    tally={}
    for kind,items in active.items():
        if kind=="tall":nodes=thickets()
        elif kind=="tuft":nodes=tuft_bank()
        else:nodes=objects["R16/PLANTING/LOW/"+kind].modifiers[0].node_group
        o=shoots_on_points("R16.1 · "+kind+" 林下和根颈",items,nodes)
        group.objects.link(o);stamp(o,kind,"low_layer_supplement")
        tally[kind]=len(items)
    tally["epiphyte_faces"]=clinging(group,ctrl)
    return tally

def tuft_bank():
    lib=bpy.data.collections.new("R16.1 · 林缘散生带状细叶")
    mat=[material_wood(),leaf_material("R161 · 林下线叶",(.066,.172,.026)),
         leaf_material("R161 · 林下线叶",(.084,.171,.041),True),leaf_material("R161 · 旧叶",(.19,.135,.044))]
    for j in range(6):
        rng=random.Random(16172+37*j);g=Geometry()
        for n in range(4):
            center=horizontal(n*2.40)*rng.uniform(.012,.116)
            for i in range(21+j):
                a=i*2.39996+rng.uniform(-.5,.5)+n
                d=horizontal(a);norm=Z.cross(d)
                start=center+d*rng.uniform(.009,.028)-Z*.016
                length=rng.uniform(.136,.353)
                reach=length*rng.uniform(.44,.96);rise=length*rng.uniform(.55,1.05)
                bend=rng.uniform(.55,1.17);width=rng.uniform(.004,.009)
                turn=rng.uniform(-.76,.66);dry=rng.random()<.072
                if dry:rise*=.5
                rings=[];tone=rng.uniform(.15,.87)
                for f in (0.,.19,.4,.63,.83,1.):
                    p=start+Z*rise*(1.68*f-bend*f*f)+d*reach*f**1.68+norm*(.043*turn*f)
                    side=(norm*cos(f*turn)+Z*sin(f*turn))*width*(1.-f**3*.97)
                    ring=[g.vertex(p-side),g.vertex(p+Z*.0015),g.vertex(p+side)]
                    if rings:
                        for k in range(2):g.face([rings[-1][k],ring[k],ring[k+1],rings[-1][k+1]],3 if dry else 1+k,tone)
                    rings.append(ring)
        obj=bpy.data.objects.new("R161 寄荫细叶 %02d"%j,g.mesh("自然弧垂与干尖",mat,True));lib.objects.link(obj)
    n=group_tree("shade_clumps",lib);n.name="R16.1 · 散生细叶";return n
