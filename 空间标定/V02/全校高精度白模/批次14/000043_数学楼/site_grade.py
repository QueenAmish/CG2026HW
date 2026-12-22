"""Frozen terrain sampler, local display grade and historic south approach."""

import gzip
import json
import math

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from building_data import LEVELS
from model_geom import Shape


class Grade:
    def __init__(self, model, plan, terrain_path):
        self.model, self.plan = model, plan
        data = json.loads(gzip.decompress(terrain_path.read_bytes()))
        self.frozen = BVHTree.FromPolygons([Vector(v) for v in data["vertices"]],data["faces"])
        self.design = None
        self.mesh_points = []
        self.mesh_faces = []
        self.road_line = []
        for row in model.campus["nearby_roads"]:
            if row["osm_id"] in {"way/301016541","way/300949482"}:
                seq = [model.local(*p) for p in row["geometry_local"]["coordinates"]]
                self.road_line.extend((a,b,row["osm_id"]) for a,b in zip(seq,seq[1:]))
        self.road_at_x = -5.67
        south_road = [r for r in self.road_line if r[2]=="way/301016541"]
        for (x0,y0),(x1,y1),_ in south_road:
            if x0<=plan.cx<=x1 and abs(x1-x0)>1:
                self.road_at_x = y0+(y1-y0)*(plan.cx-x0)/(x1-x0)
                break
        self.entry_terrace_z = self.frozen_z(plan.cx,-2.76)

    def frozen_z(self,x,y):
        hit = self.frozen.ray_cast(Vector(self.model.world(x,y,70)),Vector((0,0,-1)),100)[0]
        if hit is None:
            raise ValueError(f"Terrain extent does not cover local point {(x,y)}")
        return hit.z

    @staticmethod
    def distance_to_segment(x,y,a,b):
        dx,dy = b[0]-a[0],b[1]-a[1]
        ratio = min(1,max(0,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy)))
        return math.hypot(x-a[0]-ratio*dx,y-a[1]-ratio*dy)

    def road_dist(self,x,y):
        return min(self.distance_to_segment(x,y,a,b) for a,b,_ in self.road_line)

    def adjusted_expression(self,x,y):
        p = self.plan
        natural = self.frozen_z(x,y)
        distance = math.hypot(max(p.x0-x,0,x-p.x1),max(p.y0-y,0,y-p.y1))
        s = min(1,distance/3.02)
        fade = 1-(3*s*s-2*s*s*s)
        below_plinth = LEVELS[0]-.35
        design = natural-fade*max(0,natural-below_plinth)
        across = 1-smooth((abs(x-p.cx)-3.24)/2.33)
        from_road = smooth((y-(self.road_at_x+.61))/1.94)
        past_door = 1-smooth((y-p.y0)/1.30)
        return design+across*from_road*past_door*(self.entry_terrace_z-design)

    def z(self,x,y):
        hit = self.design.ray_cast(Vector((x,y,70)),Vector((0,0,-1)),100)[0]
        if hit is None:
            raise ValueError(f"Display grade extent does not cover {(x,y)}")
        return hit.z

    def build(self):
        p, m = self.plan, self.model
        xmin,xmax,ymin,ymax = -7.8,p.w+7.2,-8.1,p.d+3.30
        x = axis(xmin,xmax,.58,[p.x0,p.x1,p.cx,p.cx-2.7,p.cx+2.7])
        y = axis(ymin,ymax,.50,[p.y0,p.y1,self.road_at_x])
        raw_at_grid = [self.frozen_z(xx,yy) for yy in y for xx in x]
        # Boundary corrections vanish before the patch border, so neighboring sources can use the frozen surface.
        points = [(xx,yy,self.adjusted_expression(xx,yy)) for yy in y for xx in x]
        faces = []
        mats = []
        diffs = [raw-v[2] for raw,v in zip(raw_at_grid,points)]
        cut_volume,fill_volume,exterior_cut = 0.,0.,0.
        width = len(x)
        for j in range(len(y)-1):
            for i in range(width-1):
                a=j*width+i
                pair = [(a,a+1,a+width+1),(a,a+width+1,a+width)]
                faces.extend(pair)
                xx,yy = (x[i]+x[i+1])/2,(y[j]+y[j+1])/2
                inside_entry = abs(xx-p.cx)<3.63 and self.road_at_x+.25<yy<p.y0
                paving_band = abs(yy-(p.y0-.76))<.74 and p.x0-.8<xx<p.x1+.8
                road = self.road_dist(xx,yy)<1.55
                material = "paving" if (inside_entry or paving_band) else "road" if road else "earth"
                mats.extend([material]*2)
                area = (x[i+1]-x[i])*(y[j+1]-y[j])/2
                for face in pair:
                    cut = area*sum(max(0,diffs[k]) for k in face)/3
                    fill = area*sum(max(0,-diffs[k]) for k in face)/3
                    cut_volume+=cut
                    fill_volume+=fill
                    if not (p.x0<=xx<=p.x1 and p.y0<=yy<=p.y1):
                        exterior_cut+=cut
        s = Shape()
        s.vertices,s.faces,s.materials = points,faces,mats
        terrain_object=m.add("336-site-display","site",s,m.collections["site"],"inferred",
              ["V01/校园显示地形","I03"],walk="support",group="terrain",
              name="Near ground / blended display terrain")
        for face in terrain_object.data.polygons:
            face.use_smooth=True
        self.design = BVHTree.FromPolygons([Vector(v) for v in points],faces)
        self.mesh_points,self.mesh_faces = points,faces
        self.site_report = {
            "frozen_reference":"terrain_input.json.gz",
            "patch_bounds_local_m":[xmin,xmax,ymin,ymax],
            "grid_vertices":len(points),"triangles":len(faces),
            "greatest_cut_at_grid_nodes_m":max(diffs),"display_cut_integral_m3":cut_volume,
            "display_fill_integral_m3":fill_volume,"exterior_display_cut_integral_m3":exterior_cut,
            "greatest_fill_at_grid_nodes_m":-min(diffs),"edge_design_difference_m":max(
                diffs[i] for i,(xx,yy,_) in enumerate(points)
                if xx in {xmin,xmax} or yy in {ymin,ymax}),
            "method":"Local mesh has one surface with material-defined paving. Grading fades to the frozen terrain within 3.02 m of the wall. Integrators crop the frozen surface to the display patch independently of the grade calculation.",
        }
        self.plinth()
        self.entrance()

    def plinth(self):
        p,m = self.plan,self.model
        x = axis(p.x0,p.x1,.48,[p.cx-p.entry_half,p.cx+p.entry_half])
        y = axis(p.y0,p.y1,.48,[])
        walk = ([(xx,p.y0) for xx in x]+[(p.x1,yy) for yy in y[1:]]+
                [(xx,p.y1) for xx in reversed(x[:-1])]+[(p.x0,yy) for yy in reversed(y[1:-1])])
        bottom = [(x,y,self.z(x,y)-.12) for x,y in walk]
        top = [(x,y,LEVELS[0]-.16) for x,y in walk]
        n = len(walk)
        faces = [tuple(range(n,2*n))]
        faces += [(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]
        # The unexposed underside is capped by triangles to preserve a watertight structural solid.
        pivot = (p.cx,p.cy,min(z for _,_,z in bottom)-.02)
        bottom_index = n*2
        faces += [((j+1)%n,j,bottom_index) for j in range(n)]
        plinth = Shape().add(bottom+top+[pivot],faces,"stone")
        m.add("336-plinth-and-footing","foundation",plinth,m.collections["site"],
              "inferred",["I03","V01/校园显示地形"],walk="obstacle",group="foundation",
              name="Solid stepped grade plinth",anchor_indices=(0,34,n+len(x)//2))
        low,high = LEVELS[0]-.20,LEVELS[0]-.07
        trims = Shape()
        for a,b in [(p.x0,p.cx-p.entry_half),(p.cx+p.entry_half,p.x1)]:
            trims.box(a,b,p.y0-.055,p.y0,low,high,"band")
        trims.box(p.x0-.055,p.x1+.055,p.y1,p.y1+.055,low,high,"band")
        trims.box(p.x0-.055,p.x0,p.y0,p.y1,low,high,"band")
        trims.box(p.x1,p.x1+.055,p.y0,p.y1,low,high,"band")
        m.add("336-plinth-water-table","trim",trims,m.collections["site"],
              sources=["I03"],group="foundation")
        for key, xx, yy in (
            ("south-west",p.x0+2,p.y0-.18),("south-east",p.x1-2,p.y0-.18),
            ("north-west",p.x0+2,p.y1+.18),("north-east",p.x1-2,p.y1+.18),
            ("west-wall",p.x0-.15,p.cy),("east-wall",p.x1+.15,p.cy),
        ):
            z = self.z(xx,yy)
            m.contact_at(f"336-{key}",xx,yy,z)
        for j,(xx,yy,z) in enumerate(bottom):
            if j%max(1,n//24)==0:
                m.support_checks.append({"id":f"footing-{j:03}","xyz":m.world(xx,yy,self.z(xx,yy)),
                                         "support":"336-site-display","borne":"336-plinth-and-footing",
                                         "base_embed_m":.12})

    def entrance(self):
        p,m = self.plan,self.model
        foot_to_land_y = -1.07
        foot_z = self.z(p.cx,-2.70)
        steps = max(2,math.ceil((LEVELS[0]-foot_z)/.166))
        tread = .314
        begin_y = foot_to_land_y-steps*tread
        foot_z = self.z(p.cx,begin_y-.07)
        riser = (LEVELS[0]-foot_z)/steps
        half = 3.06
        base = min(self.z(p.cx+s*half,begin_y) for s in (-1,1))-.15
        points = [(p.cx,self.road_at_x,self.z(p.cx,self.road_at_x)),
                  (p.cx,begin_y-.11,self.z(p.cx,begin_y-.11))]
        for i in range(steps):
            a,b = begin_y+i*tread,begin_y+(i+1)*tread
            z = foot_z+(i+1)*riser
            span = half-.029*i
            tread_mesh = Shape().box(p.cx-span,p.cx+span,a,b,base,z,"trim")
            m.add(f"336-entry-step-{i+1:02}","stair",tread_mesh,m.collections["site"],
                  sources=["E08","I03"],walk="support",group="entry")
            points.append((p.cx,(a+b)/2,z))
        span = half-.029*(steps-1)
        land = Shape().box(p.cx-span,p.cx+span,foot_to_land_y,p.y0,base,LEVELS[0],"stone")
        m.add("336-entry-upper-landing","landing",land,m.collections["site"],
              sources=["E08","I03"],walk="support",group="entry")
        point = (p.cx,(foot_to_land_y+p.y0)/2,LEVELS[0])
        points.extend([point,(p.cx,p.y0+.18,LEVELS[0]),(p.cx,p.isouth+.80,LEVELS[0]),(p.cx,p.cy,LEVELS[0])])
        for key, hit in (("entry-foot",points[1]),("entry-tread",points[2]),("entry-landing",point)):
            m.contact_at(f"336-{key}",*hit)
        m.path("336-site-to-L1",0,points,.33)
        self.entry_report = {
            "design_source":"South central apron from both imagery searches. Exact historical stair width, leaf geometry and rise inferred.",
            "tread_count":steps,"riser_m":riser,"tread_m":tread,"approach_road_y_local":self.road_at_x,
            "landing_z_m":LEVELS[0],"ground_start_z_m":foot_z,
        }


def smooth(value):
    x=min(1,max(0,value))
    return x*x*(3-2*x)


def axis(low,high,spacing,breaks):
    count=math.ceil((high-low)/spacing)
    base=[low+i*(high-low)/count for i in range(count+1)]
    base[-1]=high
    values=sorted(base+[v for v in breaks if low<v<high])
    return [item for i,item in enumerate(values) if i==0 or item-values[i-1]>1.e-6]

