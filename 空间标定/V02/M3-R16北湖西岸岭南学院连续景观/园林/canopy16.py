"""Place editable R16 broadleaf trees and pinnate palms from the V01 tree register."""

from collections import Counter
from dataclasses import dataclass
import json
import math
import random
import sys

import bpy
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree
import numpy as np

from canopy16_inputs import (
    CLEARANCE, ENTITY, GUARD, PLACEMENT, PREFIX, R151, R152, REVISION, SUPPORT, SUPPORT_INDEX,
    SURVEY, V02, VIEW_GUIDES, digest, read,
)


R12=V02/"M3-松园湖实景深化R12"
R10=V02/"M3-松园湖精修R10"
for path in (R10/"乔木",R12/"植被",R151,R152):
    if str(path) not in sys.path:
        sys.path.insert(0,str(path))

from evergreen_r151 import lobe_prototypes
from plants_geometry import FAMILIES, bark, instance_family, make_tree, tapered
from tree_geometry import point_on, shoots_on_points, wood_path


COLLECTION="R16 · 岭南学院乔木与南庭棕榈"
RECEIPT="r16_lingnan_tree_receipt"
if (SUPPORT.parent/"整坡支承索引.json").is_file():
    SUPPORT=SUPPORT.parent/"整坡支承.npz"
    SUPPORT_INDEX=SUPPORT.parent/"整坡支承索引.json"
if (SUPPORT.parent/"西缘支承索引.json").is_file():
    SUPPORT=SUPPORT.parent/"西缘支承.npz"
    SUPPORT_INDEX=SUPPORT.parent/"西缘支承索引.json"
FOOT_TOL=.025
WALK_CLEARANCE=2.55
SERVICE_CLEARANCE=3.55
LAMP_TOP_CLEARANCE=4.05


def stamp(obj,identifier,role,row):
    obj["component_id"]=identifier
    obj["entity_id"]=ENTITY
    obj["geometry_revision"]=REVISION
    obj["source_record_id"]=", ".join(row["evidence"])
    obj["evidence_state"]=row["evidence_state"]
    obj["role"]=role


def point_array(mesh):
    coords=np.empty(len(mesh.vertices)*3,np.float32)
    mesh.vertices.foreach_get("co",coords)
    return coords.reshape(-1,3)


def _mesh_part(collection,root,row,label,mesh,suffix):
    obj=bpy.data.objects.new(label,mesh)
    obj.parent=root
    collection.objects.link(obj)
    stamp(obj,row["id"]+suffix,"woody_geometry" if suffix=="/WOOD" else "crown",row)
    return obj


def root_object(collection,row):
    obj=bpy.data.objects.new(row["id"],None)
    collection.objects.link(obj)
    obj.location=row["root_xyz_m"]
    obj.rotation_euler.z=math.radians(row["crown_bearing_deg"])
    obj.empty_display_size=.12
    obj.empty_display_type="PLAIN_AXES"
    stamp(obj,row["id"],"tree_root",row)
    for key in ("habit","height_m","root_exclusion_radius_m","crown_bearing_deg","crown_radii_m","zone","dbh_m"):
        obj[key]=row[key]
    return obj


@dataclass(frozen=True)
class LeafBank:
    group: object
    extents: tuple


def bank_children(group):
    sources=next(n for n in group.nodes if n.type=="COLLECTION_INFO").inputs["Collection"].default_value
    return sorted(sources.objects,key=lambda o:o.name)


def make_bank(group):
    corners=[]
    for child in bank_children(group):
        verts=point_array(child.data)
        lo,hi=verts.min(0),verts.max(0)
        corners.append(np.array([(x,y,z) for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])]))
    return LeafBank(group,tuple(corners))


class Libraries:
    def __init__(self):
        self.shoots={}
        self.evergreens={}
        self.palms={}
        self.palm_palette=None

    def field_shoots(self,kind):
        if kind not in self.shoots:
            label=FAMILIES[kind][0]
            group=bpy.data.node_groups.get(f"R12 · {label}实例") or instance_family(kind).group
            self.shoots[kind]=make_bank(group)
        return self.shoots[kind]

    def evergreen(self,kind):
        if kind not in self.evergreens:
            group=bpy.data.node_groups.get(f"R151 常绿冠叶 · {kind} leafy shoot instancing")
            if group is None:
                group=lobe_prototypes(kind)[0]
            self.evergreens[kind]=make_bank(group)
        return self.evergreens[kind]

    def palm(self,variant):
        if variant not in self.palms:
            label=f"R15.2 高干长羽冠 {variant:02d}"
            wood=bpy.data.meshes.get(label+" 环痕树干与叶轴")
            leaf=bpy.data.meshes.get(label+" 复叶")
            if wood is None or leaf is None:
                from planting152 import palm_materials, palm_pair
                if self.palm_palette is None:
                    self.palm_palette=palm_materials()
                wood,leaf,_=palm_pair(False,variant,*self.palm_palette)
            self.palms[variant]=wood,leaf
        return self.palms[variant]


