"""Reconstruct the flower borders, stepping stones and small seating terrace in the 386 court.

Dimensions come from the saved court. Clipped crown groupings, dark canopy fabric
and the stepping rhythm follow the college courtyard photograph E-COURT.
"""
from dataclasses import replace
import math
import random
import sys

import bpy
import bmesh
from mathutils import Vector

from scene_io import ROOT
from site_materials import pbr, project, site_material

sys.path.insert(0,str(ROOT/"乔木"))
from tree_geometry import Geometry, UP, bark_material, make_shoots, shoots_on_points, HABITS
from build_understory import clipped_shoot

PREFIX="R10/INNER386/"
TAU=math.tau


def tag(o,key,parent):
    o["component_id"]=PREFIX+key
    o["geometry_revision"]="R10-386-COURT-D03"
    o["entity_id"]="SYSU-SC-DRAFT-BLDG-000287"
    o["source_part_id"]="SYSU-SC-DRAFT-PART-000287"
    o["sources"]="E-COURT; College gallery / Shansi Hall.jpg"
    o["status"]="photo_estimated appearance / inferred extent"
    parent.objects.link(o)
    return o


def solid(group,key,points,faces,material,bevel=0.,uv=False):
    m=bpy.data.meshes.new(key)
    m.from_pydata(points,[],faces)
    m.materials.append(material)
    b=bmesh.new()
    b.from_mesh(m)
    bmesh.ops.recalc_face_normals(b,faces=list(b.faces))
    if not all(e.is_manifold for e in b.edges):
        raise ValueError("Unclosed body "+key)
    b.to_mesh(m)
    b.free()
    m.update()
    obj=tag(bpy.data.objects.new("内院 · "+key,m),key,group)
    if bevel:
        edge=obj.modifiers.new("磨边","BEVEL")
        edge.width=bevel
        edge.segments=3
        edge.limit_method="ANGLE"
        edge.harden_normals=True
    if uv:
        project(obj,-9.82671)
    return obj


def rise(obj,x,y):
    pos=obj.matrix_world.inverted()@Vector((x,y,12.2))
    hit,local,normal,face=obj.ray_cast(pos,Vector((0,0,-1)),distance=5.)
    return float((obj.matrix_world@local).z) if hit else None


def point(xy,z):
    return Vector((xy[0],xy[1],z))


def radial(theta):
    return Vector((math.cos(theta),math.sin(theta),0))


def disc(group,key,anchor,rad,top,ground,material):
    xy=[anchor+rad*radial(j*TAU/80) for j in range(80)]
    rim=[rise(ground,p.x,p.y) for p in xy]
    bottom=min(rim)-.046
    verts=[point(p,z) for z in (bottom,top) for p in xy]
    faces=[tuple(range(79,-1,-1)),tuple(range(80,160))]
    faces.extend([(j,(j+1)%80,(j+1)%80+80,j+80) for j in range(80)])
    obj=solid(group,key,verts,faces,material,.008,True)
    return obj,{"top":top,"foot":bottom,"radius":rad,"centre":list(anchor.xy),
                "edge_reveal_range_m":[top-max(rim),top-min(rim)]}


