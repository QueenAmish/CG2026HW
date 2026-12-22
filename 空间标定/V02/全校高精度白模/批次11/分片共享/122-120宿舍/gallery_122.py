"""Individually sourced eight-storey residence with an open north gallery."""

import json
import math

import bpy

from build_gallery import Gallery
from build_yard import camera_preview
from gallery_fittings import ceiling_service, four_beds, make_private_bath
from white_mesh import Geometry, frame_opening, glazing, readable_sign


class OpenGallery(Gallery):
    def __init__(self, root, scene):
        super().__init__(root, scene)
        self.c = self.f.corridor_south = 10.10
        self.cy = self.f.corridor_y = 11.36
        self.lift_y0, self.lift_y1 = 7.57, 9.95
        self.lift_open = 'L1'
        self.service_west, self.service_east = 3.235, 8.115
        first, last = self.service_east, self.l-3.235
        cuts = [first+i*(last-first)/10 for i in range(11)]
        self.suite_bounds = list(zip(cuts, cuts[1:]))
        self.bows = [(self.l*f, half, height) for f, half, height in self.opt['gallery_bows']]

    def active_rooms(self, level):
        return list(enumerate(self.suite_bounds if level else self.suite_bounds[:-1], 1))

    def edge(self, u):
        for center, half, height in self.bows:
            relative = (u-center)/half
            if abs(relative) < 1:
                return self.d+height*(.5+.5*math.cos(math.pi*relative))
        return self.d

    def profile(self, start, end, curved=True):
        samples = {start, end}
        if curved:
            for center, half, height in self.bows:
                samples.update(center+half*i/10 for i in range(-10, 11)
                               if start < center+half*i/10 < end)
        return [(u, self.edge(u) if curved else self.d) for u in sorted(samples)]

    def slab(self, key, z, up, holes, *, roof=False):
        splits = {0., self.l, *(edge for x0, x1, _, _ in holes for edge in (x0, x1))}
        # Carry the bowed edge in the same closed slab as the gallery floor.
        splits.update(u for u, _ in self.profile(0., self.l))
        g = Geometry()
        for left, right in zip(sorted(splits), sorted(splits)[1:]):
            center = (left+right)/2
            cuts = sorted((south, north) for x0, x1, south, north in holes if x0 < center < x1)
            v = 0.
            for south, north in cuts:
                g.box(left, right, v, south, z-.229, z)
                v = north
            y0, y1 = (self.d, self.d) if key == 'L1-continuous-slab' else (self.edge(left), self.edge(right))
            g.prism([(left,v), (right,v), (right,y1), (left,y0)], z-.229, z)
        kind = 'roof' if roof else 'floor'
        item, points = self.b.add(key, g, kind, kind, walk='both', src=['D122-PLAN','D122-DESIGN'])
        if key in {'L1-continuous-slab', 'L6-continuous-slab'}:
            self.b.add_checks(item, points, [0, len(points)-2])

    def rear_face(self, level, n, z, cap, ext, frames, glass, trim):
        parapet = Geometry()
        spans = [(0., self.l)]
        if n == 0:
            u = self.gate.lateral
            width = self.opt['entry_half_width_m']-.128
            spans = [(0., u-width-.012), (u+width+.012, self.l)]
            for x in (u-width, u+width):
                ext.chamfer_box(x-.15, x+.15, self.d-.274, self.d+.027, z, cap, .027)
            ext.chamfer_box(u-width-.14, u+width+.14, self.d-.274, self.d+.031, z+2.47, cap, .019)
            entrance = (u-width+.157, u+width-.157, z, z+2.47)
            frame_opening(frames, entrance, self.d-.168, .122, open_floor=True, width=.055)
        for start, end in spans:
            profile = self.profile(start, end, curved=n > 0)
            for (a, va), (b, vb) in zip(profile, profile[1:]):
                wall = [(a,va-.197), (b,vb-.197), (b,vb), (a,va)]
                parapet.prism(wall, z, z+.986)
                parapet.prism([(a,va-.219), (b,vb-.219), (b,vb+.014), (a,va+.014)], z+.986, z+1.058)
        self.b.create(f'{level}-north-gallery-structure', parapet, 'railing', 'pilaster',
                      walk='obstacle', state='photo_estimated', src=['D122-GALLERY','D122-ROOF','D122-DESIGN'])
        beam = Geometry()
        for u in (3.33, *(c for _, c in self.suite_bounds)):
            ceiling_edge = self.edge(u)
            beam.chamfer_box(u-.101, u+.101, self.c-.32, ceiling_edge-.015, cap-.27, cap, .017)
        self.b.create(f'{level}-gallery-transverse-beams', beam, 'beam', 'structure', walk='obstacle',
                      state='photo_estimated', src=['D122-GALLERY','D122-DESIGN'])

    def ends(self, n, z, cap, ext, frames, glass, trim):
        # The stair returns fall inside the frozen envelope. Their shallow
        # south steps follow the outline visible in the neighbor's permit.
        for left, right, side in ((0.,.229,'west'), (self.l-.229,self.l,'east')):
            envelope = left if side == 'west' else right
            shifts = (3.97,6.78) if side == 'west' else (4.88,7.41)
            windows = [(y-.576,y+.576,z+.87+.18*j,z+2.17+.15*j) for j,y in enumerate(shifts)]
            self.b.wall_bands(ext, 0., self.d, left, right, z, cap, windows, axis='y')
            for opening in windows:
                glazing(frames, glass, opening, left+.064, .103, axis='y', panes=2, transom=True)
            x = envelope-.047 if side == 'west' else envelope+.047
            trim.tube((x,1.57,z),(x,1.57,cap+.235),.039,16)
            for h in (.52,1.77):
                trim.box(x-.036,x+.036,1.51,1.62,z+h,z+h+.047)
        for left, right, offset in ((0.,3.235,0.),(self.l-3.235,self.l,0.),
                                    (self.service_west,self.service_east,.265)):
            u = (left+right)/2
            opening = (u-.784,u+.784,z+.994,z+2.176)
            self.b.wall_bands(ext,left,right,offset,offset+.229,z,cap,[opening])
            glazing(frames,glass,opening,offset+.066,.102,panes=2,transom=True)
        for edge in (3.235, self.l-3.235):
            trim.chamfer_box(edge-.069,edge+.067,0.,.322,z,cap,.022)

    def lift(self, level, z, cap):
        if level != 'L2':
            return super().lift(level,z,cap)
        x, y0, y1, half = self.lift_x, self.lift_y0, self.lift_y1, self.lift_half
        shaft = Geometry()
        shaft.box(x-half,x-half+.145,y0,y1+.062,z,cap)
        shaft.box(x+half-.145,x+half,y0,y1+.062,z,cap)
        shaft.box(x-half+.145,x+half-.145,y0,y0+.122,z,cap)
        shaft.box(x-half+.145,x+half-.145,y1-.092,y1+.062,z,cap)
        self.b.create('L2-lift-shaft',shaft,'wall','structure',walk='obstacle',src=['D122-FIT','D122-DESIGN'])

    def suite(self, level, n, i, left, right, z, cap, walls, frames, glass, trim):
        b, c = self.b, self.c
        key = f'{level}-dormitory-{i:02}'
        walls.box(left-.066,left+.066,.053,c-.045,z,cap)
        if i == len(self.suite_bounds) or n == 0 and i == len(self.suite_bounds)-1:
            walls.box(right-.066,right+.066,.053,c-.045,z,cap)
        mid = (left+right)/2
        door_x = mid+.477
        op = (door_x-.484,door_x+.484,z,z+2.343)
        win = (left+.291,left+1.635,z+1.125,z+2.24)
        b.wall_bands(walls,left,right,c-.045,c+.138,z,cap,[op,win])
        frame_opening(frames,op,c+.015,.116,open_floor=True,width=.039)
        glazing(frames,glass,win,c+.039,.089,panes=2,transom=False)
        self.gallery_openings(level,i,left,op,win,z,frames,trim)
        furnishings = four_beds(self.loft,b,key,left,right,z)
        furnishings.append(ceiling_service(b,key,left,right,z,cap))
        bath = key+'-ensuite'
        bath_south = 6.654
        x0, x1 = left+.133, left+1.798
        assets, mouth = make_private_bath(b,bath,x0,x1,bath_south,c-.045,z,cap,walls,frames)
        self.room(key,level,'dormitory','四人寝室',furnishings,beds=4,private_bathroom_id=bath,
                  balcony_id=key+'-balcony',local_bounds_m=[left,1.689,right,c],entry_x_m=door_x)
        self.room(bath,level,'private_bath','寝室独立卫生间',assets,en_suite_for=key,
                  local_bounds_m=[x0,bath_south,x1,c-.045])
        self.path(bath+'-entry-from-suite',level,[(door_x,6.276,z),(mouth,6.276,z),
                  (mouth,6.882,z),(mouth,7.256,z),(mouth,c-.64,z)],.104)
        self.path(key+'-entry-from-hall',level,[(door_x,self.cy,z),(door_x,c+.244,z),(door_x,c-.31,z),
                  (door_x,6.276,z),(mid,5.869,z),(mid,2.225,z)],.139)
        self.balcony(level,key,n,left,right,z,cap,walls,frames,glass,trim)

    def gallery_openings(self, level, index, left, op, win, z, frames, trim):
        c = self.c
        frames.chamfer_box(op[1]-.062,op[1]-.020,c-.812,c+.087,z+.014,z+1.827,.009)
        frames.box(op[1]-.064,op[1]-.018,c-.786,c+.105,z+1.827,z+1.865)
        for v in (c-.783,c+.064):
            frames.box(op[1]-.048,op[1]-.029,v,v+.018,z+1.855,z+2.295)
        for i in range(1,5):
            y = c-.787+i*.846/5
            frames.tube((op[1]-.044,y,z+1.863),(op[1]-.044,y,z+2.286),.012,10)
        frames.tube((op[1]-.073,c-.698,z+1.054),(op[1]-.100,c-.698,z+1.054),.012)
        # Upper security rods sit inside the external jamb of the true door.
        frames.box(op[0]+.031,op[1]-.031,c+.033,c+.108,z+1.877,z+1.915)
        for i in range(1,6):
            u = op[0]+i*(op[1]-op[0])/6
            frames.tube((u,c+.096,z+1.916),(u,c+.096,z+2.300),.010,12)
        w0,w1,low,top = win
        y = c+.155
        for u in (w0+.058,w1-.058):
            frames.tube((u,y,low+.042),(u,y,top-.050),.012,10)
        frames.tube((w0+.058,y,low+.046),(w1-.058,y,low+.046),.014,10)
        for center in (w0+(w1-w0)*.256, w0+(w1-w0)*.744):
            arch = [(center+.269*math.cos(math.pi*j/12),y,top-.233+.170*math.sin(math.pi*j/12))
                    for j in range(13)]
            for a,b in zip(arch,arch[1:]):
                frames.tube(a,b,.011,10)
            for i in range(-2,3):
                offset = i*.095
                height = top-.233+.170*math.sqrt(1-(offset/.269)**2)
                frames.tube((center+offset,y,low+.046),(center+offset,y,height),.010,10)
        trim.chamfer_box(w0-.057,w1+.055,c+.022,c+.207,low-.076,low-.013,.013)
        if level == 'L2' and index == 1:
            sign = readable_sign('210',(op[0]-.137,c+.173,z+1.55),self.b,self.b.active_floor,size=.097)
            sign['evidence_state'] = 'photo_estimated'
            sign['source_ids_json'] = json.dumps(['D122-GALLERY','D122-DESIGN'])

    def service_room(self, level, n, z, cap, walls, frames):
        x0, x1 = self.service_west, self.service_east
        c = self.c
        normal_room = (f'{level}-maintenance-room','maintenance','清洁与检修间')
        room_id,use,name = normal_room if n else ('L1-duty-room','entry_service','宿管值守与进楼服务')
        walls.box(x1-.067,x1+.067,.492,c-.046,z,cap)
        x = x0+.916
        op = (x-.461,x+.462,z,z+2.19)
        openings = [op]
        if level != 'L2':
            openings.append((self.lift_x-.98,self.lift_x+.98,z,z+2.35))
        self.b.wall_bands(walls,x0,x1,c-.045,c+.131,z,cap,openings)
        frame_opening(frames,op,c+.032,.093,open_floor=True)
        frames.box(op[1]-.057,op[1]-.012,c-.732,c+.055,z+.016,z+2.124)
        cabinets, bench = Geometry(), Geometry()
        for y in (1.83,2.71,3.65):
            cabinets.chamfer_box(x1-.681,x1-.121,y,y+.691,z,z+1.751,.023)
            cabinets.tube((x1-.693,y+.218,z+.993),(x1-.693,y+.218,z+1.143),.012)
        desk_y = 5.23 if n == 0 else 4.99
        bench.chamfer_box(x1-1.298,x1-.196,desk_y,desk_y+.573,z+.802,z+.856,.027)
        for x_leg in (x1-1.240,x1-.266):
            bench.chamfer_box(x_leg-.026,x_leg+.026,desk_y+.064,desk_y+.111,z,z+.802,.008)
            bench.chamfer_box(x_leg-.026,x_leg+.026,desk_y+.466,desk_y+.513,z,z+.802,.008)
        if n == 0:
            bench.chamfer_box(x1-.990,x1-.557,desk_y+.242,desk_y+.308,z+1.006,z+1.306,.023)
            bench.box(x1-.818,x1-.729,desk_y+.231,desk_y+.317,z+.856,z+1.007)
            bench.chamfer_box(x1-.946,x1-.541,desk_y+.774,desk_y+1.151,z+.433,z+.478,.033)
            for u in (x1-.909,x1-.570):
                for v in (desk_y+.814,desk_y+1.109):
                    bench.tube((u,v,z),(u,v,z+.432),.019,12)
        ids = []
        for suffix, geometry, cover in (('service-cabinets',cabinets,'structure'),('worktop',bench,'furniture')):
            item = room_id+'-'+suffix
            self.b.create(item,geometry,'furniture',cover,room=room_id,fixture=suffix,walk='obstacle')
            ids.append(item)
        self.room(room_id,level,use,name,ids,local_bounds_m=[x0,.49,x1,c])
        self.path(room_id+'-from-gallery',level,[(x,self.cy,z),(x,c+.21,z),(x,c-.32,z),(x,5.34,z),(x+.49,4.2,z)],.15)

    def pilotis(self, level, z, cap, ext, walls, frames):
        left,right = self.suite_bounds[-1]
        c = self.c
        x = (left+right)/2
        hole = (x-.485,x+.485,z,z+2.20)
        self.b.wall_bands(walls,left,right,c-.045,c+.13,z,cap,[hole])
        frame_opening(frames,hole,c+.015,.103,open_floor=True)
        frames.box(hole[1]-.05,hole[1]-.014,c-.68,c+.079,z+.012,z+2.15)
        ext.box(left,right,0.,.229,z,cap)
        racks = Geometry()
        panel = Geometry()
        for y in (2.31,3.39,4.47,5.55):
            racks.chamfer_box(right-.83,right-.165,y,y+.91,z,z+.124,.024)
            racks.chamfer_box(right-.802,right-.192,y+.018,y+.888,z+.118,z+2.03,.018)
            racks.chamfer_box(right-.834,right-.800,y+.046,y+.868,z+.171,z+1.985,.014)
            for v in (y+.21,y+.467,y+.702):
                panel.tube((right-.852,v,z+1.552),(right-.831,v,z+1.552),.024,12)
            panel.tube((right-.856,y+.664,z+.916),(right-.856,y+.664,z+1.173),.015,12)
        key = 'L1-power-room'
        self.b.create(key+'-switchgear',racks,'equipment','structure',room=key,fixture='enclosed_switchgear',
                      walk='obstacle',src=['D122-POWER','D122-DESIGN'])
        self.b.create(key+'-instruments',panel,'equipment','metal',room=key,fixture='switchboard_instruments',
                      walk='obstacle',src=['D122-POWER','D122-DESIGN'])
        self.room(key,level,'utility','独立配电服务间', [key+'-switchgear',key+'-instruments'],
                  local_bounds_m=[left,.229,right,c], access_state='maintenance_only_inferred')
        self.path(key+'-from-gallery',level,[(x,self.cy,z),(x,c+.24,z),(x,c-.39,z),(x,5.12,z),(x,3.83,z)],.16)

    def gallery_services(self, level, z, cap):
        b,c = self.b,self.c
        cable, lamps, fire = Geometry(), Geometry(), Geometry()
        rail_y = c+.30
        cable.box(3.29,self.l-3.39,rail_y-.091,rail_y+.091,cap-.231,cap-.196)
        for y in (rail_y-.089,rail_y+.073):
            cable.box(3.29,self.l-3.39,y,y+.018,cap-.201,cap-.108)
        for _,u in self.suite_bounds:
            if u > self.l-3.50:
                continue
            for y in (rail_y-.059, rail_y+.060):
                cable.tube((u-.57,y,cap-.206),(u-.57,y,cap),.011,12)
            cable.box(u-.612,u-.532,rail_y-.095,rail_y+.095,cap-.246,cap-.210)
        for k,y in enumerate((c+.143,c+.192)):
            h = cap-.483+k*.063
            cable.tube((3.30,y,h),(self.l-3.40,y,h),.017,14)
        for u in (7.83,16.45,24.04,31.58,40.31,45.43):
            lamps.tube((u,self.cy+.34,cap-.032),(u,self.cy+.34,cap),.158,30)
            lamps.tube((u,self.cy+.34,cap-.082),(u,self.cy+.34,cap-.032),.119,28,.148)
        # Cabinets are placed on the door-side wall between dwelling openings.
        for u in (15.702,30.968,46.294):
            fire.chamfer_box(u-.221,u+.212,c+.14,c+.349,z+.087,z+.678,.020)
            fire.chamfer_box(u-.192,u+.185,c+.341,c+.373,z+.125,z+.639,.012)
            fire.tube((u+.155,c+.381,z+.337),(u+.155,c+.381,z+.421),.014)
        key = level+'-continuous-gallery'
        for name,g,material in (('cable-and-pipes',cable,'metal'),('lights',lamps,'ceramic'),('fire-cabinets',fire,'door')):
            b.create(level+'-gallery-'+name,g,'equipment',material,room=key,fixture=name,
                     state='photo_estimated', src=['D122-GALLERY','D122-DESIGN'])
        # Floor-specific lights replace the under-slab strip retained by the general plan.

    def storey(self, n):
        # The inherited storey routine handles stair risers, thresholds, suites and IDs.
        super().storey(n)
        level = f'L{n+1}'
        prior = bpy.data.objects[level+'-gallery-lights']
        bpy.data.objects.remove(prior, do_unlink=True)
        z = self.floors[n]
        cap = (self.floors[n+1] if n+1<len(self.floors) else self.top)-.229
        self.gallery_services(level,z,cap)
        room = self.rooms[-1]
        room['fixture_ids'] = [f'{level}-gallery-{suffix}' for suffix in ('lights','cable-and-pipes','fire-cabinets')]

    def roof(self):
        self.f.uv_outline = [(0.,0.),(self.l,0.),*reversed(self.profile(0.,self.l)),(0.,0.)]
        super().roof()

    def run(self):
        result = super().run()
        result['floor_count_evidence'] = {'display_floors':8,'source_id':'D122-LEVELS','state':'documented'}
        stations = [{'u':round(center,5),'edge_v':round(self.edge(center),5)} for center, _, _ in self.bows]
        result['gallery_alignment'] = {'side':'north','orientation_state':'photo_estimated',
                                       'survey_stations_local_m':stations,
                                       'source_ids':['D122-GALLERY','D122-ROOF']}
        outline = [self.f.xy(u,v) for u,v in self.f.uv_outline]
        result['above_ground_display_outline'] = {'type':'Polygon','coordinates':[outline]}
        result['elevator_display']['skips_display_stop'] = ['L2']
        return result


def build(root):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.name = 'Campus 122 Open Gallery'
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.
    project = OpenGallery(root, scene)
    result = project.run()
    camera_preview(project, scene)
    scene['part_id'] = result['part_id']
    scene['display_name'] = result['display_name']
    (root/'model.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'model.blend'), compress=True)
