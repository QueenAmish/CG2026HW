"""Trim image-implied bases and fit generated relief to the separately built hip ridge."""
from pathlib import Path
import hashlib
import json
import math

import bmesh
import bpy
from mathutils import Vector, geometry
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent
FILES={
    "rider":("领兽_校报实拍.glb","467dbcd3737db6af633297bbd99802ac75408fa29277a511827c133f7f7d6bc6"),
    "terminal":("尾兽_物理学院实拍.glb","5b53f777ad07b32416d4f99cd66e807ba25c9f2eba57f34164db531b271bbb92"),
}


def use_geometry(kind, height):
    name,sha=FILES[kind]
    src=ROOT/"Tripo原始"/name
    if hashlib.sha256(src.read_bytes()).hexdigest()!=sha:
        raise ValueError(f"Original Tripo artifact changed {src.name}")
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(src))
    bpy.context.view_layer.update()
    created=[o for o in bpy.data.objects if o not in before]
    meshes=[o for o in created if o.type=="MESH"]
    if len(meshes)!=1:
        raise ValueError(f"Expected one original monument mesh in {src}")
    obj=meshes[0]
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    original_counts=(len(bm.verts),len(bm.faces))
    # Remove the slanted photocrop attachment below the modelled bird or beast.
    offset,slope=(.19,.36) if kind=="rider" else (.072,.116)
    geom=list(bm.verts)+list(bm.edges)+list(bm.faces)
    bmesh.ops.bisect_plane(
        bm,geom=geom,dist=.000041,plane_co=(0,0,offset),
        plane_no=(0,-slope,1),clear_inner=True)
    if kind=="terminal":
        bm=symmetric_relief(bm)
        for v in bm.verts:
            # Rear is image-inferred. Round the flat image closure without changing the front jaw.
            x,y,z=v.co
            underside=max(0.,min(1.,(z-.14)/.21))
            t=max(0.,min(1.,(y-.243)/.160))
            center=max(0.,1-(x/.337)**2)
            band=1.+.1*(1-z)
            ridge=math.cos(28.*x+6.*z+4.*math.sin(z*math.pi))
            v.co.y+=(.126*center*center+.016*(.5+.5*ridge)*center)*t*t*underside*band
    boundaries=[e for e in bm.edges if e.is_boundary]
    if boundaries:
        bmesh.ops.holes_fill(bm,edges=boundaries,sides=0)
    # The centerline cut can leave a triangulation sliver from closing an already shared edge.
    bad_faces={f for e in bm.edges if len(e.link_faces)>2 for f in e.link_faces
               if f.calc_area()<1.e-6 and sum(len(q.link_faces)==1 for q in f.edges)>=2}
    if bad_faces:
        bmesh.ops.delete(bm,geom=list(bad_faces),context="FACES_ONLY")
        loose=[e for e in bm.edges if not e.link_faces]
        if loose:
            bmesh.ops.delete(bm,geom=loose,context="EDGES")
    if any(len(edge.link_faces)!=2 for edge in bm.edges):
        raise ValueError(f"Photo replacement solid has an open or overlaid edge: {kind}")
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    zmin=min(v.co.z for v in bm.verts)
    zmax=max(v.co.z for v in bm.verts)
    lower=[v.co.y for v in bm.verts if v.co.z<zmin+.053]
    root_y=(min(lower)+max(lower))/2
    if kind=="rider":
        root_y*=.55
    scale=height/(zmax-zmin)
    xscale=.96 if kind=="rider" else .90
    yscale=.90 if kind=="rider" else .63
    intercept=(offset+slope*root_y-zmin)*scale
    along_slope=-slope/xscale
    for v in bm.verts:
        x,y,z=v.co
        v.co=Vector(((root_y-y)*scale*xscale,x*scale*yscale,(z-zmin)*scale))
    for f in bm.faces:
        f.smooth=len(f.verts)==3
    final_counts=(len(bm.verts),len(bm.faces))
    mesh=bpy.data.meshes.new(f"571 {kind} high resolution generated detail")
    bm.to_mesh(mesh)
    bm.free()
    for o in created:
        raw=o.data if o.type=="MESH" else None
        bpy.data.objects.remove(o,do_unlink=True)
        if raw is not None and raw.users==0:
            bpy.data.meshes.remove(raw)
    mesh.update()
    return mesh,{"initial_counts":original_counts,"final_counts":final_counts,
                 "canonical_axes":"+X outwards, +Z vertical","source_sha256":sha,"cropped_pedestal_parameters":[offset,slope],
                 "raw_cap_intercept_m":intercept,"raw_cap_slope":along_slope}


def symmetric_relief(bm):
    # The published reference shows the positive X side. Its jaw teeth and fin extend
    # cleanly into depth. The duplicated obverse is explicitly a reconstructed back.
    bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                          dist=.000058,plane_co=(0,0,0),plane_no=(1,0,0),clear_inner=True)
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    a=[v.co.copy() for v in bm.verts]
    faces=[tuple(v.index for v in f.verts) for f in bm.faces]
    flip={}
    for n,p in enumerate(a[:]):
        if abs(p.x)<.000083:
            p.x=0.
            flip[n]=n
        else:
            flip[n]=len(a)
            a.append(Vector((-p.x,p.y,p.z)))
    ff=faces+[
        tuple(flip[k] for k in reversed(f)) for f in faces if any(flip[k]!=k for k in f)]
    bm.free()
    temp=bpy.data.meshes.new("Symmetry repair transfer")
    temp.from_pydata(a,[],ff)
    temp.update()
    fixed=bmesh.new()
    fixed.from_mesh(temp)
    bmesh.ops.remove_doubles(fixed,verts=list(fixed.verts),dist=.000059)
    bpy.data.meshes.remove(temp)
    return fixed