class Site:
    def __init__(self):
        self.support=ArchivedSupport()
        self.clearance=ClearanceGrid()
        views=[(start,end,width) for start,end,width in VIEW_GUIDES.values() if width>0.]
        self.starts=np.array([row[0] for row in views])
        self.ends=np.array([row[1] for row in views])
        self.widths=np.array([row[2] for row in views])
        self.view_vectors=self.ends[:,:2]-self.starts[:,:2]
        self.view_lengths=np.einsum("ij,ij->i",self.view_vectors,self.view_vectors)


class ClearanceGrid:
    def __init__(self):
        with np.load(CLEARANCE) as data:
            self.origin=data["origin"]
            self.step=float(data["step"])
            self.layers={key:data[key] for key in ("root","walk","building","lamp","service")}
        self.shape=self.layers["root"].shape

    def distance(self,layer,xy):
        coordinates=np.asarray(xy,dtype=float).reshape(-1,2)
        cell=np.floor((coordinates-self.origin)/self.step).astype(int)
        col,row=cell.T
        good=(row>=0)&(row<self.shape[0])&(col>=0)&(col<self.shape[1])
        output=np.full(len(cell),32.,dtype=float)
        output[good]=self.layers[layer][row[good],col[good]]
        return output


class ArchivedSupport:
    def __init__(self):
        refs=read(SUPPORT_INDEX)["surfaces"]
        self.keys=[r["k"] for r in refs if r["k"] not in ("R15/CONTEXT/NORTH-LAKE","R152/SHORE/CAP","R152/SHORE/MORTAR")]
        patches=[]
        with np.load(SUPPORT) as data:
            for row in refs:
                if row["k"] not in self.keys:
                    continue
                key=row["token"]
                tri=data[key]
                keep=(tri[:,:,0].max(1)>-58)&(tri[:,:,0].min(1)<170)&(tri[:,:,1].max(1)>314)&(tri[:,:,1].min(1)<520)
                if key+"_lower" in data:
                    keep&=data[key+"_lower"]==0
                patches.append(tri[keep])
        vertices=np.concatenate(patches).reshape(-1,3)
        faces=np.arange(len(vertices),dtype=np.int32).reshape(-1,3)
        self.bvh=BVHTree.FromPolygons(vertices.tolist(),faces.tolist(),all_triangles=True)

    def sample(self,points):
        records=[self.bvh.ray_cast((float(x),float(y),48.),(0,0,-1),75.) for x,y in points]
        return (np.asarray([hit.z if hit is not None else -np.inf for hit,_,_,_ in records]),
                np.asarray([index if index is not None else -1 for _,_,index,_ in records]))


class Clearance:
    def __init__(self,site,row):
        self.site=site
        self.row=row
        self.origin=np.asarray(row["root_xyz_m"])
        bearing=math.radians(row["crown_bearing_deg"])
        c,s=math.cos(bearing),math.sin(bearing)
        self.rotation=np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])
        self.radii=np.asarray(row["crown_radii_m"])
        self.length=row["height_m"]
        # The framing checks only need sight lines that reach this tree's crown.
        shift=self.origin[:2]-site.starts[:,:2]
        t=np.clip(np.einsum("ij,ij->i",shift,site.view_vectors)/site.view_lengths,0,1)
        xy=site.starts[:,:2]+t[:,None]*site.view_vectors
        active=np.linalg.norm(xy-self.origin[:2],axis=1)<max(self.radii)+site.widths+2.
        self.view_start=site.starts[active]
        self.view_vec=site.view_vectors[active]
        self.view_len=site.view_lengths[active]
        self.view_dz=(site.ends-site.starts)[active,2]
        self.view_width=site.widths[active]

    def to_world(self, local):
        return np.asarray(local)@self.rotation.T+self.origin

    def ground_z(self,dx,dy):
        xy=self.to_world((dx,dy,0.))[:2]
        if self.site.clearance.distance("root",[xy])[0]<=0.:
            return None
        z,idx=self.site.support.sample([xy])
        return float(z[0]-self.origin[2]) if idx[0]>=0 else None

    def blocked_views(self, xyz,radius):
        if not len(self.view_width):
            return np.zeros(len(xyz),dtype=bool)
        rel=xyz[:,None,:2]-self.view_start[None,:,:2]
        t=np.einsum("ijk,jk->ij",rel,self.view_vec)/self.view_len
        nearest=self.view_start[None,:,:2]+t[:,:,None]*self.view_vec
        miss=np.linalg.norm(xyz[:,None,:2]-nearest,axis=2)
        line_z=self.view_start[None,:,2]+t*self.view_dz
        return np.any((t>.025)&(t<.99)&(miss<self.view_width+radius)&(abs(xyz[:,None,2]-line_z)<1.15+radius),axis=1)

    def points_clear(self, points,radius=.045):
        local=np.asarray(points,dtype=float).reshape(-1,3)
        if not len(local):
            return True
        # Keep the sharply clipped side irregular and preserve the individual crown envelope.
        relative=(local[:,:2]-[self.row["lean_m"]*.31,0.])/(self.radii*1.12)
        if np.max(np.sum(relative**2,axis=1))>1 or np.max(local[:,2])>self.length*1.13:
            return False
        world=self.to_world(local)
        xy=world[:,:2]
        distance=self.site.clearance.distance
        if np.any(distance("building",xy)<=radius+.07) or np.any(self.blocked_views(world,radius)):
            return False
        near_walk=distance("walk",xy)<=radius+.07
        near_lamp=distance("lamp",xy)<=radius+.07
        required=np.where(near_walk,WALK_CLEARANCE,0.)
        required=np.where(distance("service",xy)<=radius+.07,SERVICE_CLEARANCE,required)
        required=np.where(near_lamp,LAMP_TOP_CLEARANCE,required)
        possible=(required>0)&(local[:,2]<required+8.5)
        if possible.any():
            z,idx=self.site.support.sample(world[possible,:2])
            if np.any((idx<0)|(world[possible,2]-z<required[possible]+radius)):
                return False
        return True

    def __call__(self,p,radius):
        return self.points_clear([tuple(p)],radius)


