"""Two separate shaft meshes within the checked 120 addition envelope."""

from machine_parts import controls, raceway, traction_machine
from white_mesh import Geometry, frame_opening, glazing


class DoubleLift:
    def __init__(self, dorm):
        self.dorm,self.b = dorm,dorm.b
        self.left,self.right,self.south,self.north = dorm.f.checked_addition
        self.y0,self.y1 = dorm.f.shaft_y
        self.positions = dorm.f.shaft_x
        self.docked = {1:'L1',2:'L4'}
        self.landings = []

    def floor_and_bridges(self, level, z, index):
        deck, link, rail = Geometry(), Geometry(), Geometry()
        x0,x1,y0,y1 = self.left,self.right,self.south,self.north
        _,_,g0,g1 = self.dorm.f.courtyard
        if index<7:
            deck.box(x0,x1,y0,self.y0+.16,z-.229,z)
            deck.box(x0,x1,self.y1-.17,y1,z-.229,z)
            for left,right in ((x0,self.positions[0][0]+.17),
                               (self.positions[0][1]-.17,self.positions[1][0]+.17),
                               (self.positions[1][1]-.17,x1)):
                deck.box(left,right,self.y0+.16,self.y1-.17,z-.229,z)
        else:
            deck.box(x0,x1,y0,y1,z-.229,z)
        link.box(x0,x1,g0,y0,z-.229,z)
        link.box(x0,x1,y1,g1,z-.229,z)
        for x in (x0+.051,x1-.051):
            end = y0 if index==7 else g1
            rail.tube((x,g0+.025,z+1.062),(x,end-.021,z+1.062),.034,15)
            count = 32 if index<7 else 8
            for i in range(count):
                y = g0+.065+i*(end-g0-.115)/(count-1)
                rail.tube((x,y,z),(x,y,z+1.047),.019,12)
            if index==7:
                rail.tube((x,y1+.023,z+1.062),(x,g1-.024,z+1.062),.034,15)
                for i in range(8):
                    y = y1+.067+i*(g1-y1-.115)/7
                    rail.tube((x,y,z),(x,y,z+1.047),.019,12)
        self.b.create(level+'-lift-annex-deck',deck,'floor','floor',walk='both',src=['D120-LIFT','D120-DESIGN'])
        self.b.create(level+'-court-connecting-decks',link,'floor','floor',walk='both',src=['D120-LIFT','D120-DESIGN'])
        self.b.create(level+'-court-bridge-rails',rail,'railing','metal',walk='obstacle',src=['D120-LIFT','D120-DESIGN'])
        if index==0:
            pit = Geometry()
            for left,right in self.positions:
                a,b = self.y0,self.y1
                pit.box(left,right,a,b,z-.478,z-.355)
                pit.box(left,left+.171,a,b,z-.355,z)
                pit.box(right-.171,right,a,b,z-.355,z)
                pit.box(left+.171,right-.171,a,a+.171,z-.355,z)
                pit.box(left+.171,right-.171,b-.17,b,z-.355,z)
            self.b.create('L1-lift-pits-and-support',pit,'foundation','base',walk='obstacle')
        x = x0+.52
        south = self.dorm.cy
        north = self.dorm.d-south
        if index<7:
            self.dorm.path(level+'-cross-court-bridge',level,[(x,south,z),(x,g0+.30,z),(x,y0+.34,z),
                           (x,self.y0+.34,z),(x,self.y1-.34,z),(x,y1+.22,z),(x,g1+.52,z),(x,north,z)],.165)

    def car(self, key, number, west, east, z):
        mid = (west+east)/2
        y0,y1 = self.y0,self.y1
        support,cover = Geometry(), Geometry()
        support.chamfer_box(west+.205,east-.205,y0+.169,y1-.248,z-.127,z,.030)
        for x in (west+.208,east-.261):
            cover.chamfer_box(x,x+.052,y0+.185,y1-.252,z,z+2.221,.016)
        cover.box(west+.248,east-.248,y1-.309,y1-.249,z,z+2.218)
        cover.chamfer_box(west+.205,east-.207,y0+.166,y1-.247,z+2.211,z+2.283,.031)
        cover.tube((west+.338,y1-.341,z+1.064),(east-.338,y1-.341,z+1.064),.023,14)
        cover.tube((west+.290,y0+.599,z+1.065),(west+.290,y1-.366,z+1.065),.019,14)
        cover.chamfer_box(mid-.542,mid+.547,y0+1.10,y0+1.264,z+2.178,z+2.216,.028)
        self.b.create(key+'-car-platform',support,'floor','floor',walk='both')
        self.b.create(key+'-car-body',cover,'equipment','interior',walk='obstacle')
        level = self.docked[number]
        route = key+'-entry-into-open-car'
        self.dorm.path(route,level,[(mid,y0-.24,z),(mid,y0+.070,z),(mid,y0+.234,z),(mid,y0+1.18,z)],.172)
        return route

    def storey(self, level, index, z, cap):
        self.floor_and_bridges(level,z,index)
        for number,(west,east) in enumerate(self.positions,1):
            mid = (west+east)/2
            y0,y1 = self.y0,self.y1
            shell,frames,leaves,indicator = (Geometry() for _ in range(4))
            shell.box(west,west+.171,y0,y1,z,cap)
            shell.box(east-.171,east,y0,y1,z,cap)
            shell.box(west+.171,east-.171,y1-.17,y1,z,cap)
            cut = (mid-.640,mid+.640,z,z+2.245)
            self.b.wall_bands(shell,west+.171,east-.171,y0,y0+.171,z,cap,[cut])
            frame_opening(frames,cut,y0+.019,.154,open_floor=True,width=.054)
            frames.chamfer_box(mid-.584,mid+.584,y0-.082,y0+.214,z-.015,z+.01,.008)
            dock = level==self.docked[number]
            if dock:
                for lo,hi in ((mid-1.048,mid-.585),(mid+.585,mid+1.045)):
                    leaves.chamfer_box(lo,hi,y0+.109,y0+.160,z+.013,z+2.183,.012)
            else:
                for lo,hi in ((mid-.585,mid-.006),(mid+.006,mid+.585)):
                    leaves.chamfer_box(lo,hi,y0+.078,y0+.135,z+.013,z+2.182,.011)
            for x in (west+.218,east-.270):
                indicator.box(x,x+.048,y0+1.313,y0+1.374,z,cap)
            call = mid+.806
            indicator.chamfer_box(call-.056,call+.052,y0-.041,y0+.010,z+1.001,z+1.432,.017)
            for h in (1.117,1.24):
                indicator.tube((call,y0-.059,z+h),(call,y0-.034,z+h),.021,12)
            indicator.chamfer_box(mid-.246,mid+.241,y0-.042,y0+.006,z+2.351,z+2.486,.024)
            key = f'{level}-lift-{number}'
            self.b.create(key+'-shaft',shell,'wall','structure',walk='obstacle',src=['D120-LIFT','D120-DESIGN'])
            self.b.create(key+'-hall-frame',frames,'door','metal',walk='obstacle')
            self.b.create(key+'-hall-panel',leaves,'door','darker',walk='obstacle')
            self.b.create(key+'-call-station',indicator,'equipment','metal',room=key,fixture='lift_indicators_and_guides')
            hall = key+'-arrival'
            self.dorm.room(key,level,'lift_lobby',f'{number} 号梯候梯区',[key+'-call-station'],
                           real_stop_documented=False,demo_state='open' if dock else 'closed')
            self.dorm.path(hall,level,[(mid,self.dorm.cy,z),(mid,self.south+.44,z),(mid,y0-.24,z)],.171)
            self.landings.append({'level':level,'lift_number':number,'shaft_component_id':key+'-shaft',
                                  'door_component_id':key+'-hall-panel','frame_component_id':key+'-hall-frame',
                                  'arrival_route':hall,'car_open_route':self.car(key,number,west,east,z) if dock else None,
                                  'known_actual_stop':None})

    def machine_floor(self, z):
        level = 'L8'
        self.floor_and_bridges(level,z,7)
        self.machine_roof = z+2.49
        cap = self.machine_roof-.17
        s,n = self.south,self.north
        west,east = self.left,self.right
        midwall = (west+east)/2
        shell,frames,panes,roof = (Geometry() for _ in range(4))
        for left,right in ((west,west+.19),(midwall-.09,midwall+.09),(east-.19,east)):
            shell.box(left,right,s,n,z,cap)
        for number,(left,right) in enumerate(((west,midwall),(midwall,east)),1):
            x = (left+right)/2
            opening = (x-.543,x+.552,z,z+2.115)
            self.b.wall_bands(shell,left,right,s,s+.176,z,cap,[opening])
            frame_opening(frames,opening,s+.023,.122,open_floor=True,width=.048)
            frames.box(opening[0]+.047,opening[0]+.091,s+.071,s+.834,z+.016,z+2.057)
            louvers = (x-.577,x+.577,z+1.493,z+1.984)
            self.b.wall_bands(shell,left,right,n-.179,n,z,cap,[louvers])
            glazing(frames,panes,louvers,n-.144,.105,panes=2)
            for i in range(7):
                h = z+1.516+i*.063
                frames.box(x-.542,x+.542,n-.028,n+.018,h,h+.028)
            key = f'L8-machinery-{number}'
            motor,sheave = traction_machine(x,n-1.05,z)
            fixtures = [('traction-motor-and-coupling',motor,'structure','drive_motor_and_coupling'),
                        ('grooved-sheave-and-ropes',sheave,'metal','grooved_sheave_and_ropes'),
                        ('control-cabinet',controls(right,n,z),'interior','motor_control_cabinet'),
                        ('wall-raceway-and-cables',raceway(x,right,n,z),'metal','mounted_cable_raceway')]
            ids = []
            for name,geometry,material,kind in fixtures:
                item = key+'-'+name
                self.b.create(item,geometry,'equipment',material,room=key,fixture=kind,
                              walk='obstacle',src=['D120-PERMIT','D120-DESIGN'])
                ids.append(item)
            self.dorm.room(key,level,'equipment_room',f'{number} 号梯曳引与控制室',ids,
                           local_bounds_m=[left,s,right,n],access_state='maintenance_only_inferred')
            self.dorm.path(key+'-accessible-maintenance',level,[(x,self.dorm.cy,z),(x,s-.32,z),(x,s+.51,z),
                           (x,s+1.76,z),(x,s+3.57,z)],.163)
        roof.chamfer_box(west-.082,east+.082,s-.082,n+.082,cap,self.machine_roof,.046)
        self.b.create('elevator-annex-machine-shell',shell,'wall','plaster',walk='obstacle',src=['D120-LIFT','D120-PERMIT','D120-DESIGN'])
        self.b.create('elevator-annex-machine-doors-frames',frames,'door','metal',walk='obstacle')
        self.b.create('elevator-annex-machine-vents',panes,'window','pane',walk='obstacle')
        self.b.create('elevator-annex-roof',roof,'roof','structure',layer=self.b.roof,walk='both',src=['D120-LIFT','D120-DESIGN'])
