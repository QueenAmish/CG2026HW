"""Render the reconstructed 389 model and locked-camera comparisons from disk."""

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path

import bmesh
import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from layout_389 import Frame, GROUND, MAIN_ROOF, UPPER_ROOF, floor_z, room_by_number
from plan_389 import WEST_ENTRY_V, WEST_WALL, u, v, xy
from plan_access_389 import portal_view
from survey_389 import ANGLE
from lift_389 import CENTER as LIFT_U, Y0 as LIFT_FRONT, Y1 as LIFT_REAR


@dataclass(frozen=True)
class View:
    camera: tuple
    aim: tuple
    lens: float = 21.
    scale: float = 0.
    width: int = 1500
    height: int = 960
    indoors: bool = False
    shift: tuple = (0., 0.)
    roll: float = 0.


def room_view(level, camera, aim, lens=22.):
    floor=floor_z(level)
    return View((*camera[:2],floor+camera[2]),(*aim[:2],floor+aim[2]),lens,indoors=True)


def fitted_room(level, code, camera, aim, lens=22., width=1500, height=960):
    room=room_by_number(level,code)
    floor=floor_z(level)
    def xyz(p):
        tx,ty,z=p
        return (*room.xy(room.lo+room.width*tx,room.depth*ty),floor+z)
    return View(xyz(camera),xyz(aim),lens,width=width,height=height,indoors=True)


VIEWS = {
    "exterior": View((112.,-51.,65.),(37.4,35.8,15.5),scale=108.),
    "exterior_nw": View((-57.,117.,50.),(36.9,36.2,17.0),scale=100.),
    "roof": View((37.78,36.44,106.),(37.78,36.44,MAIN_ROOF),scale=89.,width=1450,height=1430),
    "roof_plant": View((4.0,81.0,59.),(38.1,57.07,30.1),scale=52.3),
    "roof_duct_detail": View((36.94,57.46,34.24),(32.65,59.74,33.18),28.1),
    "corner_ne": View((91.6,90.3,35.5),(68.8,58.55,18.3),scale=44.),
    "corner_sw": View((-22.3,-15.6,28.6),(18.7,13.3,16.),scale=51.),
    "wall_site": View((-.85,32.0,10.35),(12.20,34.9,8.9),scale=25.34),
    "courtyard_photo": View(portal_view((39.6477,30.8472,8.43)),portal_view((47.4689,48.394,13.9923)),19.86,
                            width=1542,height=868,shift=(.23911,.07263),roll=-.02651),
    "courtyard_entry": View(portal_view((47.91,33.28,9.31)),portal_view((48.43,49.35,12.69)),20.6,
                             width=1400,height=1028),
    "courtyard_opposite": View((*xy(806,631),10.04),(*xy(1242,634),17.16),16.50,
                                width=1500,height=999),
    "courtyard_portal": View((WEST_WALL-4.26,WEST_ENTRY_V+.08,9.60),(WEST_WALL+1.02,WEST_ENTRY_V,9.59),24.50,
                              width=1500,height=850,indoors=True),
    "court_south_entry": View((*xy(385,690),9.25),(*xy(606,638),12.7),19.1),
    "courtyard_oblique": View((64.,4.7,58.1),(47.65,38.51,17.2),scale=44.0),
    "access_lift_court": View((LIFT_U+7.8,LIFT_REAR+12.4,21.6),(LIFT_U,LIFT_REAR-.53,12.94),30.7,width=1280,height=1050),
    "access_lift_L1": View((LIFT_U+.14,LIFT_FRONT-3.55,floor_z(1)+1.63),
                           (LIFT_U,LIFT_FRONT+.12,floor_z(1)+1.30),22.8,width=1280,height=940,indoors=True),
    "access_lift_L2": View((LIFT_U+.14,LIFT_FRONT-3.55,floor_z(2)+1.63),
                           (LIFT_U,LIFT_FRONT+.12,floor_z(2)+1.30),22.8,width=1280,height=940,indoors=True),
    "access_lift_L3": View((LIFT_U+.14,LIFT_FRONT-3.55,floor_z(3)+1.63),
                           (LIFT_U,LIFT_FRONT+.12,floor_z(3)+1.30),22.8,width=1280,height=940,indoors=True),
    "court_louver_detail": View((*xy(424,742),17.67),(*xy(488,864),17.59),29.6),
    "interior": fitted_room(1,106,(.15,.093,2.60),(.66,.89,1.46),20.8,width=1400,height=1050),
    "106_back_to_front": fitted_room(1,106,(.51,.085,2.64),(.51,.91,1.52),18.8),
    "106_stage_to_seats": fitted_room(1,106,(.50,.977,1.61),(.50,.235,.80),13.5,width=1500,height=1000),
    "106_step_seating": fitted_room(1,106,(.70,.42,2.08),(.27,.70,1.16),23.2),
    "106_seat_detail": fitted_room(1,106,(.70,.24,2.03),(.65,.32,1.43),28.5),
    "106_ceiling_lights": fitted_room(1,106,(.37,.74,1.38),(.56,.24,3.18),19.0),
    "102_classroom": fitted_room(1,102,(.15,.094,1.62),(.70,.90,1.39),18.5),
    "213_seminar": fitted_room(2,213,(.84,.11,1.62),(.11,.74,1.36),19.1,width=1500,height=1125),
    "301_office": fitted_room(3,301,(.31,.17,1.71),(.72,.78,1.03),18.2,width=1420,height=975),
    "301_reverse": fitted_room(3,301,(.16,.82,1.66),(.58,.20,1.13),17.6,width=1420,height=975),
    "301_door": View((*xy(611,299),floor_z(3)+1.53),(*xy(610,347),floor_z(3)+1.12),24.0,width=1200,height=960,indoors=True),
    "117_partition": fitted_room(1,117,(.29,.41,1.59),(.93,.66,2.43),18.0,width=1380,height=950),
    "213_partition": fitted_room(2,213,(.41,.26,1.64),(.95,.63,2.21),21.0,width=1380,height=950),
    "405_partition": fitted_room(4,405,(.34,.42,1.64),(.92,.77,2.23),21.0,width=1380,height=950),
    "305_drawing": fitted_room(3,305,(.10,.11,1.57),(.66,.88,1.20),18.8),
    "305_hinge_detail": fitted_room(3,305,(.25,.18,1.37),(.27,.36,.71),27.2),
    "405_meeting": fitted_room(4,405,(.13,.51,1.65),(.94,.54,1.44),25.2,width=1450,height=969),
    "506_meeting": fitted_room(5,506,(.88,.52,1.62),(.07,.57,1.45),24.7,width=1500,height=1125),
    "720_meeting": fitted_room(7,720,(.13,.38,1.62),(.96,.62,1.40),19.5),
    "lobby": View((*xy(642,627),9.89),(*xy(764,611),9.86),20.4,indoors=True),
    "corridor": View((*xy(664,302),floor_z(3)+1.61),(*xy(1118,302),floor_z(3)+1.60),24.5,indoors=True),
    "door_and_room_sign": View((*xy(1280,836),floor_z(2)+1.61),(*xy(1295,869),floor_z(2)+1.52),23.2,indoors=True),
    "stairs": View((*xy(543,305),floor_z(3)+1.58),(*xy(521,228),floor_z(3)+2.02),21.9,indoors=True),
    "washroom": fitted_room(2,"NWC",(.53,.11,1.68),(.75,.83,1.12),20.1),
    "washroom_sink_detail": fitted_room(2,"NWC",(.81,.65,1.64),(.85,.96,1.04),23.4),
    "washroom_stall_detail": fitted_room(2,"NWC",(.27,.42,1.57),(.33,.86,.61),21.2),
    "section": View((-81.,14.0,43.2),(42.78,37.12,17.59),scale=74.4,width=1560,height=1050),
}