def transformed_extents(tip,bank):
    pos,variant,scale,turn=tip
    return (bank.extents[variant]*scale)@np.asarray(turn.to_matrix()).T+np.asarray(pos)


def pick_shoots(points,bank,clear,limit):
    good=[]
    step=max(1,math.ceil(len(points)/limit))
    for item in points[::step]:
        if clear.points_clear(transformed_extents(item,bank)):
            good.append(item)
    return good


def crown_lobes(points,bank,clear,rng,full):
    kept=[]
    for i,(pos,_,_,turn) in enumerate(points):
        if i%2!=0 and rng.random()>(.37 if full else .13):
            continue
        variant=rng.randrange(len(bank.extents))
        factor=min(1.22,max(.69,min(clear.radii)/4.7))*rng.uniform(.85,1.17)
        scale=factor,factor*rng.uniform(.91,1.30),factor*rng.uniform(.80,1.14)
        for trim in (1.,.79,.61):
            item=pos,variant,tuple(a*trim for a in scale),turn
            if clear.points_clear(transformed_extents(item,bank)):
                kept.append(item)
                break
    return kept


def buttress(wood,clear,row,rng):
    radius=row["root_exclusion_radius_m"]
    dbh=row["dbh_m"]
    ribs=0
    for i in range(6):
        direction=Vector((math.cos(i*math.tau/6+rng.uniform(-.20,.20)),math.sin(i*math.tau/6),0.)).normalized()
        flank=Vector((-direction.y,direction.x,0.))
        r=radius*rng.uniform(.74,.94)
        slices=[]
        for f in (.08,.26,.52,.76,1.):
            xy=direction*r*f+flank*.15*math.sin(f*math.pi)
            floor=clear.ground_z(xy.x,xy.y)
            if floor is None:
                break
            high=dbh*(1.46*(1-f)**2+.085)
            w=dbh*(.21*(1-f)+.035)
            slices.append([wood.vertex(xy-flank*w+Vector((0,0,floor-.035))),
                           wood.vertex(xy+flank*w+Vector((0,0,floor-.035))),
                           wood.vertex(xy+flank*w*.08+Vector((0,0,floor+high)))])
        if len(slices)<4:
            continue
        wood.face(tuple(reversed(slices[0])))
        for a,b in zip(slices[:-1],slices[1:],strict=True):
            for j in range(3):
                i2=(j+1)%3
                wood.face((a[j],a[i2],b[i2],b[j]))
        wood.face(tuple(slices[-1]))
        ribs+=1
    return ribs


def mature_forks(wood,points,clear,row,rng):
    h,dbh=row["height_m"],row["dbh_m"]
    accepted=[]
    fork_count=0
    preferred=sorted((pos for pos,_,_,_ in points if h*.53<pos.z<h*.82),key=lambda p:-p.to_2d().length)
    for tip in preferred:
        if len(accepted)==3:
            break
        if any((tip-p).to_2d().length<clear.radii[0]*.51 for p in accepted):
            continue
        spread=tip.to_2d().normalized()
        start=Vector((spread.x*dbh*.19,spread.y*dbh*.19,-.08))
        elbow=Vector((tip.x*.25,tip.y*.25,h*.31))
        branch=[start,start.lerp(elbow,.29),elbow,elbow.lerp(tip,.48)+Vector((0,0,h*.06)),tip]
        if not clear.points_clear([tuple(p) for p in branch[1:]],dbh*.25):
            continue
        wood.tube(branch,[dbh*s for s in (.42,.33,.24,.142,.035)],13,rng,ridges=.22)
        accepted.append(tip)
        fork_count+=1
    for i,top in enumerate(accepted[:2]):
        soil=clear.ground_z(top.x,top.y)
        if soil is None or math.hypot(top.x,top.y)>clear.radii[0]*.70:
            continue
        bottom=Vector((top.x-rng.uniform(.06,.22),top.y+rng.uniform(.01,.19),soil+(0.63 if i==0 else 1.2)))
        path=wood_path(top,bottom,.10,.04,Vector((1,0,0)),9)
        if clear.points_clear([tuple(p) for p in path],.045):
            tapered(wood,path,.040,.010,rng,7)
    return fork_count


