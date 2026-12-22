"""Place full 3D foliage from canopy references on the reopened, approved terrain."""

from collections import defaultdict
import json
import math
import random
import sys

import bpy
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree
import numpy as np

from project_r15 import R09,R12,ROOT,digest,read

sys.path.insert(0,str(R12/"植被"))
from plants_geometry import bark,instance_family,make_tree,shoots_on_points


SOFT={0,4,5,10,13,19,31,42,46,52,71,99,120,130,142,143}
HEIGHTS=R09/"树冠试配点位与来源.json"
TREE_PREFIX="R15/GREEN/CAMPUS"
GRASS_PREFIX="R15/GREEN/TURF"


def face_arrays(o):
    xyz=np.empty(len(o.data.vertices)*3,np.float32)
    o.data.vertices.foreach_get("co",xyz)
    mat=np.array(o.matrix_world)
    xyz=xyz.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
    o.data.calc_loop_triangles()
    f=np.empty(len(o.data.loop_triangles)*3,np.int32)
    o.data.loop_triangles.foreach_get("vertices",f)
    owners=np.empty(len(o.data.loop_triangles),np.int32)
    o.data.loop_triangles.foreach_get("polygon_index",owners)
    return xyz,f.reshape(-1,3),owners


def polygon_rings(source):
    g=source.get("geometry",source)
    if g["type"]=="Polygon":
        return [g["coordinates"]]
    if g["type"]=="MultiPolygon":
        return g["coordinates"]
    raise ValueError(g["type"])


def inside(x,y,ring):
    hit=False
    ax,ay=ring[-1]
    for bx,by in ring:
        if (ay>y)!=(by>y) and x<(bx-ax)*(y-ay)/(by-ay)+ax:
            hit=not hit
        ax,ay=bx,by
    return hit


def record_polygon(rings):
    ext=np.asarray(rings[0])
    return [*ext.min(axis=0),*ext.max(axis=0)],rings


class Terrain:
    def __init__(self,scene,park):
        self.park=park
        outlines=read(R09/"冻结空间索引.json")
        exclude=[]
        for row in outlines["mass_outlines"]:
            exclude.extend(polygon_rings(row["shape"]))
        for row in outlines["water"]:
            exclude.extend(polygon_rings(row["geometry_local"]))
        for row in read(ROOT/"北门/室内地表保护域.geojson")["features"]:
            exclude.extend(polygon_rings(row))
        self.exclusion=[]
        for g in exclude:
            box,rings=record_polygon(g)
            if -75.<box[2] and box[0]<417. and 425.<box[3] and box[1]<751.:
                self.exclusion.append((box,rings))
        verts,faces,flags=[],[],[]
        offset=0
        for ob in scene.objects:
            if ob.type!="MESH" or ob.hide_render or not ob.data.polygons:
                continue
            k=str(ob.get("component_id",""))
            attr=ob.data.attributes.get("source_surface_code")
            is_context=k in ("R15/CONTEXT/GROUND","R15/ROAD/NATIVE-GROUND")
            is_structured=(k.startswith(("R15/ROAD/","R15/NORTH/","R15/CITY/GROUND/"))
                           or "graded-surface" in k or "land-display-contact" in k)
            if not (is_context or (is_structured and ob.get("network_layer",0)==0)):
                continue
            v,t,owner=face_arrays(ob)
            if is_context and attr:
                codes=np.empty(len(ob.data.polygons),np.int32)
                attr.data.foreach_get("value",codes)
                soft=np.isin(codes[owner],tuple(SOFT))
            elif park and k=="R15/CITY/GROUND/withheld_planting":
                soft=np.ones(len(t),bool)
            else:
                soft=np.zeros(len(t),bool)
            verts.append(v)
            faces.append(t+offset)
            flags.append(soft)
            offset+=len(v)
        self.tree=BVHTree.FromPolygons(np.vstack(verts).tolist(),np.vstack(faces).tolist(),all_triangles=True)
        self.eligible=np.concatenate(flags)
        self.memo={}

    def excluded(self,x,y):
        for (lx,ly,hx,hy),rings in self.exclusion:
            if lx<=x<=hx and ly<=y<=hy and inside(x,y,rings[0]) and not any(inside(x,y,h) for h in rings[1:]):
                return True
        return False

    def ground(self,x,y):
        k=round(float(x),4),round(float(y),4)
        if k not in self.memo:
            p,n,index,_=self.tree.ray_cast((*k,47.),(0.,0.,-1.),90.)
            self.memo[k]=(float(p.z),n,bool(self.eligible[index])) if p is not None else None
        return self.memo[k]

    def soft(self,x,y):
        hit=self.ground(x,y)
        if hit is None or not hit[2] or hit[1].z<.64 or self.excluded(x,y):
            return None
        return hit

    def fit(self,x,y,radius):
        c=self.soft(x,y)
        if c is None:
            return None
        for i in range(8):
            a=math.tau*i/8.
            d=self.soft(x+math.cos(a)*radius,y+math.sin(a)*radius)
            if d is None or abs(d[0]-c[0])>.47:
                return None
        return c


