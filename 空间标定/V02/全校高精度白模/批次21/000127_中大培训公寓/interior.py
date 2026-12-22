"""Room edges, separate guest facilities and physical routes through all seven floors."""
from dataclasses import dataclass
from math import cos, radians, sin

from fixtures import (
    DORM, FOOD, OFFICE, ac, basin, bed, chair, cleaner, counter, data_socket,
    desk, fit, large_table, monitor, shelves, shower, toilet, wardrobe,
)
from geometry import BOX_FACES, Solid, slab, wall
from layout import (
    AUX_CAVITY, BUILDING_PLATE, CORE_L, CORE_N, CORE_R, D, ENTRY, LENGTH, LEVELS,
    LIFT_CAVITY, MAIN_CAVITY, NORTH_ROOM_BANDS, ROOF, SOUTH_ROOM_BANDS,
)

FIRST = LEVELS[0]
HOME = ENTRY["公寓门厅"]
DINE = ENTRY["餐饮 101–108"]
WORK = ENTRY["学术／后勤 112、113"]
INTERIOR = ("F01", "G01")
WALL = .135
LOW_CORRIDOR = 4.42
HIGH_CORRIDOR = 6.24
AXIS = 5.33
MAIN_WALL_END = 22.34
MAIN_DOCK = 22.78
MAIN_CROSS = 23.12
AUX_DOCK = 37.99


@dataclass(frozen=True)
class Room:
    key: str
    name: str
    use: str
    bounds: tuple
    source_ids: tuple
    fixture_ids: tuple = ()
    presence: str = "documented"

    def publish(self, building):
        x0,x1,y0,y1=self.bounds
        saved_bounds=self.bounds
        if building.reflect_axis is not None:
            saved_bounds=(building.reflect_axis-x1,building.reflect_axis-x0,y0,y1)
        building.rooms.append({
            "id":self.key,"level":self.key.split("-",1)[0],"name":self.name,
            "use":self.use,"state":"inferred","presence":self.presence,
            "bounds_uv_m":saved_bounds,"approximate_interior_area_m2":round((x1-x0)*(y1-y0),2),
            "source_ids":list(self.source_ids),"fixture_ids":list(self.fixture_ids),
        })


def partition(building,key,group,start,end,z,height,doors=(),sources=INTERIOR,thickness=WALL):
    a,b=start
    c,d=end
    horizontal=a!=c
    sign=1 if (c>a if horizontal else d>b) else -1
    shift=thickness/2
    p=(a,b-sign*shift) if horizontal else (a+sign*shift,b)
    q=(c,d-sign*shift) if horizontal else (c+sign*shift,d)
    offset=a if horizontal else b
    openings=[(abs(center-offset)-width/2,abs(center-offset)+width/2,z,z+2.10)
              for _,center,width in doors]
    mesh,transform=wall(p,q,z,z+height,thickness,openings)
    building.add(key,"室内实体隔墙及墙洞",mesh,"wall",group,walk="obstacle",sources=sources)
    for (door,_,_), (lo,hi,_,top) in zip(doors,openings):
        frame=Solid()
        frame.transformed_box(lo+.005,lo+.046,.015,thickness-.012,z,top-.01,"desk",transform)
        frame.transformed_box(hi-.046,hi-.005,.015,thickness-.012,z,top-.01,"desk",transform)
        frame.transformed_box(lo+.046,hi-.046,.015,thickness-.012,top-.055,top-.007,"desk",transform)
        building.add(key+"."+door+".frame","独立门框",frame,"door_frame",group,walk="obstacle",sources=sources)
        door_mesh=Solid()
        angle=radians(87)
        def swing(s,x,h):
            return transform(lo+.064+s*cos(angle)+x,thickness-.024+s*sin(angle),h)
        width=hi-lo-.135
        door_mesh.transformed_box(0,width,0,.034,z+.025,top-.069,"desk",swing)
        door_mesh.transformed_box(.075,width-.085,-.003,.002,z+.15,z+1.96,"soffit",swing)
        door_mesh.beam(swing(width-.12,.062,z+1.02),swing(width-.21,.062,z+1.02),.015,"rail")
        building.add(key+"."+door+".leaf","开合门扇及独立把手",door_mesh,"door",group,walk="obstacle",sources=sources)


