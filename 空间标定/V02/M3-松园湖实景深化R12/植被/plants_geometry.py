"""Woody axes and closed leaf forms for the Songyuan understory."""

from dataclasses import dataclass
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "M3-松园湖精修R10" / "乔木"))
from tree_geometry import Geometry, GOLDEN, horizontal, leaf_material, point_on, shoots_on_points, wood_path

UP = Vector((0,0,1))
TAU = math.tau
FAMILIES = {
    "shrub": ("分枝常绿灌", (.060,.149,.037)),
    "shelter": ("深荫大叶灌", (.047,.121,.032)),
    "fern": ("弧羽蕨叶", (.080,.192,.042)),
    "sedge": ("线状丛生草", (.086,.182,.042)),
    "broad": ("伏地阔叶草本", (.061,.147,.040)),
    "litter": ("树下干湿卷叶", (.110,.070,.027)),
    "mulch": ("堆叠锈褐落叶", (.156,.087,.031)),
    "twig": ("枯枝与残叶", (.082,.051,.019)),
    "gum_shoot": ("浅皮高干狭叶枝梢", (.074,.160,.056)),
    "iron_shoot": ("湖北铁皮桉窄披针叶", (.067,.126,.048)),
    "crown_shoot": ("林缘常绿阔叶枝梢", (.046,.127,.032)),
}


@dataclass
class Asset:
    group: object
    width: tuple
    height: tuple
    count_faces: tuple
    points: tuple


def ramp(nodes, stops):
    n = nodes.new("ShaderNodeValToRGB")
    for i,(position,color) in enumerate(stops):
        point = n.color_ramp.elements[i] if i<2 else n.color_ramp.elements.new(position)
        point.position = position
        point.color = (*color,1)
    return n


def bark(kind):
    palette = {
        "aged": ((.027,.022,.019),(.057,.045,.037),(.116,.094,.076),.032),
        "gum": ((.090,.073,.057),(.325,.288,.230),(.520,.488,.406),.007),
        "young": ((.053,.039,.030),(.109,.081,.059),(.182,.137,.096),.012),
    }
    name = "R12 · 树皮 · " + {"aged":"灰黑裂皮","gum":"浅皮脱片","young":"褐枝与幼干"}[kind]
    m = bpy.data.materials.get(name)
    if m:
        return m
    low,middle,high,bump = palette[kind]
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*middle,1)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    bsdf = n.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = .76
    tex = n.new("ShaderNodeTexCoord")
    elongated = n.new("ShaderNodeVectorMath")
    elongated.operation="MULTIPLY"
    elongated.inputs[1].default_value=(5.,5.,.72) if kind=="gum" else (9.,9.,.56)
    link(tex.outputs["Object"],elongated.inputs[0])
    macro = n.new("ShaderNodeTexNoise")
    macro.inputs["Scale"].default_value = 3.6
    macro.inputs["Detail"].default_value = 4.1
    macro.inputs["Roughness"].default_value = .69
    link(elongated.outputs[0],macro.inputs["Vector"])
    colors = ramp(n,[(.18,low),(.50,middle),(.83,high)])
    link(macro.outputs["Fac"],colors.inputs[0])
    link(colors.outputs["Color"],bsdf.inputs["Base Color"])
    ridge = n.new("ShaderNodeTexVoronoi")
    ridge.feature="DISTANCE_TO_EDGE"
    ridge.inputs["Scale"].default_value = 3.7
    link(elongated.outputs[0],ridge.inputs["Vector"])
    bump_node = n.new("ShaderNodeBump")
    bump_node.inputs["Strength"].default_value = .51 if kind=="aged" else .31
    bump_node.inputs["Distance"].default_value = bump
    link(ridge.outputs["Distance"],bump_node.inputs["Height"])
    link(bump_node.outputs["Normal"],bsdf.inputs["Normal"])
    return m


def tapered(g, path, start, end, rng, sides=7, slot=0, ridges=.12):
    q = len(path)-1
    widths = [end+(start-end)*(1-i/q)**.75 for i in range(q+1)]
    g.tube(path,widths,sides,rng,slot,ridges)


