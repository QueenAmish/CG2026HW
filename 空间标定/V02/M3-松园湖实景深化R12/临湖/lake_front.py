"""Photo-led display refinements along the 386 lake-side facade."""

from collections import Counter,defaultdict
from itertools import pairwise
from math import ceil,radians,sin
import json

import bpy
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
import numpy as np


BASIS=Matrix.Translation((198.889020,360.545985,0))@Matrix.Rotation(radians(-9.82671),4,"Z")
LOCAL=BASIS.inverted()
PART="SYSU-SC-DRAFT-PART-000287"
REVISION="SYSU-SC-R12-386-LAKE-EAST-D01"
PREFIX="R12.386.lake."
LEVELS=(("L1",10.30),("L2",13.98),("L3",17.94),("L4",21.70),("L5",25.30),("L6",28.90))
BOX=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]


def key(obj):
    return obj.get("component_id",obj.name)


def local_points(obj):
    tr=LOCAL@obj.matrix_world
    return [tr@v.co for v in obj.data.vertices]


def local_bounds(obj):
    coords=local_points(obj)
    return [[fn(p[i] for p in coords) for i in range(3)] for fn in (min,max)]


def surface(objects):
    vertices,faces=[],[]
    for obj in objects:
        offset=len(vertices)
        matrix=obj.matrix_world
        vertices.extend(tuple(matrix@v.co) for v in obj.data.vertices)
        faces.extend(tuple(offset+i for i in f.vertices) for f in obj.data.polygons)
    return BVHTree.FromPolygons(vertices,faces)


def _z(tree,x,y):
    hit=tree.ray_cast(BASIS@Vector((x,y,30)),(0,0,-1),30)[0]
    return hit.z if hit is not None else None


def finish(k):
    return next(mat for mat in bpy.data.materials if mat.get("r10_finish_part")=="000287"
                and mat.get("r10_finish_key")==k)


def _color(hex_string):
    values=(int(hex_string[i:i+2],16)/255 for i in (0,2,4))
    return tuple(v/12.92 if v<.04045 else ((v+.055)/1.055)**2.4 for v in values)+(1,)


def _stone_tone(tag,low,high):
    name="R12 386 · "+tag
    existing=bpy.data.materials.get(name)
    if existing:
        return existing
    result=finish("sills").copy()
    result.name=name
    del result["r10_finish_key"]
    result.diffuse_color=_color(high)
    for node in result.node_tree.nodes:
        if node.label=="Surface reflectance":
            node.inputs[1].default_value=_color(low)
            node.inputs[2].default_value=_color(high)
    return result


def _apron_vertical_finish(obj):
    target=_stone_tone("水边步道 · 外露灰石端面","766C61","9A8D7C")
    obj.data=obj.data.copy()
    index=len(obj.data.materials)
    obj.data.materials.append(target)
    transform=(LOCAL@obj.matrix_world).to_3x3()
    assigned=0
    for fp in obj.data.polygons:
        n=transform@fp.normal
        if abs(n.z)<.32 and n.x>.30:
            fp.material_index=index
            assigned+=1
    return assigned


def _color_outer_runs(by):
    dark=_stone_tone("外跑非踏面 · 暗色侧口","4F3D33","745D51")
    lintel=_stone_tone("外跑栏杆 · 深暖保护色","4A433B","6B6258")
    counts={"tread_vertical_faces":0,"rail_finish_objects":0}
    for cid,obj in by.items():
        if not (cid.startswith("stairs.east.") and ".run1." in cid):
            continue
        if cid.endswith("_rail"):
            for slot in obj.material_slots:
                slot.link="OBJECT"
                slot.material=lintel
            counts["rail_finish_objects"]+=1
        if ".step" not in cid:
            continue
        obj.data=obj.data.copy()
        index=len(obj.data.materials)
        obj.data.materials.append(dark)
        matrix=(LOCAL@obj.matrix_world).to_3x3()
        for fp in obj.data.polygons:
            n=matrix@fp.normal
            if abs(n.z)<.42 and n.x>.40:
                fp.material_index=index
                counts["tread_vertical_faces"]+=1
    return counts