def tagged_rooms(number,south=()):
    return [
        (f"L{number}-N{i:02}", "north", a, b)
        for i,(a,b) in enumerate(NORTH_ROOM_BANDS,1)
    ] + [
        (f"L{number}-S{i:02}", "south", a, b)
        for i,(a,b) in enumerate(south or SOUTH_ROOM_BANDS,1)
    ]


def floor_plates(building):
    for story,z in enumerate(LEVELS,1):
        level=f"L{story}"
        cavities=() if story==1 else (MAIN_CAVITY,AUX_CAVITY,LIFT_CAVITY)
        plate=slab(BUILDING_PLATE,cavities,z-.21,z,"floor")
        building.add(level+".plate",level+"实体楼板及留洞",plate,"floor",level,walk="support",sources=INTERIOR)


def core_vertical(building):
    foot=FIRST
    roof=ROOF-.20
    outer=(LIFT_CAVITY[0]-.11,LIFT_CAVITY[1]+.15,LIFT_CAVITY[2]-.12,LIFT_CAVITY[3]+.14)
    a,b,c,d=outer
    ca,cb,cc,cd=LIFT_CAVITY
    box=Solid()
    box.box(a,ca,c,d,foot,roof,"concrete")
    box.box(cb,b,c,d,foot,roof,"concrete")
    box.box(ca,cb,cd,d,foot,roof,"concrete")
    building.add("LIFT.shaft-shell","各层贯通的电梯井三面及井道",box,"wall","exterior",walk="obstacle",
                 state="documented",sources=DORM)
    for i,z in enumerate(LEVELS,1):
        level=f"L{i}"
        h=LEVELS[i]-z-.21 if i<7 else ROOF-z-.245
        group=Solid()
        mid=(a+b)/2
        for a0,b0 in ((ca,mid-.59),(mid+.59,cb)):
            group.box(a0,b0,c,cc,z,z+h,"secondary")
        group.box(mid-.59,mid+.59,c,cc,z+2.13,z+h,"secondary")
        group.box(mid-.622,mid-.59,c-.045,c,z,z+2.10,"steel")
        group.box(mid+.59,mid+.622,c-.045,c,z,z+2.10,"steel")
        group.box(mid-.622,mid+.622,c-.045,c,z+2.10,z+2.138,"steel")
        if i==1:
            group.box(ca+.06,ca+.112,cc+.02,cd-.07,z,z+2.16,"steel")
            group.box(cb-.105,cb-.053,cc+.02,cd-.07,z,z+2.16,"steel")
        else:
            group.box(mid-.59,mid-.005,c+.02,c+.053,z+.025,z+2.10,"steel")
            group.box(mid+.005,mid+.59,c+.02,c+.053,z+.025,z+2.10,"steel")
        building.add(level+".lift.portal","电梯门框、门扇与层门止口",group,"equipment",level,walk="obstacle",
                     sources=DORM,state="documented")
    car=Solid()
    car.box(ca+.085,cb-.085,cc-.13,cd-.076,FIRST-.10,FIRST,"steel")
    car.box(ca+.110,cb-.101,cd-.129,cd-.075,FIRST,FIRST+2.21,"frame")
    car.box(ca+.098,cb-.088,cc+.03,cd-.083,FIRST+2.21,FIRST+2.26,"soffit")
    car.box(ca+.123,ca+.19,cc+.19,cc+.44,FIRST+.93,FIRST+1.28,"case")
    building.add("L1.lift.car","客梯轿厢底板、厢壁及按钮板",car,"equipment","L1",walk="support",
                 sources=DORM,state="documented")


