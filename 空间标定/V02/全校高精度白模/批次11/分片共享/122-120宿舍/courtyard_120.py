"""Generate 120 as two residential wings around an open court and a later twin lift."""

import gzip
import json
import math

import bpy

from build_yard import Yard, camera_preview, read
from gallery_stairs import StairCore
from lifts_120 import DoubleLift
from plan_120 import CourtyardFrame, WingReflection, rectangle
from rooms_120 import ResidentialWing, WingMeshes
from white_mesh import BuildingMeshes, Geometry, collection, frame_opening, glazing


class CourtyardDorm120(Yard):
    def __init__(self, root, scene):
        self.root,self.scene = root,scene
        self.input = read(root/'campus_input.json')
        self.opt = read(root/'design.json')
        self.surface = json.loads(gzip.decompress((root/'site_display.json.gz').read_bytes()))
        self.f = CourtyardFrame(self.input['frozen_plan'])
        self.gate = self.f.door(self.opt)
        self.b = BuildingMeshes(scene,self.f,self.input,'D120')
        self.l,self.d,self.cy = self.f.length,self.f.depth,self.f.corridor_y
        self.base = self.surface['floor_z_m']
        self.floors = [self.base]
        for height in self.opt['floor_to_floor_m']:
            self.floors.append(self.floors[-1]+height)
        self.top = self.floors[-1]
        self.paths,self.rooms = [],[]
        self.stair_cores = [('south',StairCore(2.02,3.26,4.617,8.185)),
                            ('north',StairCore(self.l-2.02,3.26,4.617,8.185))]
        x0,x1,_,_ = self.f.courtyard
        boundaries = [x0+i*(x1-x0)/8 for i in range(9)]
        self.bays = list(zip(boundaries,boundaries[1:]))
        self.wings = [ResidentialWing(self,side) for side in ('south','north')]
        self.lift = DoubleLift(self)

    def bow_slabs(self, geometry, z):
        for side,points in self.f.end_bows.items():
            axis = 0. if side=='west' else self.l
            for a,c in zip(points,points[1:]):
                p = [(axis,a[1]),a,c,(axis,c[1])]
                if side=='west':
                    p.reverse()
                polygon = []
                for xy in p:
                    if not polygon or math.dist(xy,polygon[-1]) > .0001:
                        polygon.append(xy)
                if math.dist(polygon[0],polygon[-1]) < .0001:
                    polygon.pop()
                geometry.prism(polygon,z-.229,z)

    def deck(self, level, z, has_stairs):
        gaps = [self.f.courtyard]
        if has_stairs:
            for side,core in self.stair_cores:
                x0,x1,y0,y1 = core.hole
                if side=='north':
                    y0,y1 = self.d-y1,self.d-y0
                gaps.append((x0,x1,y0,y1))
        split = sorted({0.,self.l,*(u for x0,x1,_,_ in gaps for u in (x0,x1))})
        geometry = Geometry()
        for left,right in zip(split,split[1:]):
            at = (left+right)/2
            cuts = sorted((y0,y1) for x0,x1,y0,y1 in gaps if x0<at<x1)
            last = 0.
            for y0,y1 in cuts:
                geometry.box(left,right,last,y0,z-.229,z)
                last = y1
            geometry.box(left,right,last,self.d,z-.229,z)
        self.bow_slabs(geometry,z)
        key = f'{level}-ring-deck'
        obj,positions = self.b.add(key,geometry,'floor' if level!='L8' else 'roof','floor',walk='both',
                                   src=['D120-PLAN','D120-PERMIT','D120-LIFT','D120-DESIGN'])
        if level in ('L1','L5','L8'):
            self.b.add_checks(obj,positions,[0,len(positions)-3])

    def ground_court(self):
        x0,x1,y0,y1 = self.f.courtyard
        z = self.base
        hardscape = Geometry()
        previous = x0
        for a,b,c,d in self.f.pits:
            hardscape.box(previous,a,y0,y1,z-.485,z-.050)
            hardscape.box(a,b,y0,c,z-.485,z-.050)
            hardscape.box(a,b,d,y1,z-.485,z-.050)
            previous = b
        hardscape.box(previous,x1,y0,y1,z-.485,z-.050)
        self.b.create('open-court-paved-ground',hardscape,'site','paving',layer=self.b.site,
                      walk='both',src=['D120-MAP','D120-ROOF','D120-DESIGN'])
        stair = Geometry()
        x = self.gate.lateral
        stair.box(x-1.106,x+1.106,y0,y0+.42,z-.22,z)
        self.b.create('courtyard-access-shallow-threshold',stair,'stair','floor',layer=self.b.site,walk='both')
        self.path('L1-through-courtyard-access','L1',[(x,self.cy,z),(x,y0-.33,z),(x,y0+.24,z),
                  (x,y0+.72,z-.05),(x,y0+2.35,z-.05),(x0+5.6,y0+3.58,z-.05)],.190)

    def longitudinal_end_walls(self, level, index, z, cap, walls, frames, glass):
        x0,x1,_,_ = self.f.courtyard
        for side in ('south','north'):
            reflection = WingReflection(self.f,side)
            local,trim,lights = Geometry(),Geometry(),Geometry()
            for start,end in ((0.,x0),(x1,self.l)):
                width = end-start
                # Deep windows turn into the short-side facade at both ends.
                spans = (.267,.702) if side=='south' else (.245,.684)
                holes = [(start+u*width-.83,start+u*width+.83,z+.922,z+2.179) for u in spans]
                self.b.wall_bands(local,start,end,0.,.227,z,cap,holes)
                for hole in holes:
                    glazing(trim,lights,hole,.049,.121,panes=2,transom=True)
                    trim.chamfer_box(hole[0]-.065,hole[1]+.066,-.053,.095,hole[2]-.057,hole[2]-.004,.013)
            for combined,piece in ((walls,local),(frames,trim),(glass,lights)):
                combined.add_mirrored(piece,reflection.point,mirror=reflection.north)

    def end_facades(self, level, index, z, cap):
        walls,frames,glass = Geometry(),Geometry(),Geometry()
        self.longitudinal_end_walls(level,index,z,cap,walls,frames,glass)
        for side,points in self.f.end_bows.items():
            west = side=='west'
            x0,x1 = (0.,.228) if west else (self.l-.228,self.l)
            y0,y1 = points[0][1],points[-1][1]
            stations = ((4.08,7.73),(21.83,25.26)) if west else ((3.09,6.71),(21.69,24.81))
            for a,b,cells in ((0.,y0,stations[0]),(y1,self.d,stations[1])):
                openings = [(t-.723,t+.723,z+.975,z+2.173) for t in cells]
                self.b.wall_bands(walls,a,b,x0,x1,z,cap,openings,axis='y')
                for cut in openings:
                    glazing(frames,glass,cut,x0+.059,.112,axis='y',panes=2,transom=True)
            for i,((ux,vx),(uy,vy)) in enumerate(zip(points,points[1:])):
                toward = .216 if west else -.216
                band = [(ux,vx),(uy,vy),(uy+toward,vy),(ux+toward,vx)]
                if west:
                    band.reverse()
                walls.prism(band,z,z+.898)
                walls.prism(band,z+2.271,cap)
                screen = [(ux+toward*.51,vx),(uy+toward*.51,vy)]
                (a,p),(b,q) = screen
                inset = .047 if west else -.047
                pane = [(a,p),(b,q),(b+inset,q),(a+inset,p)]
                if west:
                    pane.reverse()
                glass.prism(pane,z+.922,z+2.255)
                frames.tube((a,p,z+.922),(b,q,z+.922),.019,12)
                frames.tube((a,p,z+2.255),(b,q,z+2.255),.019,12)
                if i%3==0 or i==19:
                    frames.tube((a,p,z+.898),(a,p,z+2.27),.027,12)
        key = f'{level}-end-bars'
        self.b.create(key+'-wall',walls,'wall','plaster',walk='obstacle',src=['D120-PERMIT','D120-DESIGN'])
        self.b.create(key+'-frames',frames,'window','window',walk='obstacle')
        self.b.create(key+'-panes',glass,'window','pane',walk='obstacle')

    def stairs(self, level, index, z, cap):
        for side,core in self.stair_cores:
            transform = WingReflection(self.f,side)
            builder = WingMeshes(self.b,transform)
            wall,frames = Geometry(),Geometry()
            lo,hi = core.x-1.63,core.x+1.63
            crossing = self.cy-.369
            boundary = hi-.13 if side=='south' else lo
            self.b.wall_bands(wall,lo,hi,crossing,crossing+.12,z,cap,core.openings(z))
            for op in core.openings(z):
                frame_opening(frames,op,crossing+.024,.107,open_floor=True)
            wall.box(boundary,boundary+.13,.229,crossing,z,cap)
            wall.box(lo,hi,2.419,2.539,z,cap)
            key = f'{level}-{side}-stairs'
            builder.create(key+'-walls',wall,'wall','interior',walk='obstacle')
            builder.create(key+'-frames',frames,'door','metal',walk='obstacle')
            if index:
                core.floor_guard(builder,level,z,key,lo,hi)
            self.room(key,level,'stairwell','短翼双跑楼梯',[])
            next_level = f'L{index+2}'
            route = core.span_stairs(builder,key,z,self.floors[index+1]-z,self.cy)
            self.path(key+'-to-'+next_level,next_level,[transform.point(p) for p in route],.185)

    def corridor_court(self, level, n, z, cap):
        x0,x1,y0,y1 = self.f.courtyard
        g0,g1,_,_ = self.f.checked_addition
        u = self.gate.lateral
        intervals = [(x0,g0),(g1,x1)]
        south = intervals if n else [(x0,u-1.106),(u+1.106,g0),(g1,x1)]
        railing,beams,lights = Geometry(),Geometry(),Geometry()
        for y,parts in ((y0,south),(y1,intervals)):
            inset = -.187 if y==y0 else .187
            for left,right in parts:
                inner = sorted((y,y+inset))
                railing.box(left,right,*inner,z,z+.949)
                railing.chamfer_box(left,right,inner[0]-.016,inner[1]+.016,z+.949,z+1.061,.016)
            for x in (x0+.186,13.281,22.461,29.32,g0-.177,g1+.175,x1-.198):
                if n==0 and abs(x-u)<1.29:
                    continue
                inner = sorted((y,y+inset*1.40))
                beams.chamfer_box(x-.119,x+.119,*inner,z+.039,cap,.017)
        for x,factor in ((x0,-1),(x1,1)):
            l,r = sorted((x,x+factor*.183))
            railing.box(l,r,y0,y1,z,z+.958)
            railing.chamfer_box(l-.019,r+.017,y0,y1,z+.958,z+1.054,.014)
            for y in (y0+1.72,y1-1.74):
                beams.chamfer_box(l,r,y-.141,y+.141,z,cap,.017)
        for y in (self.cy,self.d-self.cy):
            for x in (5.24,10.84,17.33,23.83,30.16,39.82,44.91):
                lights.chamfer_box(x-.54,x+.54,y-.069,y+.069,cap-.067,cap,.018)
        key = level+'-ring-gallery'
        self.b.create(level+'-courtyard-parapets',railing,'railing','structure',walk='obstacle')
        self.b.create(level+'-gallery-structural-bands',beams,'wall','plaster',walk='obstacle')
        self.b.create(level+'-ring-gallery-lights',lights,'equipment','ceramic',room=key,fixture='corridor_lights')
        self.room(key,level,'corridor','南北环院走廊',[level+'-ring-gallery-lights'])
        west,east = 4.58,self.l-4.58
        cy,north = self.cy,self.d-self.cy
        self.path(key+'-circulation',level,[(1.30,cy,z),(west,cy,z),(west,north,z),(east,north,z),
                  (east,cy,z),(west,cy,z)],.234)

    def rounded_seating(self, level, z):
        for side,file in (('west',0.),('east',self.l)):
            g = Geometry()
            near,far = sorted((file+(1. if side=='west' else -1.)*.24,file+(.90 if side=='west' else -.90)))
            mid = self.d*.5
            for u in (near+.083,far-.087):
                for y in (mid-.71,mid+.72):
                    g.tube((u,y,z),(u,y,z+.446),.021,12)
            g.chamfer_box(near,far,mid-.91,mid+.94,z+.433,z+.492,.054)
            for i in range(5):
                y = mid-.80+i*.40
                g.box(near+.045,far-.044,y,y+.031,z+.485,z+.511)
            key = f'{level}-{side}-bay'
            self.b.create(key+'-bench',g,'furniture','furniture',room=key,fixture='bay_bench',walk='obstacle')
            self.room(key,level,'lounge','短翼转角休息区',[key+'-bench'])
            x = 4.58 if side=='west' else self.l-4.58
            stop = 1.61 if side=='west' else self.l-1.61
            self.path(key+'-access',level,[(x,mid,z),(stop,mid,z)],.17)

    def storey(self, index):
        b = self.b
        level = f'L{index+1}'
        z = self.floors[index]
        cap = self.floors[index+1]-.229
        b.active_floor = collection(b.model,level)
        self.deck(level,z,has_stairs=index>0)
        self.end_facades(level,index,z,cap)
        self.stairs(level,index,z,cap)
        for wing in self.wings:
            wing.storey(level,index,z,cap,self.bays)
        self.corridor_court(level,index,z,cap)
        self.rounded_seating(level,z)
        self.lift.storey(level,index,z,cap)

    def roof_maintenance(self):
        level = 'L8'
        b,z = self.b,self.top
        b.active_floor = collection(b.model,level)
        self.deck(level,z,has_stairs=True)
        # Both stair heads serve the maintenance roof via open, full-width doors.
        for side,core in self.stair_cores:
            transform = WingReflection(self.f,side)
            wrapper = WingMeshes(b,transform)
            walls,frames,cover = Geometry(),Geometry(),Geometry()
            left,right = core.x-1.506,core.x+1.505
            start,end = core.lo-.19,core.hi+.31
            height = z+2.30
            for a,c in ((left,left+.117),(right-.117,right)):
                walls.box(a,c,start,end,z,height)
            walls.box(left+.117,right-.117,start,start+.116,z,height)
            cut = (core.lane_right-.489,core.lane_right+.489,z,z+2.124)
            b.wall_bands(walls,left,right,end-.13,end,z,height,[cut])
            frame_opening(frames,cut,end-.106,.108,open_floor=True,width=.042)
            frames.box(cut[1]-.056,cut[1]-.018,end-.123,end+.576,z+.011,z+2.075)
            cover.chamfer_box(left-.104,right+.103,start-.094,end+.102,height,height+.157,.041)
            wrapper.create(f'{level}-{side}-roof-exit',walls,'wall','plaster',walk='obstacle')
            wrapper.create(f'{level}-{side}-roof-door-frames',frames,'door','metal',walk='obstacle')
            wrapper.create(f'{level}-{side}-roof-stair-cap',cover,'roof','structure',layer=b.roof,walk='both')
            core.floor_guard(wrapper,level,z,f'{level}-{side}-opening',left,right)
        rim = Geometry()
        for (a,c),(e,f) in zip(self.f.uv_outline,self.f.uv_outline[1:]):
            norm = math.hypot(e-a,f-c)
            dx,dy = -.182*(f-c)/norm,.182*(e-a)/norm
            rim.prism([(a,c),(e,f),(e+dx,f+dy),(a+dx,c+dy)],z,z+.612)
        x0,x1,y0,y1 = self.f.courtyard
        add_x0,add_x1,_,_ = self.f.checked_addition
        for y,factor in ((y0,-1),(y1,1)):
            inner = sorted((y,y+.155*factor))
            for a,c in ((x0,add_x0),(add_x1,x1)):
                rim.box(a,c,*inner,z,z+.701)
        for x,offset in ((x0,-.16),(x1,.16)):
            rim.box(*sorted((x,x+offset)),y0,y1,z,z+.701)
        b.create('main-roof-parapets',rim,'roof','pilaster',layer=b.roof,walk='obstacle')
        for side in ('south','north'):
            reflection = WingReflection(self.f,side)
            wrapper = WingMeshes(b,reflection)
            supply = Geometry()
            for x,y,r in ((30.26,4.52,.58),(32.10,5.92,.55)):
                supply.chamfer_box(x-.364,x+.361,y-.338,y+.339,z,z+.122,.026)
                supply.tube((x,y,z+.119),(x,y,z+.565),r,26,r*.87)
                supply.tube((x,y,z+.563),(x,y,z+.622),r*.87,26,r*.62)
                supply.tube((x+r*.77,y,z+.336),(x+r+.36,y,z+.336),.033,14)
            for x,y in ((23.20,3.31),(26.61,3.31)):
                supply.chamfer_box(x-.205,x+.205,y-.183,y+.188,z,z+.097,.024)
            supply.tube((23.2,3.31,z+.087),(25.18,4.59,z+.967),.053,18)
            supply.tube((26.61,3.31,z+.087),(25.18,4.59,z+.967),.049,18)
            wrapper.create(f'roof-{side}-plant',supply,'equipment','structure',layer=b.roof,room='L8-roof-route',
                           fixture='round_units_and_mounts',state='photo_estimated',src=['D120-ROOF','D120-DESIGN'])
        south,north = self.cy,self.d-self.cy
        self.room('L8-roof-route',level,'roof_access','主屋面设备检修路线',['roof-south-plant','roof-north-plant'])
        self.path('L8-roof-service-loop',level,[(2.70,south,z),(2.70,9.37,z),(4.58,9.37,z),(4.58,north,z),
                  (self.l-1.34,north,z),(self.l-4.58,north,z),(self.l-4.58,south,z),
                  ((add_x0+add_x1)/2,south,z),(7.90,south,z)],.19)
        self.lift.machine_floor(z)

    def run(self):
        self.site_and_entrance()
        self.ground_court()
        for n in range(self.opt['residential_floors']):
            self.storey(n)
        self.roof_maintenance()
        e = self.surface['entry']
        x0,x1,y0,y1 = self.f.courtyard
        interior = [self.f.xy(u,v) for u,v in reversed(rectangle(x0,x1,y0,y1))]
        outer = [self.f.xy(u,v) for u,v in self.f.uv_outline]
        lx,rx,sy,ny = self.f.checked_addition
        ground = [*self.surface['contacts']]
        return {
            **{key:self.input[key] for key in ('part_id','entity_id','geometry_revision','coordinates')},
            'display_name':self.opt['display_name'],'scene':self.scene.name,'collection':'Campus_Model',
            'levels':[{'id':f'L{i+1}','floor_z_m':z,'state':'inferred',
                       'program':'residence' if i<7 else 'equipment_and_roof_access'} for i,z in enumerate(self.floors)],
            'rooms':self.rooms,'paths':self.paths,'control_points':self.b.verify_points,'site_contacts':ground,
            'design_ground_outline':{'type':'Polygon','coordinates':[outer,interior]},
            'site_surface_component_ids':['display-ground'],'site_replacement_outline':self.surface['replacement_outline'],
            'entry_approach':{'facing':e['side'],'road_id':e['road'],'outer_foot_xyz_m':self.f.xyz(e['approach_local'][0]),
                              'road_center_xy_m':e['road_xy_m'],'wall_to_road_center_m':e['road_distance_m']},
            'design_display_elevations_m':{'first_floor':self.base,'main_roof':self.top,
                 'highest_roof':self.lift.machine_roof,'frozen_nominal_relative_height':self.input['nominal_relative_display_height_m'],
                 'state':'inferred'},
            'floor_count_evidence':{'documented_base_floors':7,'documented_adjoined_lift_floors':8,
                                    'source_ids':['D120-PERMIT','D120-LIFT'],'state':'documented'},
            'dorm_capacity_basis':{'beds_per_dorm_suite':6,'public_gross_area_per_student_m2':8.5,
                  'source_ids':['D120-FIT'],'constructed_suite_count':sum(r['use']=='dormitory' for r in self.rooms)},
            'courtyard_alignment':{'court_local_bounds_m':[x0,y0,x1,y1],
                 'lift_annex_local_bounds_m':[lx,sy,rx,ny],
                 'lift_annex_outline':{'type':'Polygon','coordinates':[[self.f.xy(u,v) for u,v in rectangle(lx,rx,sy,ny)]]},
                 'ground_elevator_pits':self.surface['display_pits'],
                 'latest_checked_area_m2':252.74,'official_inferred_frame_inset_v_m':1.234,
                 'source_ids':['D120-MAP','D120-ROOF','D120-PERMIT','D120-LIFT']},
            'elevator_display':{'count':2,'actual_stop_levels':None,'car_docked_at':self.lift.docked,
                                 'shaft_v_m':[self.lift.y0,self.lift.y1], 'shaft_u_m':self.lift.positions,
                                 'landings':self.lift.landings,'source_ids':['D120-PERMIT','D120-LIFT','D120-FIT']},
            'geometry_design_variant':self.opt,
        }


def build(root):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.name = 'Campus 120 Courtyard Residence'
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.
    dorm = CourtyardDorm120(root,scene)
    result = dorm.run()
    camera_preview(dorm,scene)
    scene['part_id'] = result['part_id']
    scene['display_name'] = result['display_name']
    (root/'model.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'model.blend'),compress=True)
