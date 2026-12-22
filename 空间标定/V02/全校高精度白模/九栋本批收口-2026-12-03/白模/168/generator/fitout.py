"""Suite construction, room-level fixtures and independently checkable room routes."""
import math

from circulation import path
from envelope import wall
from geom import Assembly,round_ring


def bed(a,x,y,heading=0):
    sign=1 if heading==0 else -1
    a.fillet((x,y,.282,x+.929,y+1.96,.434),"oak",.035)
    a.fillet((x+.024,y+.025,.425,x+.906,y+1.927,.545),"white",.068,.016)
    a.fillet((x+.03,y+.611,.531,x+.902,y+1.912,.562),"cloth",.048)
    a.fillet((x+.134,y+.145,.539,x+.780,y+.478,.642),"ceiling",.111,.015)
    a.fillet((x-.016,y-.044,0,x+.947,y+.060,1.005),"laminate",.041)
    for u in (x+.06,x+.87):
        for v in (y+.088,y+1.83):
            a.box((u-.032,v-.041,.007,u+.032,v+.041,.335),"oak")
            a.shoe(u,v,0,.060,.077)
    a.box((x+.018,y+1.818,.278,x+.912,y+1.925,.357),"oak")


def wardrobe(a,x,y,w=.92,h=1.81):
    a.fillet((x,y,.038,x+w,y+.53,h),"oak",.031,.009)
    a.box((x+.02,y+.526,.104,x+w-.020,y+.554,h-.048),"laminate")
    mid=x+w/2
    a.box((mid-.006,y+.554,.11,mid+.006,y+.557,h-.068),"seal")
    for u in (mid-.069,mid+.073):
        a.pipe(((u,y+.552,.861),(u,y+.576,.883),(u,y+.576,1.082),(u,y+.551,1.107)),
               .009,"metal",8)
    for u in (x+.081,x+w-.081):
        for v in (y+.076,y+.45):
            a.shoe(u,v,0,.079,.073)


def chair(a,x,y):
    a.fillet((x-.215,y-.195,.428,x+.215,y+.204,.478),"seat",.048,.011)
    a.fillet((x-.205,y+.168,.513,x+.204,y+.228,.861),"oak",.031)
    for dx in (-.161,.161):
        for dy in (-.151,.151):
            a.pipe(((x+dx,y+dy,.016),(x+dx*.89,y+dy*.83,.434)),.016,"metal",8)
            a.shoe(x+dx,y+dy,0,.051,.052)
        a.pipe(((x+dx,y+.139,.422),(x+dx,y+.194,.827)),.013,"metal",8)


def table(a,x,y,width=1.23,depth=.55,high=.735):
    a.fillet((x,y,high,x+width,y+depth,high+.044),"laminate",.041,.009)
    for u in (x+.092,x+width-.094):
        for v in (y+.073,y+depth-.071):
            a.beam((u,v,.013),(u,v,high+.003),.043,.049,"metal")
            a.shoe(u,v,0,.079,.076)
    a.box((x+.083,y+.441,high-.131,x+width-.081,y+.479,high-.027),"oak")


def fan(a,x,y,h):
    a.pipe(((x,y,h+.03),(x,y,h-.246)),.028,"aluminum",10)
    a.pipe(((x,y,h-.279),(x,y,h-.161)),.096,"white",16)
    for i in range(3):
        angle=math.tau*i/3
        d=(math.cos(angle),math.sin(angle))
        a.beam((x+d[0]*.074,y+d[1]*.074,h-.224),
               (x+d[0]*.488,y+d[1]*.488,h-.211),.104,.024,"ceiling")
    a.pipe(((x,y,h-.295),(x,y,h-.288)),.05,"lamp",12)


def luminaire(a,x,y,h):
    a.fillet((x-.405,y-.061,h-.081,x+.407,y+.059,h-.012),"white",.020)
    a.fillet((x-.376,y-.048,h-.095,x+.377,y+.046,h-.067),"lamp",.016)