def stairs(building,name,cavity,left_lane,right_lane,tread_length,dock):
    _, x_out, _, _=cavity
    shift=(left_lane[0]+left_lane[1])/2, (right_lane[0]+right_lane[1])/2
    details=[]
    for i,(current,new) in enumerate(zip(LEVELS,LEVELS[1:]),1):
        n=10 if i==1 else 9
        mid=(new+current)/2
        increment=(new-current)/(n*2)
        x_inner=x_out-tread_length*n
        from_left=max(cavity[0],x_inner-1.02)
        plate=Solid()
        rail=Solid()
        lower_centers=[]
        upper_centers=[]
        for t in range(n):
            right=x_out-t*tread_length
            left=right-tread_length
            z_top=current+(t+1)*increment
            plate.box(left,right,*left_lane,z_top-.207,z_top,"concrete")
            lower_centers.append(((left+right)*.5,shift[0],z_top))
            right=x_inner+(t+1)*tread_length
            left=right-tread_length
            z_top=mid+(t+1)*increment
            plate.box(left,right,*right_lane,z_top-.207,z_top,"concrete")
            upper_centers.append(((left+right)*.5,shift[1],z_top))
        plate.box(from_left,x_inner,left_lane[0],right_lane[1],mid-.236,mid,"concrete")
        for lane, centers in ((left_lane,lower_centers),(right_lane,upper_centers)):
            for boundary in (lane[0]+.035,lane[1]-.035):
                for k,(x0,_,z0) in enumerate(centers):
                    if k%2==0 or k==n-1:
                        rail.beam((x0,boundary,z0),(x0,boundary,z0+.952),.019,"rail")
                rail.beam((centers[0][0],boundary,centers[0][2]+.952),
                          (centers[-1][0],boundary,centers[-1][2]+.952),.03,"rail")
        left_side=from_left+.038
        for v in (left_lane[0]+.040,right_lane[1]-.041):
            rail.beam((left_side,v,mid),(left_side,v,mid+.953),.018,"rail")
        rail.beam((left_side,left_lane[0]+.040,mid+.953),(left_side,right_lane[1]-.041,mid+.953),.030,"rail")
        group=f"L{i}"
        core=f"{group}.{name}"
        stringers=Solid()
        for lane,z_left,z_right in ((left_lane,mid-.051,current+.021),(right_lane,mid+.019,new-.052)):
            lo,hi=lane[0]+.026,lane[1]-.027
            ring=[(x_inner,lo,z_left),(x_out,lo,z_right),(x_out,hi,z_right),(x_inner,hi,z_left)]
            underside=[(u,v,z-.185) for u,v,z in ring]
            stringers.polyhedron([*underside,*ring],BOX_FACES,"concrete")
        building.add(core+".stringers","两跑一体斜底板及支承边",stringers,"stair_stringer",group,sources=INTERIOR)
        building.add(core+".flights","现浇梯级及中间平台",plate,"stair",group,walk="support",sources=INTERIOR)
        building.add(core+".handrail","分段扶手、立杆与转角",rail,"handrail",group,walk="obstacle",sources=INTERIOR)
        at_mid=(from_left+x_inner)*.5
        route=[(dock,shift[0],current),*lower_centers,
               (at_mid,shift[0],mid),(at_mid,shift[1],mid),
               *upper_centers,(dock,shift[1],new)]
        building.trace(core+".up",f"L{i+1}",route,.16)
        details.append(route)
    return details


def main_core_guard(building):
    x0,x1,y0,y1=MAIN_CAVITY
    xs0,xs1,ys0,ys1=AUX_CAVITY
    for i,z in enumerate(LEVELS[1:],2):
        group=f"L{i}"
        line=Solid()
        sides=[
            ((x0-.02,y0+.05),(x0-.02,y1-.04)),
            ((x0+.01,y0-.03),(x1-.029,y0-.03)),
            ((x0+.01,y1+.028),(x1-.029,y1+.028)),
            ((xs0-.025,ys0+.031),(xs0-.025,ys1-.039)),
            ((xs0+.023,ys0-.027),(xs1-.039,ys0-.027)),
            ((xs0+.023,ys1+.024),(xs1-.039,ys1+.024)),
        ]
        for (u,v),(a,b) in sides:
            for h in (.49,.96):
                line.beam((u,v,z+h),(a,b,z+h),.022,"steel")
            for t in (0,.25,.5,.75,1):
                x=u+t*(a-u)
                y=v+t*(b-v)
                line.beam((x,y,z),(x,y,z+.968),.017,"steel")
        building.add(group+".void-guard","楼板洞口临空边回护",line,"guardrail",group,walk="obstacle",sources=INTERIOR)


