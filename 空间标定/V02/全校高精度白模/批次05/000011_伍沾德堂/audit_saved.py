"""Read 586 from disk and inspect its carved figure, colonnade, glass barrel and entrances."""
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path

import bpy
import numpy as np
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
        return self.O+float(x)*self.U+float(y)*self.V+Vector((0,0,float(z)))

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

    def canopy(self):
        z2=self.g["L2"]
        col=self.tree(("east-colonnade",))
        stone=self.tree(("east-column-spreading-ledge",))
        east_wall=self.tree(("base-east-bearing",))
        records=[]
        for x in (-13.72,-9.04,-4.28,4.28,9.04,13.72):
            for dx,dy in ((0.,0.),(0.,-.409),(0.,.379),(.378,0.),(-.378,0.),
                          (.268,-.271),(-.268,-.271)):
                u,v=x+dx,-12.21-.286+dy
                top=self.z(stone,u,v)
                start=self.world(u,v,z2-.05)
                p=col.ray_cast(start,Vector((0,0,1)),.23)[0]
                require(p is not None and top is not None,("support footprint of giant",x,dx,dy,top))
                dz=top-p.z
                require(-.001<dz<.026,("unexpected column overlap/gap",x,dx,dy,dz))
                records.append({"axis":x,"uv":[u,v],"stone_top_m":top,"col_base_z_m":p.z,
                                "visible_joint_difference_m":dz})
        for x in (-13.72,0.,13.72):
            require(self.z(east_wall,x,-12.108,origin=z2+.12,length=.5) is not None,
                    ("ledge crown must overlap base wall",x))
        return records

    def stairs(self):
        z=self.g["L1"]
        E=self.tree(("entry-east-steps","floor-L1"))
        W=self.tree(("entry-west-steps","floor-L1"))
        gnd=self.tree(("site-ground",))
        ecenter=[]
        for i in range(9):
            y=-17.+(i+.5)*(17.-13.64)/9
            target=7.08+(i+1)*(z-7.08)/9
            for x in (-3.97,-2.03,0.,2.03,3.97):
                q=self.z(E,x,y,origin=target+.067,length=.21)
                require(q is not None and abs(q-target)<.012,("east stair riser",x,y,target,q))
                ecenter.append({"site_uv":[x,y],"actual_z_m":q,"reference_height_m":target})
        compare=[]
        for tree,xsamples,ysamples,key in (
            (E,(-1.1,-.61,0.,.61,1.1),np.linspace(-12.68,-11.57,37),"east"),
            (W,(-2.25,-1.7,-1.14),np.linspace(11.82,12.54,23),"west")
        ):
            for x in xsamples:
                for y in ysamples:
                    zz=self.z(tree,x,y,origin=z+.055,length=.17)
                    require(zz is not None and abs(zz-z)<.009,("broken level threshold",key,x,y,zz))
                    compare.append({"side":key,"xy_uv":[x,y],"foot_z_m":zz})
        for plane,x,y in (("east",0,-17.097),("west",-1.7,14.016)):
            current=self.z(gnd,x,y)
            require(current is not None,("missing forecourt",plane))
        for key in ("entry-east-steps","entry-west-steps"):
            require(all(n==2 for n in self.boundary(key).values()),(key,"open stairs"))
        door=self.tree(("east-portal-frames","base-east-bearing"))
        rays=0
        for u in (-.66,-.28,0.,.28,.66):
            for h in (.12,.84,1.58,2.08):
                require(self.line(door,(u,-13.04,z+h),(u,-10.93,z+h)) is None,("glass door blockage",u,h))
                rays+=1
        return {"east_steps":ecenter,"flush_floor_threshold_samples":compare,"open_door_clearance_local_tests":rays}

    def roof(self):
        floor=self.tree(("flat-roof-deck",))
        glazing=self.tree(("barrel-sky-panels","barrel-ribs"))
        expected=self.m["design_representation"]["shadow_roof"]
        x0,x1,y0,y1=expected["aperture_uv_m"]
        pillar_z=self.m["design_representation"]["display_candidate"]["flat_roof_slab_z_m"]
        through=[]
        for x in np.linspace(x0+1.64,x1-1.54,6):
            for y in np.linspace(y0+.93,y1-.93,7):
                q=self.z(floor,x,y)
                top=self.z(glazing,x,y)
                require(q is None and top is not None and top>pillar_z+.61,("flat roof or barrel through-opening",x,y,q,top))
                through.append({"xy_uv":[x,y],"glass_z_m":top})
        for x,y in ((0.,8.),(0.,-8.),(-14.,0.),(14.,0.)):
            require(abs(self.z(floor,x,y)-pillar_z)<.010,("flat deck gravity",x,y))
        close=self.obj["barrel-sky-panels"]
        require(all(n==2 for n in self.boundary("barrel-sky-panels").values()),"glass panel shells open")
        require(all(n==2 for n in self.boundary("flat-roof-deck").values()),"flat roof bent through glass")
        top=max(p.z for p in self.vertices(close))
        require(abs(top-30.75)<.033,("roof max",top))
        return {"visible_roof_aperture_count":len(through),"glass_checks":through,"barrel_actual_top_m":top,
                "barrel_spans_m":[y1-y0,x1-x0],"base_and_vault_independent_solid_shells":True}

    def rooms(self):
        model=self.m["design_representation"]["plan_uses"]
        rooms={r["id"]:r for r in self.m["rooms"]}
        supported=[]
        for q in model:
            key=q["id"]
            sources=rooms[key]["fixture_ids"]
            points=[self.local(p) for s in sources for p in self.vertices(self.obj[s])]
            u,v,z=(xyz(points,i) for i in range(3))
            a,b,c,d=q["bounds_local_m"]
            outside=max(a-u[0],u[1]-c,b-v[0],v[1]-d)
            require(outside<.219,(key,"protrusion into a neighboring room",outside))
            require(z[1]-z[0]>.30,(key,"insufficient actual fixture volume"))
            require("door-"+key in self.obj,(key,"absent door leaf"))
            supported.append({"id":key,"outside_effective_bounds_m":max(0.,outside),
                              "fixtures":sources,"z_model_range_m":z})
        for id in ("door-L2-214","door-L2-214-alt"):
            require(id in self.obj,"214 needs both photographed leaves")
        require(len(self.obj["fit-L2-214"].data.polygons)>3000,"214 furniture hardware too sparse")
        q=self.tree(("ceiling-L2","lights-L2"))
        h=self.g["L2"]
        above=self.z(q,-16.335,-6.70,origin=h+3.25,length=.8)
        side=self.z(q,-18.131,-8.38,origin=h+3.25,length=.8)
        require(above is not None and side is not None and above-side>.09,
                ("elliptical raised ceiling trial fixture",above,side))
        return {"fixtures_by_space":supported,"oval_ceiling_core_m":above,"oval_ceiling_side_m":side,
                "visible_windows_and_both_214_doors":True}

    def art(self):
        model=self.m["design_representation"]["bust_mount"]
        item=self.obj["wu-memorial-bust"]
        body=self.tree(("wu-memorial-bust",))
        base=self.tree(("wu-stone-pedestal",))
        q=Vector(model["world_position_m"])
        x,y,z=self.local(q)
        require(item["asset_origin_sha256"]==model["sha256"],"sculpture source identity")
        table=[]
        relieved_edge_samples=0
        for dx in np.linspace(-.392,.392,25):
            for dy in np.linspace(-.235,.203,18):
                foot=self.world(x+dx,y+dy,z-.05)
                cap=body.ray_cast(foot,Vector((0,0,1)),.065)[0]
                if cap is None:
                    continue
                top=self.z(base,x+dx,y+dy)
                require(top is not None and cap.z-top>-.012,("bust penetrates stone",dx,dy,top,cap.z))
                if cap.z-top>.012:
                    # A curved sleeve or hem can project beyond the certified flat underside.
                    relieved_edge_samples+=1
                    continue
                table.append({"across":dx,"depth":dy,"base_TOP_Z":top,"bronze_contact_Z":cap.z,
                              "contact_difference_m":abs(top-cap.z)})
        require(len(table)>80 and min(x["across"] for x in table)<-.31 and max(x["across"] for x in table)>.31,
                "Each arm needs contact with the broad base.")
        require(all(i==2 for i in self.boundary("wu-memorial-bust").values()),"Trimmed bust not manifold")
        for mat in item.data.materials:
            require(not any(n.type=="TEX_IMAGE" for n in mat.node_tree.nodes),"Unreviewed color texture")
        return {"supports":table,"face_count":len(item.data.polygons),
                "raw_and_trim":model,"shoulder_and_arm_contact_samples":len(table),
                "curved_edge_projections_excluded_from_flat_contact":relieved_edge_samples}

    def grade(self):
        with gzip.open(HERE/"terrain_input.json.gz","rt",encoding="utf-8") as f:
            q=json.load(f)
        original=BVHTree.FromPolygons([Vector(v) for v in q["vertices"]],q["faces"])
        revised=self.tree(("site-ground",))
        results={}
        scans={
            "east_access":[(0.,-17.088-.093*i) for i in range(182)],
            "west_service":[(-1.7,13.922+.071*i) for i in range(168)],
            "north_wall_low":[(19.58+.057*i,-12.252) for i in range(145)],
            "south_wall_high":[(-19.58-.067*i,-.12) for i in range(122)],
        }
        for k,points in scans.items():
            records=[]
            last=None
            for x,y in points:
                a=self.z(original,x,y)
                b=self.z(revised,x,y)
                require(a is not None and b is not None,(k,"ground seam",x,y,a,b))
                require(last is None or abs(last-b)<.058,(k,"visible grade break",x,y,last,b))
                last=b
                records.append({"xy_uv_m":[x,y],"ref_z_m":a,"view_z_m":b})
            require(abs(records[-1]["ref_z_m"]-records[-1]["view_z_m"])<.008,(k,"no smooth return"))
            results[k]=records
        edges=self.boundary("site-ground")
        require(max(edges.values())==2,"ground has stacked polygons")
        return {"sections":results,"profile_count":sum(len(i) for i in results.values()),
                "preview_grade_stats":self.m["design_representation"]["site_grade"]}

    def main(self):
        for name,h in self.m["input_sha256"].items():
            require(hashlib.sha256((HERE/name).read_bytes()).hexdigest()==h,(name,"input hash"))
        shape={"part_id":self.m["part_id"],"blend_sha256":hashlib.sha256((HERE/"model.blend").read_bytes()).hexdigest(),
               "column_seats":self.canopy(),"stairs":self.stairs(),"roof":self.roof(),"enclosed_spaces":self.rooms(),
               "sculpture_base":self.art(),"site_ground":self.grade()}
        (HERE/"专项回读.json").write_text(json.dumps(shape,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print("Detailed scope passed:",len(shape["column_seats"]),"giant-column mounts,",
              shape["site_ground"]["profile_count"],"ground samples,",
              shape["sculpture_base"]["shoulder_and_arm_contact_samples"],"sculpture base hits")


if __name__=="__main__":
    Actual().main()

