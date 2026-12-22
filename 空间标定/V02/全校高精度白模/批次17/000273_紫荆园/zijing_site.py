"""V01 site transition, the western stairs and the courtyard columns."""
from __future__ import annotations

import gzip
import json
import math
from pathlib import Path

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from zijing_geometry import SOURCES, world
from zijing_signs import west_signs

ROOT=Path(__file__).resolve().parent
STAGE0=16.26
SITE=SOURCES["site"]


def clamped(value):
    return min(1.0,max(0.0,value))


def ramp_shape(value):
    value=clamped(value)
    return value*value*(3-2*value)


class Site:
    def __init__(self,build):
        self.build=build
        self.mesh=build.mesh
        with gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf-8") as f:
            raw=json.load(f)
        self.tree=BVHTree.FromPolygons([Vector(p) for p in raw["vertices"]],raw["faces"],all_triangles=True)
        self.xs=sorted(set([round(-15+i*.69,5) for i in range(99)]+[
            -15,-7.45,-6.68,-6.12,-3.17,-2.20,-1.12,-.48,-.19,0,.48,.62,2.21,9.50,11.0,13.14,
            19.8,27.0,28.65,28.7,29.00,30.75,31.1,33.6,42.19,42.57,42.62,46.3,49.0,53.0,
        ]))
        self.ys=sorted(set([round(-22.5+i*.69,5) for i in range(110)]+[
            -22.5,-18.65,-18.15,-15.6,-12.5,-11,-2.9,-1.48,-.76,-.42,-.38,0,.25,5.18,11.78,14.72,16.35,16.55,17.31,17.68,22.8,24.39,25.3,28.62,33.9,35.2,35.48,35.8,38.0,40.22,44.43,44.74,53.1,
        ]))
        self.original=[]
        self.adjusted=[]
        self.grade=0.0
        self.preview_tree=None

    def original_z(self,u,v):
        x,y,_=world((u,v,0))
        point=self.tree.ray_cast(Vector((x,y,49)),Vector((0,0,-1)),80)[0]
        if point is None:
            raise RuntimeError(f"Outside frozen clipped terrain at {(u,v)}")
        return point.z

    def design_z(self,u,v,original):
        fade=ramp_shape(min(u-self.xs[0],self.xs[-1]-u,v-self.ys[0],self.ys[-1]-v)/4.3)
        z=original
        west=ramp_shape((1.0-u)/3.1)*ramp_shape((u+8.6)/4.2)*ramp_shape((v-.15)/2.2)*ramp_shape((18.8-v)/3.65)
        lane=15.78+.012*v
        z+=(lane-z)*west*.83
        inner=ramp_shape((u+.45)/3.76)*ramp_shape((31.5-u)/5.16)*ramp_shape((v-15.92)/2.70)*ramp_shape((35.93-v)/3.63)
        z+=(15.85+.0037*(v-18.0)-.005*(u-13)-z)*inner*.85
        south=ramp_shape((u+1.30)/4.3)*ramp_shape((43.2-u)/4.5)*ramp_shape((v+4.14)/2.20)*ramp_shape((.22-v)/1.38)
        z+=(15.62+.0049*u-z)*south*.59
        return original+(z-original)*fade

    def treatment(self,u,v):
        west_road=-6.65+.012*v<u<-2.45+.008*v and -.9<v<51
        front=-5.2<u<0.28 and -18.80<v<18.5
        branching=-14<u<-3.6 and -0.4<v<5.4
        behind=44.6<v<48.0 and -5.5<u<45.0
        trail=16.55<v<35.8 and (28.7<u<31.1 or 22.8<v<25.3 or 33.9<v<35.20)
        south_path=-2.9<v<-.42 and -.4<u<42.62
        if west_road or front or branching or behind or trail or south_path:
            return "paver"
        if -3.5<u<49 and -.45<v<45:
            return "garden"
        return "ground"

    def landscape(self):
        self.build.switch("Frozen terrain transition and paths")
        faces=[]
        for v in self.ys:
            for u in self.xs:
                src=self.original_z(u,v)
                dst=self.design_z(u,v,src)
                self.original.append((u,v,src))
                self.adjusted.append((u,v,dst))
        nx=len(self.xs)
        for j in range(len(self.ys)-1):
            for i in range(nx-1):
                a=j*nx+i
                b=a+1
                c=a+nx+1
                d=a+nx
                faces.extend([(a,b,c),(a,c,d)])
        self.preview_tree=BVHTree.FromPolygons([Vector(p) for p in self.adjusted],faces,all_triangles=True)
        soil=self.mesh.mesh("site-v01-adjustment",self.adjusted,faces,"ground","site",source=SITE,walk="support",
                            scope="site")
        soil.data.materials.append(self.mesh.paints["paver"])
        soil.data.materials.append(self.mesh.paints["garden"])
        for poly in soil.data.polygons:
            j,i=divmod(poly.index//2,nx-1)
            p=self.treatment((self.xs[i]+self.xs[i+1])*.5,(self.ys[j]+self.ys[j+1])*.5)
            poly.material_index={"ground":0,"paver":1,"garden":2}[p]
        worst=max(abs(a[2]-b[2]) for a,b in zip(self.original,self.adjusted))
        fill,cut=0.0,0.0
        for face in faces:
            old=[self.original[i] for i in face]
            show=[self.adjusted[i] for i in face]
            a,b,c=show
            area=abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))*.5
            difference=sum(b[2]-a[2] for a,b in zip(old,show))/3
            fill+=area*max(0,difference)
            cut+=area*max(0,-difference)
        cross=[]
        for axis, coordinates in [
            ("west_entry",[(u,5.18) for u in (-14,-9,-6.12,-3.17,-1.12,0,3,6)]),
            ("south_site",[(19.8,v) for v in (-9,-4,-1.48,-.38,0,2.1)]),
            ("north_site",[(12,v) for v in (36,39,44.43,46,50,53.05)]),
            ("east_site",[(u,28.62) for u in (28.65,30.75,36,42.19,42.57,45,51)]),
        ]:
            cross.append({"id":axis,"points":[{"local_uv_m":[u,v],"frozen_display_z_m":round(self.original_z(u,v),4),
                                            "candidate_display_z_m":round(self.z(u,v),4)} for u,v in coordinates]})
        return {"method":"original TIN interpolated on a local grid; zero-delta perimeter; surface volumes use mean triangle delta",
                "maximum_abs_change_m":round(worst,4),"cut_estimated_m3":round(cut,3),
                "fill_estimated_m3":round(fill,3),"alignment":"V01 EPSG:32649 EGM2008 project display",
                "sections":cross}

    def z(self,u,v):
        pos=self.preview_tree.ray_cast(Vector((u,v,32.0)),Vector((0,0,-1)),44)[0]
        if pos is None:
            raise ValueError((u,v))
        return pos.z

    def ground(self,u,v):
        return (u,v,self.z(u,v))

    def plinth(self):
        self.build.switch("Grounded walls, approaches and garden gallery")
        opts={"source":SITE,"state":"inferred","scope":"site"}
        call=self.mesh
        shape=[(6.45,0),(42.19,0),(42.19,44.43),(-.78,44.43),(-.78,35.48),
               (30.75,35.48),(30.75,16.35),(7.75,16.35),(7.75,19.72),(.48,19.72),
               (.48,11.78),(0,11.78),(0,.25),(-.22,.25),(-.22,-18.15),(6.45,-18.15)]
        for i,(a,b) in enumerate(zip(shape,shape[1:]+shape[:1])):
            x,y=a
            u,v=b
            n=math.ceil(math.dist(a,b)/2.8)
            for j in range(n):
                ox=x+(u-x)*j/n
                oy=y+(v-y)*j/n
                px=x+(u-x)*(j+1)/n
                py=y+(v-y)*(j+1)/n
                wx,wy=(0,.165) if abs(y-v)<.01 else (.165,0)
                buried=min(self.z(ox,oy),self.z(px,py))-.18
                points=[(ox-wx,oy-wy),(px-wx,py-wy),(px+wx,py+wy),(ox+wx,oy+wy)]
                call.prism(f"footing-{i:02d}-{j:02d}",points,buried,STAGE0-.014,"stone","foundation",**opts)
        for name,u,v in [("south-wall",10.3,-.38),("north-wall",19.8,44.74),("east-wall",42.57,28.62),
                         ("west-north-wing",-1.12,40.22),("court-east",29.00,24.39),("southwest",-0.48,-.38),
                         ("R02-annex-southwall",4.8,-18.22),("R02-annex-westplinth",-.33,-8.44),
                         ("R02-annex-eastfoundation",6.57,-7.04),("R02-restaurant-foyer-northwall",4.12,19.88)]:
            self.build.contact(name,self.ground(u,v))

    def step_porch(self,name,start,end,y0,y1,low):
        opts={"source":SOURCES["west"],"state":"photo_estimated","scope":"site"}
        mesh=self.mesh
        step0=start+.39
        step1=step0+.34
        step2=step1+.34
        t0=low+(STAGE0-low)/3
        t1=low+2*(STAGE0-low)/3
        z0=min(self.z(start,(y0+y1)*.5),low)-.14
        for i,(a,b,t) in enumerate(((start,step0,t0),(step0,step1,t1),(step1,end,STAGE0))):
            mesh.box(f"{name}-porch-block-{i}",a,b,y0,y1,z0,t,"stone","site",walk="support",**opts)
            mesh.box(f"{name}-nosing-{i}",a-.032,a+.045,y0+.018,y1-.018,t-.069,t+.007,
                     "trim","finish",**opts)
        mid=(y0+y1)*.5
        route=[self.ground(start-.24,mid),((start+step0)*.5,mid,t0),((step0+step1)*.5,mid,t1),
               ((step1+step2)*.5,mid,STAGE0),(end-.09,mid,STAGE0)]
        self.build.contact(name+"-landing",(end-.10,mid,STAGE0))
        return route

    def main_approaches(self):
        self.build.level=1
        mesh=self.mesh
        west=SOURCES["foyer-r02"]
        ph={"source":west,"state":"photo_estimated","scope":"site"}
        lobby=self.step_porch("west-hotel",-2.48,.242,-.76,11.88,15.77)
        self.build.path("L1-campus-lane-to-hotel",[
            self.ground(-7.45,5.18),self.ground(-6.12,5.18),self.ground(-3.17,5.18),
        ]+lobby+[(2.27,5.18,STAGE0),(3.49,6.18,STAGE0),(7.97,6.18,STAGE0)],.22)
        eat=self.step_porch("west-dining",-1.90,.77,13.70,15.98,15.79)
        self.build.path("L1-campus-lane-to-restaurant",[self.ground(-6.12,14.84),self.ground(-3.17,14.84)]+eat+
                        [(2.58,14.84,STAGE0),(7.91,14.84,STAGE0)],.20)
        mesh.box("hotel-canopy-slab",-2.25,.25,-.58,11.93,19.15,19.47,"trim","roof",**ph)
        mesh.box("hotel-canopy-fascia",-2.29,-2.12,-.61,11.95,19.12,19.552,"trim","finish",**ph)
        mesh.box("hotel-canopy-inside-return",.01,.31,-.51,11.89,19.04,19.27,"stone","finish",**ph)
        mesh.box("hotel-canopy-south-return",-2.28,-.90,-.65,-.52,19.14,19.52,"trim","finish",**ph)
        mesh.box("hotel-porch-north-pier",-.037,.22,11.47,11.77,16.26,19.183,"trim","column",**ph)
        mesh.box("hotel-porch-south-pier",-.021,.23,.20,.52,16.26,19.181,"stone","column",**ph)
        mesh.box("hotel-sign-stone-left",-.075,.031,7.12,11.40,16.265,19.15,"stone","finish",**ph)
        for i,y in enumerate((7.89,8.84,9.81,10.66)):
            mesh.box(f"hotel-sign-vertical-joint-{i}",-.082,-.044,y-.013,y+.013,16.31,18.83,"base","finish",**ph)
        for i,z in enumerate((17.08,18.07)):
            mesh.box(f"hotel-sign-horizontal-joint-{i}",-.081,-.045,7.17,11.33,z-.008,z+.008,"base","finish",**ph)
        mesh.box("hotel-sign-panel",-.115,-.060,7.45,9.56,17.44,17.93,"trim","finish",**ph)
        for y in (2.25,5.65,9.17):
            mesh.disc(f"west-portal-downlight-{y:.2f}",-1.20,y,19.095,19.157,.092,"light","equipment",**ph)
        mesh.box("hotel-door-plaque",-.040,.024,1.20,1.44,17.86,18.035,"slab","finish",**ph)
        mesh.box("restaurant-canopy-slab",-1.66,1.64,11.93,16.17,19.01,19.30,"trim","roof",**ph)
        mesh.box("restaurant-canopy-fascia",-1.74,-1.60,11.87,16.22,18.973,19.36,"trim","finish",**ph)
        mesh.box("restaurant-door-side-stone",.65,1.46,15.65,16.19,16.26,19.04,"stone","finish",**ph)
        mesh.box("restaurant-stair-low-soffit",-.31,1.82,16.15,18.28,19.03,19.277,"trim","roof",**ph)
        mesh.disc("restaurant-porch-stair-bearing-column",-.16,16.46,16.26,19.057,.165,"stone","column",**ph)
        mesh.box("restaurant-porch-stair-bearing-base",-.39,.046,16.24,16.68,self.z(-.16,16.46)-.073,16.26,
                 "stone","site",walk="support",**ph)
        self.build.contact("R02-left-porch-column",(-.16,16.46,16.26))
        mesh.box("restaurant-door-screen-foot",-.51,.51,16.02,16.38,16.12,16.19,"stone","finish",**ph)
        for i in range(4):
            x=-.43+i*.226
            mesh.box(f"restaurant-door-screen-post-{i}",x,x+.067,16.08,16.18,16.19,18.44,
                     "stone","finish",**ph)
        for z in (16.38,17.21,18.29):
            mesh.box(f"restaurant-screen-line-{z:.2f}",-.48,.33,16.085,16.176,z,z+.09,
                     "trim","finish",**ph)
        west_signs(mesh)
        self.build.path("L1-R02-shared-west-forecourt",
                        [self.ground(-4.5,4.40),self.ground(-4.25,10.55),self.ground(-3.18,14.84)],.17)
        self.outdoor_stair()
        for key,a,b,side in [("south-door",10.2,11.34,"s"),("north-kitchen",3.15,4.65,"n"),("east-supply",36.84,38.12,"e"),("east-front-supply",13.23,14.50,"e")]:
            if side=="s":
                mesh.box(key+"-step-a",a,b,-.61,-.20,15.54,15.94,"stone","site",source=SITE,walk="support",scope="site")
                mesh.box(key+"-step-b",a,b,-.20,.26,15.54,STAGE0,"trim","site",source=SITE,walk="support",scope="site")
            elif side=="n":
                mesh.box(key+"-step-a",a,b,44.22,45.02,15.66,STAGE0,"stone","site",
                         source=SITE,walk="support",scope="site")
                mesh.box(key+"-step-b",a,b,45.02,45.35,15.66,16.09,"trim","site",source=SITE,walk="support",scope="site")
            else:
                mesh.box(key+"-step-a",42.0,42.66,a,b,15.04,STAGE0,"stone","site",source=SITE,walk="support",scope="site")
                mesh.box(key+"-step-b",42.66,43.09,a,b,15.04,15.92,"trim","site",source=SITE,walk="support",scope="site")
                mesh.box(key+"-step-c",43.09,43.46,a,b,15.04,15.58,"trim","site",source=SITE,walk="support",scope="site")

    def outdoor_stair(self):
        self.build.switch("Restaurant open stair")
        mesh=self.mesh
        ph={"source":["ZJ-WEST-PORTAL","ZJ-DINING-DETAIL","ZJ-DESIGN-LEVELS"],"scope":"stair"}
        wide=(16.45,18.29)
        y=(wide[0]+wide[1])*.5
        start=.54
        start_z=16.26
        up=20.02
        mid=(start_z+up)*.5
        number=11
        run=.264
        dz=(up-start_z)/22
        mesh.box("outside-restaurant-stair-start",-1.16,start,wide[0],wide[1],15.60,start_z,
                 "stone","site",walk="support",**ph)
        path=[self.ground(-3.17,y),self.ground(-1.22,y),(-.79,y,start_z),(.25,y,start_z)]
        for flight,at,z in ((1,start,start_z),(2,start+run*number+1.11,mid)):
            top=at+run*number
            for i in range(number):
                h=z+(i+1)*dz
                a=at+i*run
                mesh.box(f"outside-stair-{flight}-step-{i+1:02d}",a,a+run,*wide,h-.23,h,"stone","stair",
                         source=ph["source"],walk="support",scope="stair")
                path.append((a+run/2,y,h))
            for j,v in enumerate((16.50,18.24)):
                mesh.tube(f"outside-stair-{flight}-rail-{j}",(at,v,z+.96),(top,v,z+number*dz+.96),
                          .032,"stone","finish",walk="obstacle",**ph)
                for i in range(0,number+1,2):
                    u=at+i*run
                    h=z+i*dz
                    mesh.tube(f"outside-stair-{flight}-post-{j}-{i}",(u,v,h),(u,v,h+.98),.027,
                              "metal","finish",walk="obstacle",**ph)
                mesh.beam(f"outside-stair-{flight}-carriage-{j}",(at,v,z-.16),(top,v,z+number*dz-.15),
                          .14,.27,"slab","stair",**ph)
            landing_end=top+(1.11 if flight==1 else 1.69)
            mesh.box(f"outside-stair-landing-{flight}",top,landing_end,16.25,18.34,z+number*dz-.26,z+number*dz,
                     "stone","stair",walk="support",**ph)
            path.append((top+.35,y,z+number*dz))
            for n,v in enumerate((16.53,18.13)):
                xx=top+.52
                mesh.box(f"outside-stair-landing-{flight}-pier-{n}",xx-.11,xx+.11,v-.11,v+.11,
                         self.z(xx,v)-.07,z+number*dz-.19,"stone","column",**ph)
        path += [(8.35,y,up),(8.35,16.29,up),(8.35,15.76,up)]
        self.build.path("L2-west-dining-exterior-stair",path,.22,level=2)

    def gallery(self):
        self.build.switch("Courtyard roofs and walking surfaces")
        mesh=self.mesh
        ph={"source":SOURCES["garden"],"state":"photo_estimated","scope":"site"}
        low=16.16
        for key,a,b,c,d in [
            ("east",28.46,18.57,30.75,35.48),
            ("north",1.42,33.64,28.46,35.48),
        ]:
            mesh.box(f"court-{key}-footing",a,c,b,d,15.11,low,"slab","site",walk="support",**ph)
            mesh.box(f"court-{key}-soffit",a-.17,c+.13,b-.12,d+.05,18.86,19.105,"trim","roof",**ph)
            mesh.box(f"court-{key}-fascia",a-.21,c+.16,b-.15,d+.07,18.88,19.155,"stone","finish",**ph)
        rows=[(28.74,y) for y in (19.00,23.28,27.45,31.66,34.18)]+[(x,33.97) for x in (1.77,6.00,10.32,14.65,18.88,23.16,27.44)]
        for i,(x,y) in enumerate(rows):
            mesh.disc(f"court-pier-base-{i:02d}",x,y,low,low+.145,.189,"stone","column",**ph)
            mesh.tube(f"court-pier-shaft-{i:02d}",(x,y,low+.145),(x,y,18.78),.134,"stucco","column",
                      sides=20,radius_top=.119,**ph)
            mesh.disc(f"court-pier-cap-{i:02d}",x,y,18.76,18.883,.171,"trim","column",**ph)
            self.build.contact(f"court-column-{i+1:02d}",(x,y,low))
        for i,(a,c,B,D) in enumerate([(31.13,39.4,-1.06,-.79),(13.6,20.15,-2.65,-2.21),(4.23,6.25,26.4,27.23)]):
            for j in range(3):
                x0=a+(c-a)*j/3
                x1=a+(c-a)*(j+1)/3
                z=self.z((x0+x1)*.5,(B+D)*.5)
                mesh.box(f"garden-stone-edge-{i}-{j}",x0,x1,B,D,z-.10,z+.295,"stone","site",
                         source=SITE,scope="site")
        for j,(a,b,c,d) in enumerate([(9.1,26.1,18.9,27.6),(21.2,26.3,26.1,27.6),(15.6,19.1,24.6,20.22)]):
            for i in range(int((c-a)/.68)):
                u=a+.34+i*.66
                v=(b+d)*.5+.12*math.sin(i*2.8)
                z=self.z(u,v)
                mesh.ellipse(f"court-low-plant-{j}-{i}",(u,v,z+.17),(.83,.71,.39),"garden","site",source=SITE,scope="site")
        for q in range(7):
            u=6.49+3.13*q
            v=24.49+.51*math.sin(q*.58)
            z=self.z(u,v)
            mesh.disc(f"court-path-stepping-stone-{q}",u,v,z-.041,z+.025,.42,"paver","site",
                      source=SITE,walk="support",scope="site",sides=8)


def scene_site(build):
    work=Site(build)
    values=work.landscape()
    work.plinth()
    work.main_approaches()
    work.gallery()
    return values
