"""Build crown groups and ground cover using the saved support and editable plant geometry."""

from collections import Counter, defaultdict
import math
import random

import bpy
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree
import numpy as np

from project_r151 import ART, EXTENT, R09, R12, WORK, put_path, read

put_path(R12/"植被")
from plants_geometry import bark, instance_family, make_tree, point_on, shoots_on_points, tapered
from tree_geometry import Geometry, bark_material, horizontal, leaf_material
from evergreen_r151 import canopy_lobes, lobe_prototypes

TREE="R151/LANDSCAPE/TREE/"
SOURCE="AERIAL-ESRI-X19 plus R09 canopy heights and dated site references"


def mark(o, identifier):
    o["component_id"]=identifier
    o["geometry_revision"]="R15.1-landscape-display-01"
    o["source_record_id"]=SOURCE
    o["evidence_state"]="inferred_display"


def collection(scene, title):
    group=bpy.data.collections.new(title)
    scene.collection.children.link(group)
    return group


def flat_rings(geo):
    if geo["type"]=="Polygon":
        return [geo["coordinates"]]
    if geo["type"]=="MultiPolygon":
        return geo["coordinates"]
    raise ValueError(geo["type"])


def point_inside(x,y,ring):
    hit=False
    ax,ay=ring[-1]
    for bx,by in ring:
        if (ay>y)!=(by>y) and x<(bx-ax)*(y-ay)/(by-ay)+ax:
            hit=not hit
        ax,ay=bx,by
    return hit


