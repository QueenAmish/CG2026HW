"""Six-person suites, independent sanitary rooms and attached balconies."""

from gallery_fittings import balcony_fixtures, ceiling_service, make_private_bath
from plan_120 import WingReflection
from white_mesh import Geometry, frame_opening, glazing


class WingMeshes:
    def __init__(self, builder, reflection):
        self.builder,self.reflection = builder,reflection
        self.tag = builder.tag

    def create(self, key, geometry, role, material, **options):
        if self.reflection.north:
            adapted = Geometry()
            adapted.add_mirrored(geometry,self.reflection.point,mirror=True)
            geometry = adapted
        return self.builder.create(key,geometry,role,material,**options)

    def wall_bands(self, *args, **options):
        self.builder.wall_bands(*args,**options)


def desk(g, edge, start, inward, z):
    def limits(a,b):
        return tuple(sorted((edge+inward*a,edge+inward*b)))

    lo,hi = limits(.01,.48)
    g.chamfer_box(lo,hi,start,start+.704,z+.722,z+.768,.019)
    for i in (.066,.414):
        x = edge+inward*i
        for y in (start+.053,start+.650):
            g.tube((x,y,z),(x,y,z+.726),.018,12)
    g.box(*limits(.031,.125),start+.031,start+.673,z+.768,z+1.070)
    g.chamfer_box(*limits(.035,.349),start+.034,start+.671,z+1.035,z+1.070,.013)
    g.chamfer_box(*limits(.55,.954),start+.148,start+.561,z+.435,z+.479,.022)
    g.chamfer_box(*limits(.918,.963),start+.155,start+.554,z+.472,z+.863,.019)
    for ux in (.588,.909):
        for uy in (.182,.527):
            x,y = edge+inward*ux,start+uy
            g.tube((x,y,z),(x,y,z+.443),.014,10)


def bunk_sets(b, key, left, right, z):
    assets = []
    runs = [(left+.145,1.645,'left'),(right-1.065,1.645,'right'),(right-1.065,3.795,'right')]
    for i,(x,y,ladder_side) in enumerate(runs,1):
        frame = Geometry()
        for u in (x,x+.902):
            for v in (y,y+2.012):
                frame.tube((u,v,z),(u,v,z+1.974),.028,12)
        for h in (.408,1.555):
            for v in (y,y+2.011):
                frame.tube((x,v,z+h),(x+.902,v,z+h),.024,12)
            for u in (x,x+.901):
                frame.tube((u,y,z+h),(u,y+2.012,z+h),.024,12)
            for j in range(11):
                v = y+.066+j*.186
                frame.box(x+.024,x+.877,v,v+.023,z+h-.018,z+h+.015)
        for u in (x,x+.901):
            frame.tube((u,y+.043,z+1.836),(u,y+1.965,z+1.836),.019,12)
            for j in range(8):
                v = y+.065+j*.269
                frame.tube((u,v,z+1.567),(u,v,z+1.835),.012,10)
        if ladder_side == 'left':
            upper = ((x+.928,y+1.628,z+1.612),(x+.928,y+1.952,z+1.612))
            lower = ((x+1.076,y+1.628,z),(x+1.076,y+1.952,z))
        else:
            upper = ((x-.025,y+.337,z+1.614),(x-.025,y+.657,z+1.614))
            lower = ((x-.164,y+.337,z),(x-.164,y+.657,z))
        for start,end in zip(lower,upper):
            frame.tube(start,end,.020,12)
        for j in range(1,7):
            ratio = j/7
            pair = [tuple(a[k]+ratio*(c[k]-a[k]) for k in range(3)) for a,c in zip(lower,upper)]
            frame.tube(*pair,.017,12)
        item = f'{key}-bunk-frame-{i}'
        b.create(item,frame,'furniture','metal',room=key,fixture='bunk_frame',walk='obstacle')
        assets.append(item)
        for j,h in enumerate((.423,1.570),1):
            g = Geometry()
            g.chamfer_box(x+.031,x+.870,y+.048,y+1.963,z+h,z+h+.120,.050)
            g.chamfer_box(x+.174,x+.746,y+.071,y+.392,z+h+.119,z+h+.188,.041)
            slot = 2*(i-1)+j
            item = f'{key}-bed-{slot}'
            b.create(item,g,'furniture','bed',room=key,fixture='resident_bed',bed_slot=slot,walk='obstacle',
                     src=['D120-FIT','D120-DESIGN'])
            assets.append(item)
    desk_runs = [(left+.155,3.792,1),(left+.155,4.508,1),(right-.153,5.955,-1),
                 (right-.153,6.697,-1),(left+1.069,1.694,1),(left+1.069,2.432,1)]
    for i,(x,y,side) in enumerate(desk_runs,1):
        g = Geometry()
        desk(g,x,y,side,z)
        item = f'{key}-study-place-{i}'
        b.create(item,g,'furniture','furniture',room=key,fixture='study_desk_and_chair',bed_slot=i,
                 walk='obstacle',src=['D120-FIT','D120-DESIGN'])
        assets.append(item)
    for side,x in enumerate((left+.156,right-.711)):
        banks = Geometry()
        low_y,high_y = (4.541,5.207) if side==0 else (5.952,6.615)
        banks.chamfer_box(x,x+.551,low_y,high_y,z+1.087,z+2.557,.024)
        for j in range(3):
            start = z+1.109+j*.474
            face = x+.549 if side==0 else x-.027
            banks.chamfer_box(face,face+.029,low_y+.032,high_y-.035,start,start+.431,.010)
            px = face+.039 if side==0 else face-.008
            banks.tube((px,high_y-.150,start+.118),(px,high_y-.150,start+.258),.009,10)
        anchor = (left+.061,x+.154) if side==0 else (x+.418,right-.063)
        for y in (low_y+.056,high_y-.091):
            banks.box(*anchor,y,y+.036,z+1.061,z+1.232)
        item = f'{key}-wardrobe-bank-{side+1}'
        b.create(item,banks,'furniture','furniture',room=key,fixture='three_person_lockers',walk='obstacle',
                 src=['D120-FIT','D120-DESIGN'])
        assets.append(item)
    return assets