def ensuite(building,room,level,z,h,x2,near,face):
    width=2.49
    x=x2-width
    if face=="north":
        c,d=near+.013,near+2.20
        close_y=d
    else:
        c,d=near-2.20,near-.013
        close_y=c
    door=c+.77
    partition(building,room+".Bath.W",level,(x,d),(x,c),z,h,(("wc",door,.91),),sources=DORM)
    partition(building,room+".Bath.cross",level,(x,close_y),(x2,close_y),z,h,sources=DORM)
    key=room+"B"
    ids=[
        basin(building,key,"basin",x+.79,d-.30,z),
        toilet(building,key,"wc",x+1.82,c+.48,z),
        shower(building,key,"shower",x+1.81,d-.56,z),
    ]
    Room(key,"套内独立卫浴","private_bath",(x,x2,c,d),DORM,tuple(ids)).publish(building)
    building.trace(key+".approach",level,[(x-.52,door,z),(x+.43,door,z)],.13)
    return door


def furnish_suite(building,room,level,z,h,bounds,face,capacity):
    a,b,c,d=bounds
    bed_v=d-1.17 if face=="north" else c+.18
    desk_v=d-.71 if face=="north" else c+.17
    entry_v=c if face=="north" else d
    door_x=a+1.20
    inside=c+.65 if face=="north" else d-.65
    chair_v=desk_v-.46 if face=="north" else desk_v+.64
    if capacity==2:
        beds=[bed(building,room,"bed-A",a+.30,bed_v,z),
              bed(building,room,"bed-B",a+2.49,bed_v,z,True)]
    else:
        beds=[bed(building,room,"bed-single",a+.64,bed_v,z,False,1.16)]
    ids=rooms_desk(building,room,a,b,c,d,z,face,capacity,desk_v,chair_v)
    ids.extend(beds)
    ids.append(wardrobe(building,room,"wardrobe",a+2.08,c+.166 if face=="north" else d-.665,z,x=1.13 if capacity==2 else .90))
    ac_v=d-.162 if face=="north" else c+.178
    ids.append(ac(building,room,"ac",b-1.26,ac_v,z+2.37,"south" if face=="north" else "north"))
    ids.append(data_socket(building,room,"data",b-.82,ac_v,z+.82))
    if capacity==1:
        ids.append(large_table(building,room,"study-side",a+3.32,bed_v+.181,z,1.05,.46,DORM))
    bath_door=ensuite(building,room,level,z,h,b-.008,entry_v,face)
    Room(room,("双人" if capacity==2 else "单人")+"起居室","dormitory_room",bounds,DORM,tuple(ids)).publish(building)
    access=(AXIS if level!="L1" else 5.02)
    building.trace(room+".entry",level,[(door_x,access,z),(door_x,inside,z)],.177)
    approach_x=b-.008-2.49-.53
    free_y=c+2.52 if face=="north" else d-2.47
    building.trace(room+".to.Bath",level,[(door_x,inside,z),(door_x,free_y,z),
                   (approach_x,free_y,z),(approach_x,bath_door,z)],.119)


def rooms_desk(building,room,a,b,c,d,z,face,capacity,desk_v,chair_v):
    f="north" if face=="north" else "south"
    ids=[
        desk(building,room,"desk-window",b-1.57,desk_v,z,1.24,.57,casework=True),
        chair(building,room,"chair-window",b-1.31,chair_v,z,f),
    ]
    if capacity==2:
        # The second worktop is on the wall side, outside the door and bathroom approaches.
        other_u=a+.23
        other_v=c+2.26 if face=="north" else d-2.82
        ids += [desk(building,room,"desk-wall",other_u,other_v,z,.87,.519),
                chair(building,room,"chair-wall",other_u+.09,other_v+.52 if face=="north" else other_v-.47,z,
                      "south" if face=="north" else "north")]
    return ids
def ceiling_light(building,room,key,u,v,z,length=.95,sources=DORM):
    unit=Solid()
    unit.box(u-length/2,u+length/2,v-.122,v+.122,z-.062,z,"steel")
    unit.box(u-length/2+.034,u+length/2-.034,v-.095,v+.095,z-.083,z-.061,"chalk")
    return fit(building,room,key,"吸顶灯壳及灯罩",unit,"equipment",sources=sources,walk=None)


