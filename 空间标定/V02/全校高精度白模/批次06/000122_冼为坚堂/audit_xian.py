"""Reopen the exact saved 260 model and independently inspect the visible critical fits."""

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"共享"))
from check_model import make_tree,point_z_error


def test():
    p=json.loads((HERE/"平面高程与构件.json").read_text(encoding="utf-8"))
    bpy.ops.wm.open_mainfile(filepath=str(HERE/"model.blend"),load_ui=False)
    bpy.context.view_layer.update()
    dp=bpy.context.evaluated_depsgraph_get()
    objects={o["component_id"]:o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"}
    def tree(matcher):
        return make_tree([o for n,o in objects.items() if matcher(n)],dp)

    def need(ok,message):
        if not ok:
            raise ValueError(message)

    def z_ray(tree,xy,high=90):
        q=tree.ray_cast(Vector((xy[0],xy[1],high)),Vector((0,0,-1)),120)[0]
        return None if q is None else q.z

    support=tree(lambda name:name.startswith("structural.slab") or "raked_seating_and_aisles" in name)
    sources=Counter()
    base_errors=[]
    zs=defaultdict(list)
    for name,ob in objects.items():
        m=re.fullmatch(r"room\.(LECTURE|111|112|117|L3-CONFERENCE)\.seat\.(\d{3})/metal",name)
        if not m:
            continue
        key,seat=m.groups()
        points=[ob.matrix_world@q.co for q in ob.data.vertices]
        minimum=min(q.z for q in points)
        zs[key].append(minimum)
        low=[q for q in points if abs(q.z-minimum)<.0035]
        interval=max(1,len(low)//6)
        for v in sorted(low,key=lambda x:(x.x,x.y))[::interval]:
            e=point_z_error(support,v)
            need(e is not None and e<.015,(key,seat,e))
            base_errors.append(e)
        sources[key]+=1
    expected={"LECTURE":210,"111":50,"112":30,"117":60,"L3-CONFERENCE":60}
    need(dict(sources)==expected,dict(sources))
    need(len(set(round(q,3) for q in zs["LECTURE"]))==15,"lecture raked seating tiers lost")

    origin=Vector(p["local_origin_v01_m"])
    east,north=map(Vector,p["world_axes_matrix"])
    n=Vector((*north,0.))
    def xyz(x,y,z):
        xy=origin+x*east+y*north
        return Vector((*xy,z))

    slots=tree(lambda n:n.startswith("facade.south.open_breeze_block/"))
    hit=[]
    for x,z in p["breeze_slots_local_x_z"]:
        clear=slots.ray_cast(xyz(x,-6.98,z),n,1.34)[0]
        need(clear is None,("blocked actual aperture",x,z))
        unit=slots.ray_cast(xyz(x,-6.98,z-.097),n,1.34)[0]
        need(unit is not None,("sill missing below aperture",x,z))
        hit.append(x)
    marquee=tree(lambda n:n.startswith("facade.south.entry_rounded_marquee"))
    right=tree(lambda n:n.startswith("facade.south.return_wall_under_marquee"))
    contacts=[]
    for y in (-11.36,-10.94,-10.1,-9.5,-8.71,-7.46,-6.56):
        xy=xyz(-8.172,y,0)
        lower=marquee.ray_cast(Vector((xy.x,xy.y,19.0)),Vector((0,0,1)),3)[0]
        top=z_ray(right,xy,20.30)
        need(lower is not None and top is not None and .092<top-lower.z<.246,("marquee bearing",y,top,lower))
        contacts.append(top-lower.z)
    wall_base=tree(lambda n:n=="gallery.yang.pacific_relief/stone")
    gallery_touches=[]
    for x in (-20.91,-19.64,-18.35,-17.11,-15.81):
        anchor=xyz(x,-1.53,16.86)
        surface=wall_base.ray_cast(anchor+Vector((0,0,-.114)),Vector((0,0,1)),.19)[0]
        need(surface is not None and abs(surface.z-anchor.z)<.004,("gallery floor trim",anchor,surface))
        gallery_touches.append(abs(surface.z-anchor.z))

    outside=[o for o in bpy.data.collections["Review_Reference"].all_objects if o.get("component_id")=="context.native_outer/terrain"]
    ref=make_tree(outside,dp)
    grade=tree(lambda n:n=="site.transition_surface/terrain")
    outline=[Vector(q) for q in p["site"]["patch_xy_world"]]
    c=sum(outline[:-1],Vector((0,0)))/len(outline[:-1])
    seams=[]
    for a,b in zip(outline,outline[1:]):
        for i in range(1,23):
            q=a.lerp(b,i/23)
            u=(c-q).normalized()
            survey=z_ray(ref,q-u*.023)
            white=z_ray(grade,q+u*.023)
            if white is None:
                white=z_ray(ref,q+u*.023)
            need(survey is not None and white is not None and abs(white-survey)<.035,("grade seam",q,survey,white))
            seams.append(abs(white-survey))
    art=objects["gallery.yang.actual_campus_bust/sculpture"]
    plinth=tree(lambda n:n.startswith("gallery.yang.stone_plinth/"))
    mesh=[art.matrix_world@v.co for v in art.data.vertices]
    floor=min(x.z for x in mesh)
    feet=[v for v in mesh if abs(v.z-floor)<.0012]
    deltas=[]
    for v in feet:
        attach=z_ray(plinth,v,floor+.039)
        need(attach is not None and abs(attach-v.z)<.009,("kept mount missing",v,attach))
        deltas.append(abs(attach-v.z))
    bm=bmesh.new()
    bm.from_mesh(art.data)
    broken=sum(not e.is_manifold for e in bm.edges)
    bm.free()
    need(broken==0,"sculpture boundary opened")
    verdict={"passed":True,"total_audited_seats":sum(sources.values()),"actual_mesh_seats_by_room":dict(sources),
             "actual_seat_floor_support_tests":len(base_errors),"maximum_seat_coupling_error_m":max(base_errors),
             "raked_back_to_front_difference_m":max(zs["LECTURE"])-min(zs["LECTURE"]),
             "true_breeze_block_apertures_passed":len(hit),"marquee_bearing_points":contacts,
             "gallery_wall_floor_checks":len(gallery_touches),"max_gallery_wall_floor_discrepancy_m":max(gallery_touches),
             "terrain_transition_pairs":len(seams),"largest_transition_across_46mm_m":max(seams),
             "figure_actual_polygon_count":len(art.data.polygons),
             "figure_edges_nonmanifold":broken,"independent_figure_mount_points":len(deltas),
             "max_figure_mount_discrepancy_m":max(deltas)}
    (HERE/"冼为坚堂专项保存回读.json").write_text(json.dumps(verdict,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(verdict,ensure_ascii=False))


if __name__=="__main__":
    test()
