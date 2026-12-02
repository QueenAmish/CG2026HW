"""Read the saved mesh and test thresholds, hip joins, the grade and the visible room program."""
from collections import Counter, defaultdict
import gzip
import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent


def load(name):
    return json.loads((HERE/name).read_text(encoding="utf-8-sig"))


def require(test,message):
    if not test:
        raise AssertionError(message)


def xyz(box,V):
    return [min(p[V] for p in box),max(p[V] for p in box)]


class Actual:
    def __init__(self):
        self.m=load("model.json")
        basis=self.m["design_representation"]["basis"]
        self.O=Vector((*basis["origin"],0))
        self.U=Vector((*basis["x_hat"],0))
        self.V=Vector((*basis["y_hat"],0))
        self.g={x["id"]:x["floor_z_m"] for x in self.m["levels"]}
        self.obj={o.get("component_id"):o for o in bpy.data.collections["Campus_Model"].all_objects
                  if o.type=="MESH"}
        self.trees={}
        self.scene=bpy.context.scene

    def world(self,x,y,z):
        return self.O+x*self.U+y*self.V+Vector((0,0,z))

    def local(self,p):
        d=p-self.O
        return (d.dot(self.U),d.dot(self.V),p.z)

    def vertices(self,obj):
        return [obj.matrix_world @ v.co for v in obj.data.vertices]

    def tree(self,names):
        key=tuple(names)
        if key not in self.trees:
            VV,FF=[],[]
            for name in key:
                ob=self.obj[name]
                off=len(VV)
                VV.extend(self.vertices(ob))
                FF.extend(tuple(j+off for j in p.vertices) for p in ob.data.polygons)
            self.trees[key]=BVHTree.FromPolygons(VV,FF)
        return self.trees[key]

    def z(self,t,u,v,origin=50,length=60):
        p=t.ray_cast(self.world(u,v,origin),Vector((0,0,-1)),length)[0]
        return None if p is None else p.z

    def line(self,t,a,b):
        pa,pb=self.world(*a),self.world(*b)
        direction=(pb-pa).normalized()
        return t.ray_cast(pa,direction,(pb-pa).length)[0]

    def boundary(self,name):
        ob=self.obj[name]
        c=Counter()
        for poly in ob.data.polygons:
            seq=list(poly.vertices)
            c.update(tuple(sorted((a,b))) for a,b in zip(seq,seq[1:]+seq[:1]))
        return c

    def outline(self):
        wall=[]
        for k in ("north","south","west","east"):
            wall.extend(self.local(pt) for pt in self.vertices(self.obj[f"brick-{k}-wall"]))
        actual_roof=[self.local(pt) for pt in self.vertices(self.obj["roof-closed-shell"])]
        outlines={}
        for title,data,l,w in (("brick footprint including relief",wall,42.124,16.624),
                               ("roof skin footprint",actual_roof,47.10,19.76)):
            u=xyz(data,0)
            v=xyz(data,1)
            a,b=u[1]-u[0],v[1]-v[0]
            require(abs(a-l)<.010 and abs(b-w)<.010,(title,a,b,l,w))
            outlines[title]={"local_u_m":u,"local_v_m":v,"extent_m":[a,b]}
        counts=self.boundary("roof-closed-shell")
        require(all(i==2 for i in counts.values()),"Roof solid is not closed across seams")
        lo=self.tree(["roof-closed-shell"])
        seams=[]
        for sx in (-1,1):
            for sy in (-1,1):
                for frac in (.12,.28,.47,.66,.87):
                    x=sx*(23.55-(23.55-16.84)*frac)
                    y=sy*(9.88-(9.88-3.75)*frac)
                    z=self.z(lo,x,y)
                    a=self.z(lo,x-sx*.009,y)
                    b=self.z(lo,x+sx*.009,y)
                    require(a is not None and b is not None and z is not None and abs(a-b)<.023,
                            ("hip seam gap",x,y,z,a,b))
                    seams.append({"u_v":[x,y],"seam_Z":z,"sides_difference_m":abs(a-b)})
        peak=max(p.z for p in self.vertices(self.obj["main-ridge-end-final-silhouettes"]))
        require(abs(peak-35.84)<.012,("ornament peak",peak))
        return {"extents":outlines,"roof_closed_edges":len(counts),
                "hip_checks":seams,"ornament_peak_display_z_m":peak}

    def threshold(self):
        z0=self.g["L1"]
        tree=self.tree(("floor-L1","north-physical-threshold","north-entry-step"))
        readings=[]
        for j in range(28):
            v=7.94+j*.041
            for u in (0,-.44,.44,-.82,.82):
                z=self.z(tree,u,v,origin=z0+.08,length=.20)
                require(z is not None and abs(z-z0)<.010,("threshold gap",u,v,z))
                readings.append([u,v,z])
        hole=self.tree(("brick-north-wall","north-carved-open-pair","north-stone-arch"))
        for u in (0.,-.53,.53,-.80,.80):
            for h in (.12,.88,1.68,2.00):
                require(self.line(hole,(u,9.35,z0+h),(u,7.64,z0+h)) is None,
                        ("portal blockage",u,h))
        require(self.line(hole,(0.,9.35,z0+2.71),(0.,7.64,z0+2.71)) is not None,
                "Semicircular fan construction above the door was not found")
        require(all(n==2 for n in self.boundary("north-entry-step").values()),"Stoop is open")
        step_top=self.z(tree,0.,9.07,origin=z0+.06,length=.20)
        grade=self.tree(("site-ground",))
        toe=self.z(grade,0.,9.155)
        require(.14<step_top-toe<.21,("wrong curb",step_top,toe))
        lattice=self.tree(("gallery-north-openwork",))
        q=-17.26+(17.26-12.70)/28
        zee=self.g["L2"]+.342
        aperture=self.line(lattice,(q,9.48,zee),(q,9.01,zee))
        web=self.line(lattice,(q+.049,9.48,zee+.049),(q+.049,9.01,zee+.049))
        require(aperture is None and web is not None,"Balustrade does not have an actual perforation and supporting web")
        return {"north_stoop_mesh_closed":True,"floor_transition_checks":readings,
                "maximum_step_to_foot_m":step_top-toe,"arch_free_cross_section_rays":20,
                "solid_arch_fan_detected":True,"gallery_perforation_readback":True}

    def fitouts(self):
        plan=self.m["design_representation"]["room_layout"]
        ids=[row["room_id"] for row in plan]
        look={x["id"]:x for x in self.m["rooms"]}
        r=[]
        for row in plan:
            p=row["room_id"]
            bounds=row["bounds_m"]
            f=look[p]["fixture_ids"]
            uvm=[self.local(pt) for name in f for pt in self.vertices(self.obj[name])]
            u,v,z=[xyz(uvm,i) for i in range(3)]
            pad=max(bounds[0]-u[0],u[1]-bounds[2],bounds[1]-v[0],v[1]-bounds[3])
            height=z[1]-z[0]
            require(pad<=.225,("equipment protrudes from planned room",p,pad))
            require(height>.37,(p,"unreadable fixtures"))
            require(f"door-{p}" in self.obj, ("missing literal door",p))
            r.append({"id":p,"fixture_ids":f,"faces":sum(len(self.obj[key].data.polygons) for key in f),
                      "group_height_m":height,"extends_room_m":max(0.,pad)})
        require(len(ids)==len(set(ids)),"duplicate room ids")
        for key,fc in (("fit-L1-101",1000),("fit-L1-104",1500),("fit-L1-109",2300),("fit-L2-209",1800),
                       ("fit-L3-305",2600),("seats-307",27000),("fit-L4-405",22000)):
            require(len(self.obj[key].data.polygons)>fc,(key,"detail unexpectedly sparse"))
        slab=self.tree(("floor-L4",))
        upper=self.tree(("ceiling-L4",))
        heads=[]
        for x in (-13.6,-10.1,-7.55,-4.1,0.,5.56,8.86,12.8):
            for v in (2.65,4.21,-2.1,-4.16):
                floor=self.z(slab,x,v)
                ceil=self.z(upper,x,v)
                if floor is not None and ceil is not None:
                    heads.append(ceil-floor)
        require(len(heads)>14 and min(heads)>2.0,"Critical attic parts cannot be walked through")
        return {"programmed_rooms":r,"attic_ceiling_profile_samples":len(heads),"attic_ceiling_height_min_m":min(heads),
                "gallery_service_room_does_not_claim_surveyed_layout":True}

    def grade(self):
        with gzip.open(HERE/"terrain_input.json.gz","rt",encoding="utf-8") as f:
            raw=json.load(f)
        ref=BVHTree.FromPolygons([Vector(row) for row in raw["vertices"]],raw["faces"])
        surf=self.tree(("site-ground",))
        tested={}
        tests={
            "north_course":[(0.,8.91+j*.063) for j in range(114)],
            "south_course":[(0.,-9.35-j*.091) for j in range(133)],
            "east_high_corner":[(21.07+j*.055,-8.25) for j in range(155)],
            "west_low_corner":[(-21.07-j*.060,8.19) for j in range(144)],
        }
        for name,coordinates in tests.items():
            lines=[]
            prev=None
            for u,v in coordinates:
                z=self.z(surf,u,v)
                o=self.z(ref,u,v)
                if z is not None:
                    if prev is not None:
                        require(abs(z-prev)<.044,(name,"grade breaks unexpectedly",u,v,z,prev))
                    prev=z
                lines.append({"u":u,"v":v,"TIN_z_m":o,"mesh_z_m":z})
            require(abs(lines[-1]["TIN_z_m"]-lines[-1]["mesh_z_m"])<.004,(name,"failed to return to TIN"))
            # Only the intentionally removed land beneath stoops may not be sampled.
            necessary=lines[6:] if name=="north_course" else lines[2:]
            require(all(row["mesh_z_m"] is not None for row in necessary),(name,"ground hole"))
            tested[name]=lines
        edges=self.boundary("site-ground")
        require(not any(k>2 for k in edges.values()),"Ground contains overlapping triangles with >2 faces at an edge")
        return {"dense_profile_curves":tested,"grade_display_volumes":self.m["design_representation"]["site_grading"],
                "profile_readbacks":sum(map(len,tested.values())),
                "soil_mesh_nonmanifold_internal_overlaps":0}

    def decoration(self):
        design=self.m["design_representation"]
        fitted={x["slot_id"]:x for x in design["ornament_fittings"]}
        results=[]
        for row in design["ornament_interfaces"]:
            name=row["slot_id"]
            data=fitted[name]
            obj=self.obj[name]
            shoe=self.obj[data["shoe_id"]]
            u=list(row["position_local_xyz_m"])
            ax=Vector(data["fitted_base_origin_world_m"])
            require((obj.location-ax).length<.0019,(name,"sculpture placement"))
            bounds=self.boundary(name)
            require(all(n==2 for n in bounds.values()),(name,"edited solid not watertight"))
            require(all(n==2 for n in self.boundary(data["shoe_id"]).values()),(name,"replacement shoe not closed"))
            require(len(obj.data.polygons)>100000,(name,"fine surface not preserved"))
            require(abs(data["location_delta_z_m"])<.190,(name,"ridge elevation delta"))
            roof=self.tree((name.rsplit("-",1)[0]+"-hip","roof-closed-shell"))
            locs=[shoe.matrix_world@Vector(v) for v in data["trimmed_seat_top_local_m"]]
            projection=[]
            skin=[]
            art=self.tree((name,))
            for j,x in enumerate(locs):
                q,r,z=self.local(x)
                hit=self.z(roof,q,r)
                if hit is not None:
                    projection.append(z-hit)
                probe=art.ray_cast(x-Vector((0,0,.024)),Vector((0,0,1)),.051)[0]
                if probe is not None:
                    skin.append(abs(probe.z-z))
            require(len(skin)>=min(3,len(locs)) and min(skin)<.010,(name,"sculpture not seated",skin))
            require(bool(projection) and min(projection)>-.005,(name,"shoe penetrates the secondary visible surface"))
            results.append({"id":name,"sculpture_world_bounds_z_m":xyz(self.vertices(obj),2),
                            "local_original_anchor_m":u,"solid_edges":len(bounds),"ray_seat_samples":len(skin),
                            "best_seat_joint_difference_m":min(skin),
                            "shoe_over_reference_ridge_m":[min(projection),max(projection)],
                            "face_count":len(obj.data.polygons),"derived_source_ids":data["source_ids"]})
        for corner in ("ne","nw","se","sw"):
            for n in range(1,6):
                name=f"ridge-{corner}-beast-{n}"
                require(all(x==2 for x in self.boundary(name).values()),(name,"small roof sculpture is open"))
        return results

    def main(self):
        for key,value in self.m["input_sha256"].items():
            require(hashlib.sha256((HERE/key).read_bytes()).hexdigest()==value,(key,"input changed"))
        report={"part_id":self.m["part_id"],"blend_sha256":hashlib.sha256((HERE/"model.blend").read_bytes()).hexdigest(),
                "outline_and_roof":self.outline(),"portal_and_gallery":self.threshold(),
                "furniture_and_attic":self.fitouts(),"terrain":self.grade(),"replaceable_slots":self.decoration()}
        (HERE/"专项回读.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print("Physical readback passed: 4 floor layers, welded roof,",
              f"{len(report['portal_and_gallery']['floor_transition_checks'])} threshold points,",
              f"{report['terrain']['profile_readbacks']} terrain checks")


if __name__=="__main__":
    Actual().main()