class Mesh:
    def __init__(self,materials):
        self.materials=materials
        self.points=[]
        self.faces=[]
        self.slots=[]

    def add(self,points,faces,slot=0):
        first=len(self.points)
        self.points.extend(points)
        self.faces.extend(tuple(first+i for i in f) for f in faces)
        self.slots.extend([slot]*len(faces))

    def box(self,a,b,slot=0):
        x,y,z=a
        u,v,w=b
        self.add([(x,y,z),(u,y,z),(u,v,z),(x,v,z),(x,y,w),(u,y,w),(u,v,w),(x,v,w)],BOX,slot)

    def cross_sections(self,rows,slot=0):
        n=len(rows[0])
        origin=Vector(rows[0][0])
        arms=[Vector(p)-origin for p in rows[0]]
        normal=sum((a.cross(b) for a,b in pairwise((*arms,arms[0]))),Vector((0,0,0)))
        heading=Vector(rows[1][0])-origin
        if normal.dot(heading)<0:
            rows=[list(reversed(section)) for section in rows]
        faces=[tuple(reversed(range(n)))]
        for i in range(len(rows)-1):
            k=i*n
            for j in range(n):
                t=(j+1)%n
                faces.append((k+j,k+t,k+t+n,k+j+n))
        faces.append(tuple((len(rows)-1)*n+i for i in range(n)))
        self.add([p for row in rows for p in row],faces,slot)

    def x_section(self,x0,x1,yz,slot=0):
        self.cross_sections([[(x,y,z) for y,z in yz] for x in (x0,x1)],slot)


def _archive(src,replacement):
    if "r12_source_view_hidden" not in src:
        src["r12_source_view_hidden"]=bool(src.hide_get())
        src["r12_source_render_hidden"]=bool(src.hide_render)
    src["r12_display_successor"]=key(replacement)
    src.hide_set(True)
    src.hide_render=True


def emit(parent,label,data,source,role,state="photo_estimated",archive=()):
    cid=PREFIX+label
    mesh=bpy.data.meshes.new(cid)
    mesh.from_pydata(data.points,[],data.faces)
    for material in data.materials:
        mesh.materials.append(material)
    mesh.update()
    mesh.polygons.foreach_set("material_index",np.asarray(data.slots,dtype=np.int32))
    if any(m.get("r10_finish_key") in {"terracotta","terracotta_dark","bronze","steel"} for m in data.materials):
        uv=mesh.uv_layers.new(name="R10 Surface Metres",do_init=False)
        fields=[]
        for polygon in mesh.polygons:
            is_wall=abs(polygon.normal.z)<.69
            y_axis=abs(polygon.normal.x)>abs(polygon.normal.y)
            for index in polygon.loop_indices:
                p=mesh.vertices[mesh.loops[index].vertex_index].co
                fields.append((p.y if is_wall and y_axis else p.x,p.z if is_wall else p.y))
        uv.uv.foreach_set("vector",np.asarray(fields,dtype=np.float32).ravel())
    obj=bpy.data.objects.new(cid,mesh)
    parent.objects.link(obj)
    obj.matrix_world=BASIS
    obj["component_id"]=cid
    obj["part_id"]=PART
    obj["entity_id"]=source["entity_id"]
    obj["source_geometry_revision"]=source.get("geometry_revision","")
    obj["geometry_revision"]=REVISION
    obj["display_option"]=REVISION
    obj["reference_component"]=key(source)
    obj["source_ids_json"]='["E-LAKE","R11-386-WORLD-REOPEN"]'
    obj["evidence_state"]=state
    obj["role"]=role
    if role in {"guardrail","foundation","column","beam"}:
        obj["walk_role"]="obstacle"
    for old in archive:
        _archive(old,obj)
    return obj


class Wing:
    def __init__(self,source):
        self.mesh=surface([source])
        self.values={}

    def x(self,y,z=18.20):
        mark=(round(float(y),6),round(float(z),4))
        if mark not in self.values:
            start=BASIS@Vector((64.2,y,z))
            ray=(BASIS.to_3x3()@Vector((-1,0,0))).normalized()
            hit=self.mesh.ray_cast(start,ray,16)[0]
            if hit is None:
                raise RuntimeError(f"Cannot find the underlying curved wall at local {y:.5f} {z:.3f}")
            self.values[mark]=(LOCAL@hit).x
        return self.values[mark]

    def ribbon(self,part,v0,v1,z0,z1,back,front,slot=0,step=.34):
        rows=[]
        for v in np.linspace(v0,v1,max(2,ceil((v1-v0)/step))+1):
            x=self.x(v)
            rows.append([(x+back,v,z0),(x+front,v,z0),(x+front,v,z1),(x+back,v,z1)])
        part.cross_sections(rows,slot)