def corridor_level(building, number):
    z=LEVELS[number-1]
    h=(LEVELS[number]-z-.211) if number<7 else ROOF-z-.211
    level=f"L{number}"
    plank=tagged_rooms(number)
    walls={"north":[],"south":[]}
    for key,face,a,b in plank:
        walls[face].append((key[-3:],a+1.20,1.08))
    doors_n=walls["north"]+[("core",MAIN_CROSS,1.60)]
    doors_s=walls["south"]+[("aux",AUX_DOCK,1.11),("services",49.02,.98)]
    partition(building,level+".corridor.N",level,(.25,HIGH_CORRIDOR),(50.29,HIGH_CORRIDOR),z,h,doors_n)
    partition(building,level+".corridor.S",level,(50.29,LOW_CORRIDOR),(.25,LOW_CORRIDOR),z,h,doors_s)
    internal_n=sorted({x for _,face,a,b in plank if face=="north" for x in (a,b) if .26<x<50.27})
    internal_s=sorted({x for _,face,a,b in plank if face=="south" for x in (a,b) if .26<x<50.27})
    for j,u in enumerate(internal_n,1):
        partition(building,f"{level}.N.wall{j}",level,(u,HIGH_CORRIDOR+.067),(u,D-.249),z,h)
    for j,u in enumerate(internal_s,1):
        partition(building,f"{level}.S.wall{j}",level,(u,.247),(u,LOW_CORRIDOR-.066),z,h)
    for key,face,a,b in plank:
        extent=(a,b,HIGH_CORRIDOR+.069,D-.254) if face=="north" else (a,b,.255,LOW_CORRIDOR-.070)
        furnish_suite(building,key,level,z,h,extent,face,1 if number==7 else 2)

    utility=level+"-Utility"
    uf=[shelves(building,utility,"rack",47.68,.50,z,1.61,.39,DORM),
        cleaner(building,utility,48.30,1.44,z)]
    Room(utility,"楼层清洁与设备间","utility_room",(47.37,50.29,.25,LOW_CORRIDOR),INTERIOR,tuple(uf),"inferred").publish(building)
    building.trace(utility+".route",level,[(49.02,AXIS,z),(49.02,3.63,z)],.17)

    partition(building,level+".core.clean.S",level,(17.02,7.02),(20.24,7.02),z,h,
              (("clean",18.51,.99),))
    partition(building,level+".core.clean.W",level,(17.02,7.09),(17.02,10.55),z,h)
    partition(building,level+".core.clean.N",level,(20.24,10.55),(17.08,10.55),z,h)
    partition(building,level+".core.clean.E",level,(20.24,7.09),(20.24,10.485),z,h)
    key=level+"-Cleaning"
    f=[cleaner(building,key,17.73,9.51,z),shelves(building,key,"storage",18.51,9.63,z,1.34,.49,DORM)]
    Room(key,"公寓保洁储物","utility_room",(17.08,20.18,7.06,10.52),DORM,tuple(f),"inferred").publish(building)
    building.trace(key+".approach",level,[(21.41,6.67,z),(18.51,6.67,z),(18.51,7.60,z)],.145)

    key=level+"-Study"
    f=[large_table(building,key,"table",26.70,8.15,z,1.36,.61,DORM),
       chair(building,key,"chair-a",26.88,7.62,z),
       chair(building,key,"chair-b",27.63,7.62,z),
       chair(building,key,"chair-c",27.11,8.87,z,"south")]
    Room(key,"候梯厅及书桌","living_lounge",(24.12,29.30,6.33,10.50),DORM,tuple(f),"inferred").publish(building)
    building.trace(level+".core-to-corridor",level,
                   [(MAIN_DOCK,13.44,z),(MAIN_CROSS,13.44,z),(MAIN_CROSS,10.75,z),
                    (MAIN_CROSS,6.25,z),(MAIN_CROSS,AXIS,z)],.19)
    building.trace(level+".hall-west-east",level,[(1.06,AXIS,z),(25.85,AXIS,z),(49.8,AXIS,z)],.25)
    building.trace(level+".aux-corridor",level,[(AUX_DOCK,2.83,z),(AUX_DOCK,AXIS,z)],.17)

    corridor=level+"-Hall"
    lamps=tuple(ceiling_light(building,corridor,f"lamp-{i}",x,AXIS,z+h)
                for i,x in enumerate((3.4,9.6,15.7,21.6,28.2,34.5,40.2,46.7),1))
    Room(corridor,"东西连续走廊","circulation",(.25,50.29,LOW_CORRIDOR,HIGH_CORRIDOR),INTERIOR,lamps,"inferred").publish(building)
    Room(level+"-MainStair","主楼梯","stairwell",MAIN_CAVITY,INTERIOR,(),"inferred").publish(building)
    Room(level+"-AuxStair","辅助楼梯","stairwell",AUX_CAVITY,INTERIOR,(),"inferred").publish(building)


