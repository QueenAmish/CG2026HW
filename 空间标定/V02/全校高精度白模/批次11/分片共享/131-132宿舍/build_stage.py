"""Independently source both U-plan models on the sealed batch-eight geometry."""

import json
import bpy
import build_yard as foundation
from courtyard_variant import CourtyardFrame
from white_mesh import Geometry, frame_opening,glazing


class CourtyardDorm(foundation.Yard):
    def __init__(self,folder,scene):
        super().__init__(folder,scene)
        self.lift=None
        if settings:=self.opt.get("elevator_attachment"):
            from lift_parts import Lift
            self.lift=Lift(self,settings)

    def site_and_entrance(self):
        super().site_and_entrance()
        if self.gate.side=="south":
            for item in self.b.site.objects:
                if item.get("component_id") in ("entry-podium-and-real-stairs","entry-handrail","entry-mounted-canopy"):
                    item.data.flip_normals()

    def perimeter(self,n,z,cap,wall,frames,panes,decor):
        b=self.b
        rooms=[(l,r,(l+r)/2.) for l,r in zip(self.bays,self.bays[1:])]
        single=self.opt["south_reveal"]=="large-centered"
        south=[]
        for i,(left,right,m) in enumerate(rooms):
            if n==0 and self.gate.side=="south" and left<self.gate.lateral<right:
                x=self.gate.lateral
                opening=(x-.996,x+.996,z,z+2.429)
                south.append(opening)
                frame_opening(frames,opening,.078,.121,open_floor=True)
                frames.box(x+.903,x+.946,-.719,.160,z+.015,z+2.381)
                continue
            centers=[m] if single else [m-1.07,m+1.07]
            for pos in centers:
                w=1.23 if single else .801
                opening=(pos-w,pos+w,z+(.826 if single else .976),z+2.341)
                south.append(opening)
                glazing(frames,panes,opening,.075,.099,panes=3 if single else 2,transom=single)
                decor.chamfer_box(opening[0]-.102,opening[1]+.102,-.163,.041,opening[2]-.076,opening[2],.013)
                decor.chamfer_box(opening[0]-.093,opening[1]+.093,-.183,.019,opening[3],opening[3]+.081,.016)
                if single:
                    for k in range(1,6):
                        x=opening[0]+2*w*k/6.
                        frames.tube((x,.029,opening[2]+.041),(x,.029,opening[3]-.059),.011)
        b.wall_bands(wall,0,self.l,0,.232,z,cap,south)
        decor.chamfer_box(0,self.l,-.063,.022,cap-.093,cap-.039,.010)
        north=[]
        portal=self.lift.shell_portal(z) if self.lift else None
        for _,_,m in rooms:
            width=1.30 if single else .91
            if not self.w+.22<m-width<m+width<self.e-.22:
                continue
            if portal and m+width>=portal[0]-.105 and m-width<=portal[1]+.105:
                continue
            op=(m-width,m+width,z+1.14,z+2.24)
            north.append(op)
            glazing(frames,panes,op,self.s-.15,.085,panes=3 if single else 2)
            decor.chamfer_box(op[0]-.062,op[1]+.062,self.s-.02,self.s+.134,z+1.041,z+1.132,.013)
        if portal:
            north.append(portal)
            frame_opening(frames,portal,self.s-.157,.121,open_floor=True)
        b.wall_bands(wall,self.w,self.e,self.s-.23,self.s,z,cap,north)
        for left,right in ((0.,self.w),(self.e,self.l)):
            center=(left+right)/2.
            wing=[(center+a-.66,center+a+.66,z+1.233,z+2.359) for a in (-1.313,1.313)]
            b.wall_bands(wall,left,right,self.d-.238,self.d,z,cap,wing)
            for op in wing:
                glazing(frames,panes,op,self.d-.143,.083,panes=2)
                for j in range(4):
                    y=z+1.8+j*.121
                    decor.box(op[0]+.045,op[1]-.043,self.d-.073,self.d+.061,y,y+.021)
        for u in (self.w-.214,self.e):
            windows=[(self.s+a,self.s+a+1.22,z+1.27,z+2.244) for a in (.96,3.65)]
            b.wall_bands(wall,self.s,self.d-.238,u,u+.214,z,cap,windows,axis="y")
            for op in windows:
                glazing(frames,panes,op,u+.07,.080,axis="y",panes=2)
        for u in (0.,self.l-.231):
            windows=[(1.69,3.58,z+1.16,z+2.279),
                     (self.s+1.26,self.s+2.782,z+1.01,z+2.285),
                     (self.s+3.72,self.s+4.771,z+1.048,z+2.228)]
            if n==0 and u==0. and self.gate.side=="west":
                op=(self.cy-.991,self.cy+.991,z,z+2.42)
                windows.append(op)
                frame_opening(frames,op,.055,.121,axis="y",open_floor=True)
                frames.box(.087,.935,self.cy+.884,self.cy+.926,z+.013,z+2.353)
            for op in windows:
                if op[2]>z:
                    glazing(frames,panes,op,u+.069,.085,axis="y",panes=2,transom=True)
            b.wall_bands(wall,0,self.d-.238,u,u+.232,z,cap,windows,axis="y")

    def storey(self,n):
        super().storey(n)
        level=f"L{n+1}"
        z=self.floors[n]
        if self.b.tag=="D131":
            fixture=Geometry()
            for l,r in zip(self.bays,self.bays[1:]):
                x=(l+r)/2.+.459
                lower,upper=self.c-.772,self.c+.003
                fixture.tube((x,lower,z+.178),(x,upper,z+2.073),.015)
                fixture.tube((x,upper,z+.178),(x,lower,z+2.073),.015)
            self.b.create(level+"-room-door-bracing",fixture,"door","metal",state="photo_estimated",
                          src=["D131-DOOR","D131-DESIGN"],walk="obstacle")
        if self.lift:
            for item in self.b.active_floor.objects:
                if item.get("fixture_kind") in ("bed","desk","wardrobe","chair"):
                    item["evidence_state"]="inferred"
                    item["source_ids_json"]='["D132-FIT","D132-DESIGN"]'
            self.lift.add_floor(n)

    def roof(self):
        super().roof()
        if self.lift:
            self.lift.add_top()

    def run(self):
        data=super().run()
        if self.lift:
            data.update(self.lift.manifest())
            for level in data["levels"]:
                level["existence_state"]="documented"
                level["existence_sources"]=["D132-PLAN","D132-LIFT"]
        return data


def build(folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.name="Courtyard Dorm White Model"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.
    foundation.YardPlan=CourtyardFrame
    dorm=CourtyardDorm(folder,scene)
    manifest=dorm.run()
    foundation.camera_preview(dorm,scene)
    scene["display_name"]=manifest["display_name"]
    scene["part_id"]=manifest["part_id"]
    (folder/"model.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/"model.blend"),compress=True)
    print(manifest["display_name"],manifest["dorm_capacity_basis"])
