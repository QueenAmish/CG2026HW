"""Reopen 119 and render its west approach, suites, and model sections."""

import argparse
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from render_single import SingleReview,render_yard
from single_frame import SinglePlatePlan

render_yard.YardPlan=SinglePlatePlan


class PrivateSuiteReview(SingleReview):
    def exteriors(self):
        super().exteriors()
        z,d,l=self.z,self.d,self.l
        self.render("entry_site_context",(l*.33,d*.53,z+5.58),(-30,d+21,z+23.7),scale=l+10.75,res=(1530,1020))
        self.render("south_balcony_row",(l*.355,.81,z+5.28),(l*.285,-22,z+8.69),scale=23.4,res=(1480,940))
        self.render("north_recesses",(l*.54,d-.49,z+5.8),(l*.44,d+23,z+9.47),scale=23.4,res=(1460,950))

    def interiors(self):
        shades=self.scene.display.shading
        last=shades.studio_light,shades.show_shadows
        shades.studio_light,shades.show_shadows="studio.sl",False
        level=self.model["levels"][2]
        z=level["floor_z_m"]
        rooms={room["id"]:room for room in self.model["rooms"] if room["level"]==level["id"]}
        dorm=rooms["L3-dorm-S04"]
        left,near,right,far=dorm["local_bounds_m"]
        x=left+1.335
        self.render("interior",(x,near+.4,z+1.15),(left+.79,far-.32,z+1.55),lens=17.,res=(1470,990))
        self.render("furniture_close",(right-.66,2.02,z+1.16),(left+.58,3.53,z+1.5),lens=18.4,res=(1410,970))
        a,b,c,d=rooms[dorm["bathroom_id"]]["local_bounds_m"]
        same=(a+c)*.5
        self.render("private_bath",(same,d-.32,z+1.29),(same,b+.06,z+1.55),lens=14.3,res=(1320,1000))
        self.render("private_bath_fixture",(a+.24,b+.89,z+.86),(c-.238,d-.2,z+1.414),lens=15.7,res=(1320,960))
        a,b,c,d=rooms[dorm["balcony_id"]]["local_bounds_m"]
        self.render("balcony",(c-.43,.32,z+1.01),(a+.45,.67,z+1.53),lens=16.1,res=(1390,985))
        self.render("balcony_entry",(x,.38,z+1.12),(x+.15,2.47,z+1.53),lens=19.1,res=(1430,955))
        north=rooms["L3-dorm-N07"]
        a,b,c,d=north["local_bounds_m"]
        self.render("north_suite",(a+1.39,d-.33,z+1.11),(a+.75,b+.31,z+1.55),lens=16.2,res=(1420,960))
        cy=self.opts["corridor_center_m"]
        self.render("corridor",(8.12,cy,z+1.435),(self.l-.86,cy+.09,z+1.54),lens=20.,res=(1440,960))
        lift=self.l*self.opts["lift_fraction"]
        self.render("elevator",(lift,4.92,z+1.15),(lift+.68,7.13,z+1.62),lens=17.4,res=(1400,970))
        self.render("elevator_car",(lift,3.49,z+1.22),(lift+.05,5.91,z+1.61),lens=15.6,res=(1400,970))
        self.render("service_room",(lift-.61,1.18,z+1.11),(lift+1.75,2.30,z+1.57),lens=15.7,res=(1390,970))
        self.render("stairs",(1.12,2.68,z+1.125),(1.01,5.027,z+1.58),lens=19.7,res=(1380,965))
        shades.studio_light,shades.show_shadows=last

    def lift_section(self):
        if not self.requested("section_lift"):
            return
        self.__init__(self.root,self.filter)
        x=self.l*self.opts["lift_fraction"]
        origin=self.point((x,self.d*.5,self.z))
        vector=(self.point((x+1.,self.d*.5,self.z))-origin).normalized()
        bpy.context.view_layer.update()
        for obj in self.scene.objects:
            if obj.type!="MESH":
                continue
            distances=[(obj.matrix_world@Vector(p)-origin).dot(vector) for p in obj.bound_box]
            if max(distances)<1e-5:
                obj.hide_render=True
            elif min(distances)<-1e-5:
                inverse=obj.matrix_world.inverted()
                normal=(obj.matrix_world.to_3x3().transposed()@vector).normalized()
                mesh=bmesh.new()
                mesh.from_mesh(obj.data)
                bmesh.ops.bisect_plane(mesh,geom=[*mesh.verts,*mesh.edges,*mesh.faces],dist=.00008,
                                       plane_co=inverse@origin,plane_no=normal,clear_inner=True,clear_outer=False)
                mesh.to_mesh(obj.data)
                mesh.free()
        center_z=(self.z+self.cap)*.5
        self.render("section_lift",(x,self.d*.55,center_z),(x-64,self.d*.55,center_z),scale=25.7,res=(1260,1120))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building",type=Path)
    parser.add_argument("--views",nargs="+")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    review=PrivateSuiteReview(args.building.resolve(),args.views)
    review.exteriors()
    review.interiors()
    review.plans()
    review.section()
    review.lift_section()
