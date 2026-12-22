"""Editable pinnate palms and mixed low planting based on the paired rows in the site photo."""
from collections import defaultdict
import math
import random

import bpy
from mathutils import Euler, Vector
import numpy as np

from site152 import DATA, R10, R12, R151, V02, put, read
from terrain152 import collection, stamp
from materials152 import sunlit_leaf

put(R10/"乔木")
put(R12/"植被")
put(V02/"M3-松园湖样板R14/植被")
from tree_geometry import Geometry, horizontal, leaf_material, point_on, shoots_on_points
from plants_geometry import bark
from hedge_369 import group_tree, plant_asset

UP=Vector((0.,0.,1.))


def botanical_mat(label,color,rough,veined=False):
    mat=bpy.data.materials.new("R15.2 · "+label)
    mat.diffuse_color=(*color,1)
    mat.use_nodes=True
    tree=mat.node_tree
    shader=tree.nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value=rough
    shader.inputs["Specular IOR Level"].default_value=.30
    tex=tree.nodes.new("ShaderNodeTexCoord")
    vec=tree.nodes.new("ShaderNodeVectorMath");vec.operation="MULTIPLY"
    vec.inputs[1].default_value=(19.,20.,2.4) if veined else (3.,3.,13.)
    tree.links.new(tex.outputs["Object"],vec.inputs[0])
    fac=tree.nodes.new("ShaderNodeTexNoise");fac.inputs["Scale"].default_value=1.85;fac.inputs["Detail"].default_value=3.1
    tree.links.new(vec.outputs[0],fac.inputs[0])
    ramp=tree.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position=.23;ramp.color_ramp.elements[0].color=(*(v*.67 for v in color),1.)
    ramp.color_ramp.elements[1].position=.79;ramp.color_ramp.elements[1].color=(*(v*1.24 for v in color),1.)
    tree.links.new(fac.outputs["Fac"],ramp.inputs[0]);tree.links.new(ramp.outputs[0],shader.inputs["Base Color"])
    bump=tree.nodes.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.17;bump.inputs["Distance"].default_value=.003
    tree.links.new(fac.outputs["Fac"],bump.inputs["Height"]);tree.links.new(bump.outputs[0],shader.inputs["Normal"])
    return mat


def form_trunk(low,rng,geometry,palette):
    h=2.48 if low else 16.
    head=h*(.39 if low else .785)
    shaft_len=.23*h if not low else .11*h
    lower=head-shaft_len
    radius=.138 if low else .274
    lean=horizontal(rng.uniform(0,math.tau))*(.16 if low else rng.uniform(.13,.58))
    second=UP.cross(lean)*rng.uniform(.13,.38)
    def axis(z):
        f=max(0.,z/head)
        return lean*(f**1.3)+second*math.sin(math.pi*f)+UP*z
    # Closely spaced, shallow scars are an actual profile around the grey stem.
    levels=[]
    z=.06
    while z<lower-.10:
        levels.extend([z,z+.014 if low else z+.024,z+.045 if low else z+.080])
        z+=rng.uniform(.105,.16) if low else rng.uniform(.19,.32)
    levels=sorted(set([-.10,0.,*filter(lambda v:v<lower-.03,levels),lower]))
    p=[axis(z) for z in levels];rr=[]
    for i,z in enumerate(levels):
        f=max(0.,z/lower)
        basal=.38*math.exp(-z*z/(.19 if low else .87))
        rr.append(radius*(1.0+basal+.105*math.sin(f*math.pi)-.16*f+(.033 if i%3==0 else 0.)))
    geometry.tube(p,rr,16 if low else 22,rng,0,.037)
    neck=[axis(z) for z in np.linspace(lower-.04,head+.08,13)]
    geometry.tube(neck,[radius*(.88+.18*math.sin(f*math.pi)-.23*f) for f in np.linspace(0,1,13)],
                  18,rng,1,.044)
    return h,head,radius,axis