class ResidentialWing:
    def __init__(self, dorm, side):
        self.dorm,self.side = dorm,side
        self.reflection = WingReflection(dorm.f,side)
        self.b = WingMeshes(dorm.b,self.reflection)
        self.c,self.cy = dorm.f.corridor_south,dorm.f.corridor_y

    def path(self, key, level, points, clearance):
        self.dorm.path(key,level,[self.reflection.point(p) for p in points],clearance)

    def balcony(self, key, level, left, right, z, cap, walls, frames, panes, trim):
        mid = (left+right)/2
        edge = 1.43
        cut = (mid-.659,mid+.659,z,z+2.235)
        win = (mid+.804,right-.235,z+.963,z+2.213)
        self.b.wall_bands(walls,left,right,edge,edge+.218,z,cap,[cut,win])
        frame_opening(frames,cut,edge+.029,.133,open_floor=True)
        glazing(frames,panes,win,edge+.065,.098,panes=2,transom=True)
        glazing(frames,panes,(cut[0]-.515,cut[0]-.019,z+.030,z+2.191),edge+.076,.076,panes=1)
        trim.chamfer_box(cut[0]-.54,cut[1]+.038,edge+.092,edge+.172,z-.015,z+.008,.009)
        trim.box(left+.061,right-.061,.033,.178,z,z+.517)
        trim.tube((left+.061,.111,z+1.098),(right-.061,.111,z+1.098),.031,16)
        for i in range(1,17):
            u = left+.051+i*(right-left-.1)/17
            trim.tube((u,.111,z+.514),(u,.111,z+1.103),.011,10)
        annex = key+'-balcony'
        asset = balcony_fixtures(self.b,annex,left,right,z,cap)
        title = '独立北阳台' if self.side=='north' else '独立南阳台'
        self.dorm.room(annex,level,'balcony',title,[asset],linked_to_suite=key,
                       local_bounds_m=self.reflection.bounds(left,.03,right,edge),wing=self.side)
        self.path(annex+'-entry-from-suite',level,[(mid,1.69,z),(mid,1.61,z),(mid,1.311,z),(mid,.690,z)],.149)

    def suite(self, level, i, left, right, z, cap, walls, frames, panes, trim):
        b,c = self.b,self.c
        key = f'{level}-{self.side}-dormitory-{i:02}'
        for u in (left,right) if i==8 else (left,):
            walls.box(u-.066,u+.066,.060,c-.067,z,cap)
        mid = (left+right)/2
        door = mid+.254
        opening = (door-.495,door+.495,z,z+2.265)
        window = (left+.285,left+1.209,z+1.31,z+2.18)
        b.wall_bands(walls,left,right,c-.067,c+.129,z,cap,[opening,window])
        frame_opening(frames,opening,c+.019,.098,open_floor=True)
        glazing(frames,panes,window,c-.015,.092,panes=2)
        frames.box(opening[1]-.061,opening[1]-.017,c-.821,c+.081,z+.015,z+2.207)
        frames.tube((opening[1]-.071,c-.699,z+1.048),(opening[1]-.107,c-.699,z+1.048),.013)
        assets = bunk_sets(b,key,left,right,z)
        assets.append(ceiling_service(b,key,left,right,z,cap))
        bath = key+'-ensuite'
        a,d = left+.117,left+1.776
        y0,y1 = 5.364,c-.067
        wet, mouth = make_private_bath(b,bath,a,d,y0,y1,z,cap,walls,frames)
        self.dorm.room(key,level,'dormitory','六人寝室',assets,beds=6,private_bathroom_id=bath,balcony_id=key+'-balcony',
                       local_bounds_m=self.reflection.bounds(left,1.65,right,c),wing=self.side,entry_x_m=door)
        self.dorm.room(bath,level,'private_bath','寝室独立卫生间',wet,en_suite_for=key,
                       local_bounds_m=self.reflection.bounds(a,y0,d,y1),wing=self.side)
        self.path(key+'-entry-from-hall',level,[(door,self.cy,z),(door,c+.25,z),(door,c-.31,z),
                  (door,6.02,z),(mid+.085,5.40,z),(mid+.085,2.74,z),(mid+.085,1.83,z),(mid,1.69,z)],.141)
        self.path(bath+'-entry-from-suite',level,[(door,5.194,z),(mouth,5.194,z),(mouth,5.60,z),
                  (mouth,6.21,z),(mouth,6.91,z)],.103)
        self.balcony(key,level,left,right,z,cap,walls,frames,panes,trim)

    def entry_room(self, level, left, right, z, cap, walls, frames, panes):
        b,c = self.b,self.c
        x = self.dorm.gate.lateral
        width = self.dorm.opt['entry_half_width_m']-.128
        for u in (left,right):
            walls.box(u-.065,u+.065,.223,c-.065,z,cap)
        gateway = (x-width,x+width,z,z+2.61)
        b.wall_bands(walls,left,right,0.,.231,z,cap,[gateway])
        frame_opening(frames,gateway,.044,.142,width=.059,open_floor=True)
        grille = (x-.88,x+.88,z+2.292,z+2.604)
        glazing(frames,panes,grille,.067,.096,panes=4)
        inner = (x-1.018,x+1.016,z,z+2.393)
        b.wall_bands(walls,left,right,c-.065,c+.125,z,cap,[inner])
        frame_opening(frames,inner,c+.012,.121,open_floor=True)
        g = Geometry()
        for lo,hi in ((left+.172,left+.779),(right-.797,right-.175)):
            g.chamfer_box(lo,hi,1.01,2.26,z,z+.570,.027)
            g.chamfer_box(lo-.027,hi+.028,1.044,2.245,z+.537,z+.628,.023)
        g.chamfer_box(right-.79,right-.154,4.12,5.42,z,z+.997,.037)
        g.chamfer_box(right-.881,right-.111,4.09,5.45,z+.986,z+1.052,.024)
        g.chamfer_box(right-.625,right-.225,4.57,4.635,z+1.103,z+1.385,.021)
        g.box(right-.461,right-.375,4.535,4.666,z+1.05,z+1.108)
        key = 'L1-south-entry-service'
        item = key+'-seating-and-service-desk'
        b.create(item,g,'furniture','furniture',room=key,fixture='reception_desk_and_seating',walk='obstacle')
        self.dorm.room(key,level,'entry_service','南侧入楼与宿舍服务',[item],
                       local_bounds_m=self.reflection.bounds(left,.231,right,c))
        self.path(key+'-hall-connection',level,[(x,1.04,z),(x,4.31,z),(x,7.21,z),(x,self.cy,z)],.218)

    def storey(self, level, index, z, cap, bays):
        walls,frames,panes,trim = (Geometry() for _ in range(4))
        for i,(left,right) in enumerate(bays,1):
            if index==0 and self.side=='south' and i==3:
                self.entry_room(level,left,right,z,cap,walls,frames,panes)
            else:
                self.suite(level,i,left,right,z,cap,walls,frames,panes,trim)
        for name,geo,role,material in [('room-shell',walls,'wall','interior'),('openings',frames,'window','window'),
                                       ('window-lights',panes,'window','pane'),('balcony-rails',trim,'trim','structure')]:
            self.b.create(f'{level}-{self.side}-{name}',geo,role,material,walk='obstacle')
