"""Create review images by reopening each delivered Blender model."""

import argparse
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

here = Path(__file__).resolve().parent
shared = here.parent
sys.path[:0] = [str(here), str(shared/'124-125宿舍'), str(shared/'批八构件基准')]
from plan_120 import CourtyardFrame
from render_gallery import GalleryReview
import render_yard


class Review122(GalleryReview):
    def __init__(self, root, views=None):
        super().__init__(root, views)
        self.f.corridor_south = 10.1
        self.f.corridor_y = 11.36

    def exteriors(self):
        super().exteriors()
        length,d,z = self.l,self.d,self.z
        self.render('corner_nw',(5.26,d-.25,z+5.22),(-11.1,d+18.1,z+9.4),scale=18.9,res=(1380,1010))
        self.render('entry_approach',(6.2,d+4.9,z+.36),(-5.51,d+15.7,z+5.49),
                    scale=17.5,res=(1380,960))
        self.render('north_gallery_overview',(length*.48,d+.21,z+7.09),(length*.64,d+37.7,z+10.08),
                    scale=42.9,res=(1580,940))

    def interiors(self):
        shades = self.scene.display.shading
        settings = shades.studio_light, shades.show_shadows
        shades.studio_light, shades.show_shadows = 'studio.sl', False
        floor = self.model['levels'][2]['floor_z_m']
        second = self.model['levels'][1]['floor_z_m']
        room = next(room for room in self.model['rooms'] if room['id'] == 'L3-dormitory-04')
        left,_,right,_ = room['local_bounds_m']
        center = (left+right)/2
        entrance = room['entry_x_m']
        self.render('interior',(center,2.08,floor+1.16),(entrance-.082,6.595,floor+1.52),lens=16.8,res=(1510,990))
        self.render('furniture_close',(left+1.06,4.59,floor+1.27),(center+.285,2.29,floor+1.54),
                    lens=17.7,res=(1440,980))
        bath = next(x for x in self.model['rooms'] if x['id'] == room['private_bathroom_id'])
        x0,y0,x1,y1 = bath['local_bounds_m']
        self.render('private_bath',((x0+x1)/2-.06,y1-.56,floor+1.01),(x1-.25,y0+.38,floor+1.59),
                    lens=14.8,res=(1240,1020))
        self.render('balcony',(right-.58,.53,floor+1.05),(left+.58,1.09,floor+1.53),lens=16.3,res=(1390,980))
        self.render('balcony_entry',(center,.43,floor+1.06),(center-.022,3.18,floor+1.62),lens=18.3,res=(1330,955))
        self.render('corridor',(26.10,10.91,second+1.43),(9.05,11.92,second+1.6),lens=16.5,res=(1470,980))
        self.render('corridor_reverse',(13.42,10.99,second+1.43),(42.67,11.72,second+1.66),
                    lens=18.5,res=(1470,980))
        self.render('stairs',(1.31,5.61,floor+1.22),(2.30,8.66,floor+1.61),lens=17.6,res=(1330,950))
        lift = self.model['elevator_display']['local_shaft_bounds_m']
        x = (lift[0]+lift[2])/2
        self.render('elevator',(x,lift[3]+.06,self.z+1.1),(x+.54,12.23,self.z+1.57),lens=16.4,res=(1330,980))
        self.render('elevator_car',(x,lift[1]+.44,self.z+1.35),(x+.19,lift[3]+.34,self.z+1.6),
                    lens=16.4,res=(1300,980))
        self.render('duty_room',(7.18,4.62,self.z+1.16),(4.63,6.48,self.z+1.62),lens=17.8,res=(1320,940))
        self.render('power_room',(self.l-3.82,4.19,self.z+1.1),(self.l-6.26,7.03,self.z+1.56),
                    lens=19,res=(1290,940))
        shades.studio_light, shades.show_shadows = settings