def blade_mesh(name,leaves,materials):
    # Each leaflet has a folded upper surface and a closed lower surface. Buffers
    # are shared by many entire palm trees; dimensions are in local metres.
    base=np.asarray([s[0] for s in leaves]);d=np.asarray([s[1] for s in leaves])
    length=np.array([s[2] for s in leaves]); width=np.array([s[3] for s in leaves])
    flex=np.array([s[4] for s in leaves]);tone=np.array([s[5] for s in leaves])
    slot=np.array([s[6] for s in leaves]);roll=np.array([s[7] for s in leaves])
    n=len(leaves)
    across=np.column_stack((-d[:,1],d[:,0],np.zeros(n)))
    across/=np.maximum(np.linalg.norm(across,axis=1)[:,None],1e-6)
    normal=np.cross(d,across)
    widthdir=across*np.cos(roll[:,None])+normal*np.sin(roll[:,None])
    normal=np.cross(d,widthdir)
    verts=np.empty((n,5,3,3),np.float32)
    for j,t in enumerate((0.,.22,.48,.77,1.)):
        body=base+d*(length*t)[:,None]
        body[:,2]+=length*(.17*np.sin(t*math.pi)-flex*t*t)
        w=width*(.09,.89,1.,.67,.016)[j]
        verts[:,j,0]=body-widthdir*(w*.51)[:,None]
        verts[:,j,1]=body+widthdir*(w*.49)[:,None]
        verts[:,j,2]=body+normal*(w*.205)[:,None]
    b=np.arange(n,dtype=np.int32)*15
    quad=np.array([(j*3+k,j*3+(k+1)%3,(j+1)*3+(k+1)%3,(j+1)*3+k)
                   for j in range(4) for k in range(3)],np.int32)
    quads=(b[:,None,None]+quad).reshape(-1,4)
    caps=(b[:,None,None]+np.array([[2,1,0],[12,13,14]],np.int32)).reshape(-1,3)
    m=bpy.data.meshes.new(name)
    m.vertices.add(n*15);m.vertices.foreach_set("co",verts.ravel())
    totals=np.r_[quads.ravel(),caps.ravel()]
    starts=np.r_[np.arange(0,quads.size,4),quads.size+np.arange(0,caps.size,3)].astype("i")
    m.loops.add(len(totals));m.loops.foreach_set("vertex_index",totals)
    m.polygons.add(len(starts));m.polygons.foreach_set("loop_start",starts)
    for mat in materials: m.materials.append(mat)
    m.polygons.foreach_set("material_index",np.r_[np.repeat(slot,12),np.repeat(slot,2)].astype("i"))
    m.update(calc_edges=True)
    c=m.attributes.new("leaf_tone","FLOAT","FACE")
    c.data.foreach_set("value",np.r_[np.repeat(tone,12),np.repeat(tone,2)].astype("f"))
    m["leaflets"]=n
    return m