def court_furniture(group,ground,lookup):
    props=[]
    ribs=Geometry()
    rng=random.Random(371386)
    canvas,tree,shader=pbr("386 · 八幅森林绿防水伞布","14634F",.71)
    shader.inputs["Sheen Weight"].default_value=.24
    brass,_,bsdf=pbr("386 · 古铜伞骨","826546",.38)
    bsdf.inputs["Metallic"].default_value=.76
    for k,radius in [(1,1.68),(2,1.23)]:
        umbrella=lookup[f"court.table_and_umbrella.{k}"]
        table=umbrella.data
        center=sum((umbrella.matrix_world@v.co for v in list(table.vertices)[:10]),Vector())/10.
        h=max(rise(ground,*(center+radial(TAU*i/80)*radius).xy) for i in range(80))+.022
        base,detail=disc(group,f"水洗石圆台-{k}",center,radius,h,ground,site_material("washed"))
        detail["table"]=umbrella["component_id"]
        detail["feet"]=[]
        for item in [umbrella]+[lookup[f"court.patio_chair.{k}.{i}"] for i in range(4)]:
            bottom=min((item.matrix_world@v.co).z for v in item.data.vertices)
            item["R10_previous_bottom"]=bottom
            item["R10_court_support"]=base["component_id"]
            item.location.z+=h-bottom
            detail["feet"].append(item["component_id"])
        bpy.context.view_layer.update()
        # Keep every original table component. The new canopy replaces the coarse upper fabric only.
        umbrella.data=umbrella.data.copy()
        bm=bmesh.new()
        bm.from_mesh(umbrella.data)
        plastic=[f for f in bm.faces if f.material_index==2]
        if len(plastic)!=10:
            raise ValueError("Unexpected archived canopy mesh")
        bmesh.ops.delete(bm,geom=plastic,context="FACES")
        bm.to_mesh(umbrella.data)
        bm.free()
        umbrella.data.update()
        crown=point(center,h+2.29)
        verts=[]
        faces=[]
        # Each panel dips between two sewn ribs. Both faces are ray-traceable.
        n=64
        levels=[.027,.11,.27,.5,.74,.94,1.]
        def panel(t,j):
            side,u=divmod(j,8)
            v=u/8.
            corner=radial(TAU*side/8+.23).lerp(radial(TAU*(side+1)/8+.23),v)
            return crown+corner*(1.19*t)-UP*(.44*t**.84+.049*math.sin(math.pi*v)*t**1.15)
        for d in [0.,.006]:
            index=len(verts)
            for i,t in enumerate(levels):
                verts.extend([panel(t,j)-UP*d for j in range(n)])
                if i:
                    for j in range(n):
                        a=index+(i-1)*n+j
                        b=index+(i-1)*n+(j+1)%n
                        faces.append((a,b,b+n,a+n))
        offset=len(verts)//2
        for a in (0,(len(levels)-1)*n):
            for j in range(n):
                b=a+(j+1)%n
                faces.append((a+j,b,b+offset,a+j+offset))
        solid(group,f"绿帆布遮阳伞-{k}",verts,faces,canvas)
        ribs.tube([crown-UP*.18,crown+UP*.006,crown+UP*.085,crown+UP*.113],
                  [.035,.052,.031,.006],14,rng,ridges=.013)
        for j in range(0,n,8):
            pts=[panel(t,j)-UP*.013 for t in levels]
            ribs.tube(pts,[.011,.012,.011,.011,.01,.009,.008],7,rng,ridges=.01)
            ribs.tube([crown-UP*.58,pts[3]],[.009,.007],6,rng,ridges=.01)
        props.append(detail)
    ribs_mesh=ribs.mesh("内院 · 铜色伞骨",[brass])
    tag(bpy.data.objects.new(ribs_mesh.name,ribs_mesh),"伞骨与接头",group)
    return props


def paving(group,ground,lookup):
    old=lookup["court.inner_paths"]
    old.hide_render=True
    old.hide_set(True)
    old.hide_viewport=True
    old["r10_superseded_by"]="R10/INNER386/踏石"
    old["r10_preserve"]="original path outline"
    # Start at the west gallery and break at the three-way junction before continuing east.
    paths=[([(206.23,374.78),(208.45,374.68),(211.91,375.925),(217.67,376.60),
             (224.12,377.96),(230.48,380.52),(232.70,381.23)],.82),
           ([(217.73,377.19),(218.36,380.72),(218.68,383.42)],.57),
           ([(226.87,375.04),(226.06,377.84)],.70)]
    rng=random.Random(287)
    props=[]
    for number,(route,width) in enumerate(paths):
        anchors=[Vector(v) for v in route]
        ends=[0.]
        for p,q in zip(anchors,anchors[1:]):
            ends.append(ends[-1]+(q-p).length)
        def at(d):
            j=next((i for i,s in enumerate(ends[1:]) if d<=s),len(anchors)-2)
            return anchors[j].lerp(anchors[j+1],(d-ends[j])/(ends[j+1]-ends[j]))
        count=round(ends[-1]/.56)
        pitch=ends[-1]/count
        for step in range(count):
            a=at((step+.086)*pitch)
            b=at((step+.914)*pitch)
            def normal(d):
                return (at(min(ends[-1],d+.39))-at(max(0.,d-.39))).normalized().orthogonal()
            left,right=normal(step*pitch),normal((step+1)*pitch)
            w=width/2.+rng.uniform(-.012,.012)
            xy=[a-left*w,b-right*w,b+right*w,a+left*w]
            z=[rise(ground,*loc) for loc in xy]
            if number==1 and step>=count-2:
                z=[max(h,10.25-(count-1-step)*.062) for h in z]
            upper=[point(loc,local+.028) for loc,local in zip(xy,z)]
            lower=[point(loc,min(h-.086,rise(ground,*loc)-.048)) for loc,h in zip(xy,z)]
            f=[(0,3,2,1),(4,5,6),(4,6,7)]+[(j,(j+1)%4,(j+1)%4+4,j+4) for j in range(4)]
            obj=solid(group,f"踏石-{number+1}-{step+1:02d}",lower+upper,f,
                      site_material(rng.choice(("granite","lightstone","granite"))),.009,True)
            props.append({"id":obj["component_id"],"corners":[list(q) for q in upper]})
    return props