def coat_sign(parent,by):
    source=by["lake.arc.facade.brick_sweep"]
    wing=Wing(source)
    trim,clay=finish("painted_trim"),finish("terracotta")
    port=Mesh([trim,clay])
    left,right=-9.0,14.42
    down,up=15.89,20.28
    # The brick field follows the real facade, including its curve.
    wing.ribbon(port,left,right,down,up,-.026,.051,1)
    for z in (down,up-.17):
        wing.ribbon(port,left-.115,right+.115,z,z+.17,.014,.235)
    for y in (left+.055,left+1.03,right-1.04,right-.055):
        wing.ribbon(port,y-.10,y+.10,down+.14,up-.13,.014,.195)
    for n in range(5):
        z=16.26+.648*n
        for a,b in ((-13.32,left-.27),(right+.16,17.52)):
            wing.ribbon(port,a,b,z,z+.105,-.036,.168)
    olds=[obj for k,obj in by.items() if k.startswith("lake.arc.facade.sign_")
          or k.startswith("R10.386.detail.lake.title.inner_jambs")
          or ("horizontal_course." in k and k.startswith("lake.arc.facade."))]
    panel=emit(parent,"curved-sign-field",port,source,"detail",archive=olds)
    result=[panel]
    for code in ("emblem.cast","title.zh","title.en","title.sysbs"):
        old=by["R10.386.detail.lake."+code]
        points=[]
        for q in local_points(old):
            v=2.60+(q.y-2.86)*2.28
            z=18.065+(q.z-18.18)*2.12
            points.append((wing.x(v)+.055+(q.x-60.182)*1.04,v,z))
        shape=Mesh([old.material_slots[0].material])
        shape.add(points,[tuple(f.vertices) for f in old.data.polygons])
        result.append(emit(parent,"inscription."+code,shape,old,"sign",archive=[old]))
    eave=Mesh([trim,finish("sills")])
    wing.ribbon(eave,-13.86,17.49,20.925,21.23,-.038,.191,0)
    wing.ribbon(eave,-13.85,17.48,20.898,20.938,-.035,.127,1)
    result.append(emit(parent,"curved-eave-drip-and-fascia",eave,by["lake.arc.low_roof"],"detail"))
    return result,{"photo_frame_to_wing_ratio":.736,
                   "new_developed_frame_width_m":right-left,
                   "model_frame_to_full_arc_y_ratio":round((right-left)/(18.255-(-14.564)),4),
                   "source_literal_preserved":True}


def fold_stairs(parent,by):
    white=finish("painted_trim")
    stone=finish("sills")
    darker=_stone_tone("外跑承台 · 阴面红褐石","534138","826B60")
    replacement=[]
    metrics=[]
    for i,(low,_) in enumerate(LEVELS[:-1],1):
        previous=by[f"R11.386.east.folded-stair-opaque-fascia.{i}"]
        wall=Mesh([white,stone,darker])
        desc=[]
        for direction in (1,2):
            stem=f"stairs.east.{low}.run{direction}.step"
            steps=sorted((o for cid,o in by.items() if cid.startswith(stem)),key=key)
            reads=[local_bounds(o) for o in steps]
            stations=sorted((((a[1]+b[1])*.5,b[2]) for a,b in reads),key=lambda p:p[0])
            y0=min(a[1] for a,_ in reads); y1=max(b[1] for _,b in reads)
            first,last=stations[0][1],stations[-1][1]
            za=first-(last-first)/(2*(len(stations)-1))
            zb=last+(last-first)/(2*(len(stations)-1))
            u0,u1=reads[0][0][0]+.016,reads[0][1][0]-.024
            wall.x_section(u0,u1,((y0,za-.323),(y1,zb-.323),(y1,zb-.125),(y0,za-.125)),
                            2 if direction==1 else 1)
            if direction==2:
                # The bright side belongs to the existing return run sloping down
                # towards the north in the lake-east photograph.
                b=reads[0][1][0]
                wall.x_section(b-.026,b+.188,((y0,za-.323),(y1,zb-.323),
                                               (y1,zb+.886),(y0,za+.886)))
                wall.x_section(b-.043,b+.207,((y0,za+.861),(y1,zb+.861),
                                               (y1,zb+.915),(y0,za+.915)),1)
            else:
                b=reads[0][1][0]
                wall.x_section(b-.020,b+.051,((y0,za-.333),(y1,zb-.333),
                                               (y1,zb+.016),(y0,za+.016)),2)
            desc.append({"run":direction,"steps":len(steps),"y_interval":[y0,y1],
                         "side_plane_tread_x_bounds":[u0,u1],"z_at_south":za,"z_at_north":zb})
        mid=by[f"stairs.east.{low}.mid_platform"]
        lo,hi=local_bounds(mid)
        wall.box((lo[0]+.021,lo[1]+.004,hi[2]-.352),
                 (hi[0]-.031,hi[1]-.014,hi[2]-.198),2)
        shown=emit(parent,"stair-return-white-plate."+str(i),wall,previous,"guardrail",archive=[previous])
        replacement.append(shown)
        metrics.append({"floor":low,"visible_white_side_run":2,"run_records":desc})
    return replacement,metrics