def ground_food(building,z,h):
    level="L1"
    zones=(("Prep",2.55,"备餐与电热加工"),("Wash",5.96,"回收消洗"),("Store",8.93,"干货库"))
    westdoors=tuple((name,entry,.96) for name,entry,_ in zones)
    partition(building,"L1.food.staff-divider",level,(6.23,.248),(6.23,10.56),z,h,westdoors,sources=FOOD)
    for v in (4.31,7.52):
        partition(building,f"L1.food.staff-cross-{v:.2f}",level,(.252,v),(6.16,v),z,h,sources=FOOD)

    key="L1-Prep"
    f=[counter(building,key,"electric",.59,.56,z,2.21,.71,"cook"),
        counter(building,key,"workbench",1.38,3.22,z,2.81,.648,"cabinet"),
        shelves(building,key,"racking",.68,2.15,z)]
    Room(key,"后厨电热备餐","kitchen",(.255,6.18,.255,4.24),FOOD,tuple(f),"inferred").publish(building)

    key="L1-Wash"
    f=[counter(building,key,"wash-basin",1.16,6.75,z,2.02,.66,"sink"),
       shelves(building,key,"dish-shelves",.71,5.09,z,1.61,.42),
       counter(building,key,"tray-pickup",3.40,6.65,z,1.77,.69)]
    Room(key,"后厨洗消与回收","food_wash_room",(.255,6.18,4.38,7.45),FOOD,tuple(f),"inferred").publish(building)

    key="L1-Store"
    f=[shelves(building,key,"stock-a",.68,9.92,z,2.77,.47),
       shelves(building,key,"stock-b",.55,8.23,z,1.55,.43),
       counter(building,key,"sorting",3.48,9.81,z,2.12,.67)]
    Room(key,"干货与备品库","food_storage",(.255,6.18,7.59,10.54),FOOD,tuple(f),"inferred").publish(building)

    partition(building,"L1.food.restroom.W",level,(22.57,.248),(22.57,2.58),z,h,sources=FOOD)
    partition(building,"L1.food.restroom.N",level,(25.54,2.58),(22.64,2.58),z,h,(("door",24.12,.91),),sources=FOOD)
    key="L1-FoodWC"
    f=[basin(building,key,"basin",23.32,1.15,z,FOOD),toilet(building,key,"toilet",24.57,.87,z,FOOD)]
    Room(key,"餐饮区卫生间","toilet_room",(22.63,25.52,.255,2.51),FOOD,tuple(f),"inferred").publish(building)

    key="L1-Service"
    f=[counter(building,key,"display",19.27,5.90,z,3.77,.663,"display"),
       counter(building,key,"bar",20.46,8.51,z,3.91,.682,"sink"),
       shelves(building,key,"cups",23.06,6.25,z,1.97,.48)]
    menu=Solid()
    for i in range(4):
        x=20.15+i*1.07
        menu.box(x,x+.94,8.60,8.68,z+1.41,z+1.92,"case")
        menu.box(x+.055,x+.892,8.58,8.605,z+1.46,z+1.866,"chalk")
    f.append(fit(building,key,"menu-panels","四块可编辑的菜单灯箱壳",menu,"equipment",sources=FOOD,walk=None))
    Room(key,"餐饮柜台及服务区","food_service",(19.07,25.57,2.60,10.53),FOOD,tuple(f)).publish(building)

    key="L1-Dining"
    tables=[(8.30,2.70),(17.32,2.70),(8.30,6.08),(11.82,6.08),(15.31,6.08),
            (12.18,8.67),(15.41,8.67),(17.33,4.61)]
    items=[]
    for j,(a,b) in enumerate(tables,1):
        items.append(large_table(building,key,f"T{j:02}",a,b,z,1.26,.74,FOOD))
        for i,(shift,edge,direction) in enumerate(((.066,-.46,"north"),(.71,-.46,"north"),
                                                   (.066,.76,"south"),(.71,.76,"south")),1):
            items.append(chair(building,key,f"T{j:02}.C{i}",a+shift,b+edge,z,direction,FOOD))
    for j,(a,b) in enumerate(((9.0,3.15),(13.0,3.15),(16.43,3.15),(9.0,6.48),(13.0,6.48),(16.43,6.48)),1):
        items.append(ceiling_light(building,key,f"lamp-{j}",a,b,z+h,1.04,FOOD))
    Room(key,"101—108房餐饮厅","dining_room",(6.29,19.07,.25,10.53),FOOD,tuple(items)).publish(building)

    for (name,entry,_) in zones:
        building.trace("L1-"+name+".staff-door",level,
                       [(7.00,entry,z),(6.24,entry,z),(5.48,entry,z)],.168)
    building.trace("L1-food-service-threshold",level,[(3.85,-1.09,14.907),(3.85,-.77,15.079),
                   (3.85,-.35,z),(3.85,0,z),(3.85,.87,z)],.14)
    building.trace("L1-food-service-continuity",level,[(7.08,8.99,z),(7.08,5.96,z),(7.08,2.55,z)],.17)
    building.trace("L1-food-service-restroom",level,[(24.12,3.68,z),(24.12,2.58,z),(24.12,2.01,z)],.17)