def hvac(a,x,y,h,direction=1):
    a.fillet((x-.434,y-.086,h-.432,x+.435,y+.082,h-.179),"white",.037,.009)
    a.box((x-.363,y+.080*direction-.005,h-.407,x+.365,y+.081*direction+.005,h-.365),"seal")
    for j in range(8):
        u=x-.355+j*.101
        a.box((u,y+.081*direction-.002,h-.396,u+.075,y+.083*direction+.011,h-.388),"aluminum")
    a.pipe(((x+.425,y,h-.284),(x+.505,y-.074,h-.28),(x+.531,y-.074,h-.551)),.013,"gray",8)


def basin(a,x,y):
    a.fillet((x-.274,y-.20,.747,x+.27,y+.278,.831),"white",.082,.012)
    groups=[]
    for h,w,d in ((.827,.192,.156),(.791,.151,.107),(.771,.060,.051)):
        groups.append([(u,v,h) for u,v in round_ring(x-w,y+.018-d,x+w,y+.018+d,.035,4)])
    a.loft(groups,"precast")
    a.pipe(((x,y+.191,.815),(x,y+.196,.960),(x,y+.107,.971),(x,y+.063,.921)),
           .014,"aluminum",10)
    a.pipe(((x,y,.746),(x,y,.539),(x,y+.203,.528)),.024,"metal",8)
    a.beam((x-.216,y-.041,.741),(x-.213,y+.21,.542),.049,.043,"aluminum")
    a.beam((x+.217,y-.039,.741),(x+.219,y+.209,.544),.049,.043,"aluminum")


def toilet(a,x,y):
    a.fillet((x-.177,y-.362,0,x+.178,y+.262,.399),"white",.152,.027)
    a.fillet((x-.222,y-.376,.366,x+.222,y+.292,.451),"white",.181,.015)
    a.fillet((x-.169,y-.31,.449,x+.176,y+.206,.460),"precast",.136)
    a.fillet((x-.166,y+.117,.426,x+.166,y+.323,.791),"white",.045)
    a.pipe(((x,y+.228,.784),(x,y+.228,.805)),.022,"aluminum",10)


def bath_assets(a,w,d,h):
    toilet(a,.489,d-.75)
    basin(a,w-.41,.41)
    a.fillet((w-.674,.591,1.112,w-.149,.609,1.686),"aluminum",.016)
    a.box((w-.650,.591,1.140,w-.175,.594,1.663),"glass")
    a.fillet((w-.732,d-.624,1.748,w-.296,d-.320,2.194),"white",.040)
    a.pipe(((w-.492,d-.523,1.74),(w-.492,d-.525,1.36),(w-.678,d-.536,1.10)),.014,"metal",8)
    a.pipe(((w-.483,d-.413,1.738),(w-.595,d-.477,1.58)),.011,"aluminum",8)
    a.pipe(((w-.733,d-.231,.65),(w-.733,d-.231,2.021),
            (w-.731,d-.392,2.08),(w-.631,d-.474,2.048)),.015,"aluminum",11)
    a.pipe(((w-.628,d-.475,2.047),(w-.599,d-.665,2.022)),.042,"aluminum",14)
    a.box((w-.92,d-.11,.031,w-.10,d-.066,.043),"precast")
    a.pipe(((w-.32,d-.296,0),(w-.32,d-.296,.008)),.064,"seal",12)
    luminaire(a,w*.52,d*.6,h)