def bbox_from_shoots(points,bank):
    if not points:
        return np.empty((0,3))
    return np.concatenate([transformed_extents(row,bank) for row in points])


def _tree_stats(root,clear,wood,leaves):
    local_leaves=np.asarray(leaves,dtype=float).reshape(-1,3)
    verts=point_array(wood.data)
    world_leaves=clear.to_world(local_leaves)
    all_points=np.vstack((clear.to_world(verts),world_leaves))
    low,high=all_points.min(0),all_points.max(0)
    root["r16_tree_bbox_min_m"]=low.tolist()
    root["r16_tree_bbox_max_m"]=high.tolist()
    if len(world_leaves):
        root["r16_actual_crown_bounds_min_m"]=world_leaves.min(0).tolist()
        root["r16_actual_crown_bounds_max_m"]=world_leaves.max(0).tolist()
    root["r16_minimum_wood_z_m"]=float(low[2])


def crown_response(root,row,site,clear,wood,shoots):
    """Bias primary forks toward gaps in the surveyed canopy. Hold the root and all low trunk vertices."""
    if not hasattr(site,"competition"):
        plan=read(PLACEMENT)
        site.competition=np.array([[*t["crown_center_xy_m"],max(t["crown_radii_m"]),t["height_m"]] for t in
            plan["trees"]+plan["retained_trees"]])
    local=site.competition
    d=local[:,:2]-np.asarray(row["crown_center_xy_m"])
    r=np.linalg.norm(d,axis=1)
    limit=local[:,2]+max(row["crown_radii_m"])+3.5
    w=np.maximum(0.,1-r/limit)**1.5*np.clip(local[:,3]/row["height_m"],.35,1.5)
    w[r<.1]=0.
    net=-(d/np.maximum(r[:,None],.1)*w[:,None]).sum(0)
    rng=random.Random(66731+row["seed"])
    a=math.atan2(net[1],net[0])-math.radians(row["crown_bearing_deg"])
    a+=rng.uniform(-.28,.28) if np.linalg.norm(net)>.05 else rng.uniform(-math.pi,math.pi)
    side=np.array([math.cos(a),math.sin(a)])
    h=row["height_m"]; width=min(row["crown_radii_m"])
    asymmetry=min(.24,.064+.19*np.linalg.norm(net)+rng.random()*.041)
    crown_lift=float(np.clip(rng.uniform(-.071,.038)+w.sum()*.041,-.07,.103))
    if row["feature_tree"]:crown_lift-=.038
    def develop(q):
        m=np.asarray(q,dtype=float)
        span=np.linalg.norm(m[:,:2],axis=1)
        high=np.clip((m[:,2]-2.75)/max(h*.37,1.6),0.,1.)
        projection=m[:,:2]@side/np.maximum(.41,span)
        sector=np.arctan2(m[:,1],m[:,0])-a
        weight=high*np.clip(span/width,.0,1.0)
        m[:,:2]*=(1.+weight*(asymmetry*projection+.115*np.sin(sector*3.1)+.046*np.cos(sector*5.)))[:,None]
        m[:,:2]+=high[:,None]*asymmetry*side*width*.23
        m[:,2]+=high*h*(crown_lift*np.clip((1.-m[:,2]/h)*2.3,0,1.)+weight*.072*np.sin(sector*2.))
        return m
    # Evaluate the same growth field at branch vertices and at the insertion of each twig.
    # Crown limits, sight lines and clearance tests still run on the transformed vertices.
    old=np.array(wood.verts);new=develop(old.copy())
    safe=site.clearance.distance("building",clear.to_world(new)[:,:2])>.08
    take=1. if safe.all() else .45
    for f in (take,.26,0.):
        v=old+f*(new-old)
        moved=(np.linalg.norm(v-old,axis=1)>.00001)
        p=clear.to_world(v[moved])
        if not len(p):break
        if np.any(site.clearance.distance("building",p[:,:2])<.06):continue
        roadway=site.clearance.distance("service",p[:,:2])<.06
        path=site.clearance.distance("walk",p[:,:2])<.06
        q=(roadway|path)&(p[:,2]<clear.origin[2]+6.)
        if q.any():
            z,ids=site.support.sample(p[q,:2])
            if np.any(ids<0) or np.any(p[q,2]-z<np.where(roadway[q],SERVICE_CLEARANCE,WALK_CLEARANCE)):continue
        break
    wood.verts=[tuple(t) for t in v]
    start=np.array([tuple(p) for p,_,_,_ in shoots])
    if not len(start):return shoots
    tips=start+f*(develop(start.copy())-start)
    root["r16_growth_angle_rad"]=float(a)
    root["r16_crown_response"]=float(f*asymmetry)
    root["r16_lower_crown_lift_m"]=float(f*crown_lift*h)
    root["r16_competition_index"]=float(w.sum())
    return [(Vector(x),i,size,rot) for x,(_,i,size,rot) in zip(tips,shoots)]