def leaf(g, base, axis, length, width, rng, hue=.5, roll=.65):
    g.blade(base,axis,length,width,rng,hue,roll=roll)


def shrub_geometry(rng, variant, kind):
    g = Geometry()
    height = (.46,.69,.87,1.03,1.19,.79)[variant]
    width = (.43,.52,.71,.64,.79,.70)[variant]
    open_leaf = kind=="shelter"
    stance = horizontal(rng.uniform(0,TAU))
    for n in range(10+variant%3):
        b = horizontal(n*GOLDEN+.30*rng.uniform(-1,1))
        layer = .37+.57*rng.random()
        tip = width*rng.uniform(.57,.99)*b + stance*width*.16 + UP*(height*layer)
        seat = b*width*rng.uniform(.03,.19) - UP*.03
        shaft = wood_path(seat,tip,.14*width,.09*height,stance,5)
        tapered(g,shaft,.014+.014*height,.0023,rng,7)
        for i in range(5+variant%2):
            f = .29+.70*(i+rng.uniform(.02,.66))/(5+variant%2)
            anchor = point_on(shaft,f)
            heading = (b*.65+UP.cross(b)*(-1 if i%2 else 1)*rng.uniform(.45,.83)+UP*rng.uniform(-.19,.37)).normalized()
            end = anchor+heading*rng.uniform(.092,.229)*(1.44 if open_leaf else 1.)
            axis = wood_path(anchor,end,width*.06, height*.04,b,3)
            tapered(g,axis,.0048,.0009,rng,5)
            for j in range(4+int(open_leaf)):
                attach = point_on(axis,(j+rng.uniform(.26,.70))/(4+int(open_leaf)))
                angle = heading*.44 + UP.cross(heading)*(-1 if j%2 else 1)*rng.uniform(.52,1.)
                d = (angle+UP*rng.uniform(-.38,.49)).normalized()
                length = rng.uniform(.048,.102)*(1.62 if open_leaf else 1.)
                leaf(g,attach,d,length,length*rng.uniform(.31,.52),rng, rng.betavariate(2.0,2.4))
    return g


def fern_geometry(rng,variant):
    g = Geometry()
    for k in range(6+variant%4):
        axis = horizontal(k*GOLDEN+rng.uniform(-.50,.5))
        span = rng.uniform(.29,.66)*(1.13 if variant>2 else .94)
        lift = rng.uniform(.21,.52)
        warp = rng.uniform(-.14,.15)
        root = axis*rng.uniform(.003,.04)-UP*.018
        spine = [root + span*axis*t + UP.cross(axis)*(span*warp*t*t) +
                 UP*(lift*math.sin(math.pi*.79*t)*(.87+.17*t))
                 for t in (0,.12,.23,.34,.45,.56,.67,.78,.88,1)]
        tapered(g,spine,.006,.0011,rng,5)
        n = 7+variant%3
        for j in range(n):
            t = .19+.77*j/n
            side = UP.cross(axis)
            anchor = point_on(spine,t)
            pinna = span * (.228*math.sin(math.pi*t)**.72+.026) * rng.uniform(.84,1.15)
            for sign in (-1,1):
                offset = 0 if sign>0 else .015
                d = (axis*(.29+.38*t)+side*sign+UP*rng.uniform(-.17,.20)).normalized()
                length = pinna*rng.uniform(.84,1.17)
                leaf(g,point_on(spine,t+offset),d,length,length*rng.uniform(.27,.40),rng,
                     min(.98,rng.uniform(.27,.64)+.28*t),.42)
        leaf(g,spine[-2],(spine[-1]-spine[-2]).normalized(),span*.26,span*.058,rng,.72,.31)
    return g


