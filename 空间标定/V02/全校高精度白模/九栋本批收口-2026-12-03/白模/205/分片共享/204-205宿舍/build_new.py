"""Create the East Gate dormitory display from source coordinates and editable components."""

import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE/'reference')]
from build_suites import SuiteDorm
from build_yard import camera_preview
from facades import shell
from roof_plant import roof_plant
from rooms_new import FurnishedSuites
from white_mesh import Geometry


class EastGateDorm(SuiteDorm):
    def __init__(self, folder, scene):
        super().__init__(folder,scene)
        self.bays=FurnishedSuites(self)
        spec={
            "plaster":(.76,.76,.74),"interior":(.86,.86,.83),"pane":(.49,.55,.58),
            "window":(.36,.39,.40),"structure":(.64,.65,.64),"base":(.55,.55,.54),
            "ground":(.69,.70,.67),"paving":(.72,.73,.72),"floor":(.78,.78,.75),
            "bed":(.62,.62,.59),"furniture":(.74,.72,.68),"pilaster":(.82,.82,.80),
            "ceramic":(.93,.92,.90),"roof":(.66,.67,.66),"metal":(.48,.50,.51),
        }
        for material,rgb in spec.items():
            self.b.materials[material].diffuse_color=(*rgb,1.0)
        if self.b.tag=="D205":
            w=self.opt["west_end_wing_m"]
            e=self.l-self.opt["east_end_wing_m"]
            depth=self.opt["end_wing_north_m"]
            self.shoulders=((0.,w,depth),(w,e,self.s),(e,self.l,depth))
        self.roof_contacts=[]
        self.tank_assembly=None

    def perimeter(self,level,n,z,cap):
        shell(self,level,n,z,cap)

    def roof(self):
        self.b.active_floor=self.b.roof
        self.deck("roof-structure",self.top,False)
        z=self.top
        parapet, gutter, flash = (Geometry() for _ in range(3))
        corners=[tuple(p) for p in self.shell[:-1]]
        section=[(.008,z-.007),(.208,z-.007),(.208,z+.681),(.264,z+.694),
                 (.264,z+.745),(-.043,z+.745),(-.043,z+.692),(.008,z+.676)]
        rings=[]
        for offset,height in section:
            points=[]
            for i,(x,y) in enumerate(corners):
                a=Vector((x-corners[i-1][0],y-corners[i-1][1])).normalized()
                b=Vector((corners[(i+1)%len(corners)][0]-x,corners[(i+1)%len(corners)][1]-y)).normalized()
                points.append((x-offset*(a.y+b.y),y+offset*(a.x+b.x),height))
            rings.append(points)
        n=len(corners)
        sides=[(i*n+k,((i+1)%len(rings))*n+k,((i+1)%len(rings))*n+(k+1)%n,i*n+(k+1)%n)
               for i in range(len(rings)) for k in range(n)]
        parapet.push([p for row in rings for p in row],sides)
        for y in (.43,self.s-.35):
            gutter.box(.226,self.l-.26,y-.05,y+.052,z-.008,z+.020)
            for x in (1.12,19.27,self.l-1.18):
                gutter.tube((x,y,z+.017),(x,y,z+.038),.094,18)
                for off in (-.059,-.031,0,.031,.059):
                    flash.box(x+off-.007,x+off+.007,y-.062,y+.061,z+.037,z+.041)
        self.b.create("roof-parapet-and-coping",parapet,"roof","pilaster",src=[self.b.tag+"-AERIAL-2024",self.b.tag+"-DESIGN"],state="photo_estimated")
        self.b.create("roof-edge-drain-channels",gutter,"trim","metal")
        self.b.create("roof-drain-inlet-grilles",flash,"equipment","metal")
        self.roof_contacts=roof_plant(self)
        self.lift.add_top()
        plant_top = self.tank_assembly["highest_elevation_m"] if self.tank_assembly else self.top+1.932
        self.max_top=max(self.max_top,plant_top)

    def run(self):
        data=super().run()
        data["roof_mesh_support_checks"]=self.roof_contacts
        baseline = self.b.tag+"-V02-B12-REBUILD-R02"
        data["geometry_design_variant"]["display_revision"] = baseline
        if self.tank_assembly:
            variant = data["geometry_design_variant"]
            variant["baseline_display_revision"] = baseline
            variant["display_revision"] = baseline+"-ROOF-01"
            data["roof_tank_assembly"] = self.tank_assembly
        if self.opt.get("verified_elevator_layout"):
            variant=data["geometry_design_variant"]
            variant["baseline_display_revision"]=variant["display_revision"]
            variant["display_revision"]=variant["display_revision"]+"-LIFT-VERIFIED-2025-CLEAR-THRESHOLDS"
            variant["lift_registration_source"]="D205-VERIFIED-2025"
        data["geometry_design_variant"]["interiors_evidence_scope"]="2026房型、2023套型与抽查六层房号，排布与家具精尺寸为推定"
        data["evidence_scope"]={"north_east_upper":"photo_estimated","south_and_west":"inferred","lift_footprint":"documented"}
        for r in data["rooms"]:
            if r["use"]=="dormitory":
                r.update({"documented_occupancy":r["design_beds"],"layout_state":"inferred",
                          "occupancy_source":self.b.tag+"-FIT"})
        return data


def save(folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.name="East Gate Dormitory"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.
    project=EastGateDorm(folder,scene)
    data=project.run()
    camera_preview(project,scene)
    scene["part_id"]=data["part_id"]
    scene["display_name"]=data["display_name"]
    (folder/"model.json").write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8",newline="\n")
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/"model.blend"),compress=True)
    print(data["display_name"],data["dorm_capacity_basis"])