def glass_gallery(parent,by,terrain):
    pale,clay,stone=finish("painted_trim"),finish("terracotta_dark"),finish("sills")
    footstone=_stone_tone("低位柱脚 · 湖边潮湿石","514741","7B6D5D")
    frame=Mesh([pale,clay,stone,footstone])
    south,north=17.80,33.33
    x=41.28
    frame.box((39.619,south,13.541),(41.582,north,13.984))
    frame.box((41.482,south-.035,13.525),(41.691,north+.035,13.937),2)
    frame.box((39.62,south,10.021),(41.566,north,10.30),2)
    frame.box((41.012,south-.034,9.687),(41.557,north+.034,10.321),1)
    frame.box((41.491,south-.046,10.292),(41.621,north+.046,10.383),2)
    anchors=[]
    for y in (18.10,21.48,24.75,28.11,31.03,33.035):
        z=_z(terrain,x,y)
        if z is None:
            raise RuntimeError("Missing ground under a photographed colonnade projection")
        frame.box((x-.226,y-.223,min(z-.019,9.650)),(x+.226,y+.223,9.776))
        if z<8.96:
            frame.box((x-.254,y-.246,z-.019),(x+.254,y+.246,z+.115),3)
        frame.box((x-.165,y-.160,10.279),(x+.165,y+.160,13.561))
        frame.box((x-.215,y-.207,13.422),(x+.215,y+.207,13.590),2)
        frame.box((x-.201,y-.196,10.273),(x+.201,y+.196,10.415),2)
        anchors.append([x,y,z])
    e=emit(parent,"rear-open-piers-and-brick-crossbeam",frame,by["E.L1.lake_bays"],"column","inferred")
    e["footing_controls_local_xyz"]=json.dumps(anchors)
    return e,anchors


def east_spandrels(parent,by):
    pale,stone=finish("painted_trim"),finish("sills")
    mesh=Mesh([pale,stone])
    controls=[]
    for level,z in LEVELS[2:]:
        stem=f"E.{level}.lake_bays"
        _,high=local_bounds(by[stem])
        panes=[local_bounds(obj) for cid,obj in by.items() if cid.startswith(stem+".pane.")]
        glass_bottom=min(lo[2] for lo,_ in panes)
        glass_top=max(hi[2] for _,hi in panes)
        x=high[0]
        sill_top=min(z+.533,glass_bottom-.13)
        head_bottom=glass_top+.19
        head_top=min(high[2]-.032,z+3.26)
        mesh.box((x-.027,9.135,z+.072),(x+.109,33.34,sill_top))
        mesh.box((x+.072,9.126,z+.072),(x+.188,33.36,z+.121),1)
        mesh.box((x-.028,9.135,head_bottom),(x+.093,33.34,head_top))
        controls.append({"floor":level,"sill_top_z":sill_top,"glass_bottom_z":glass_bottom,
                         "glass_top_z":glass_top,"head_bottom_z":head_bottom,
                         "existing_glazing_retained":len(panes)})
    return emit(parent,"east-window-spandrels",mesh,by["E.L4.lake_bays"],"detail"),controls