def herb_geometry(rng,variant,broad):
    g = Geometry()
    n = (9+variant%5) if broad else (13+variant%6)
    scale = .83+.10*variant
    for k in range(n):
        axis = horizontal(k*GOLDEN+rng.uniform(-.58,.58))
        root = axis*rng.uniform(.008,.057)-UP*.023
        if broad:
            stem = rng.uniform(.04,.22)*scale
            reach = rng.uniform(.046,.15)*scale
            tip = root+axis*reach+UP*stem
            bend = root.lerp(tip,.54)+UP*.039
            tapered(g,[root,bend,tip],.0046,.0015,rng,5)
            direction = (axis+UP*rng.uniform(-.19,.43)).normalized()
            length = rng.uniform(.09,.215)*scale
            leaf(g,tip,direction,length,length*rng.uniform(.40,.59),rng,rng.uniform(.24,.89),.43)
        else:
            length = rng.uniform(.183,.492)*scale
            direction = (axis*rng.uniform(.36,1.06) + UP*rng.uniform(.45,1.22)).normalized()
            leaf(g,root,direction,length,rng.uniform(.011,.025),rng,rng.uniform(.17,.89),.24)
    return g


def leaf_fall(rng,variant,is_branch):
    g = Geometry()
    if not is_branch:
        length = rng.uniform(.079,.185)
        base = Vector((-.44*length,0,-.008))
        leaf(g,base,Vector((1,.14,.04)),length,length*rng.uniform(.29,.58),rng,rng.uniform(.15,.89),.34)
        return g
    p = [Vector((x,y,z)) for x,y,z in [(-.16,.014,-.012),(-.07,0,-.006),(.05,-.018,.0),(.15,-.057,.015)]]
    tapered(g,p,.015,.0015,rng,6)
    fork = [p[1],Vector((.015,.061,.002)),Vector((.095,.093,.008))]
    tapered(g,fork,.006,.001,rng,5)
    for j in range(3):
        a = point_on(p,.32+.25*j)
        leaf(g,a,Vector((.82,(-1)**j*.5,.0)),rng.uniform(.089,.14),.040,rng,.66)
    return g


def leaf_pocket(rng,variant):
    g = Geometry()
    for j in range(7+variant%4):
        d = horizontal(j*GOLDEN+rng.uniform(-.50,.5))
        slide = horizontal(rng.uniform(0,TAU))*rng.uniform(.011,.14)
        base = slide + UP*(rng.uniform(-.008,.028)+.023*j/(7+variant%4))
        length = rng.uniform(.067,.146)
        angle = d+UP*rng.uniform(-.18,.31)
        leaf(g,base,angle,length,length*rng.uniform(.31,.56),rng,rng.uniform(.16,.91),.47)
    return g


def shoot_geometry(rng,variant,kind):
    g = Geometry()
    broad = kind=="crown_shoot"
    full = rng.uniform(.45,.73)*(1.26 if broad else 1.)
    main = [Vector((full*t,.045*math.sin(t*math.pi*1.18), .055*t-.077*t*t)) for t in (0,.25,.51,.76,1.)]
    tapered(g,main,.008,.0014,rng,5)
    n = 7+variant%3
    for i in range(n):
        anchor = point_on(main,.10+.84*(i+.29)/n)
        side = -1 if i%2==0 else 1
        d = Vector((.52,side*rng.uniform(.57,.91),rng.uniform(-.40,.36))).normalized()
        tip = anchor+d*rng.uniform(.13,.31)*(1.25 if broad else 1)
        branch = wood_path(anchor,tip,.016,.018,UP,3)
        tapered(g,branch,.0031,.0008,rng,4)
        for j in range(6+int(broad)*2):
            start = point_on(branch,.14+.82*(j+.27)/(6+int(broad)*2))
            direction = Vector((.31+rng.random()*.45,side*rng.uniform(.02,1.02),rng.uniform(-.55,.26))).normalized()
            length = rng.uniform(.079,.151)
            slim = rng.uniform(.17,.29) if kind=="iron_shoot" else rng.uniform(.11,.23)
            width = length*(rng.uniform(.34,.44) if broad else slim)
            leaf(g,start,direction,length,width,rng,rng.betavariate(2.1,2.1),.47)
    return g