class Household:
    def __init__(self,P,g,s,k,unit,z,top,ext):
        self.P,self.g,self.s,self.k,self.unit,self.z,self.top,self.ext=P,g,s,k,unit,z,top,ext
        self.w,self.d=unit.width,unit.depth
        self.prefix=f"L{k}_{unit.id}"
        self.h=top-z
        self.rows=[]
        self.routes=[]
        self.source=(s.source+"-FIT",s.source+"-DESIGN")
        self.entry=self.w*.59
        self.roomfront=self.d-3.24
        self.bathw=min(2.24,self.w*.38)
        self.bathd=min(2.30,self.roomfront-.58)
        self.access_v=max(self.bathd+.243,self.roomfront-.427)
        self.cent=unit.width*.66

    def L(self,x,y,h=0):
        return self.unit.place(x,y,self.z+h)

    def context(self,key,short,use,objects,center,capacity=None):
        rid=self.prefix+"_"+key
        record={"id":rid,"level":f"L{self.k}","name":short,"use":use,"state":"inferred",
                "source_ids":list(self.source),"fixture_ids":[],"center_local":self.L(*center)[:2]}
        if capacity is not None:
            record.update({"capacity":capacity, "capacity_source_state":"documented_suite_size" if use=="suite_living" else "inferred_bedroom_capacity",
                           "room_partition_state":"inferred"})
        for tag,a,cat,blocked in objects:
            needle=rid+"_"+tag
            obj=self.P.emit(needle,self.g,a,cat,warp=lambda x,y,h:self.L(x,y,h),
                    room=rid,source=self.source,walk="obstacle" if blocked else None)
            if obj:
                record["fixture_ids"].append(needle)
        self.rows.append(record)
        return rid

    def boxwall(self,key,a,b,holes=(),depth=.118):
        start=self.L(*a)[:2]
        end=self.L(*b)[:2]
        wall(self.P,self.g,self.prefix+"_"+key,start,end,self.z,self.top,holes,
             self.source,depth=depth,material="ceiling",outdoors=False)

    def finish_shell(self):
        w,d=self.w,self.d
        self.boxwall("actual_suite_entry",(0,0),(w,0),
             ((self.entry-.63,self.entry+.63,0,2.26,"door"),),.148)
        self.boxwall("side_partition_r",(w,0),(w,d))
        self.boxwall("side_partition_l",(0,d),(0,0))
        # Only cover spans that lack a real external wall. The facade sashes
        # provide real daylight at the sleeping rooms and the balcony aperture.
        if self.ext:
            edge_a,edge_b=self.ext[4]
            x0,y0,_=self.L(0,d)
            x1,y1,_=self.L(1,d)
            limits=sorted((x-x0)*(x1-x0)+(y-y0)*(y1-y0) for x,y in (edge_a,edge_b))
            left=max(0.,min(w,limits[0]))
            right=max(0.,min(w,limits[1]))
            for j,(lo,hi) in enumerate(((0,left),(right,w))):
                if hi-lo>.018:
                    self.boxwall(f"enclosed_return_beyond_facade_{j}",(hi,d),(lo,d))
        else:
            self.boxwall("inside_alcove_back",(w,d),(0,d))
        b=self.bathw
        bedge=self.bathd
        self.boxwall("bath_rear_wall",(b,bedge),(0,bedge))
        self.boxwall("bath_left_entry_return",(b,0),(b,bedge),
             ((.79,1.81,0,2.12,"door"),))

    def floor_route(self,key,course,clear=.17):
        self.routes.append(path(self.prefix+"_"+key,self.k,[self.L(*q) for q in course],
                                clear,"suite_inner"))

    def bedroom(self,start,end,suffix,count):
        f=self.roomfront
        width=end-start
        gap=min(.69,width*.18)
        door=start+width*.56
        # Retain an uninterrupted aisle from the suite to a true bedroom aperture.
        self.boxwall("bedroom_"+suffix+"_front",(start,f),(end,f),
             ((door-start-.54,door-start+.54,0,2.18,"door"),))
        if end<self.w-.01:
            self.boxwall("bedroom_"+suffix+"_end",(end,f),(end,self.d))
        if start>0:
            self.boxwall("bedroom_"+suffix+"_other_side",(start,self.d),(start,f))
        beds,case,lights=Assembly(),Assembly(),Assembly()
        spacing=width/count
        if count==3 and width/3<1.13:
            raise ValueError("A three-person bedroom needs an extra bed bay.")
        probe=[]
        for j in range(count):
            x=start+(j+.5)*spacing-.455
            y=self.d-2.17
            bed(beds,x,y)
            probe.append(self.P.frame.world(*self.L(x+.477,y+.72,.560)))
        wardrobe(case,start+.068,f+.17,min(.91,width*.25),h=1.65)
        u=(start+end)/2
        fan(lights,u,f+1.38,self.h)
        luminaire(lights,u,f+1.0,self.h)
        hvac(lights,u,self.d-.16,self.h)
        rid=self.context("sleep_"+suffix,f"{count}人寝室","bedroom",
             (("actual_beds_and_mattresses",beds,"furniture",True),("floor_fixed_wardrobe",case,"furniture",True),
              ("wall_ac_and_ceiling_fan",lights,"equipment",False)),(u,f+1.5),count)
        self.rows[-1]["saved_mattress_probe_world"]=probe
        self.floor_route("bedroom_"+suffix+"_threshold",
              ((self.cent,self.access_v),(door,self.access_v),(door,f+.38)))

    def interior(self):
        self.finish_shell()
        w,d=self.w,self.d
        b=self.bathw
        bb=self.bathd
        bath,desk,sofa,electric=Assembly(),Assembly(),Assembly(),Assembly()
        bath_assets(bath,b-.06,bb-.047,self.h)
        self.context("bath","套内独立卫生间","bathroom",
                     (("ceramic_basin_wc_shower_and_hot_water_unit",bath,"equipment",True),),(b*.52,bb*.60))
        # Move the bathroom test station through the jamb into its clear approach.
        self.floor_route("private_bath_through_jamb",
                         ((self.entry,1.31),(b+.35,1.31),(b-.34,1.31)),.17)
        self.floor_route("suite_lobby_and_balcony_hall",
                         ((self.entry,-.62),(self.entry,.43),(self.entry,1.31),
                          (self.entry,min(2.52,self.access_v-.10)),(self.cent,self.access_v),
                          (self.cent,self.roomfront+.23),(self.cent,d-.20)),.185)
        self.bedroom(.0,w*.47 if self.unit.beds>=4 else w*.51,"1",2 if self.unit.beds<=4 else 3)
        if self.unit.beds>=3:
            start=w*.728 if self.unit.beds==4 else w*.736
            self.bedroom(start,w,"2",self.unit.beds-(3 if self.unit.beds>=5 else 2))
        radius=w*.164
        depth_limit=max(2.66,self.roomfront)
        counter_y=.87
        table(desk,w-1.44,counter_y,1.23,.53)
        chair(desk,w-1.00,counter_y+.92)
        if depth_limit>3.55:
            table(desk,w-1.37,2.94,1.16,.40)
        long_seat=self.access_v-bb>.90
        if long_seat:
            y0,y1=bb+.14,min(bb+.77,self.access_v-.23)
            sofa.fillet((.34,y0,.111,2.16,y1,.431),"oak",.081,.018)
            sofa.fillet((.366,y0+.029,.426,2.13,y1-.021,.492),"cloth",.062,.013)
            sofa.fillet((.34,y0+.033,.467,2.16,y0+.166,.854),"seat",.043)
            for x in (.47,2.02):
                for y in (y0+.110,y1-.094):
                    sofa.shoe(x,y,0,.085,.098)
                sofa.fillet((x-.10,y0+.024,.43,x+.09,y1-.074,.594),"cloth",.045)
        else:
            chair(sofa,w-.438,min(self.roomfront-.35,2.45))
        for y in (1.28,self.roomfront-.44):
            luminaire(electric,self.cent,y,self.h)
        electric.box((w-.20,1.32,.39,w-.111,1.54,.492),"aluminum")
        electric.box((w-.205,1.386,.417,w-.202,1.452,.454),"seal")
        electric.box((w-.252,.75,.315,w-.183,.847,.377),"cream")
        electric.box((w-.256,.762,.337,w-.253,.806,.350),"board")
        living=self.context("living","套房起居与学习区","suite_living",(
              ("study_desks_and_seat",desk,"furniture",True),("sofa_with_actual_foot_pads",sofa,"furniture",True),
              ("power_network_and_ceiling_lights",electric,"equipment",False)),(w*.56,self.d*.42),self.unit.beds)
        if self.ext:
            xy=self.ext[3]
            ax,ay=self.unit.outward
            end=(xy[0]+ax*.795,xy[1]+ay*.795,self.z-.014)
            before=self.L(self.cent,self.d-.20)
            self.routes.append(path(self.prefix+"_physical_balcony_threshold",self.k,
                                    (before,self.L(self.cent,self.d+.039),end),.17,"balcony"))
        return self.rows,self.routes