def apron_guard(parent,by):
    apron=by["lake.arc.apron_floor"]
    rim=Wing(apron)
    pale=_stone_tone("临湖护板 · 浅色石","D0CEC3","E9E7D9")
    cap=finish("painted_trim")
    guard=Mesh([pale,cap])
    south,north=-1.85,7.96

    def ribbon(start,stop,inside,outside,base,top,slot=0,profile_step=.188):
        rows=[]
        for y in np.linspace(start,stop,ceil((stop-start)/profile_step)+1):
            x=rim.x(y,10.214)
            rows.append([(x+inside,y,base),(x+outside,y,base),(x+outside,y,top),(x+inside,y,top)])
        guard.cross_sections(rows,slot)

    ribbon(south,north,-.174,.009,9.842,11.429)
    ribbon(south-.008,north+.008,-.193,.055,11.414,11.477,1)
    ribbon(south,north,-.073,.036,9.849,9.944,1)
    courses=np.linspace(south,north,20)
    for a,b in pairwise(courses):
        ribbon(a+.007,b-.007,-.006,.031,9.943,11.413,profile_step=.25)
    controls=[[rim.x(y,10.214)-.086,y] for y in np.linspace(south+.11,north-.11,17)]
    shown=emit(parent,"apron-front-ivory-guard",guard,apron,"guardrail","photo_estimated")
    return shown,{"existing_walkway_edge_width_m":north-south,"shoe_depth_m":.174,
                  "section_joint_count":len(courses)-1,"local_rim_controls":controls}


def wet_neck(parent,by,terrain,bed):
    water=by["R10/LAKE/VOLUME"]
    base=water.data.shape_keys.key_blocks[0]
    take=len(water.data.vertices)//2
    usages=Counter()
    for poly in water.data.polygons:
        ids=tuple(poly.vertices)
        if max(ids)<take:
            usages.update(tuple(sorted(e)) for e in pairwise((*ids,ids[0])))
    neighbors=defaultdict(list)
    for (a,b),n in usages.items():
        if n==1:
            neighbors[a].append(b)
            neighbors[b].append(a)
    first=min(neighbors)
    chain=[first]
    last=None
    while True:
        now=chain[-1]
        following=next(j for j in neighbors[now] if j!=last)
        if following==first:
            break
        if following in chain:
            raise RuntimeError("The fixed shore reference does not form one closed boundary")
        chain.append(following)
        last=now
    pts=[(LOCAL@(water.matrix_world@base.data[i].co)).xy for i in chain]
    double_area=sum(a.x*b.y-a.y*b.x for a,b in zip(pts,pts[1:]+pts[:1]))
    orientation=1 if double_area>0 else -1
    tracks=[]
    state=[]
    for i,p in enumerate(pts+pts[:1]):
        if 55.6<p.x<62.18 and 17.72<p.y<23.03:
            state.append(i%len(pts))
        elif state:
            if len(state)>4:
                tracks.append(state)
            state=[]
    muted=_stone_tone("软岸端泥石 · 暖深碎石","60554B","86765F")
    detail=Mesh([muted])
    controls=[]
    for run in tracks:
        profiles=[]
        saved_controls=[]
        for j,i in enumerate(run):
            p=pts[i]
            previous=pts[(i-1)%len(pts)]
            following=pts[(i+1)%len(pts)]
            d=(following-previous).normalized()
            away=orientation*Vector((d.y,-d.x))
            fade=min(1,j/7,(len(run)-1-j)/7)
            wet=p-away*(.035+.078*fade)
            crest=p+away*(.024+.073*fade)
            dry=p+away*(.075+.254*fade)
            zw=_z(bed,wet.x,wet.y)
            zg=_z(terrain,dry.x,dry.y)
            if zw is None or zg is None:
                continue
            crown=max(8.648,min(zg+.032,8.753))+.009*fade*sin(j*.72)
            profiles.append([(*wet,zw-.020),(*wet,zw+.012),(*crest,crown),
                             (*dry,zg-.009),(*dry,min(zg-.121,zw+.038))])
            saved_controls.append({"tank_rim_local_xy":list(p),"wet_toe_local_xyz":[*wet,zw],
                                   "dry_contact_local_xyz":[*dry,zg]})
        if len(profiles)>3:
            detail.cross_sections(profiles)
            controls.extend(saved_controls)
    if not controls:
        return None,{"kept_fixed_dry_neck":True,"muted_stone_profiles":0}
    obj=emit(parent,"dry-neck-wet-stone-transition",detail,by["lake.arc.apron_floor"],
             "shore_slope","inferred")
    return obj,{"kept_fixed_dry_neck":True,"muted_stone_profiles":len(controls),
                "outline_read_from_water":True,"profile_controls":controls}