def prototype(kind,variant):
    rng = random.Random(588297 + 10108*variant+sum(map(ord,kind))*309)
    if kind in ("shrub","shelter"):
        return shrub_geometry(rng,variant,kind)
    if kind=="fern":
        return fern_geometry(rng,variant)
    if kind in ("sedge","broad"):
        return herb_geometry(rng,variant,kind=="broad")
    if kind in ("litter","twig"):
        return leaf_fall(rng,variant,kind=="twig")
    if kind=="mulch":
        return leaf_pocket(rng,variant)
    return shoot_geometry(rng,variant,kind)


def instance_family(kind):
    title, green = FAMILIES[kind]
    leaf_top = leaf_material("R12 "+title,green)
    leaf_bottom = leaf_material("R12 "+title,green,underside=True)
    mats = [bark("young"),leaf_top,leaf_bottom]
    dependencies = bpy.data.collections.new("R12 · "+title+" · 六种实体原样")
    radii, heights, faces, points = [],[],[],[]
    # Numbered child names fix the attribute-to-prototype index after save and reopen.
    for j in range(6):
        geom = prototype(kind,j)
        name = f"R12 · {title} · {j:02d}"
        data = geom.mesh(name,mats,with_tone=True)
        obj = bpy.data.objects.new(name,data)
        obj["r12_mesh_family"] = kind
        obj["r12_mesh_variant"] = j
        dependencies.objects.link(obj)
        radii.append(max(math.hypot(x,y) for x,y,z in geom.verts))
        heights.append(max(z for x,y,z in geom.verts))
        faces.append(len(geom.faces))
        points.append(np.asarray(geom.verts,dtype=np.float32))
    group = bpy.data.node_groups.new("R12 · "+title+"实例","GeometryNodeTree")
    group.interface.new_socket(name="Geometry",in_out="INPUT",socket_type="NodeSocketGeometry")
    group.interface.new_socket(name="Geometry",in_out="OUTPUT",socket_type="NodeSocketGeometry")
    n,link = group.nodes,group.links.new
    source,end = n.new("NodeGroupInput"),n.new("NodeGroupOutput")
    source.location=(-660,280);end.location=(275,280)
    coll = n.new("GeometryNodeCollectionInfo")
    coll.location=(-660,80)
    coll.inputs["Collection"].default_value=dependencies
    coll.inputs["Separate Children"].default_value=True
    coll.inputs["Reset Children"].default_value=True
    inst = n.new("GeometryNodeInstanceOnPoints")
    inst.location=(40,280)
    inst.inputs["Pick Instance"].default_value=True
    link(source.outputs["Geometry"],inst.inputs["Points"])
    link(coll.outputs["Instances"],inst.inputs["Instance"])
    for i,(attribute,datatype,target) in enumerate((
            ("shoot_variant","INT","Instance Index"),("shoot_scale","FLOAT_VECTOR","Scale"),
            ("shoot_angles","FLOAT_VECTOR","Rotation"))):
        named=n.new("GeometryNodeInputNamedAttribute")
        named.location=(-635,-105-145*i)
        named.data_type=datatype
        named.inputs["Name"].default_value=attribute
        plug=named.outputs["Attribute"]
        if target=="Rotation":
            rotation=n.new("FunctionNodeEulerToRotation")
            rotation.location=(-330,-395)
            link(plug,rotation.inputs[0]);plug=rotation.outputs[0]
        link(plug,inst.inputs[target])
    link(inst.outputs["Instances"],end.inputs[0])
    return Asset(group,tuple(radii),tuple(heights),tuple(faces),tuple(points))


def base_roots(wood,rng,dbh,support,aged):
    count = 6 if aged else 5
    for i in range(count):
        d = horizontal(i*TAU/count+rng.uniform(-.23,.23))
        reach = dbh*rng.uniform(.68,1.16)
        coords = []
        for f in (.04,.22,.46,.74,1.0):
            xy = reach*f*d
            h = support(xy.x,xy.y)
            if h is None:
                break
            xy.z = h+dbh*.27*(1-f)**2-.026*f
            coords.append(xy)
        if len(coords)>2:
            tapered(wood,coords,dbh*.183,.008,rng,8,ridges=.19)