class Review120(render_yard.Review):
    def __init__(self, root, views=None):
        render_yard.YardPlan = CourtyardFrame
        super().__init__(root,views)

    def exteriors(self):
        length,d,z = self.l,self.d,self.z
        center = (length*.5,d*.47,z+11.58)
        for name,axis,scale,resolution in [
            ('south',(0,-100,0),56.,(1620,1050)),('north',(0,100,0),56.,(1620,1050)),
            ('west',(-100,0,0),37.8,(1300,1075)),('east',(100,0,0),37.8,(1300,1075)),
        ]:
            self.render(name,center,(0,0,0),scale=scale,res=resolution,global_direction=axis)
        self.render('exterior',center,(length+52,-78,z+59),scale=62.7,res=(1560,1050))
        self.render('roof',(length*.5,d*.5,self.cap),(length*.5,d*.5,self.cap+93),
                    scale=54.8,res=(1560,1030),top=True)
        self.render('roof_oblique',(length*.5,d*.5,self.cap-1.7),(length+28,-13,self.cap+58),
                    scale=57.2,res=(1580,1040))
        self.render('courtyard_aerial',(27.41,d*.50,z+12.6),(length-3.8,-12.7,z+53),
                    scale=47.7,res=(1570,1020))
        self.render('corner_sw',(5.18,4.43,z+5.47),(-15.7,-16.4,z+8.23),scale=22.4,res=(1380,985))
        self.render('corner_ne',(length-4.69,d-4.26,z+4.75),(length+15,d+17.2,z+8.9),
                    scale=23,res=(1380,985))
        self.render('arc_east',(length,d*.50,z+6.5),(length+30,d*.57,z+8.3),scale=15.5,res=(1300,960))
        self.render('arc_west',(0.,d*.50,z+6.0),(-28,d*.35,z+8.3),scale=16.7,res=(1300,960))
        self.render('wall_site',(1.95,d*.51,z+.64),(-10,d*.41,z+3.18),scale=14.0,res=(1400,970))
        x = self.f.door(self.opts).lateral
        self.render('entry',(x,-.88,z+1.12),(x+4.75,-8.3,z+2.89),scale=10.0,res=(1400,960))
        self.render('entry_approach',(x,-1.90,z+.86),(x-6.7,-14.4,z+5.54),scale=14.6,res=(1400,930))

    def interiors(self):
        settings = self.scene.display.shading
        backup = settings.studio_light, settings.show_shadows
        settings.studio_light,settings.show_shadows = 'studio.sl',False
        room_db = {room['id']:room for room in self.model['rooms']}
        z = self.model['levels'][2]['floor_z_m']
        room = room_db['L3-south-dormitory-05']
        a,_,b,_ = room['local_bounds_m']
        mid = (a+b)/2
        self.render('interior',(mid,1.78,z+1.10),(mid+.26,6.48,z+1.58),lens=15.6,res=(1500,980))
        self.render('furniture_close',(b-.79,2.4,z+1.145),(mid+.04,5.41,z+1.63),lens=16.5,res=(1430,965))
        self.render('north_dorm',(mid+.09,self.d-1.87,z+1.11),(mid+.24,self.d-6.48,z+1.6),
                    lens=15.8,res=(1480,980))
        bath = room_db[room['private_bathroom_id']]
        x0,y0,x1,y1 = bath['local_bounds_m']
        self.render('private_bath',((x0+x1)/2-.052,y1-.39,z+1.02),(x1-.36,y0+.29,z+1.57),
                    lens=14.0,res=(1220,1020))
        self.render('balcony',(b-.54,.62,z+1.08),(a+.52,.85,z+1.54),lens=16.8,res=(1370,970))
        self.render('stairs',(1.55,5.11,z+1.2),(2.57,8.60,z+1.55),lens=17.9,res=(1350,945))
        self.render('court_corridor',(40.7,9.39,z+1.42),(9.04,8.71,z+1.56),lens=17.4,res=(1450,965))
        x0,x1,y0,y1 = self.f.courtyard
        self.render('courtyard',(37.1,(y0+y1)/2,self.z+6.52),(11.52,y0+3.21,self.z+2.24),
                    lens=18.4,res=(1460,970))
        self.render('court_bridge',(32.6,y1+.40,z+1.20),(32.54,y0+.27,z+1.65),lens=18.3,res=(1400,960))
        self.render('south_entry_service',(self.opts['entry_u_m']+.28,2.10,self.z+1.2),
                    (self.opts['entry_u_m']+.34,6.18,self.z+1.55),lens=17.6,res=(1360,955))
        lift_info = self.model['elevator_display']
        lift_face = lift_info['shaft_v_m'][0]
        for i,(west,east) in enumerate(lift_info['shaft_u_m'],1):
            mid = (west+east)/2
            dock = lift_info['car_docked_at'][str(i)]
            floor = next(s['floor_z_m'] for s in self.model['levels'] if s['id']==dock)
            self.render(f'elevator_car_{i}',(mid,lift_face+1.12,floor+1.34),(mid+.133,lift_face-.61,floor+1.62),
                        lens=16.83,res=(1360,955))
        self.render('elevator_front',(35.56,lift_face+.1,self.z+1.31),(35.38,8.62,self.z+1.65),
                    lens=17.7,res=(1480,965))
        mroot = self.model['levels'][-1]['floor_z_m']
        m = room_db['L8-machinery-1']['local_bounds_m']
        cx = (m[0]+m[2])/2
        self.render('machine_room',(cx,m[3]-.73,mroot+1.22),(cx-.13,m[1]+1.17,mroot+1.61),
                    lens=17.5,res=(1310,960))
        self.render('machine_drive_close',(cx+.08,m[3]-1.054,mroot+.569),(cx-.83,m[3]-2.61,mroot+1.22),
                    lens=19.2,res=(1320,960))
        self.render('machine_controls_close',(m[2]-.791,m[3]-2.66,mroot+.988),(cx-.66,m[3]-3.72,mroot+1.42),
                    lens=21.8,res=(1280,960))
        self.render('machine_entry',(35.52,m[1],mroot+1.22),(34.14,6.40,mroot+1.66),lens=16.6,res=(1420,960))
        settings.studio_light,settings.show_shadows = backup

    def plans(self):
        shades = self.scene.display.shading
        backup = shades.studio_light,shades.show_shadows
        shades.studio_light,shades.show_shadows = 'studio.sl',False
        hidden = ('Roof_shell','Footing','Ground_and_entries','Ground_reference_context')
        for key in hidden:
            bpy.data.collections[key].hide_render=True
        for level in self.model['levels']:
            label,z = level['id'],level['floor_z_m']
            for row in self.model['levels']:
                bpy.data.collections[row['id']].hide_render = row['id']!=label
            self.render(f'floor_{label}',(self.l/2,self.d/2,z),(self.l/2,self.d/2,z+70),
                        scale=self.l*1.087,res=(1690,1130),top=True)
        for level in self.model['levels']:
            bpy.data.collections[level['id']].hide_render=False
        for key in hidden:
            bpy.data.collections[key].hide_render=False
        shades.studio_light,shades.show_shadows = backup

    def section_at(self, name, cut, axis, eye, target, scale, res):
        if not self.requested(name):
            return
        origin = self.point(cut)
        normal = (self.point((cut[0]+axis[0],cut[1]+axis[1],cut[2]))-origin).normalized()
        bpy.context.view_layer.update()
        for obj in self.scene.objects:
            if obj.type!='MESH':
                continue
            offsets = [((obj.matrix_world@Vector(p))-origin).dot(normal) for p in obj.bound_box]
            if max(offsets)<1e-6:
                obj.hide_render=True
            elif min(offsets)<-1e-6:
                to_local = obj.matrix_world.inverted()
                local_normal = (obj.matrix_world.to_3x3().transposed()@normal).normalized()
                work = bmesh.new()
                work.from_mesh(obj.data)
                bmesh.ops.bisect_plane(work,geom=[*work.verts,*work.edges,*work.faces],dist=.00007,
                                       plane_co=to_local@origin,plane_no=local_normal,clear_inner=True)
                work.to_mesh(obj.data)
                work.free()
        self.render(name,target,eye,scale=scale,res=res)

    def section(self):
        z = self.z+11.34
        self.section_at('section',(6.24,self.d*.5,self.z),(1,0),(-51,self.d*.50,z),
                        (6.24,self.d*.50,z),35.5,(1430,1170))
        if self.requested('section_lift'):
            bpy.ops.wm.open_mainfile(filepath=str(self.root/'model.blend'),load_ui=False)
            self.scene = bpy.data.scenes[self.model['scene']]
            self.eye = self.scene.camera
            self.section_at('section_lift',(35.5,self.d*.50,self.z),(0,1),(35.5,-60,z),
                            (35.5,self.d*.50,z),30.7,(1380,1220))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('building', type=Path)
    parser.add_argument('--views', nargs='+')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    model = args.building.resolve()
    review_type = Review120 if model.name.startswith('000030') else Review122
    review = review_type(model,args.views)
    review.exteriors()
    review.interiors()
    review.plans()
    review.section()