def place_broadleaf(collection,root,row,library,site):
    clear=Clearance(site,row)
    kind={"fig":"tree","broadleaf":"tree","camphor":"iron","airy":"gum"}[row["habit"]]
    rng=random.Random(row["seed"]+90)
    radius=np.asarray(row["crown_radii_m"])*(.83,.86)
    recipe={"height":row["height_m"],"dbh":row["dbh_m"],"crown":radius,"habit":kind,"lean":row["lean_m"],
            "bearing":0.,"seed":row["seed"]}
    geometry,form,shoot_points,pruned=make_tree(recipe,clear.ground_z,clear)
    shoot_points=crown_response(root,row,site,clear,geometry,shoot_points)
    old_bank=library.field_shoots(form)
    shoot_points=pick_shoots(shoot_points,old_bank,clear,360 if row["feature_tree"] else 245)
    if not shoot_points:
        raise ValueError(f"No supported branches remain for {row['id']}.")
    native_kind={"fig":"fig","broadleaf":"fig","camphor":"camphor","airy":"smooth"}[row["habit"]]
    dense_bank=library.evergreen(native_kind)
    lobes=crown_lobes(shoot_points,dense_bank,clear,rng,row["habit"] in ("fig","camphor"))
    if not lobes:
        raise ValueError(f"No editable crown remains for {row['id']}.")
    if row["feature_tree"]:
        root["r16_buttress_count"]=buttress(geometry,clear,row,rng)
        root["r16_fork_count"]=mature_forks(geometry,shoot_points,clear,row,rng)
    bark_kind="aged" if row["feature_tree"] or kind=="iron" else "gum" if kind=="gum" else "young"
    base=row["id"]
    wood=_mesh_part(collection,root,row,base+" 枝干与根",geometry.mesh(base+" 枝干与根",[bark(bark_kind)]),"/WOOD")
    for label,points,bank,suffix in (("实体枝叶",shoot_points,old_bank,"/LEAF-SHOOTS"),("常绿冠末枝",lobes,dense_bank,"/CROWN")):
        obj=shoots_on_points(base+" "+label,points,bank.group)
        obj.parent=root
        collection.objects.link(obj)
        stamp(obj,base+suffix,"crown",row)
        obj["instance_count"]=len(points)
    _tree_stats(root,clear,wood,np.concatenate([bbox_from_shoots(shoot_points,old_bank),bbox_from_shoots(lobes,dense_bank)]))
    return {"wood_vertices":len(wood.data.vertices),"shoots":len(shoot_points),"mature_lobes":len(lobes),
            "early_pruned":pruned,"major_forks":root.get("r16_fork_count",0),"buttress":root.get("r16_buttress_count",0)}


def place_palm(collection,root,row,library,site):
    clear=Clearance(site,row)
    wood_mesh,leaf_mesh=library.palm(row["seed"]%8)
    ident=row["id"]
    wood=_mesh_part(collection,root,row,ident+" 羽状棕榈树干与叶轴",wood_mesh,"/WOOD")
    leaves=_mesh_part(collection,root,row,ident+" 羽状棕榈复叶",leaf_mesh,"/FRONDS")
    rx,ry=row["crown_radii_m"]
    scale=(rx/4.72,ry/4.72,row["height_m"]/16.)
    wood.scale=leaves.scale=scale
    # Record real leaf extents and stem overlap with the sampled ground.
    local=point_array(leaves.data)*scale
    all_points=np.vstack([clear.to_world(point_array(wood.data)*scale),clear.to_world(local)])
    root["r16_minimum_wood_z_m"]=float(all_points[:,2].min())
    root["r16_tree_bbox_min_m"]=all_points.min(0).tolist()
    root["r16_tree_bbox_max_m"]=all_points.max(0).tolist()
    leaf_world=clear.to_world(local)
    root["r16_actual_crown_bounds_min_m"]=leaf_world.min(0).tolist()
    root["r16_actual_crown_bounds_max_m"]=leaf_world.max(0).tolist()
    return {"wood_vertices":len(wood_mesh.vertices),"leaflets":leaf_mesh.get("leaflets",0),
            "palm_variant":row["seed"]%8}