def topiary(group,ground,lookup):
    axes=Geometry()
    rng=random.Random(232638)
    # Low plum-leaf and yellow-green groups by the walk and at the edges of the five beds.
    # Each station has a woody stake, curved main forks and short leafy twigs.
    samples=[
        (208.93,376.27,.46,1),(209.58,376.27,.39,0),(210.05,378.14,.40,0),
        (210.89,378.07,.46,0),(211.77,377.62,.50,0),(209.32,377.75,.42,0),
        (214.28,379.53,.49,1),(214.24,378.56,.43,0),(215.14,378.65,.46,0),
        (216.88,381.37,.50,1),(217.19,380.57,.39,0),(216.16,381.33,.31,0),
        (213.48,377.49,.35,0),(210.36,374.53,.52,1),(211.35,374.90,.50,1),
        (216.09,374.53,.40,0),(216.90,374.49,.47,0),(217.64,374.15,.41,0),
        (218.28,374.09,.41,0),(218.95,374.07,.36,1),(219.66,373.93,.43,0),
        (220.45,373.71,.54,0),(221.33,373.71,.44,1),(222.14,373.53,.49,0),
        (223.45,375.90,.55,1),(224.54,376.25,.51,1),(225.45,376.35,.40,0),
        (223.82,381.43,.46,0),(224.25,382.40,.49,0),(224.12,380.30,.55,0),
        (225.18,380.14,.53,0),(226.00,380.66,.49,0),(226.87,382.87,.47,1),
        (226.82,383.78,.39,0),(225.96,384.08,.36,0),(230.13,382.84,.53,0),
        (230.71,383.57,.44,0),(229.49,383.49,.55,0),(229.48,382.65,.39,1)]
    groups=[]
    for kind,tone in [("garden glossy",(.074,.191,.049)),("garden plum",(.077,.052,.060))]:
        HABITS[kind]=replace(HABITS["hedge"],green=tone,leaf_length=.046,leaf_width=.024)
        groups.append(make_shoots(kind,mesh_builder=clipped_shoot,prefix="R10 Court"))
    points=[[],[]]
    roots=[]
    beds=[item for code,item in lookup.items() if code.startswith("court.planting_bed.")]
    kerbs=[item for code,item in lookup.items() if code.startswith("court.planting_kerb.")]
    stems=[bpy.data.objects[f"R10-T-CT-{i:02d}"] for i in range(5,12)]
    spliced=set()
    for x,y,radius,style in samples:
        if any(rise(cur,x,y) is not None for cur in kerbs):
            continue
        host=next((bed for bed in beds if rise(bed,x,y)!=None),ground)
        z=rise(host,x,y)
        start=Vector((x,y,z-.027))
        pivot=start+UP*(radius*.50)
        mid=start+UP*(radius*.87)
        existing=min(stems,key=lambda o:(o.matrix_world.translation-start).length_squared)
        graft=None
        if (existing.matrix_world.translation-start).length<.40 and existing.name not in spliced:
            graft=existing.name
            spliced.add(graft)
            axes.tube([existing.matrix_world.translation+UP*.047,pivot],[.014,.010],8,rng)
        else:
            axes.tube([start,pivot],[.032,.018],8,rng)
        branches=[]
        for j in range(12):
            tip=mid+radial(2.4*j)*(radius*rng.uniform(.28,.5))+UP*(radius*rng.uniform(-.30,.32))
            axes.tube([pivot,pivot.lerp(tip,.52)-UP*.025,tip],[.014,.009,.005],5,rng)
            branches.append(tip)
        number=int(2225*radius**2+.5)+90
        for j in range(number):
            height=-.81+1.81*(j+.5)/number
            direction=radial((j*2.39996+rng.random()*.17))*math.sqrt(1-height*height)+UP*height
            target=mid+direction*radius*rng.uniform(.62,.78)
            twig=min(branches,key=lambda tip:(target-tip).length_squared)
            axes.tube([twig,target],[.005,.003],4,rng)
            scale=rng.uniform(.89,1.16)
            rotation=direction.to_track_quat("X","Z").to_euler()
            points[style].append((target,rng.randrange(5),(scale,scale*1.19,scale*1.23),rotation))
        roots.append({"base":[x,y,z],"support":host["component_id"],"radius":radius,
                      "type":"dark" if style else "green","shoots":number,"existing_stem":graft})
    wood=axes.mesh("内院 · 圆剪灌木丛骨架",[bark_material("fig")])
    tag(bpy.data.objects.new(wood.name,wood),"修剪带-枝干",group)
    for n in (0,1):
        title=("常绿顶梢","深叶顶梢")[n]
        obj=shoots_on_points("内院 · "+title,points[n],groups[n])
        tag(obj,"修剪带-"+title,group)
    return roots


def apply(scene):
    lookup={o.get("component_id",""):o for o in scene.objects if o.type=="MESH"}
    ground=lookup["R10/SITE/GROUND"]
    group=bpy.data.collections.new("09 · 善思堂 飞石、修剪带与坐席")
    scene.collection.children.link(group)
    seats=court_furniture(group,ground,lookup)
    pads=paving(group,ground,lookup)
    hedge=topiary(group,ground,lookup)
    bpy.context.view_layer.update()
    return {"reference":"E-COURT","seats":seats,"stones":pads,"clipped_shrubs":hedge,
            "leaf_shoots":sum(s["shoots"] for s in hedge),"objects":len(group.objects)}