def ground_academic(building,z,h):
    level="L1"
    partition(building,"L1.school.divider",level,(44.26,10.55),(44.26,.249),z,h,
              (("meeting",6.20,1.11),),sources=OFFICE)
    key="L1-Office112"
    f=[]
    for i,(u,v) in enumerate(((39.27,2.30),(40.91,2.30),(39.47,7.79)),1):
        f.extend((desk(building,key,f"desk{i}",u,v,z,1.36,.66,OFFICE,True),
                  chair(building,key,f"chair{i}",u+.32,v-.493,z,"north",OFFICE),
                  monitor(building,key,f"screen{i}",u+.684,v+.33,z+.76)))
    f.append(shelves(building,key,"files",39.24,.73,z,2.71,.38,OFFICE))
    Room(key,"112 学术／学校业务办公","office",(38.62,44.22,.255,10.55),OFFICE,tuple(f)).publish(building)

    key="L1-Meeting113"
    f=[large_table(building,key,"table",46.10,3.35,z,2.97,1.18,OFFICE),
       shelves(building,key,"archives",46.51,.72,z,2.86,.47,OFFICE)]
    for side,y,direction in (("south",2.89,"north"),("north",4.54,"south")):
        for i,x in enumerate((46.40,47.21,48.00),1):
            f.append(chair(building,key,f"{side}{i}",x,y,z,direction,OFFICE))
    Room(key,"113 会谈及业务资料室","meeting_room",(44.30,50.28,.255,10.55),OFFICE,tuple(f)).publish(building)
    office_x=LENGTH-WORK
    building.trace("L1-112-to-113","L1",[(office_x,8.72,z),(office_x,6.20,z),
                   (44.26,6.20,z),(46.35,6.20,z)],.18)