def palm_pair(low,variant,woods,leaves):
    rng=random.Random((64327 if low else 94711)+variant*1723)
    wood=Geometry()
    h,head,rad,axis=form_trunk(low,rng,wood,woods)
    radius=1.72 if low else 4.72
    phase=rng.uniform(0,math.tau)
    leaf_data=[]
    frond_n=(24+rng.randrange(5)) if low else (31+rng.randrange(6))
    for j in range(frond_n):
        layer=(j+.5)/frond_n
        angle=phase+j*2.399963+rng.uniform(-.11,.11)
        along=horizontal(angle);side=UP.cross(along)
        origin=axis(head)+UP*(rad*(1.5*layer-.83))
        hanging=j<max(3,frond_n//6)
        end_z=radius*(-.62+1.53*layer**1.20)*rng.uniform(.88,1.11)
        if low: end_z=max(-head*.87,end_z*.80)
        length=radius*rng.uniform(.83,1.09)*(1.-.50*layer**2.2)
        arch=radius*(.31+.17*layer)*rng.uniform(.84,1.17)
        curve=rng.uniform(-.19,.19)*radius
        steps=18
        path=[]
        for f in np.linspace(0,1,steps):
            p=origin+along*(length*f)+side*(curve*(f**1.8-.35*f))
            p.z+=arch*math.sin(math.pi*f*.89)+end_z*f
            path.append(p)
        wood.tube(path,[rad*(.184*(1-f)**1.17+.014) for f in np.linspace(0,1,steps)],7,rng,2 if not hanging else 3,.066)
        count=(38+rng.randrange(9)) if low else (57+rng.randrange(13))
        for k in range(count):
            t=.065+.918*(k+.4)/count
            for s in (-1.,1.):
                mark=min(.998,max(.012,t+rng.uniform(-.007,.007)))
                start=point_on(path,mark)
                band=math.sin(math.pi*mark)**.65
                size=radius*(.054+.225*band)*rng.uniform(.88,1.12)*(1.-.14*layer)
                w=size*rng.uniform(.056,.095)
                bank=s*(.88+.22*math.sin(mark*9+j))
                bearing=(along*(.16+.50*mark)+side*bank+UP*((.38 if layer>.61 else .10)
                          -(.36 if hanging else .20)*mark+rng.uniform(-.20,.16))).normalized()
                f=rng.uniform(.49,.88)*(1.06 if hanging else .93)
                slot=2 if (j<2 and rng.random()<.66) else (1 if (j+k//7)%5 in (1,2) else 0)
                leaf_data.append((tuple(start),tuple(bearing),size,w,f,rng.uniform(.29,.84),slot,rng.uniform(-.63,.66)))
    base="R15.2 "+("林下矮冠" if low else "高干长羽冠")+f" {variant:02d}"
    return wood.mesh(base+" 环痕树干与叶轴",woods),blade_mesh(base+" 复叶",leaf_data,leaves),frond_n


def palm_materials():
    wood=[botanical_mat("棕榈灰绿老茎",(.20,.187,.154),.73),
          botanical_mat("黄绿冠轴",(.17,.232,.081),.54,True),
          botanical_mat("羽叶主脉",(.119,.193,.046),.56,True),
          botanical_mat("宿存叶基",(.161,.117,.068),.78)]
    leaf=[sunlit_leaf(leaf_material("R152羽状棕榈青叶",(.084,.220,.062)),.26),
          sunlit_leaf(leaf_material("R152羽状棕榈向光叶",(.138,.281,.074)),.29),
          sunlit_leaf(leaf_material("R152棕榈少量成熟叶",(.180,.183,.078)),.19)]
    return wood,leaf


def revised_palms(scene,floor,by):
    receipt=read(R151/"复核/R15.1装配记录.json")["landscape"]
    soils=read(DATA/"岸边矮棕榈与地被.json")
    col=collection(scene,"R15.2 · 北湖岸边矮棕榈")
    trees=[(r["id"],False,r["height_m"],max(r["radii_m"])*1.075,r["xy"]) for r in receipt["trees"] if r["habit"]=="palm"]
    trees.extend((r["id"],True,r["height_m"]*1.14,max(1.34,r["height_m"]*.77),r["xyz_m"][:2])
                 for r in receipt["low_palm_rows"])
    trees.extend((r["id"],True,r["height"],r["radius"],r["xy"]) for r in soils["palms"])
    woods,leaves=palm_materials()
    forms={}
    logs=[]
    for i,(key,low,h,rad,xy) in enumerate(trees):
        ground=floor.sample(*xy)
        if ground is None: raise ValueError(("palm ground",key,xy))
        orig=by.get(key)
        if orig is None:
            orig=bpy.data.objects.new(key,None);col.objects.link(orig);stamp(orig,key)
            orig.empty_display_size=.16
        orig.location=(xy[0],xy[1],ground[0])
        # Preserve existing root identity. Variant meshes are separately editable.
        pick=(low,i%8)
        if pick not in forms: forms[pick]=palm_pair(*pick,woods,leaves)
        wood,leaf,n_fronds=forms[pick]
        rot=(.438+i*2.399963)%(math.tau)
        for suffix,mesh in (("/WOOD",wood),("/FRONDS",leaf)):
            part=by.get(key+suffix)
            if part is None:
                part=bpy.data.objects.new(key+suffix,mesh);col.objects.link(part)
                stamp(part,key+suffix);part.parent=orig
            else:
                part.data=mesh
            part.location=(0,0,0);part.rotation_euler=(0,0,rot)
            part.scale=(rad/(1.72 if low else 4.72),rad/(1.72 if low else 4.72),
                        h/(2.48 if low else 16.))
        orig["r152_display_height_m"]=h
        logs.append({"id":key,"layer":"low" if low else "tall","root_xyz":[*xy,ground[0]],
                     "fronds":n_fronds,"leaflets":leaf["leaflets"],"display_radius_m":rad})
    return logs


def creeping(rng,kind,variant):
    geom=Geometry()
    short=kind=="runners"
    phase=rng.uniform(0,math.tau)
    for s in range(10+variant%4):
        d=horizontal(phase+s*2.399963+rng.uniform(-.24,.24));side=UP.cross(d)
        span=rng.uniform(.18,.37) if short else rng.uniform(.15,.34)
        height=rng.uniform(.055,.21) if short else rng.uniform(.19,.42)
        start=d*rng.uniform(.0,.045)-UP*.010
        pts=[start+d*(span*f)+side*.034*math.sin(f*5.+s)*f+
             UP*(height*(1.48*f-.53*f*f)+math.sin(math.pi*f)*height*.14) for f in np.linspace(0,1,8)]
        geom.tube(pts,[.005*(1-f)+.001 for f in np.linspace(0,1,8)],5,rng)
        for j in range(10):
            f=.08+.88*(j+.42)/10
            a=point_on(pts,f)
            for direction in (-1,1):
                axis=(d*.43+side*direction*rng.uniform(.61,1.16)+UP*rng.uniform(-.17,.49)).normalized()
                l=rng.uniform(.047,.096) if short else rng.uniform(.079,.157)
                geom.blade(a,axis,l,l*rng.uniform(.30,.57),rng,rng.uniform(.29,.87),roll=.46)
    return geom


def low_beds(scene,floor):
    plan=read(DATA/"岸边矮棕榈与地被.json")["understory"]
    by_kind=defaultdict(list)
    for row in plan:
        x,y=row["xy"];q=floor.sample(x,y)
        if q is None or q[1].z<.57: continue
        angle=(q[1].to_track_quat("Z","Y")@Euler((0.,0.,row["bearing"])).to_quaternion()).to_euler()
        s=row["scale"]
        by_kind[row["kind"]].append((Vector((x,y,q[0]-.009)),row["variant"],(s,s*.94,s),angle))
    col=collection(scene,"R15.2 · 沿石岸连续地被与低灌")
    count={}
    for kind,pts in by_kind.items():
        if kind=="shrub":
            group=bpy.data.node_groups.get("R14 · 369 南阶低篱 · green")
            if group is None: group=plant_asset("green")[0]
        else:
            lib=bpy.data.collections.new("R15.2 岸边低株原型 "+kind)
            color=(.169,.292,.055) if kind=="runners" else (.100,.251,.060)
            mats=[bark("young"),sunlit_leaf(leaf_material("R152水岸"+kind,color),.24),
                  sunlit_leaf(leaf_material("R152水岸"+kind,color,underside=True),.30)]
            for variant in range(6):
                geom=creeping(random.Random(313333+variant*501+(101 if kind=="runners" else 211)),kind,variant)
                label=f"R152 {kind} {variant:02}"
                lib.objects.link(bpy.data.objects.new(label,geom.mesh(label,mats,with_tone=True)))
            group=group_tree("R152_"+kind,lib)
        ob=shoots_on_points("R15.2 · 岸边 "+kind,pts,group);col.objects.link(ob)
        stamp(ob,"R152/SHORE/UNDERSTORY/"+kind)
        count[kind]=len(pts)
    return count


def reseat(scene,floor,by):
    box=(90,450,220,660)
    moved=[]
    for obj in scene.objects:
        if obj.hide_render: continue
        key=obj.get("component_id","")
        if (obj.type=="EMPTY" and obj.get("display_height_m") and
            key.startswith(("R151/LANDSCAPE/TREE/","R15/GREEN/CAMPUS/T"))):
            x,y,z=obj.matrix_world.translation
            if box[0]<x<box[2] and box[1]<y<box[3]:
                q=floor.sample(x,y)
                if q and abs(q[0]-z)>.0003:
                    obj.location.z+=q[0]-z;moved.append([key,z,q[0]])
        elif key.startswith("R151/LANDSCAPE/UNDERSTORY/") and obj.type=="MESH":
            # These point meshes have identity world matrices in the archived extent.
            assert np.allclose(np.asarray(obj.matrix_world),np.eye(4))
            changes=0
            for v in obj.data.vertices:
                x,y,z=v.co
                if box[0]<x<box[2] and box[1]<y<box[3]:
                    q=floor.sample(x,y)
                    if q and abs(q[0]-.014-z)>.006:
                        v.co.z=q[0]-.014;changes+=1
            if changes: moved.append([key,changes])
    return moved