def clamp(x,lo,hi):
    return min(hi,max(lo,x))


def tree(objs):
    vertices,faces=[],[]
    for o in objs:
        n=len(vertices)
        vertices.extend(o.matrix_world @ x.co for x in o.data.vertices)
        faces.extend(tuple(n+i for i in f.vertices) for f in o.data.polygons)
    return BVHTree.FromPolygons(vertices,faces)


def support_fit(b,layout):
    """Preserve the ridge itself and only fit a thin ceramic shoe beneath the edited mesh."""
    fit=[]
    artifacts={}
    for kind,h in (("rider",.425),("terminal",.716)):
        artifacts[kind]=use_geometry(kind,h)
    bpy.context.view_layer.update()
    for row in layout:
        key=row["slot_id"]
        kind=key.rsplit("-",1)[1]
        template,notes=artifacts[kind]
        anchor=Vector(row["position_world_xyz_m"])
        theta=math.radians(row["yaw_world_deg"])
        u=Vector((math.cos(theta),math.sin(theta),0.))
        v=Vector((-u.y,u.x,0.))
        g=tree([b.mesh[key.rsplit("-",1)[0]+"-hip"],b.mesh["roof-closed-shell"]])

        def ridge_z(x,y):
            w=anchor+u*x+v*y
            hit=g.ray_cast(Vector((w.x,w.y,42.)),Vector((0,0,-1)),27.)[0]
            if hit is None:
                # An overhanging ceramic shoe is still supported along the actual ridge axis.
                w=anchor+u*x
                hit=g.ray_cast(Vector((w.x,w.y,42.)),Vector((0,0,-1)),27.)[0]
            if hit is None:
                raise ValueError(f"No solid ridge support for shape {key}")
            return hit.z

        bg=notes["raw_cap_intercept_m"]
        original=notes["raw_cap_slope"]
        aim_slope=(ridge_z(.075,0)-ridge_z(-.075,0))/.15
        aim_slope=clamp(aim_slope,-.63,.63)
        decorated=template.copy()
        decorated.materials.clear()
        decorated.materials.append(b.mats["roof_trim"])
        sources=["ZS-03","ZS-04","ZS-32" if kind=="rider" else "ZS-33"]
        foot=[Vector((w.co.x,w.co.y)) for w in decorated.vertices if abs(w.co.z-bg-original*w.co.x)<.0012]
        if len(foot)<7:
            raise ValueError(f"Could not identify the trimmed base ring for {key}")
        ring=[foot[idx] for idx in geometry.convex_hull_2d(foot)]
        area=sum(a.x*c.y-a.y*c.x for a,c in zip(ring,ring[1:]+ring[:1]))
        if area<0:
            ring.reverse()
        for vr in decorated.vertices:
            x,y,z=vr.co
            h_above=z-bg-original*x
            w=clamp(1.-h_above/(.33*row["reference_height_m"]),0,1)
            vr.co.z+=(aim_slope-original)*x*w*w
        adjust=max(ridge_z(p.x,p.y)-(bg+aim_slope*p.x) for p in ring)+.010
        obj=b.mesh[key]
        old_mesh=obj.data
        obj.data=decorated
        obj.location=(anchor.x,anchor.y,adjust)
        obj.rotation_euler.z=theta
        obj["source_ids_json"]=json.dumps(sources,ensure_ascii=False)
        obj["visible_side_origin"]="Edited Tripo from an actual photographed 571 hip ridge specimen"
        obj["unseen_surfaces"]="Reconstruction for display with an inferred plain/fluted rear"
        if old_mesh.users==0:
            bpy.data.meshes.remove(old_mesh)

        live_top=[(p.x,p.y,bg+aim_slope*p.x+.004) for p in ring]
        seat_width=.52 if kind=="terminal" else .65
        live_under=[]
        for p,(_,__,h) in zip(ring,live_top):
            x,y=.97*p.x,seat_width*p.y
            live_under.append((x,y,min(h-.018,ridge_z(x,y)-adjust-.013)))
        n=len(ring)
        faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
        faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
        insert=bpy.data.meshes.new(key+" structural shoe")
        insert.from_pydata(live_under+live_top,[],faces)
        insert.update()
        insert.materials.append(b.mats["roof_edge"])
        shoe=bpy.data.objects.new("戗脊雕件的实体陶座 "+key,insert)
        shoe.location=obj.location
        shoe.rotation_euler.z=theta
        b.groups["Roof"].objects.link(shoe)
        b.mesh[key+"-ceramic-shoe"]=shoe
        b.tags(shoe,key+"-ceramic-shoe","roof_ornament","inferred",sources,"Roof","L4","obstacle")
        change=adjust-anchor.z
        aperture=max(a[2]-d[2] for a,d in zip(live_top,live_under))
        if abs(change)>.19 or aperture>.335:
            raise ValueError((key,"Generated sculpture would overrun its historic ridge position",change,aperture))
        fit.append({"slot_id":key,"shoe_id":key+"-ceramic-shoe","preliminary_anchor_world_m":list(anchor),
                    "fitted_base_origin_world_m":list(obj.location),"yaw_world_deg":row["yaw_world_deg"],
                    "trimmed_seat_top_local_m":live_top,"seat_upper_intersection_m":.004,
                    "location_delta_z_m":change,"cut_slope":aim_slope,"thickest_shoe_display_m":aperture,
                    "source_ids":sources,"property":"photo_supported_inferred_mesh",
                    "model_counts":notes})
    for template,_ in artifacts.values():
        if template.users==0:
            bpy.data.meshes.remove(template)
    return fit

