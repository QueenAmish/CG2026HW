"""Editable single and four-person suites with their own wet-room routes."""

import math

from single_fittings import (
    basin_fixture, open_door_leaf, shower_fixture, single_bed, toilet_fixture,
)
from white_mesh import Geometry, frame_opening
from yard_fittings import furniture


class Suites:
    four = {1, 4, 5, 6, 9}

    def __init__(self, project):
        self.p = project
        self.b = project.b
        self.bed = single_bed()
        self.desk, self.cabinet, self.chair = [item[0] for item in furniture("resident-fit")[1:]]
        self.bays = {}
        x = 3.38
        for i in range(1, 10):
            w = 4.48 if i in self.four else 2.64
            self.bays[i] = (x, x+w)
            x += w
        self.service_start = x

    def portal(self, walls, doors, left, right, wall_y, x, z, cap, opening_width=.93,
               hinge_right=True, swing_degrees=90):
        op = (x-opening_width/2, x+opening_width/2, z, z+2.18)
        self.b.wall_bands(walls, left, right, wall_y-.105, wall_y, z, cap, [op])
        frame_opening(doors, op, wall_y-.083, .106, open_floor=True, width=.038)
        if swing_degrees==90:
            open_door_leaf(doors, op, hinge_right, wall_y-.096, z)
            return
        move=Geometry()
        open_door_leaf(move,op,hinge_right,wall_y-.096,z)
        anchor_x=op[1]-.046 if hinge_right else op[0]+.044
        anchor_y=wall_y-.096
        angle=math.radians(swing_degrees-90)
        u,v=math.cos(angle),math.sin(angle)
        def rotate(p):
            a,b=p[0]-anchor_x,p[1]-anchor_y
            return anchor_x+a*u-b*v,anchor_y+a*v+b*u,p[2]
        doors.add_mirrored(move,rotate)

    def component(self, prefix, kind, geometry, *, material="furniture", role="furniture", walk="obstacle", **kw):
        cid = prefix + "-" + kind
        self.b.create(cid, geometry, role, material, room=prefix, fixture=kind, walk=walk,
                      src=[self.b.tag+"-FIT",self.b.tag+"-DESIGN"], **kw)
        return cid

    def place(self, mesh, key, label, translate, flip=False, **kw):
        placed = Geometry()
        placed.add_mirrored(mesh, translate, flip)
        return self.component(key,label,placed,**kw)

    def room_services(self,key,l,r,y,z,cap):
        x=(l+r)/2
        fan,light,ac=Geometry(),Geometry(),Geometry()
        fan.tube((x,y,cap-.44),(x,y,cap),.019,16)
        fan.tube((x,y,cap-.464),(x,y,cap-.396),.096,20)
        fan.tube((x,y,cap-.027),(x,y,cap),.058,16)
        for i in range(3):
            angle=i*math.tau/3
            fan.prism([(x+a*math.cos(angle)-b*math.sin(angle),y+a*math.sin(angle)+b*math.cos(angle))
                       for a,b in ((.064,-.048),(.464,-.059),(.535,.016),(.482,.076),(.072,.048))],
                      cap-.440,cap-.423)
        light.chamfer_box(x-.49,x+.49,1.45,1.53,cap-.055,cap,.013)
        ac.chamfer_box(r-.92,r-.124,.227,.433,cap-.383,cap-.105,.024)
        for i in range(6):
            h=cap-.344+i*.020
            ac.box(r-.861,r-.162,.431,.442,h,h+.008)
        ac.tube((r-.30,.412,cap-.39),(r-.30,.197,cap-.45),.018,12)
        return [self.component(key,k,g,material="ceramic",role="equipment",walk=None)
                for k,g in (("ceiling-fan",fan),("ceiling-light",light),("room-ac-unit",ac))]

    def beds_and_study(self,key,l,r,z,cap,count):
        ids = []
        if count == 1:
            ids.append(self.place(self.bed,key,"bed-1",lambda p:(l+.28+p[1],.32+p[0],z+p[2]),True,bed_slot=1))
            for src,name in ((self.desk,"desk"),(self.cabinet,"wardrobe"),(self.chair,"chair")):
                ids.append(self.place(src,key,name,lambda p:(l+.125+p[0],1.49+p[1],z+p[2])))
        else:
            for row,x in enumerate((l+.085,r-2.10)):
                bed=Geometry()
                bed.add_mirrored(self.bed,lambda p:(x+p[1],.32+p[0],z+p[2]),True)
                bed.add_mirrored(self.bed,lambda p:(x+p[1],.32+p[0],z+p[2]+1.14),True)
                for a in (.09,1.91):
                    for y in (.371,1.193):
                        bed.tube((x+a,y,z),(x+a,y,z+2.161),.023,14)
                for y in (1.251,):
                    for a in (.288,.624):
                        bed.tube((x+a,y,z),(x+a,y,z+1.713),.018)
                    for j in range(1,7):
                        h=z+.249*j
                        bed.tube((x+.288,y,h),(x+.624,y,h),.016)
                for a,b in ((.05,.267),(.640,1.95)):
                    bed.tube((x+a,1.19,z+1.994),(x+b,1.19,z+1.994),.018)
                ids.append(self.component(key,f"bunk-{row+1}",bed,material="bed",bed_slot=row*2+1))
            for k,(anchor,y,hand) in enumerate(((l+.10,1.455,1),(r-.10,1.455,-1),
                                                  (r-.10,2.305,-1),(r-.10,3.155,-1)),1):
                for mesh,name in ((self.desk,"desk"),(self.cabinet,"wardrobe"),(self.chair,"chair")):
                    ids.append(self.place(mesh,key,f"{name}-{k}",lambda p:(anchor+hand*p[0],y+.426*p[1],z+p[2]),hand<0))
        ids.extend(self.room_services(key,l,r,2.46,z,cap))
        outlet = Geometry()
        outlet.chamfer_box(r-.105,r-.065,1.93,2.085,z+.55,z+.646,.009)
        for y in (1.966,2.029):
            outlet.box(r-.112,r-.104,y,y+.032,z+.579,z+.605)
        ids.append(self.component(key,"network-outlet",outlet,material="window",role="equipment",walk=None))
        return ids

    def bath(self,key,l,r,s,n,z):
        basin,wc,shower,heater=Geometry(),Geometry(),Geometry(),Geometry()
        basin_fixture(basin,l+.312,s+.62,z)
        toilet_fixture(wc,l+.10,n-.51,z,-1)
        shower_fixture(shower,r-.117,n-.31,z)
        heater.tube((r-.19,n-.65,z+2.245),(r-.19,n-.26,z+2.245),.115,16)
        heater.tube((r-.19,n-.31,z+2.14),(r-.19,n-.31,z+1.50),.017,12)
        return [self.component(key,name,g,material=mat,role="equipment",walk=w)
                for name,g,mat,w in (
                    ("basin",basin,"ceramic","obstacle"),("wc",wc,"ceramic","obstacle"),
                    ("shower",shower,"metal",None),("water-heater",heater,"ceramic",None))]

    def four_bed(self,level,i,z,cap,walls,doors):
        p=self.p
        l,r = self.bays[i]
        key=f"{level}-dorm-{i:02d}"
        bath=key+"-bath"
        x=(l+r)/2
        self.portal(walls,doors,l,r,p.c,x,z,cap)
        ids=self.beds_and_study(key,l+.07,r-.07,z,cap,4)
        b0,b1,y0=l+.075,l+1.92,3.29
        walls.box(b1-.095,b1,y0,p.c-.105,z,cap)
        self.portal(walls,doors,b0,b1,y0,l+1.32,z,cap,.81,hinge_right=False)
        wet=self.bath(bath,b0,b1-.095,y0,p.c-.117,z)
        p.room(bath,level,"bathroom","四人套房卫浴",wet,local_bounds_m=[b0,y0,b1,p.c-.105],served_room_ids=[key])
        p.room(key,level,"dormitory","四人学生宿舍",ids,local_bounds_m=[l+.07,.23,r-.07,p.c-.105],
               entry_x_m=x,design_beds=4,bathroom_id=bath)
        p.path(key+"-entry",level,[(x,p.cy,z),(x,p.c-.25,z),(x,2.12,z)],.175)
        p.path(bath+"-entry",level,[(x,2.91,z),(l+1.32,2.91,z),(l+1.32,3.76,z)],.14)

    def single_pair(self,level,i,j,z,cap,walls,doors):
        p=self.p
        l,m=self.bays[i]
        _,r=self.bays[j]
        common=f"{level}-suite-{i:02d}-{j:02d}"
        wet=common+"-bath"
        self.portal(walls,doors,l,r,p.c,m,z,cap,1.03,swing_degrees=167)
        if self.b.tag=="D204":
            y,hall_y,lobby_y,locker0,locker1,landing_y,inside_y=3.86,4.35,4.34,4.21,4.71,3.53,3.10
        else:
            y,hall_y,lobby_y,locker0,locker1,landing_y,inside_y=4.32,4.81,4.81,4.67,5.17,3.99,3.56
        center_l,center_r=m-.808,m+.808
        # A T-shaped vestibule serves two bedroom doors and the shared bath.
        for a,b,x,right in ((l,center_l,l+.83,False),(center_r,r,r-.83,True)):
            self.portal(walls,doors,a,b,y,x,z,cap,.88,hinge_right=right)
        self.portal(walls,doors,center_l,center_r,y,m,z,cap,.82)
        walls.box(m-.054,m+.054,.231,1.782,z,cap)
        walls.box(center_l-.055,center_l+.055,1.72,y-.105,z,cap)
        walls.box(center_r-.055,center_r+.055,1.72,y-.105,z,cap)
        walls.box(center_l,center_r,1.72,1.828,z,cap)
        wet_ids=self.bath(wet,center_l+.059,center_r-.058,1.83,y-.106,z)
        p.room(wet,level,"bathroom","两个单人房共卫",wet_ids,local_bounds_m=[center_l,1.83,center_r,y],
               served_room_ids=[f"{level}-dorm-{k:02d}" for k in (i,j)])
        box=Geometry()
        box.chamfer_box(l+.18,l+.46,locker0,locker1,z,z+1.57,.014)
        box.chamfer_box(r-.48,r-.16,locker0,locker1,z,z+1.57,.014)
        p.room(common,level,"suite_lobby","双单人间共用套间入口",[self.component(common,"utility-lockers",box)])
        p.path(common+"-entry",level,[(m,p.cy,z),(m,lobby_y,z)],.18)
        p.path(wet+"-entry",level,[(m,lobby_y,z),(m,y+.17,z),(m,y-.48,z)],.143)
        for k,a,b,x,opposite in ((i,l,m,l+.83,False),(j,m,r,r-.83,True)):
            key=f"{level}-dorm-{k:02d}"
            ids=[]
            # Rounded single bed at the south wall, study equipment facing the outside flank.
            ids.append(self.place(self.bed,key,"bed-1",lambda q:(a+.28+q[1],.32+q[0],z+q[2]),True,bed_slot=1))
            side=-1 if opposite else 1
            anchor=b-.11 if opposite else a+.11
            for mesh,name in ((self.desk,"desk"),(self.cabinet,"wardrobe"),(self.chair,"chair")):
                ids.append(self.place(mesh,key,name,lambda q:(anchor+side*q[0],1.395+.71*q[1],z+q[2]),opposite))
            fixture=Geometry()
            fixture.chamfer_box(anchor-.042,anchor+.05,2.636,2.789,z+.532,z+.635,.008)
            ids.append(self.component(key,"network-outlet",fixture,material="window",role="equipment",walk=None))
            ids.extend(self.room_services(key,a+.08,b-.08,2.22,z,cap))
            p.room(key,level,"dormitory","单人研究生宿舍",ids,local_bounds_m=[a+.059,.23,b-.059,y-.105],
                   entry_x_m=x,design_beds=1,bathroom_id=wet,suite_id=common)
            # Routes stay outside the tucked chairs.
            inner = x + (-.49 if opposite else .49)
            p.path(key+"-entry",level,[(m,hall_y,z),(x,hall_y,z),(x,landing_y,z),(inner,landing_y,z),(inner,inside_y,z)],.137)

    def build(self,level,z,cap):
        walls,doors=Geometry(),Geometry()
        for i,(l,r) in self.bays.items():
            if i in self.four:
                self.four_bed(level,i,z,cap,walls,doors)
            elif i in (2,7):
                self.single_pair(level,i,i+1,z,cap,walls,doors)
            if i not in (3,8):
                walls.box(l-.061,l+.061,.231,self.p.c-.105,z,cap)
        walls.box(self.service_start-.06,self.service_start+.06,.231,self.p.c-.105,z,cap)
        self.b.create(level+"-dormitory-partitions",walls,"wall","interior",walk="obstacle")
        self.b.create(level+"-dormitory-door-sets",doors,"door","door",walk="obstacle")