def _remove_owned(scene,collection):
    for obj in list(collection.all_objects):
        if obj.get("component_id","").startswith(PREFIX):
            bpy.data.objects.remove(obj,do_unlink=True)
    if collection.users:
        scene.collection.children.unlink(collection)
    if not collection.users:
        bpy.data.collections.remove(collection)


def _create(scene,rows,site):
    collection=bpy.data.collections.new(COLLECTION)
    scene.collection.children.link(collection)
    collection["geometry_revision"]=REVISION
    library=Libraries()
    details={}
    try:
        for idx,row in enumerate(rows):
            obj=root_object(collection,row)
            build=place_palm if row["habit"]=="palm" else place_broadleaf
            details[row["id"]]=build(collection,obj,row,library,site)
            if (idx+1)%20==0:
                print("R16 trees placed",idx+1,flush=True)
    except Exception:
        _remove_owned(scene,collection)
        raise
    return collection,details


def _object_ids(scene):
    return {obj.get("component_id"):obj for obj in scene.objects if obj.get("component_id")}


def _apply_old_visibility(scene,rows):
    objects=_object_ids(scene)
    suppressed={row["id"] for row in rows}
    for obj in scene.objects:
        identifier=obj.get("component_id","")
        if obj.get("r16_tree_hidden_by")==REVISION and not any(
            identifier==key or identifier.startswith(key+"/") for key in suppressed
        ):
            obj.hide_render,obj.hide_viewport=json.loads(obj["r16_tree_prior_visibility"])
            del obj["r16_tree_prior_visibility"]
            del obj["r16_tree_hidden_by"]
    repairs=[]
    for row in rows:
        root=objects.get(row["id"])
        if root is None:
            continue
        count=0
        for obj in [root,*root.children_recursive]:
            if not obj.get("component_id","").startswith(row["id"]):
                continue
            if not obj.get("r16_tree_hidden_by"):
                obj["r16_tree_prior_visibility"]=json.dumps([obj.hide_render,obj.hide_viewport])
            obj.hide_render=True
            obj.hide_viewport=True
            obj["r16_tree_hidden_by"]=REVISION
            count+=1
        repairs.append({"id":row["id"],"parts_hidden":count,"reason":row["reason"]})
    return repairs


def _legacy_support(scene,site,plan,current,adjust=False):
    objects=_object_ids(scene)
    results=[]
    for row in plan["retained_trees"]:
        ident=row["id"]
        root=objects.get(ident)
        wood=objects.get(ident+"/WOOD")
        if (root is None or wood is None or wood.type!="MESH" or not len(wood.data.vertices)
                or root.hide_render or wood.hide_render):
            continue
        x,y,z=map(float,root.matrix_world.translation)
        point=current.ray_cast((x,y,48.),(0,0,-1),75.)[0]
        if point is None:
            continue
        road_distance=float(site.clearance.distance("walk",[(x,y)])[0])
        root_limit=float(site.clearance.distance("root",[(x,y)])[0])
        old_z=float(row.get("legacy_original_root_z_m",row["root_xyz_m"][2]))
        starting_z=z
        minimum_wood_z=float(_world_mesh(wood)[:,2].min())
        old_delta=minimum_wood_z-float(point.z)
        action="current_wood_supported"
        if old_delta>FOOT_TOL:
            action="unresolved_foot_clearance"
            if adjust and min(road_distance,root_limit)>=max(.60,row["root_exclusion_radius_m"]*.60):
                # Lower a genuinely suspended stem while preserving its inherited horizontal location.
                target_z=min(float(point.z),z-old_delta-.065)
                transform=root.matrix_world.copy()
                transform.translation.z=target_z
                root.matrix_world=transform
                root["r16_tree_prior_root_z_m"]=starting_z
                root["r16_tree_ground_adjustment_m"]=target_z-starting_z
                for view_layer in scene.view_layers:
                    view_layer.update()
                z=float(root.matrix_world.translation.z)
                minimum_wood_z=float(_world_mesh(wood)[:,2].min())
                action="reseated_in_r16" if minimum_wood_z-float(point.z)<=FOOT_TOL else "unresolved_foot_clearance"
        results.append({"id":ident,"xy_m":[x,y],"original_root_z_m":round(old_z,6),
                        "root_z_before_apply_m":round(starting_z,6),"root_z_after_apply_m":round(z,6),
                        "current_support_z_m":round(float(point.z),6),"lowest_wood_z_m":round(minimum_wood_z,6),
                        "lowest_wood_minus_support_m":round(minimum_wood_z-float(point.z),6),
                        "nearest_active_pavement_m_grid":round(road_distance,3),
                        "action":action,"moved_in_earlier_grade_pass":abs(starting_z-old_z)>.025})
    return {"checked_instances":len(results),"rows":results,
            "reseated_now":sum(r["action"]=="reseated_in_r16" for r in results),
            "unsupported":sum(r["action"]=="unresolved_foot_clearance" for r in results)}


