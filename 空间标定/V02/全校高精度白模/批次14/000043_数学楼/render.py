"""Open the final blend and regenerate neutral, untextured review views."""

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector


ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from building_data import LEVELS

SIZES={
    "elevation":(1440,780), "overview":(1472,1024),
    "plan":(1552,856), "close":(1350,955), "section":(1552,848),
}


class Frame:
    def __init__(self,root):
        self.root=root
        self.meta=json.loads((root/"model.json").read_text(encoding="utf-8"))
        bpy.ops.wm.open_mainfile(filepath=str(root/"model.blend"),load_ui=False)
        self.scene=bpy.data.scenes[self.meta["scene"]]
        self.cam=self.scene.camera
        self.objects=list(bpy.data.collections["Campus_Model"].all_objects)
        self.origin=Vector(self.meta["local_origin_xy_m"])
        self.u=Vector(self.meta["local_x_axis_world"])
        self.v=Vector(self.meta["local_y_axis_world"])
        self.w=self.meta["frozen_perimeter_local_m"][1]
        self.d=self.meta["frozen_perimeter_local_m"][3]
        self.cx,self.cy=self.w/2,self.d/2
        self.room={r["id"]:r for r in self.meta["rooms"]}
        self.specs={}
        self.cap=bpy.data.materials.new("Review section face")
        self.cap.diffuse_color=(.52,.512,.49,1)
        self.cut_meshes=[]

    def world(self,x,y,z):
        a=self.origin+self.u*x+self.v*y
        return Vector((a.x,a.y,z))

    def camera(self,name,where,at,size="close",scale=None,lens=29,near=.045,mode="full",
               keep_level=None,world_eye=None):
        self.specs[name]={
            "camera_local":where,"target_local":at,"orthographic_m":scale,"focal_length_mm":lens,
            "clip_start_m":near,"image_size_px":SIZES[size],"view_mode":mode,
            "level_index":keep_level,"world_eye":world_eye,
        }

    def arrangement(self):
        w,d,cx,cy=self.w,self.d,self.cx,self.cy
        z=LEVELS[0]
        for k,(name,vec) in enumerate((("south",(0,-72)),("east",(78,0)),
                                      ("north",(0,72)),("west",(-78,0)))):
            from_here=(cx,cy,29.4)
            target=self.world(*from_here)
            eye=(target.x+vec[0],target.y+vec[1],target.z)
            self.camera(name,from_here,from_here,"elevation",64 if k%2==0 else 37,mode="elevation",world_eye=eye)
        self.camera("exterior",(w+28,-64,53),(cx,cy-.6,27.9),"overview",69)
        self.camera("roof",(cx+8,-27,85),(cx,cy,30),"overview",64)
        self.camera("roof_hip_detail",(-4,4,55),(8,cy,36),"close",22)
        self.camera("corner_southwest",(-18,-16,36),(7,4,26.9),"close",31)
        self.camera("corner_northeast",(w+18,d+15,34),(w-6,d-4,28.2),"close",30)
        self.camera("entry",(cx-7.9,-16,24.8),(cx,-.7,23.3),"close",17.2)
        self.camera("wall_site",(-19,-21,26.2),(10,3,22.4),"close",38)
        self.camera("section",(cx,-72,28.45),(cx,cy,28.45),"section",57,
                    mode="section")
        self.camera("interior",(4.55,-24,42.2),(12.4,cy,20.96),"overview",37,
                    mode="floor",keep_level=0)
        for k,z in enumerate(LEVELS,1):
            self.camera(f"floor_L{k}",(cx,cy,z+69),(cx,cy,z),"plan",56.5,
                        mode="floor",keep_level=k-1)
        z=LEVELS[0]
        self.camera("foyer",(cx+.18,1.46,z+1.65),(cx-.1,7.9,z+1.59),"close",lens=24,mode="inside")
        self.camera("corridor",(cx+16,cy+.13,LEVELS[1]+1.68),(cx-15,cy+.015,LEVELS[1]+1.57),
                    "close",lens=24,mode="inside")
        self.camera("stairs",(11.85,cy+.47,z+1.56),(10.80,17.50,z+1.82),"close",lens=25,mode="inside")
        for view,key in (("room_104","L1-west_classroom"),("first_floor_meeting","L1-south_meeting"),
                         ("room_210","L2-seminar"),
                         ("reading_room","L3-reading"),("computing_room","L4-west_lab"),
                         ("washroom","L2-wc")):
            r=self.room[key]
            x0,x1,y0,y1=r["bounds_local_m"]
            z=LEVELS[int(r["level"][1:])-1]
            depth=y1-y0
            eye=(x1-.64,y0+.82,z+1.70)
            at=(x0+1.38,y0+depth*.57,z+1.19)
            if view in {"room_104","computing_room"}:
                eye=(x0+.64,y0+.82,z+1.70)
                at=(x1-1.38,y0+depth*.57,z+1.19)
            if view=="first_floor_meeting":
                eye=(x1-1.08,y1-1.71,z+1.48)
                at=(x0+1.44,y0+depth*.45,z+1.53)
            if view=="washroom":
                eye=(x0+.59,y0+.62,z+1.73)
                at=((x0+x1)/2,y1-1.16,z+1.16)
            self.camera(view,eye,at,"close",lens=23 if view!="computing_room" else 21,mode="inside")

    def cut(self,obj,point,normal,discard_positive):
        corners=[obj.matrix_world@Vector(q) for q in obj.bound_box]
        signed=[(p-point).dot(normal) for p in corners]
        if (min(signed)>=0 if discard_positive else max(signed)<=0):
            obj.hide_render=True
            return
        if not min(signed)<-1.e-5<max(signed):
            return
        mesh=obj.data.copy()
        before=obj.data
        obj.data=mesh
        self.cut_meshes.append((obj,before,mesh))
        mat=len(mesh.materials)
        mesh.materials.append(self.cap)
        bm=bmesh.new()
        bm.from_mesh(mesh)
        loc=obj.matrix_world.inverted()@point
        n=(obj.matrix_world.inverted().to_3x3()@normal).normalized()
        result=bmesh.ops.bisect_plane(
            bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
            dist=1.e-6,plane_co=loc,plane_no=n,
            clear_inner=not discard_positive,clear_outer=discard_positive,
        )
        edge=[el for el in result["geom_cut"]
              if isinstance(el,bmesh.types.BMEdge) and el.is_valid and el.is_boundary]
        if edge and obj.get("view_group")!="terrain":
            for face in bmesh.ops.holes_fill(bm,edges=edge,sides=0)["faces"]:
                face.material_index=mat
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()

    def draw(self,name):
        s=self.specs[name]
        mode,k=s["view_mode"],s["level_index"]
        for obj in self.objects:
            if mode=="floor":
                obj.hide_render=(obj.get("level_index")!=k or obj.get("view_group") in {"ceiling"})
                if obj.get("level_index")==k-1 and obj.get("view_group")=="stairs":
                    obj.hide_render=False
                if not obj.hide_render:
                    self.cut(obj,self.world(self.cx,self.cy,LEVELS[k]+1.49),Vector((0,0,1)),True)
            elif mode=="section":
                obj.hide_render= obj.get("view_group") in {"terrain","rainwater"}
                if not obj.hide_render:
                    self.cut(obj,self.world(self.cx,self.cy+4.69,27),Vector((self.v.x,self.v.y,0)),False)
            elif mode=="elevation":
                obj.hide_render=obj.get("view_group")=="terrain"
            else:
                obj.hide_render=False
        self.scene.display.shading.show_shadows=mode in {"full","elevation"}
        self.scene.display.shading.light="FLAT" if mode=="floor" else "STUDIO"
        self.scene.display.shading.studio_light="paint.sl" if mode!="inside" else "studio.sl"
        location=Vector(s["world_eye"]) if s["world_eye"] else self.world(*s["camera_local"])
        target=self.world(*s["target_local"])
        direction=target-location
        if direction.xy.length<.0001 and direction.z<0:
            # Keep the historical south wall horizontal at the bottom of the plan.
            self.cam.rotation_euler=(0,0,math.atan2(self.u.y,self.u.x))
        else:
            self.cam.rotation_euler=direction.to_track_quat("-Z","Y").to_euler()
        self.cam.location=location
        if s["orthographic_m"]:
            self.cam.data.type="ORTHO"
            self.cam.data.ortho_scale=s["orthographic_m"]
        else:
            self.cam.data.type="PERSP"
            self.cam.data.lens=s["focal_length_mm"]
        self.cam.data.clip_start=s["clip_start_m"]
        self.cam.data.clip_end=300
        self.scene.render.resolution_x,self.scene.render.resolution_y=s["image_size_px"]
        self.scene.render.filepath=str(self.root/"visual"/(name+".png"))
        bpy.context.view_layer.update()
        bpy.ops.render.render(write_still=True)
        for obj,before,mesh in self.cut_meshes:
            obj.data=before
            bpy.data.meshes.remove(mesh)
        self.cut_meshes.clear()


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root",type=Path,default=ROOT)
    ap.add_argument("--views",nargs="*")
    args=ap.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    root=args.root.resolve()
    (root/"visual").mkdir(exist_ok=True)
    app=Frame(root)
    app.arrangement()
    for name in (args.views or app.specs):
        app.draw(name)
    (root/"render_views.json").write_text(json.dumps(app.specs,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()