class UpperFloor:
    def __init__(self,scene):
        index=read(WORK/"R15真实表面索引.json")["surfaces"]
        mesh=np.load(WORK/"R15真实表面三角组.npz")
        shapes=np.vstack([mesh[k] for k,s in index.items() if s["level"] in (None,0)])
        self.floor=BVHTree.FromPolygons(shapes.reshape(-1,3).tolist(),
                                        np.arange(shapes.size//3).reshape(-1,3).tolist(),all_triangles=True)
        display=np.load(WORK/"显示地表索引.npz")
        self.plantable=display["eligible"]
        self.paint=display["label"]
        self.z_grid=display["z"]
        self.step=(EXTENT[2]-EXTENT[0])/self.paint.shape[1]
        self.footprint_bins=defaultdict(list)
        for rec in read(R09/"冻结空间索引.json")["mass_outlines"]:
            for rings in flat_rings(rec["shape"]):
                poly=np.array(rings[0])
                x,y=poly.min(axis=0)
                X,Y=poly.max(axis=0)
                if X<EXTENT[0]-12 or x>EXTENT[2]+12 or Y<EXTENT[1]-12 or y>EXTENT[3]+12:
                    continue
                for i in range(math.floor((x-1)/8),math.floor((X+1)/8)+1):
                    for j in range(math.floor((y-1)/8),math.floor((Y+1)/8)+1):
                        self.footprint_bins[i,j].append((x,y,X,Y,rings))

    def cell(self,x,y):
        z=int(math.floor((EXTENT[3]-y)/self.step))
        w=int(math.floor((x-EXTENT[0])/self.step))
        return (z,w) if 0<=z<self.paint.shape[0] and 0<=w<self.paint.shape[1] else None

    def roof(self,x,y):
        for x0,y0,x1,y1,rings in self.footprint_bins[math.floor(x/8),math.floor(y/8)]:
            if (x0<=x<=x1 and y0<=y<=y1 and point_inside(x,y,rings[0])
                    and not any(point_inside(x,y,r) for r in rings[1:])):
                return True
        return False

    def hit(self,x,y):
        p,n,i,_=self.floor.ray_cast((x,y,47.),(0,0,-1),56.)
        if p is None:
            return None
        return float(p.z),n if n.z>=0 else -n

    def soft(self,x,y):
        k=self.cell(x,y)
        if k is None or not self.plantable[k]:
            return None
        return self.hit(x,y)

    def enough_space(self,x,y,r):
        floor=self.soft(x,y)
        if floor is None or floor[1].z<.68:
            return None
        for a in (0.,.7854,1.5708,2.3562,3.1416,3.927,4.7124,5.4978):
            candidate=self.soft(x+r*math.cos(a),y+r*math.sin(a))
            if not candidate or abs(candidate[0]-floor[0])>.46:
                return None
        return floor

    def crown_clear(self,x,y,z,r):
        for dx,dy in ((0.,0.),(r,0.),(-r,0.),(0.,r),(0.,-r)):
            if self.roof(x+dx,y+dy):
                return False
        k=self.cell(x,y)
        if k is None or not np.isfinite(self.z_grid[k]):
            return True
        # A crown may overhang a shore or path. Keep branch tips above the walkable envelope.
        min_clear=2.1 if self.plantable[k] else 4.65 if y>=639.5 else 2.88
        return z-float(self.z_grid[k])>=min_clear


def palm_tree(item,row,support,clear):
    rng=random.Random(row["seed"])
    h,r=item["height_m"],item["radii_m"][0]
    g=Geometry()
    foliage=Geometry()
    phase=math.radians(item["bearing_deg"])
    f_scale=float(np.clip(r/3.45,.28,1.27))
    lean=horizontal(phase)*row["lean"]*.5
    shaft=[]
    for i in range(26):
        f=i/25
        p=lean*f*f
        p.z=h*.86*f-(.09 if i==0 else 0.)
        shaft.append(p)
    radii=[row["dbh"]*(.50+.14*math.exp(-i/1.7))*(1+.038*(i%2)) for i in range(26)]
    g.tube(shaft,radii,18,rng,ridges=.056)
    neck=[shaft[-2],shaft[-1],shaft[-1]+Vector((0,0,h*.035)),shaft[-1]+Vector((0,0,h*.082))]
    g.tube(neck,[radii[-1]*.98,radii[-1]*1.04,radii[-1]*.94,radii[-1]*.62],18,rng,ridges=.069)
    for i in range(5):
        d=horizontal(phase+math.tau*i/5)
        p=d*row["dbh"]*.57
        height=support(p.x,p.y)
        if height is not None:
            tapered(g,[Vector((0,0,.14)),p+Vector((0,0,height-.012))],row["dbh"]*.18,.025,rng,sides=7)
    fronds=0
    for i in range(15):
        angle=phase+i*2.399963+rng.uniform(-.11,.11)
        direction=horizontal(angle)
        across=horizontal(angle+math.pi/2)
        layer=i%3
        span=r*rng.uniform(.79,1.08)*(1-.12*layer)
        rise=(rng.uniform(.42,.69)+layer*.55)*f_scale
        droop=rng.uniform(.62,1.22)*(1-.29*layer)*f_scale
        start=neck[-2]+Vector((0,0,layer*.18))
        ridge=[]
        for j in range(15):
            f=j/14
            ridge.append(start+direction*(span*f)+across*(.24*math.sin(math.pi*f))+
                         Vector((0,0,rise*math.sin(math.pi*f*.76)-droop*f**3)))
        if not all(clear(p,.06) for p in ridge):
            continue
        tapered(g,ridge,.034*f_scale,.0037*f_scale,rng,sides=6)
        fronds+=1
        for j in range(4,26):
            f=j/26
            p=point_on(ridge,f)
            for side in (-1,1):
                d=(direction*(.24+.51*f)+across*side*.87+Vector((0,0,-.24-.56*f))).normalized()
                length=r*(.105+.155*math.sin(math.pi*f))*rng.uniform(.9,1.11)
                width=rng.uniform(.070,.115)*(1.12-.34*f)*f_scale
                if clear(p+d*length,.065):
                    foliage.blade(p,d,length,width,rng,rng.uniform(.39,.72),roll=.31)
    return g,foliage,fronds


def make_wood(name,geometry,mats,root,col,suffix):
    ob=bpy.data.objects.new(name+" "+suffix,geometry.mesh(name+" "+suffix,mats,with_tone=True))
    mark(ob,name+("/FRONDS" if suffix=="羽状叶" else "/WOOD"))
    ob.parent=root
    col.objects.link(ob)
    return ob


def create_trees(scene, floor, plan):
    target=collection(scene,"R15.1 · 北湖、北门及滨江实体乔木")
    banks={}
    crowns={}
    trees=[]
    failures=[]
    for q in plan["trees"]:
        x,y=q["xy"]
        valid=floor.enough_space(x,y,.38 if q["habit"]=="palm" else .46)
        if valid is None:
            failures.append({"id":q["id"],"reason":"ground_support"})
            continue
        z,normal=valid
        rng=random.Random(7135171+int(q["id"].split("/")[-1])*59)
        h=q["height_m"]
        # The palm row has short radial fronds. Broadleaf patches mix open and compact habits.
        kind=("palm" if q["habit"]=="palm" else "tree" if rng.random()<.69
              else "iron" if h>14 and rng.random()<.75 else "gum")
        row={"height":h,"dbh":rng.uniform(.285,.41) if kind=="palm" else min(1.24,max(.39,h*rng.uniform(.038,.058))),
             "crown":q["radii_m"],"habit":kind,"lean":rng.uniform(.18,.87),"bearing":q["bearing_deg"],
             "seed":rng.randrange(1,99999900)}
        def support(dx,dy):
            hit=floor.soft(x+dx,y+dy)
            return hit[0]-z if hit is not None else None
        def clear(p,r):
            return floor.crown_clear(x+p.x,y+p.y,z+p.z,r)
        name=q["id"]
        root=bpy.data.objects.new(name,None)
        mature_lobes=0
        if kind=="palm":
            wood,foliage,count=palm_tree(q,row,support,clear)
            if count<7 or not foliage.faces:
                failures.append({"id":name,"reason":"palm_crown_clearance"})
                bpy.data.objects.remove(root)
                continue
            palette=(bark_material("palm"),leaf_material("R15.1 北湖羽状棕榈叶",(.072,.155,.041)),
                     leaf_material("R15.1 北湖羽状棕榈叶",(.072,.155,.041),underside=True))
            make_wood(name,wood,palette,root,target,"枝干")
            make_wood(name,foliage,palette,root,target,"羽状叶")
            rendered_radius=float(np.quantile(np.linalg.norm(np.array(foliage.verts)[:,:2],axis=1),.96))
            tips=len(foliage.faces)
        else:
            wood,form,points,pruned=make_tree(row,support,clear)
            if form not in banks:
                banks[form]=instance_family(form)
            bank=banks[form]
            trimmed=[]
            sample_indices=[set(v.argmin(axis=0))|set(v.argmax(axis=0)) for v in bank.points]
            for p,i,s,turn in points:
                v=(bank.points[i][list(sample_indices[i])]*s)@np.asarray(turn.to_matrix()).T
                if all(clear(p+Vector(vector),.025) for vector in v):
                    trimmed.append((p,i,s,turn))
            count=len(trimmed)
            if count<116:
                failures.append({"id":name,"reason":"broadleaf_crown_clearance","remaining":count})
                bpy.data.objects.remove(root)
                continue
            make_wood(name,wood,[bark("aged" if kind=="iron" else "gum" if kind=="gum" else "young")],
                      root,target,"枝干")
            ob=shoots_on_points(name+" 实体阔叶枝",trimmed,bank.group)
            ob.parent=root
            target.objects.link(ob)
            mark(ob,name+"/LEAVES")
            profile={"tree":"fig","iron":"camphor","gum":"smooth"}[kind]
            if profile not in crowns:
                crowns[profile]=lobe_prototypes(profile)
            bank_lobes=crowns[profile]
            scale=float(np.clip(min(row["crown"])/5.4,.92,1.37))
            clusters=canopy_lobes(trimmed,rng,scale,bank_lobes,clear)
            canopy=shoots_on_points(name+" 常绿树冠实体末枝",clusters,bank_lobes[0])
            canopy.parent=root
            target.objects.link(canopy)
            mark(canopy,name+"/EVERGREEN-CROWN")
            mature_lobes=len(clusters)
            rendered_radius=float(np.quantile([math.hypot(p.x,p.y) for p,_,_,_ in trimmed],.96))
            tips=count
        root.location=(x,y,z)
        root.empty_display_type="PLAIN_AXES"
        root.empty_display_size=.29
        target.objects.link(root)
        mark(root,name)
        root["display_height_m"]=h
        root["target_crown_radii_m"]=q["radii_m"]
        root["display_shape"]=q["habit"]
        root["zone"]=q["zone"]
        if clue:=q.get("source_canopy_height_hint_id"):
            root["height_hint_id"]=clue
        trees.append({**q,"xyz_m":[x,y,z],"dbh_m":row["dbh"],
                      "actual_habit_geometry":kind,"leaf_clusters_or_frond_count":count,
                      "mature_lobe_count":mature_lobes,
                      "foliage_points_or_faces":tips,"rendered_foliage_core_radius_m":round(rendered_radius,3)})
    return trees,failures


def shore_palms(scene,floor,trees):
    col=collection(scene,"R15.1 · 北湖林下矮棕榈")
    palette=(bark_material("palm"),leaf_material("R15.1 北湖羽状棕榈叶",(.072,.155,.041)),
             leaf_material("R15.1 北湖羽状棕榈叶",(.072,.155,.041),underside=True))
    rng=random.Random(6431121)
    located=[]
    for t in trees:
        if t["habit"]!="palm":
            continue
        x0,y0,_=t["xyz_m"]
        side=-1 if t["group"]=="北湖西岸" else 1
        offsets=[(side*.42,2.14),(side*.65,-2.08),(side*1.35,2.48),(side*1.21,-2.66)]
        rng.shuffle(offsets)
        for dx,dy in offsets:
            x,y=x0+dx,y0+dy
            if not (hit:=floor.enough_space(x,y,.77)):
                continue
            z,n=hit
            r=rng.uniform(.96,1.34)
            height=rng.uniform(1.6,2.64)
            name=f"R151/LANDSCAPE/SHORE-PALM/{len(located)+1:03}"

            def support(dx,dy):
                p=floor.soft(x+dx,y+dy)
                return p[0]-z if p else None

            def clear(p,radius):
                q=floor.soft(x+p.x,y+p.y)
                return q is not None and z+p.z>q[0]+.48

            wood,leaf,count=palm_tree({"height_m":height,"radii_m":[r,r*.9],"bearing_deg":rng.uniform(0,360)},
                      {"dbh":rng.uniform(.154,.233),"seed":rng.randrange(1,1<<30),"lean":.15},support,clear)
            if count<6:
                continue
            root=bpy.data.objects.new(name,None)
            mark(root,name)
            root.location=(x,y,z)
            root.empty_display_size=.18
            col.objects.link(root)
            make_wood(name,wood,palette,root,col,"枝干")
            make_wood(name,leaf,palette,root,col,"羽状叶")
            located.append({"id":name,"xyz_m":[x,y,z],"height_m":height,"supported_fronds":count})
            break
    return located


def shore_cap(scene,floor):
    feature=next(f for f in read(ART/"北湖北门地表与冠群.geojson")["features"]
                 if f["properties"]["id"]=="R15实际显示北湖边缘")
    # The cap follows the existing display water edge. Its stone section is an inferred detail.
    water_z=next(o for o in scene.objects if o.get("component_id")=="R15/CONTEXT/NORTH-LAKE")["source_grid_display_z_m"]
    all_vertices=[]
    faces=[]
    for source in flat_rings(feature["geometry"]):
        ring=np.asarray(source[0][:-1])
        area=.5*np.sum(ring[:,0]*np.roll(ring[:,1],-1)-np.roll(ring[:,0],-1)*ring[:,1])
        if area<0:
            ring=ring[::-1]
        rows=[]
        for a,b in zip(ring,np.roll(ring,-1,axis=0)):
            span=float(np.linalg.norm(b-a))
            if span<.005:
                continue
            rows.extend(a+(b-a)*f for f in np.linspace(0.,1.,max(1,math.ceil(span/.37)),endpoint=False))
        start=len(all_vertices)
        for i,p in enumerate(rows):
            t=p-rows[i-1]
            u=rows[(i+1)%len(rows)]-p
            d=t/np.linalg.norm(t)+u/np.linalg.norm(u)
            n=np.array([d[1],-d[0]])/np.linalg.norm(d)
            inn=p-n*.02
            out=p+n*.23
            act=floor.hit(*out)
            top=float(np.clip((act[0] if act else water_z)+.055,water_z+.092,water_z+.32))
            end=float(act[0] if act else water_z-.027)
            all_vertices.extend([(inn[0],inn[1],water_z-.10),(inn[0],inn[1],top),
                          (out[0],out[1],top-.029),(out[0],out[1],min(top-.035,end-.043))])
        for i in range(len(rows)):
            a=start+i*4
            b=start+((i+1)%len(rows))*4
            for k in (0,1,2,3):
                j=(k+1)%4
                faces.append((a+k,a+j,b+j,b+k))
    mesh=bpy.data.meshes.new("北湖连续石缘及贴合面")
    mesh.from_pydata(all_vertices,[],faces)
    mesh.update()
    obj=bpy.data.objects.new("R15.1 北湖 · 临水窄石缘",mesh)
    mat=bpy.data.materials["R15 PBR · 临水压顶 · 浅灰毛面"]
    mesh.materials.append(mat)
    col=collection(scene,"R15.1 · 北湖临水石缘")
    col.objects.link(obj)
    mark(obj,"R151/LANDSCAPE/SHORE/STONE-EDGE")
    obj["source_record_id"]="R15 display water edge; SYSU business school North Gate photograph"
    return {"id":obj.get("component_id"),"faces":len(faces),"project_display_water_z_m":water_z}


def small_plants(scene,floor,trees):
    rng=np.random.default_rng(1578153)
    generated=defaultdict(list)
    col=collection(scene,"R15.1 · 湖岸花床、矮灌与短草")
    read_beds=read(ART/"北湖北门地表与冠群.geojson")["features"]
    regional_hedges=[]
    for row in read_beds:
        if row["properties"].get("hedge"):
            for rings in flat_rings(row["geometry"]):
                regional_hedges.append((np.min(rings[0],axis=0),np.max(rings[0],axis=0),rings))
    tree_xy=np.array([t["xyz_m"][:2] for t in trees])
    if not len(tree_xy):
        return {}
    seen=set()
    root_spacing=1.08
    for t in trees:
        x0,y0,z=t["xyz_m"]
        cluster=min(4.5,max(2.6,min(t["radii_m"])*.60))
        for i in range(22):
            a=rng.uniform(0.,math.tau)
            d=rng.uniform(1.4,cluster)
            x,y=x0+d*math.cos(a),y0+d*math.sin(a)
            key=round(x/root_spacing),round(y/root_spacing)
            if key in seen or (np.linalg.norm(tree_xy-(x,y),axis=1)<.76).any():
                continue
            cell=floor.cell(x,y)
            if cell is None or (floor.paint[cell]==1 and i%4!=0):
                continue
            hit=floor.enough_space(x,y,.45)
            if hit is None:
                continue
            bed=floor.paint[cell]==2
            if not bed and rng.random()>.64:
                continue
            choices=(["fern","broad","sedge","litter","shrub"] if bed else ["fern","broad","litter"])
            p=(.23,.19,.14,.23,.21) if bed else (.34,.30,.36)
            kind=str(rng.choice(choices,p=p))
            seen.add(key)
            h,n=hit
            tilt=n.to_track_quat("Z","Y")@Euler((0.,0.,rng.uniform(0.,math.tau))).to_quaternion()
            scale=float(rng.uniform(.62,1.08))
            generated[kind].append((Vector((x,y,h-.017)),int(rng.integers(0,6)),
                                    (scale,scale*rng.uniform(.76,1.03),scale*rng.uniform(.65,1.02)),tilt.to_euler()))
    # The low garden strips use separately rooted compact shrubs along their planted inner edges.
    for lower,upper,rings in regional_hedges:
        if np.prod(upper-lower)<9:
            continue
        path=rings[0]
        for p,q in zip(path,path[1:]):
            segment=np.asarray(q)-np.asarray(p)
            count=max(1,round(np.linalg.norm(segment)/.94))
            middle=np.mean(path,axis=0)
            for f in np.linspace(.12,.88,count):
                x,y=np.asarray(p)+segment*f
                inside=middle-np.array([x,y])
                x,y=np.array([x,y])+inside/max(.1,np.linalg.norm(inside))*rng.uniform(.45,.78)
                k=floor.cell(x,y)
                slot=round(x/.84),round(y/.84)
                if (k is None or floor.paint[k] not in (1,2) or slot in seen or
                    not (h:=floor.enough_space(x,y,.42)) or
                    (np.linalg.norm(tree_xy-(x,y),axis=1)<.83).any()):
                    continue
                scale=float(rng.uniform(.56,.8))
                generated["shrub"].append((Vector((x,y,h[0]-.014)),int(rng.integers(0,6)),
                                   (scale,scale*rng.uniform(.88,1.1),scale*rng.uniform(.6,.77)),
                                   Euler((0,0,rng.uniform(0,math.tau)))))
                seen.add(slot)
    result={}
    for kind,values in generated.items():
        body=shoots_on_points("R15.1 林下实体 · "+kind,values,instance_family(kind).group)
        col.objects.link(body)
        mark(body,"R151/LANDSCAPE/UNDERSTORY/"+kind)
        body["instances_count"]=len(values)
        result[kind]=len(values)
    template=next(o for o in scene.objects if o.get("component_id")=="R13/TURF/l0")
    group=template.modifiers[0].node_group
    base_col=next(n for n in group.nodes if n.type=="COLLECTION_INFO").inputs["Collection"].default_value
    kinds=sorted(o["variant_number"] for o in base_col.objects if not o.data.get("r14_cut_grass_by_hardscape"))
    rows=np.column_stack(np.nonzero((floor.paint==1)&floor.plantable))
    xyz=[]
    rotation=[]
    size=[]
    variants=[]
    for a,b in rows[::2]:
        if (a+b)%3 or rng.random()>.83:
            continue
        x=EXTENT[0]+(b+.5)*floor.step+rng.uniform(-.08,.08)
        y=EXTENT[3]-(a+.5)*floor.step+rng.uniform(-.08,.08)
        if (hit:=floor.enough_space(x,y,.24)) is None:
            continue
        z,n=hit
        q=n.to_track_quat("Z","Y")@Euler((0.,0.,rng.uniform(0.,math.tau))).to_quaternion()
        xyz.append((x,y,z-.014))
        rotation.append(list(q.to_euler()))
        size.append(list(rng.uniform([.81,.82,.69],[1.03,1.09,.97])))
        variants.append(int(rng.choice(kinds[:18])))
    mesh=bpy.data.meshes.new("R15.1 花床短草根株")
    mesh.from_pydata(xyz,[],[])
    for name,raw,dtype,t in (("patch_rpy",rotation,"FLOAT_VECTOR","vector"),("patch_scale",size,"FLOAT_VECTOR","vector"),
                             ("patch_index",variants,"INT","value")):
        a=mesh.attributes.new(name,dtype,"POINT")
        a.data.foreach_set(t,np.asarray(raw,dtype=np.float32 if t=="vector" else np.int32).ravel())
    ob=bpy.data.objects.new(mesh.name,mesh)
    col.objects.link(ob)
    mark(ob,"R151/LANDSCAPE/TURF/BEDS")
    ob.modifiers.new("与地表共享色场的实体草株","NODES").node_group=group
    result["short_turf"]=len(xyz)
    return result


def apply(scene):
    plan=read(ART/"树木显示位置与冠幅.json")
    floor=UpperFloor(scene)
    new,problems=create_trees(scene,floor,plan)
    groups=Counter(t["zone"] for t in new)
    assert all(groups[z]>=8 for z in ("北湖","园北路与逸仙路","北门广场","滨江")),groups
    updated={t["id"] for t in plan["trees"]}
    assert updated=={r["id"] for r in new}|{r["id"] for r in problems}
    superseded=set(plan["superseded_r15_tree_ids"])
    archived=[]
    for o in scene.objects:
        old=o.get("component_id","")
        if not old.startswith("R15/GREEN/CAMPUS/"):
            continue
        if old in superseded or old.rsplit("/",1)[0] in superseded or "/UNDERSTORY/" in old:
            # Keep the former local planting in the file for comparison and rollback.
            o.hide_render=True
            o.hide_viewport=True
            archived.append(o.name)
    return {"trees":new,"not_built":problems,"superseded_r15_root_ids":sorted(superseded),
            "archived_object_count":len(archived),"archived_object_names":sorted(archived),
            "preserved_old_roots":126-len(superseded),"low_palm_rows":shore_palms(scene,floor,new),
            "shore_display_edge":shore_cap(scene,floor),"understory":small_plants(scene,floor,new)}