def public_lobby(P,g,s,k,z,top):
    a,b,c=Assembly(),Assembly(),Assembly()
    x,y=s.entry
    if k==1:
        a.fillet((x-4.15,y+1.35,z+.035,x-2.09,y+2.03,z+1.02),"oak",.05,.009)
        a.fillet((x-4.16,y+1.27,z+1.011,x-2.05,y+2.08,z+1.075),"laminate",.04,.012)
        for u in (x-3.61,x-2.37):
            for v in (y+1.47,y+1.89):
                a.shoe(u,v,z,.112,.100)
        a.fillet((x-3.295,y+1.767,z+1.074,x-2.915,y+1.979,z+1.115),"metal",.02)
        a.beam((x-3.1,y+1.89,z+1.112),(x-3.10,y+1.89,z+1.35),.063,.073,"metal")
        a.fillet((x-3.362,y+1.853,z+1.31,x-2.84,y+1.912,z+1.60),"board",.022)
        for j in range(10):
            u=x+2.48+j*.225
            for k0 in range(3):
                h=z+.377+k0*.25
                b.box((u,y+1.22,h,u+.200,y+1.56,h+.226),"aluminum")
                b.box((u+.018,y+1.213,h+.105,u+.181,y+1.221,h+.135),"seal")
        p=(x+3.14,y+2.54)
        for i in (-1,1):
            u=p[0]+i*.37
            b.box((u-.054,p[1]-.052,z+.013,u+.054,p[1]+.049,z+.44),"metal")
        b.fillet((p[0]-.79,p[1]-.217,z+.43,p[0]+.79,p[1]+.221,z+.493),"oak",.043)
        b.fillet((p[0]-.78,p[1]+.147,z+.503,p[0]+.78,p[1]+.217,z+.77),"seat",.029)
        bound=(x-4.35,y+1.15,x+4.80,y+2.87)
        rid="L1_open_entrance_service_lobby"
        ext=P.emit(rid+"_concierge_desk_with_real_mounts",g,a,"furniture",room=rid,
                   walk="obstacle",source=s.source+"-DESIGN")
        P.emit(rid+"_mailboxes_and_public_bench",g,b,"furniture",room=rid,
               walk="obstacle",source=s.source+"-DESIGN")
    else:
        ext=None
    hx=top-.237
    mid=s.spine
    for x0 in range(1,10):
        u=x0*(6.48 if s.number=="168" else 4.7)
        c.fillet((u-.331,mid-.074,hx,u+.336,mid+.073,hx+.068),"aluminum",.019)
        c.fillet((u-.303,mid-.052,hx-.019,u+.304,mid+.054,hx+.008),"lamp",.014)
        for x1 in (u-.254,u+.26):
            c.pipe(((x1,mid,hx+.064),(x1,mid,top+.006)),.009,"metal",8)
    P.emit(f"L{k}_main_hall_light_strips",g,c,"equipment",source=s.source+"-DESIGN")
    if not ext:
        return []
    return [{"id":rid,"level":"L1","name":"候选入口服务厅及信箱","use":"service_lobby","state":"inferred",
             "fixture_ids":[rid+suf for suf in ("_concierge_desk_with_real_mounts","_mailboxes_and_public_bench")],
             "local_room_bounds_m":bound}]