def reconcile_legacy(scene,adjust=True):
    """Check or seat inherited trunks against the current scene, preserving their XY."""
    plan=read(PLACEMENT)
    site=Site()
    return _legacy_support(scene,site,plan,_support_bvh(scene,site.support.keys),adjust=adjust)


def _verify_inputs(plan):
    for key,path in (("source_support_archive_sha256",SUPPORT),("root_guard_sha256",GUARD),("survey_sha256",SURVEY),
                     ("clearance_archive_sha256",CLEARANCE)):
        if plan[key]!=digest(path):
            raise RuntimeError(f"{path.name} 已更新，需用 plan_canopy16.py 刷新树根与冠幅。")


def apply(scene):
    """Attach the planned tree meshes and local visibility overrides. Return a JSON-safe receipt."""
    plan=read(PLACEMENT)
    _verify_inputs(plan)
    expected={r["id"] for r in plan["trees"]}
    collection=scene.collection.children.get(COLLECTION)
    if collection is not None:
        present={o.get("component_id") for o in collection.objects if o.type=="EMPTY"}
        complete=present==expected and all(o.children for o in collection.objects if o.type=="EMPTY")
        if complete and scene.get(RECEIPT):
            receipt=json.loads(scene[RECEIPT])
            if receipt.get("placement_sha256")==digest(PLACEMENT):
                return {**receipt,"applied_now":False,"legacy_support":reconcile_legacy(scene)}
        if not all(o.get("component_id","").startswith(PREFIX) for o in collection.all_objects):
            raise ValueError("乔木集合内有其他装配的对象，不能刷新。")
        _remove_owned(scene,collection)
    site=Site()
    _,details=_create(scene,plan["trees"],site)
    overrides=_apply_old_visibility(scene,plan["suppressed_legacy_trees"])
    for view_layer in scene.view_layers:
        view_layer.update()
    legacy_support=_legacy_support(scene,site,plan,_support_bvh(scene,site.support.keys),adjust=True)
    receipt={"geometry_revision":REVISION,"placement_sha256":digest(PLACEMENT),"tree_count":len(details),
             "tree_counts_by_habit":plan["counts_by_habit"],"retained_legacy_count":len(plan["retained_trees"]),
             "legacy_visibility_overrides":overrides,"legacy_support":legacy_support,
             "mesh_details":details,"applied_now":True}
    scene[RECEIPT]=json.dumps(receipt,ensure_ascii=False)
    return receipt


def _world_mesh(obj):
    coords=point_array(obj.data).astype(np.float64)
    matrix=np.asarray(obj.matrix_world)
    return coords@matrix[:3,:3].T+matrix[:3,3]


def _support_objects(scene,keys):
    accepted=set(keys)
    for obj in scene.objects:
        if obj.type!="MESH" or obj.hide_render:
            continue
        key=obj.get("component_id") or obj.name
        if key in accepted or key.startswith(("R16/WALK/","R16/WEST/SHOULDER")):
            yield obj


def _support_bvh(scene,keys):
    coords=[]
    faces=[]
    offset=0
    for obj in _support_objects(scene,keys):
        mesh=obj.data
        obj_coords=_world_mesh(obj)
        mesh.calc_loop_triangles()
        indices=np.empty(len(mesh.loop_triangles)*3,dtype=np.int32)
        mesh.loop_triangles.foreach_get("vertices",indices)
        tri=indices.reshape(-1,3)
        lower=mesh.attributes.get("r16_room_subgrade")
        if lower is not None:
            i=np.empty(len(mesh.loop_triangles),dtype=np.int32)
            mesh.loop_triangles.foreach_get("polygon_index",i)
            values=np.empty(len(lower.data),dtype=np.int32)
            lower.data.foreach_get("value",values)
            tri=tri[values[i]==0]
        local=obj_coords[tri]
        candidate=(local[:,:,0].max(1)>-58)&(local[:,:,0].min(1)<169)&(local[:,:,1].max(1)>314)&(local[:,:,1].min(1)<520)
        if not candidate.any():
            continue
        selected,inverse=np.unique(tri[candidate].ravel(),return_inverse=True)
        coords.append(obj_coords[selected])
        faces.append(inverse.reshape(-1,3)+offset)
        offset+=len(selected)
    if not faces:
        raise ValueError("当前保存件没有乔木可核的地表几何。")
    return BVHTree.FromPolygons(np.concatenate(coords).tolist(),np.concatenate(faces).tolist(),all_triangles=True)