def mark(o,name,source):
    o["component_id"]=name
    o["geometry_revision"]="R15-north-vegetation-display-01"
    o["source_record_id"]=source
    o["evidence_state"]="inferred"


def wood_candidates(park):
    rng=np.random.default_rng(15175)
    rows=[]
    for n in read(HEIGHTS)["points"]:
        x,y,z=n["xy_z_m"]
        if 77.<x<371. and 429.<y<647.3:
            high=float(np.clip(n["height_m"],4.8,24.2))
            d=float(np.clip(n["radius_m"],1.75,5.2))
            rows.append((x,y,high,d,n["id"],float(rng.uniform())+.029*high))
    if park:
        city=read(ROOT/"市政道路/市政分层道路.geojson")["features"]
        patches=sum([polygon_rings(f) for f in city if f["properties"].get("role")=="OSM 林地参照可植区"],[])
        for ix,rings in enumerate(patches):
            (x0,y0,x1,y1),_=record_polygon(rings)
            for i in range(85):
                x,y=rng.uniform([x0,y0],[x1,y1])
                if inside(x,y,rings[0]):
                    h=float(rng.uniform(7.,15.))
                    rows.append((x,y,h,float(rng.uniform(2.5,4.6)),f"OSM-WOOD-{ix+1}",float(rng.uniform())+.025*h))
    return sorted(rows,key=lambda q:q[-1],reverse=True)


def create_trees(scene,col,terrain,park):
    rng=random.Random(15137)
    flowers={}
    current=[]
    protected=[o.matrix_world.translation.copy() for o in scene.objects if o.type=="EMPTY" and "dbh_m" in o]
    receipt=[]
    for x,y,h,r,source,_ in wood_candidates(park):
        if (any((x-px)**2+(y-py)**2<max(4.75,.83*(r+pr))**2 for px,py,pr in current)
                or any((x-p.x)**2+(y-p.y)**2<15. for p in protected)):
            continue
        base=None
        for dx,dy in ((0.,0.),(.79,0.),(-.79,0.),(0.,.79),(0.,-.79),(1.1,1.1),(-1.1,-1.1)):
            if base:=terrain.fit(x+dx,y+dy,min(.74,.23+h*.024)):
                x,y=x+dx,y+dy
                break
        if base is None:
            continue
        n=len(current)
        h=float(h)
        z=base[0]
        kind="gum" if n%6 in (1,2) else "iron" if (n%9==3 and h>11.) else "tree"
        row={"height":h,"dbh":min(.92,max(.20,h*rng.uniform(.035,.053))),
             "crown":(r*rng.uniform(.84,1.12),r*rng.uniform(.76,1.05)),
             "habit":kind,"lean":rng.uniform(.09,.39),"bearing":rng.uniform(0,360),
             "seed":151390+n*6719}

        def support(dx,dy):
            p=terrain.soft(x+dx,y+dy)
            return None if not p else p[0]-z

        def clear(p,spread):
            xx,yy,zz=x+p.x,y+p.y,z+p.z
            if any(terrain.excluded(xx+dx,yy+dy) for dx,dy in ((0.,0.),(spread,0),(0,spread),(-spread,0),(0,-spread))):
                return False
            q=terrain.ground(xx,yy)
            return not q or q[2] or zz-q[0]>2.85

        wood,kind_geometry,points,_=make_tree(row,support,clear)
        if len(points)<115:
            continue
        if kind_geometry not in flowers:
            flowers[kind_geometry]=instance_family(kind_geometry)
        bank=flowers[kind_geometry]
        safe=[]
        for p,i,s,turn in points:
            extremes=bank.points[i]
            indices=set(extremes.argmin(axis=0))|set(extremes.argmax(axis=0))
            verts=(extremes[list(indices)]*s)@np.array(turn.to_matrix()).T
            if all(clear(p+Vector(v),.025) for v in verts):
                safe.append((p,i,s,turn))
        if len(safe)<90:
            continue
        current.append((x,y,r))
        name=f"{TREE_PREFIX}/T{n+1:03}"
        root=bpy.data.objects.new(name,None)
        root.location=(x,y,z)
        root.empty_display_size=.28
        root.empty_display_type="PLAIN_AXES"
        col.objects.link(root)
        mark(root,name,source)
        root["display_height_m"]=h
        root["crown_radius_m"]=r
        root["family_description"]="naturally grown broadleaf visual form, species unresolved"
        m=bpy.data.objects.new(name+" 枝干",wood.mesh(name+" 真实枝干",[bark("aged" if kind=="iron" else "gum" if kind=="gum" else "young")]))
        col.objects.link(m)
        m.parent=root
        mark(m,name+"/WOOD",source)
        ob=shoots_on_points(name+" 实体叶枝",safe,bank.group)
        ob.parent=root
        col.objects.link(ob)
        mark(ob,name+"/LEAVES",source)
        receipt.append({"root":name,"source_reference":source,"xyz_m":[x,y,z],"leaf_clusters":len(safe),
                        "height_m":h,"shape_radii_m":list(row["crown"])})
        if len(receipt)>125:
            break
    assert len(receipt)>30,len(receipt)
    return receipt