COMPARISONS = ("courtyard_photo", "courtyard_entry", "courtyard_opposite", "courtyard_portal", "roof",
               "interior", "106_back_to_front", "102_classroom", "213_seminar", "305_drawing", "405_meeting", "506_meeting")
ORTHOS = {"south":(0.,-120.,0.,97.),"east":(120.,0.,0.,82.),"north":(0.,120.,0.,97.),"west":(-120.,0.,0.,82.)}


class Review:
    def __init__(self, source, output, preview):
        bpy.ops.wm.open_mainfile(filepath=str(source / "model.blend"), load_ui=False)
        self.scene=bpy.context.scene
        self.frame=Frame()
        self.output=output
        self.preview=preview
        self.output.mkdir(exist_ok=True,parents=True)
        self.scene.render.engine="BLENDER_WORKBENCH"
        self.scene.render.threads_mode="FIXED"
        self.scene.render.threads=2
        self.scene.render.image_settings.file_format="PNG"
        self.scene.render.image_settings.color_mode="RGB"
        self.scene.render.resolution_percentage=100
        self.scene.display.render_aa="8" if preview else "16"
        self.scene.world.color=(.82,.84,.87)
        self.scene.view_settings.view_transform="Standard"
        self.shade=self.scene.display.shading
        self.shade.show_cavity=True
        self.shade.cavity_type="BOTH"
        self.shade.cavity_ridge_factor=1.08
        self.shade.cavity_valley_factor=.9
        self.shade.curvature_ridge_factor=1.10
        self.shade.curvature_valley_factor=.88
        self.shade.color_type="MATERIAL"
        self.shade.show_object_outline=False
        lights=bpy.context.preferences.studio_lights
        preset=Path(__file__).resolve().with_name("review_neutral.sl")
        if preset.name not in lights:
            lights.load(str(preset),"STUDIO")
        self.camera=self.scene.camera
        self.camera.data.clip_start=.023
        self.camera.data.clip_end=500.

    def configure_pose(self,item,world_eye=None,top=False):
        self.shade.studio_light="review_neutral.sl"
        self.shade.show_shadows=not item.indoors
        self.camera.data.type="ORTHO" if item.scale else "PERSP"
        self.camera.data.lens=item.lens
        self.camera.data.sensor_fit="HORIZONTAL"
        self.camera.data.shift_x,self.camera.data.shift_y=item.shift
        if item.scale:
            self.camera.data.ortho_scale=item.scale
        aim=Vector(self.frame.xyz(item.aim))
        eye=Vector(self.frame.xyz(item.camera)) if world_eye is None else aim+Vector(world_eye)
        self.camera.location=eye
        if top:
            self.camera.rotation_euler=(0.,0.,ANGLE)
        else:
            aim_rotation=(aim-eye).to_track_quat("-Z","Y")
            self.camera.rotation_euler=(aim_rotation @ Quaternion((0.,0.,1.),item.roll)).to_euler()
        self.scene.render.resolution_x=item.width if not self.preview else round(item.width*.67)
        self.scene.render.resolution_y=item.height if not self.preview else round(item.height*.67)
        bpy.context.view_layer.update()

    def place(self,name,item,world_eye=None,top=False):
        self.configure_pose(item,world_eye,top)
        self.scene.render.filepath=str(self.output/f"{name}.png")
        bpy.ops.render.render(write_still=True)

    def floor(self,level):
        excluded = [c for c in self.scene.collection.children if c.name != "Campus_Model" and c.name != "Review"]
        layers=list(bpy.data.collections["Campus_Model"].children)
        shelves=[o for o in bpy.data.collections[f"L{level}"].all_objects
                 if o.get("role")=="ceiling" or o.get("component_id","").endswith("-access-lift-display-cap")]
        tint={
            "interior":(.51,.52,.51),"plaster":(.44,.45,.45),"floor":(.84,.84,.82),
            "desk_surface":(.62,.61,.58),"upholstery":(.48,.50,.50),"ceramic":(.81,.81,.79),
        }
        base={key:tuple(bpy.data.materials[key].diffuse_color) for key in tint}
        for key,rgb in tint.items():
            bpy.data.materials[key].diffuse_color=(*rgb,1.)
        for c in excluded:
            c.hide_render=True
        for c in layers:
            c.hide_render=c.name!=f"L{level}"
        for o in shelves:
            o.hide_render=True
        z=floor_z(level)
        if level<7:
            view=View((37.46,36.42,z+88.),(37.46,36.42,z),scale=85.8,width=1530,height=1330,indoors=True)
        else:
            view=View((26.2,59.47,z+57.),(26.2,59.47,z),scale=30.,width=1580,height=850,indoors=True)
        self.place(f"floor_L{level}",view,top=True)
        for c in [*excluded,*layers]:
            c.hide_render=False
        for o in shelves:
            o.hide_render=False
        for key,rgba in base.items():
            bpy.data.materials[key].diffuse_color=rgba

    def section(self):
        cut=Vector(self.frame.xyz((40.76,38.,12.)))
        direction=Vector((*self.frame.long,0.))
        bpy.context.view_layer.update()
        for obj in self.scene.objects:
            if obj.type!="MESH":
                continue
            distances=[(obj.matrix_world@Vector(p)-cut).dot(direction) for p in obj.bound_box]
            if max(distances)<0.:
                obj.hide_render=True
            elif min(distances)<0.:
                inv=obj.matrix_world.inverted()
                m=bmesh.new()
                m.from_mesh(obj.data)
                args=[*m.verts,*m.edges,*m.faces]
                plane=bmesh.ops.bisect_plane(m,geom=args,dist=.00004,plane_co=inv@cut,
                        plane_no=(inv.to_3x3()@direction).normalized(),clear_inner=True,clear_outer=False)
                border=[e for e in plane["geom_cut"] if isinstance(e,bmesh.types.BMEdge) and e.is_boundary]
                if border and obj.get("role") not in {None,"site","trim","window"}:
                    bmesh.ops.holes_fill(m,edges=border,sides=0)
                m.to_mesh(obj.data)
                m.free()
        self.place("section",VIEWS["section"])

    def render(self,names):
        for name in names:
            if name in ORTHOS:
                dx,dy,dz,scale=ORTHOS[name]
                aim=(35.625,35.15,18.55)
                view=View(aim,aim,scale=scale,width=1550,height=705)
                self.place(name,view,world_eye=(dx,dy,dz))
            elif name.startswith("floor_L"):
                self.floor(int(name[-1]))
            elif name=="section":
                self.section()
            else:
                self.place(name,VIEWS[name],top=name=="roof")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("views",nargs="*")
    parser.add_argument("--preview",action="store_true")
    parser.add_argument("--output",type=Path)
    parser.add_argument("--before",type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    source=args.folder.resolve()
    out=(args.output or source/"visual").resolve()
    all_names=[*ORTHOS,*(name for name in VIEWS if name!="section"),*(f"floor_L{i}" for i in range(1,8)),"section"]
    if args.before:
        shots=args.views or COMPARISONS
        Review(args.before.resolve(),out/"before",args.preview).render(shots)
        Review(source,out/"after",args.preview).render(shots)
        (out/"camera_parameters.json").write_text(json.dumps({name:vars(VIEWS[name]) for name in shots},indent=2)+"\n",encoding="utf-8")
    else:
        Review(source,out,args.preview).render(args.views or all_names)


if __name__=="__main__":
    main()