def make_tree(row, ground, clear):
    rng = random.Random(row["seed"])
    h, dbh = row["height"],row["dbh"]
    short = row["habit"]=="sapling"
    aged = row["habit"]=="iron"
    high = row["habit"] in ("gum","iron")
    rx,ry = row["crown"]
    sway = row["lean"]*horizontal(math.radians(row["bearing"]))
    wobble = UP.cross(sway).normalized()*rng.uniform(.07,.32)
    wood = Geometry()
    base_roots(wood,rng,dbh,ground,aged)
    trunk = []
    for k,f in enumerate((0,.034,.107,.187,.292,.410,.526,.632,.734,.836,.923,.972)):
        p = sway*f**1.32+wobble*math.sin(TAU*f*.93)
        p.z = h*f if k else -max(.082,dbh*.25)
        trunk.append(p)
    r = [.71,.57,.53,.493,.453,.40,.345,.258,.183,.114,.049,.013]
    wood.tube(trunk,[dbh*g for g in r],18 if aged else (13 if high else 10),rng,ridges=.30 if aged else .115)
    form = "iron_shoot" if aged else ("gum_shoot" if high else "crown_shoot")
    phase = rng.uniform(0,TAU)
    params = []
    pruned = 0
    n = 14 if high else (10 if short else 13)
    for i in range(n):
        layer = i/(n-1)
        t0 = (.48 if high else .34)+layer*(.39 if high else .54)+rng.uniform(-.035,.04)
        anchor = point_on(trunk,min(.92,max(.29,t0)))
        az = phase+GOLDEN*i+rng.uniform(-.30,.30)
        x,y = math.cos(az),math.sin(az)
        extent = rng.uniform(.66,1.10)*(1-.44*layer**1.6)
        tip = Vector((x*rx*extent,y*ry*extent,h*(.71+.237*layer+rng.uniform(-.05,.044))))+sway*.67
        span = horizontal(az)
        path = wood_path(anchor,tip,rng.uniform(-.18,.18),h*rng.uniform(-.020,.033),UP.cross(span),6)
        if not all(clear(q,.08) for q in path):
            pruned += 1
            continue
        thickness=dbh*(.178 if high else .222)*(1-.48*layer)*rng.uniform(.76,1.28)
        tapered(wood,path,thickness,max(.003,dbh*.022),rng,10)
        secondary = 7 if high else (5 if short else 6)
        for j in range(secondary):
            f = .27+.72*(j+.55)/secondary
            p=point_on(path,f)
            across = UP.cross(span)*(1 if j%2 else -1)
            d=(span*rng.uniform(.29,.81)+across*rng.uniform(.56,1.15)+UP*rng.uniform(-.16,.73)).normalized()
            q=p+d*(min(rx,ry)*rng.uniform(.22,.49)*(1-.28*layer))
            twig = wood_path(p,q,.032,rng.uniform(-.09,.096),across,4)
            if not all(clear(k,.090) for k in twig):
                pruned+=1
                continue
            tapered(wood,twig,thickness*rng.uniform(.28,.46),.0028,rng,6)
            for k in range(8):
                r = .23+.77*(k+.41)/8
                pos=point_on(twig,r)
                d2 = (d*rng.uniform(.37,.93)+across*rng.uniform(-.76,.71)+UP*rng.uniform(-.45,.34)).normalized()
                scale=rng.uniform(.62,1.26)*(.63 if short else 1.0)
                if not clear(pos,scale*.52):
                    pruned+=1
                    continue
                orient = d2.to_track_quat("X","Z").to_euler()
                dims=(scale,scale*rng.uniform(.74,1.23),scale*rng.uniform(.77,1.14))
                params.append((pos,rng.randrange(6),dims,orient))
    return wood, form, params, pruned
