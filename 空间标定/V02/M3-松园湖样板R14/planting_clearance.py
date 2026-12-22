"""Remove individual blades encroaching on newly recovered road and stair footprints."""
import hashlib
import json

import bpy
from mathutils import Euler
from mathutils.bvhtree import BVHTree
import numpy as np

from site_support import material_indices, triangles, world_vertices
from turf_detail_r14 import point_attribute

ATTRIBUTE_TYPES={
    "FLOAT":(np.float32,"value",1), "INT":(np.int32,"value",1), "BOOLEAN":(bool,"value",1),
    "FLOAT_VECTOR":(np.float32,"vector",3), "FLOAT_COLOR":(np.float32,"color",4),
}


class Footprints:
    def __init__(self, scene):
        chunks=[]
        bounds=[]
        for ob in scene.objects:
            if ob.type!="MESH" or ob.hide_render:
                continue
            road=ob.data.attributes.get("r14_road_zone")
            approach=str(ob.get("component_id","")).startswith("R14/APPROACH/")
            if not road and not approach:
                continue
            cells=triangles(ob)
            if road:
                codes=material_indices(ob,road.data)
                for zone in set(codes)-{0}:
                    xy=world_vertices(ob)[cells[codes==zone],:2]
                    if len(xy):
                        chunks.append(xy)
                        bounds.append(box(xy))
            else:
                xy=world_vertices(ob)[cells,:2]
                chunks.append(xy)
                bounds.append(box(xy))
        if not chunks:
            raise ValueError("No R14 hard surface for the vegetation exclusion")
        xy=np.vstack(chunks)
        area=(xy[:,1,0]-xy[:,0,0])*(xy[:,2,1]-xy[:,0,1])-(xy[:,1,1]-xy[:,0,1])*(xy[:,2,0]-xy[:,0,0])
        xy=xy[abs(area)>1.e-9]
        verts=np.column_stack((xy.reshape(-1,2),np.zeros(3*len(xy))))
        faces=np.arange(len(verts),dtype=np.int32).reshape(-1,3)
        self.hard=BVHTree.FromPolygons(verts.tolist(),faces.tolist(),all_triangles=True)
        self.roots=[]
        for row in json.loads(scene["r14_vegetation_receipt"])["older_tree_adjustments"]:
            if advisory:=row.get("grass_advisory"):
                x,y=advisory["xy_m"]
                radius=advisory["small_root_margin_radius_m"]
                self.roots.append((x,y,radius))
                bounds.append((x-radius,y-radius,x+radius,y+radius))
        self.bounds=bounds
        self.tris=len(faces)

    def near(self, points, margin):
        test=np.zeros(len(points),bool)
        for x0,y0,x1,y1 in self.bounds:
            test|=((points[:,0]>=x0-margin)&(points[:,0]<=x1+margin)&
                   (points[:,1]>=y0-margin)&(points[:,1]<=y1+margin))
        return test

    def covered(self,x,y,buffer=0.):
        if any((x-cx)**2+(y-cy)**2<=(r+buffer)**2 for cx,cy,r in self.roots):
            return True
        if self.hard.ray_cast((float(x),float(y),1.),(0.,0.,-1.),2.)[0] is not None:
            return True
        if buffer:
            near=self.hard.find_nearest((float(x),float(y),0.),buffer)[0]
            return near is not None
        return False


def box(xy):
    p=xy.reshape(-1,2)
    return (*p.min(axis=0),*p.max(axis=0))


def positions(mesh):
    value=np.empty(len(mesh.vertices)*3,np.float32)
    mesh.vertices.foreach_get("co",value)
    return value.reshape(-1,3)


def subset_points(obj,keep,variants=None):
    src=obj.data
    if len(src.polygons):
        raise ValueError("Expected an instancer made of points")
    target=bpy.data.meshes.new(src.name+" · R14")
    xyz=np.ascontiguousarray(positions(src)[keep])
    target.vertices.add(len(xyz))
    target.vertices.foreach_set("co",xyz.ravel())
    for attr in src.attributes:
        if attr.is_internal or attr.name=="position" or attr.domain!="POINT":
            continue
        spec=ATTRIBUTE_TYPES.get(attr.data_type)
        if spec is None:
            raise ValueError(f"Point attribute {attr.name} has unsupported type {attr.data_type}")
        dtype,channel,width=spec
        values=variants if attr.name=="patch_index" and variants is not None else point_attribute(
            src,attr.name,dtype,channel,width)
        dest=target.attributes.new(attr.name,attr.data_type,"POINT")
        dest.data.foreach_set(channel,np.ascontiguousarray(values[keep]).ravel())
    for key in src.keys():
        target[key]=src[key]
    target.update()
    obj.data=target


def prototype_data(proto):
    mesh=proto.data
    width=int(mesh["blades"])
    verts=positions(mesh).reshape(width,4,3,3)
    slots=np.empty(len(mesh.polygons),np.int32)
    mesh.polygons.foreach_get("material_index",slots)
    colours=point_attribute(mesh,"blade_colour",np.float32,"value").reshape(width,12)
    return verts,colours,slots[:width*9:9]