def share_soil(scene,park):
    mat=bpy.data.materials.get("松园 · 湖畔草坡")
    assert mat is not None and mat.get("r13_palette")
    world=next(o for o in scene.objects if o.get("component_id")=="R15/CONTEXT/GROUND")
    slot=next(i for i,m in enumerate(world.data.materials) if m and (m==mat or "季润裸地与草底" in m.name))
    world.data.materials[slot]=mat
    if park:
        bed=next(o for o in scene.objects if o.get("component_id")=="R15/CITY/GROUND/withheld_planting")
        bed.data.materials[0]=mat
    road=next(o for o in scene.objects if o.get("component_id")=="R15/ROAD/NATIVE-GROUND")
    m=road.data
    n=len(m.polygons)
    zone=np.empty(n,np.int32)
    code=np.empty(n,np.int32)
    m.attributes["r15_road_zone"].data.foreach_get("value",zone)
    m.attributes["source_surface_code"].data.foreach_get("value",code)
    eligible=(zone==0)&np.isin(code,tuple(SOFT))
    material_index=np.empty(n,np.int32)
    m.polygons.foreach_get("material_index",material_index)
    owners=next((i for i,p in enumerate(m.materials) if p==mat),None)
    if owners is None:
        owners=len(m.materials)
        m.materials.append(mat)
    material_index[eligible]=owners
    m.polygons.foreach_set("material_index",material_index)
    road["r15_soil_slot"]=owners
    road["r15_soil_material"]=mat.name
    road["r15_recoloured_soft_face_count"]=int(eligible.sum())
    return {"grass_and_soil_common_node_group":mat.get("r13_palette"),
            "natural_road_shoulder_faces":int(eligible.sum())}


def append_turf(scene,col,terrain,park):
    template=next(o for o in scene.objects if o.get("component_id")=="R13/TURF/l0")
    gn=template.modifiers[0].node_group
    originals=next(n for n in gn.nodes if n.type=="COLLECTION_INFO").inputs["Collection"].default_value
    prototypes=sorted(originals.objects,key=lambda o:o["variant_number"])
    indices=[o["variant_number"] for o in prototypes if not o.data.get("r14_cut_grass_by_hardscape")]
    assert len(indices)>=5
    rng=np.random.default_rng(271531)
    rows=[]
    vectors=[]
    layer=[]
    near_roads=[(366.,516.4,33.),(180.,559.,34.),(179.,630.,28.),(153.,607.,20.),(199.,494.,23.)]
    if park:
        near_roads += [(145.,715.,27.),(237.,688.,31.),(208.,730.,30.)]
    step=.57
    visited=set()
    for cx,cy,rr in near_roads:
        for ix in range(math.floor((cx-rr)/step),math.ceil((cx+rr)/step)):
            for iy in range(math.floor((cy-rr)/step),math.ceil((cy+rr)/step)):
                if (ix,iy) in visited:
                    continue
                visited.add((ix,iy))
                x,y=step*np.array([ix,iy])+rng.uniform(-.083,.083,2)
                if (x-cx)**2+(y-cy)**2>rr*rr or (y>=648. and not park):
                    continue
                a=terrain.fit(x,y,.50)
                if a is None:
                    continue
                z,n,_=a
                q=n.to_track_quat("Z","Y")
                rotation=q@Euler((0.,0.,float(rng.uniform(0,math.tau)))).to_quaternion()
                rows.append((x,y,z-.013))
                vectors.append([list(rotation.to_euler()),list(rng.uniform([.87,.88,.70],[1.01,1.03,1.10]))])
                layer.append(int(rng.choice(indices[:18])))
    assert rows
    data=bpy.data.meshes.new("R15 实体草簇分级约束点")
    data.from_pydata(rows,[],[])
    ob=bpy.data.objects.new(data.name,data)
    col.objects.link(ob)
    mark(ob,GRASS_PREFIX+"/CONTACT","R09 terrain, R14 geometry and field palette")
    soil=share_soil(scene,park)
    for key,value,t,d in (("patch_rpy",np.array(vectors)[:,0,:],"FLOAT_VECTOR","vector"),
                          ("patch_scale",np.array(vectors)[:,1,:],"FLOAT_VECTOR","vector"),
                          ("patch_index",layer,"INT","value")):
        a=data.attributes.new(key,t,"POINT")
        a.data.foreach_set(d,np.asarray(value,dtype=np.int32 if t=="INT" else np.float32).ravel())
    ob.modifiers.new("近中远原生草叶实例","NODES").node_group=gn
    return {"processed_patch_count":len(rows),"uses_camera_distance_lod":True,**soil}