def _actual_leaf_bounds(obj):
    if len(obj.modifiers)==0:
        xyz=_world_mesh(obj)
        return xyz.min(0),xyz.max(0),len(obj.data.polygons)
    group=obj.modifiers[0].node_group
    bank=make_bank(group)
    n=len(obj.data.vertices)
    variants=np.empty(n,dtype=np.int32)
    scales=np.empty(3*n,dtype=np.float32)
    angles=np.empty(3*n,dtype=np.float32)
    obj.data.attributes["shoot_variant"].data.foreach_get("value",variants)
    obj.data.attributes["shoot_scale"].data.foreach_get("vector",scales)
    obj.data.attributes["shoot_angles"].data.foreach_get("vector",angles)
    points=point_array(obj.data)
    local=np.concatenate([(bank.extents[k]*s)@np.asarray(Euler(a).to_matrix()).T+p
                          for p,k,s,a in zip(points,variants,scales.reshape(-1,3),angles.reshape(-1,3),strict=True)])
    matrix=np.asarray(obj.matrix_world)
    xyz=local@matrix[:3,:3].T+matrix[:3,3]
    ready=sum(len(o.data.polygons)>0 for o in bank_children(group))
    return xyz.min(0),xyz.max(0),ready


def _review(scene,plan):
    objects=_object_ids(scene)
    site=Site()
    current=_support_bvh(scene,site.support.keys)
    results=[]
    issues=[]
    for row in plan["trees"]:
        identifier=row["id"]
        root=objects.get(identifier)
        wood=objects.get(identifier+"/WOOD")
        leaf_ids=("/FRONDS",) if row["habit"]=="palm" else ("/LEAF-SHOOTS","/CROWN")
        leaves=[objects.get(identifier+label) for label in leaf_ids]
        if root is None or wood is None or any(o is None for o in leaves):
            issues.append([identifier,"组件缺失"])
            continue
        if any(o.parent!=root or o.hide_render for o in [wood,*leaves]) or root.hide_render:
            issues.append([identifier,"根脚、枝干和冠层未挂在同一可见树下"])
            continue
        xyz=np.asarray(root.matrix_world.translation)
        offset=float(np.linalg.norm(xyz-np.asarray(row["root_xyz_m"])))
        hit=current.ray_cast((float(xyz[0]),float(xyz[1]),48.),(0,0,-1),75.)[0]
        ground_error=None if hit is None else float(xyz[2]-hit.z)
        verts=_world_mesh(wood)
        root_dist=float(site.clearance.distance("root",[xyz[:2]])[0])
        q=verts[(verts[:,2]-xyz[2])<2.20]
        hits=int(np.count_nonzero(site.clearance.distance("root",q[:,:2])<=0.))
        actual_leaves=[_actual_leaf_bounds(o) for o in leaves]
        floor_overlap=float(xyz[2]-verts[:,2].min())
        if offset>.009 or ground_error is None or abs(ground_error)>FOOT_TOL or not (.024<=floor_overlap<=.75):
            issues.append([identifier,"实际保存根脚未贴合表面",offset,ground_error,floor_overlap])
        if hits or root_dist<=.45:
            issues.append([identifier,"低位实体枝干进入保留域",hits,root_dist])
        if any(a[2]<=0 for a in actual_leaves):
            issues.append([identifier,"冠层未引用可编辑实体"])
        if not len(wood.data.polygons):
            issues.append([identifier,"树干无面"])
        results.append({"id":identifier,"root_xyz_m":xyz.tolist(),"root_delta_m":offset,
                        "crown_response":root.get("r16_crown_response"),"branch_lift_m":root.get("r16_lower_crown_lift_m"),
                        "display_support_delta_m":ground_error,"trunk_sink_m":floor_overlap,
                        "root_keepout_distance_m":root_dist,"low_wood_points_in_keepout":hits,
                        "actual_crown_bounds_min_m":np.asarray([v[0] for v in actual_leaves]).min(0).tolist(),
                        "actual_crown_bounds_max_m":np.asarray([v[1] for v in actual_leaves]).max(0).tolist(),
                        "actual_wood_faces":len(wood.data.polygons)})
    for old in plan["suppressed_legacy_trees"]:
        root=objects.get(old["id"])
        if root is not None and any(not o.hide_render or not o.hide_viewport for o in [root,*root.children_recursive]
                                    if o.get("component_id","").startswith(old["id"])):
            issues.append([old["id"],"既有乔木未从更新后的实体道路退出"])
    legacy=_legacy_support(scene,site,plan,current)
    for item in legacy["rows"]:
        if item["action"]=="unresolved_foot_clearance":
            issues.append([item["id"],"继承树干最低点仍高于保存地表",item["lowest_wood_minus_support_m"]])
    return {"status":"passed" if not issues else "failed","passed":not issues,"tree_count":len(results),
            "geometry_revision":REVISION,"issues":issues,"planned_count":len(plan["trees"]),
            "feet_checked":sum(r["display_support_delta_m"] is not None for r in results),
            "tree_counts_by_habit":plan["counts_by_habit"],"trees":results,"legacy_support":legacy}


def review(scene):
    """Read the editable trunks, leaf instances and supporting geometry from the active saved scene."""
    return _review(scene,read(PLACEMENT))