def make_prototype(source,geom,keep,index,name):
    vert,tone,slots=geom
    vertices=vert[keep].reshape(-1,3)
    count=len(vertices)//12
    faces=[]
    pat=tuple((a*3+b,a*3+(b+1)%3,(a+1)*3+(b+1)%3,(a+1)*3+b) for a in range(3) for b in range(3))
    for j in range(count):
        n=j*12
        faces.extend(tuple(n+k for k in face) for face in pat+((2,1,0),(9,10,11)))
    data=bpy.data.meshes.new(name)
    data.from_pydata(vertices.tolist(),[],faces)
    for material in source.data.materials:
        data.materials.append(material)
    data.polygons.foreach_set("material_index",np.repeat(slots[keep],11))
    c=data.attributes.new("blade_colour","FLOAT","POINT")
    c.data.foreach_set("value",np.ascontiguousarray(tone[keep]).ravel())
    data["blades"]=count
    data["support_m"]=source.data["support_m"]
    data["r14_cut_grass_by_hardscape"]=True
    data.update()
    if data.validate(verbose=False):
        raise RuntimeError(f"Broken R14 clipped grass {name}")
    proto=bpy.data.objects.new(name,data)
    proto["variant_number"]=index
    return proto


def trim_grass(obj,footprints):
    m=obj.data
    base=next(n for n in obj.modifiers[0].node_group.nodes if n.type=="COLLECTION_INFO").inputs["Collection"].default_value
    xyz=positions(m)
    index=point_attribute(m,"patch_index",np.int32,"value")
    rpy=point_attribute(m,"patch_rpy",np.float32,"vector",3)
    scale=point_attribute(m,"patch_scale",np.float32,"vector",3)
    original=sorted(base.objects,key=lambda p:p["variant_number"])
    geometry=[prototype_data(o) for o in original]
    keep_pts=np.ones(len(xyz),bool)
    radius=float(original[0].data["support_m"])*.72+.027
    hits=np.flatnonzero(footprints.near(xyz,radius))
    new_index=index.copy()
    cache={}
    removed=0
    trim_count=0
    # The centroids and extrema of the four folded cross-sections are sampled against real faces.
    # An extra 4 mm protects the small LOD widening and the segments between consecutive stations.
    for i in hits:
        variant=int(index[i])
        x,y,_=xyz[i]
        shape=geometry[variant][0]
        if all(footprints.covered(x+vx*radius,y+vy*radius)
               for vx,vy in ((0,0),(1,1),(-1,1),(1,-1),(-1,-1),(-1,0),(1,0),(0,1),(0,-1))):
            removed+=len(shape)
            keep_pts[i]=False
            continue
        rot=np.asarray(Euler(rpy[i].tolist()).to_matrix(),np.float32)
        centre=shape.mean(axis=2)
        roots=(centre*scale[i])@rot.T+xyz[i]
        decision=np.ones(len(shape),bool)
        # A per-blade contact mask keeps the old placement, the shadow and the ends of the leaves.
        for leaf,samples in enumerate(roots):
            if any(footprints.covered(a,b,.004) for a,b,_ in samples):
                decision[leaf]=False
        count=int(decision.sum())
        if count==len(shape):
            continue
        removed+=len(shape)-count
        if not count:
            keep_pts[i]=False
            continue
        trim_count+=1
        signature=(variant,hashlib.sha256(np.packbits(decision).tobytes()).digest())
        if signature not in cache:
            num=len(base.objects)
            name=f"R14 · 草缘修剪 {obj['component_id'].rsplit('/',1)[-1]} {num:04d}"
            dependent=make_prototype(original[variant],geometry[variant],decision,num,name)
            base.objects.link(dependent)
            cache[signature]=num
        new_index[i]=cache[signature]
    subset_points(obj,keep_pts,new_index)
    return {"id":obj["component_id"],"scoped_patches":len(hits),"completely_removed":int(np.count_nonzero(~keep_pts)),
            "partially_trimmed":trim_count,"trimmed_prototypes":len(cache),"excluded_blades":int(removed)}


def trim_understory(scene,footprints):
    result=[]
    for o in scene.objects:
        if o.type!="MESH" or o.hide_render or "r12_instance_count" not in o:
            continue
        points=world_vertices(o)
        keep=np.ones(len(points),bool)
        for idx in np.flatnonzero(footprints.near(points,.22)):
            x,y,_=points[idx]
            keep[idx]=not footprints.covered(x,y,.05)
        if keep.all():
            continue
        subset_points(o,keep)
        o["r12_instance_count"]=int(keep.sum())
        o["r14_road_clearance"]=True
        result.append({"component":o.get("component_id",o.name),"cleared_roots":int(np.count_nonzero(~keep))})
    return result


def apply(scene):
    footprints=Footprints(scene)
    turf=[]
    for o in scene.objects:
        if str(o.get("component_id","")).startswith("R13/TURF/"):
            turf.append(trim_grass(o,footprints))
            print("Turf contact",turf[-1],flush=True)
    under=trim_understory(scene,footprints)
    bpy.context.view_layer.update()
    return {"new_hard_triangles":footprints.tris,"trunk_root_reservations":len(footprints.roots),
            "turf":turf,"understory":under}