def understory(col,terrain,trees):
    rng=random.Random(151903)
    by=defaultdict(list)
    for number,item in enumerate(trees):
        x,y,_=item["xyz_m"]
        if number%3==1:
            continue
        for i in range(17):
            angle=rng.uniform(0.,math.tau)
            distance=rng.uniform(1.28,3.54)
            dx,dy=x+distance*math.cos(angle),y+distance*math.sin(angle)
            kind=rng.choices(["fern","broad","shrub","litter"],[.33,.27,.20,.20])[0]
            spread={"fern":.50,"broad":.50,"shrub":.58,"litter":.28}[kind]
            if not (base:=terrain.fit(dx,dy,spread)):
                continue
            if any((dx-p[0].x)**2+(dy-p[0].y)**2<(spread*.92)**2 for p in by[kind][-65:]):
                continue
            orientation=base[1].to_track_quat("Z","Y")@Euler((0.,0.,angle)).to_quaternion()
            scale=rng.uniform(.61,.91)
            by[kind].append((Vector((dx,dy,base[0]-.011)),rng.randrange(6),(scale,scale*.9,scale),
                             orientation.to_euler()))
    counts={}
    for kind,values in by.items():
        family=instance_family(kind)
        title="R15 林下 "+kind
        obj=shoots_on_points(title,values,family.group)
        col.objects.link(obj)
        mark(obj,TREE_PREFIX+"/UNDERSTORY/"+kind,"canopy density and terrain support")
        obj["instances_count"]=len(values)
        counts[kind]=len(values)
    return counts


def apply(scene,*,park=False):
    t=Terrain(scene,park)
    collection=bpy.data.collections.new("R15 · 校园实体乔木和短草")
    scene.collection.children.link(collection)
    trees=create_trees(scene,collection,t,park)
    sward=append_turf(scene,collection,t,park)
    report={"trees":trees,"tree_count":len(trees),"height_reference_sha256":digest(HEIGHTS),
            "includes_city_wood_reference":park,"sward":sward,
            "understory":understory(collection,t,trees),
            "placement_status":"canopy reference positions with inferred trunks"}
    scene["r15_campus_planting"]=json.dumps(report,ensure_ascii=False)
    return report


def review_final(scene):
    observed=json.loads(scene["r15_campus_planting"])
    scene_contact=Terrain(scene,observed["includes_city_wood_reference"])
    mapping={o.get("component_id",""):o for o in scene.objects if o.get("component_id")}
    misses=[]
    for root in observed["trees"]:
        obj=mapping[root["root"]]
        x,y,z=obj.matrix_world.translation
        h=scene_contact.soft(x,y)
        if h is None or abs(h[0]-z)>.008:
            misses.append(root["root"])
        assert mapping[root["root"]+"/WOOD"].data.polygons and mapping[root["root"]+"/LEAVES"].modifiers
    assert not misses,misses
    grass=mapping[GRASS_PREFIX+"/CONTACT"]
    assert len(grass.data.vertices)==observed["sward"]["processed_patch_count"]
    assert len(grass.modifiers[0].node_group.nodes)>20
    probe=0
    for i in range(0,len(grass.data.vertices),11):
        x,y,z=grass.data.vertices[i].co
        assert scene_contact.fit(x,y,.465)
        probe+=1
    lower=0
    for kind,count in observed["understory"].items():
        ob=mapping[TREE_PREFIX+"/UNDERSTORY/"+kind]
        assert len(ob.data.vertices)==count
        for i in range(0,len(ob.data.vertices),5):
            x,y,_=ob.data.vertices[i].co
            assert scene_contact.fit(x,y,.28)
            lower+=1
    return {"actual_tree_roots_passed":len(observed["trees"]),"tested_native_grass_centres_and_edges":probe,
            "grass_instances":len(grass.data.vertices),"understory_contacts_sampled":lower}