def ground_housing(building,z,h):
    level="L1"
    west=11.99
    east=24.94
    suite_west=12.08
    suite_east=18.32
    suite_door=suite_west+1.2
    partition(building,"L1.west-fire-zone",level,(west,.248),(west,D-.253),z,h,sources=("F01","F06"))
    partition(building,"L1.east-fire-zone",level,(east,.248),(east,D-.0675),z,h,sources=("F01","F05"))
    partition(building,"L1.food-north-fire-zone",level,(east,D),(CORE_R-.12,D),z,h,sources=("F01","F05"))
    partition(building,"L1.housing.bedroom.S",level,(suite_west,5.56),(suite_east,5.56),z,h,
              (("room",suite_door,1.08),),sources=DORM)
    partition(building,"L1.housing.bedroom.E",level,(suite_east,5.628),(suite_east,10.61),z,h,sources=DORM)
    partition(building,"L1.housing.bedroom.N",level,(CORE_L-.013,10.61),(suite_east-.067,10.61),z,h,sources=DORM)
    furnish_suite(building,"L1-N01",level,z,h,(suite_west,suite_east,5.629,10.536),"north",2)

    partition(building,"L1.housing.clean.N",level,(24.865,4.42),(18.35,4.42),z,h,
              (("staff",22.51,1.00),),sources=("F01","F06"))
    partition(building,"L1.housing.clean.W",level,(18.35,.254),(18.35,4.35),z,h,sources=INTERIOR)
    partition(building,"L1.auxiliary.W",level,(33.85,.252),(33.85,4.35),z,h,sources=INTERIOR)
    partition(building,"L1.auxiliary.E",level,(38.51,4.35),(38.51,.252),z,h,sources=INTERIOR)
    partition(building,"L1.auxiliary.N",level,(38.567,4.42),(33.784,4.42),z,h,sources=INTERIOR)
    key="L1-Utility"
    f=[counter(building,key,"cleaning-sink",18.67,.62,z,1.71,.69,"sink",OFFICE),
       cleaner(building,key,21.16,1.64,z),shelves(building,key,"locker",19.26,3.33,z,1.93,.47,OFFICE)]
    Room(key,"首层宿管后勤和保洁","utility_room",(18.41,24.87,.255,4.34),INTERIOR,tuple(f),"inferred").publish(building)
    building.trace(key+".entry",level,[(22.51,5.02,z),(22.51,4.42,z),(22.51,3.57,z)],.16)

    key="L1-Reception"
    f=[desk(building,key,"reception-table",24.66,12.57,z,1.21,.727,OFFICE,True),
       chair(building,key,"reception-chair",24.93,12.06,z,"north",OFFICE),
       monitor(building,key,"control",25.26,12.93,z+.752),
       large_table(building,key,"waiting-table",19.58,8.30,z,1.26,.56,DORM),
       chair(building,key,"waiting-seat-a",19.86,7.78,z),
       chair(building,key,"waiting-seat-b",20.12,8.97,z,"south")]
    Room(key,"公寓管理及候客","reception",(18.40,31.74,5.1,14.29),INTERIOR,tuple(f),"inferred").publish(building)
    Room("L1-Hall","北中门厅及支廊","circulation",(12.08,24.87,4.42,5.56),INTERIOR,(),"inferred").publish(building)
    Room("L1-MainStair","主楼梯","stairwell",MAIN_CAVITY,INTERIOR,(),"inferred").publish(building)
    Room("L1-AuxStair","辅助楼梯","stairwell",AUX_CAVITY,INTERIOR,(),"inferred").publish(building)
    building.trace("L1-housing-reception-to-suite",level,[(HOME,13.78,z),(HOME,11.78,z),(23.16,11.78,z),
                    (23.16,5.02,z),(suite_door,5.02,z)],.163)
    building.trace("L1-housing-reception-to-main-stair",level,[(HOME,11.78,z),(MAIN_DOCK,11.78,z)],.166)
    building.trace("L1-aux-stair-private-egress",level,[(AUX_DOCK,1.32,z),(AUX_DOCK,.36,z),(AUX_DOCK,-.33,z),
                    (AUX_DOCK,-.78,15.079),(AUX_DOCK,-1.11,14.907)],.155)


def build_interior(building,approaches):
    floor_plates(building)
    core_vertical(building)
    stairs(building,"main-stair",MAIN_CAVITY,(11.18,12.40),(12.83,14.05),.27,MAIN_DOCK)
    stairs(building,"aux-stair",AUX_CAVITY,(.48,1.78),(2.20,3.47),.211,AUX_DOCK)
    main_core_guard(building)
    h=LEVELS[1]-FIRST-.211
    with building.reflected_plan(LENGTH):
        ground_food(building,FIRST,h)
        ground_academic(building,FIRST,h)
    ground_housing(building,FIRST,h)
    for story in range(2,8):
        corridor_level(building,story)
    building.trace("L1-from-campus-housing","L1",approaches["housing"]+[(HOME,13.66,FIRST)],.20)
    building.trace("L1-from-campus-dining","L1",approaches["restaurant"]+[(DINE,9.49,FIRST)],.19)
    building.trace("L1-from-campus-academic","L1",approaches["academic"]+[(WORK,8.72,FIRST)],.19)