def platform_and_foot(parent,by,terrain,bed):
    apex=by["lake.arc.round_landing"]
    white=finish("painted_trim")
    stone=finish("sills")
    dark=finish("steps")
    high_stone=_stone_tone("圆台外裙 · 浅白石","C4C1B6","E8E5D9")
    side=Mesh([high_stone,stone])
    cx,cy=55.33,2.94
    angles=np.linspace(-1.70,1.70,49)
    rows=[]
    for a in angles:
        x,y=cx+3.073*np.cos(a),cy+3.073*np.sin(a)
        p,q=cx+2.963*np.cos(a),cy+2.963*np.sin(a)
        rows.append([(x,y,9.713),(x,y,10.307),(p,q,10.307),(p,q,9.713)])
    side.cross_sections(rows)
    display=emit(parent,"circular-landing-finished-front",side,apex,"detail")
    toe=Mesh([dark,stone])
    y=32.64
    stop=next((x for x in np.arange(43.0,52.4,.11) if _z(bed,float(x),y) is not None),None)
    if stop is None:
        return [display],{"local_toe_layout":"No saved near wet contact at the assay line"}
    rows=[]
    for x in np.linspace(41.36,float(stop)+.057,38):
        point=_z(terrain,x,y)
        foundation=_z(bed,x,y)
        z=point if point is not None else foundation
        if z is None:
            continue
        top=max(z-.009,min(8.66,max(z+.022,8.40)))
        rows.append([(x,y-.104,z-.022),(x,y+.104,z-.022),(x,y+.104,top),(x,y-.104,top)])
    if len(rows)<3:
        raise RuntimeError("The low independent bank return has insufficient support")
    toe.cross_sections(rows)
    appended=emit(parent,"east-low-return-at-existing-water-foot",toe,
                   by["E.L1.lake_bays"],"foundation","inferred")
    return [display,appended],{"start_local":[41.36,y],"first_real_saved_water_bed_local":[float(stop),y],
                              "toe_mesh_width_m":.208,"uses_existing_water_surface":True,
                              "bottom_support_points":len(rows)}


def apply(scene):
    """Install only the photo-supported R12 alternative on the 386 lake facade."""
    by={key(o):o for o in scene.objects if o.type=="MESH"}
    done=[k for k,o in by.items() if o.get("display_option")==REVISION]
    if done:
        return {"already_applied":True,"new_components":done}
    bpy.context.view_layer.update()
    ground=surface([o for k,o in by.items() if not o.hide_render and k in {
        "R11/SITE/GROUND/359-BASEMENT-CLIP","R11.SHORE.north.regraded-legacy-earth",
        "R11.SHORE.soft.closed-banks"
    }])
    bed=surface([by["R10/LAKE/BED"]])
    group=bpy.data.collections.new("386 · R12 湖东实照复核")
    by["lake.arc.low_roof"].users_collection[0].children.link(group)
    group["display_option"]=REVISION
    signs,scale=coat_sign(group,by)
    stairs,flights=fold_stairs(group,by)
    gallery,anchors=glass_gallery(group,by,ground)
    facing,spandrel_controls=east_spandrels(group,by)
    guard,guard_controls=apron_guard(group,by)
    toe,foot=platform_and_foot(group,by,ground,bed)
    apron_faces=_apron_vertical_finish(by["lake.arc.apron_floor"])
    stair_face_finishes=_color_outer_runs(by)
    stone_neck,neck_note=wet_neck(group,by,ground,bed)
    elements=[*signs,*stairs,gallery,facing,guard,*toe]+([stone_neck] if stone_neck is not None else [])
    bpy.context.view_layer.update()
    return {"revision":REVISION,"part_id":PART,"new_components":[key(obj) for obj in elements],
            "curved_sign_ratio":scale,"east_folded_stair_routes":flights,
            "rear_colonnade_footing_controls_local":anchors,"original_water_toe":foot,
            "east_window_spandrels":spandrel_controls,"pale_apron_guard":guard_controls,
            "apron_vertical_stone_finish_faces":apron_faces,
            "outer_stair_finish_controls":stair_face_finishes,"dry_neck_contact":neck_note,
            "archived_display_objects":{cid:o["r12_display_successor"] for cid,o in by.items()
                                         if "r12_display_successor" in o}}
