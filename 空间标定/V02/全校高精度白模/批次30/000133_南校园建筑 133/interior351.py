"""Lay out the 351 accommodation, grocery hall and lower campus services."""

import basis351 as b
import fixtures351 as f
from mesh351 import Frame, Parts, pierced_wall


def wall_frame(axis, offset):
    return Frame((0,offset),(1,offset)) if axis == "x" else Frame((offset,0),(offset,1))


def leaf(frame, low, high, z, head, side):
    panel = Parts()
    for x0, x1 in ((low,low+.047),(high-.047,high)):
        panel.box(x0,x1,-.088,.088,z,head,"woodlight")
    panel.box(low+.047,high-.047,-.086,.086,head-.055,head,"woodlight")
    span=high-low-.088
    a,c = sorted((.066*side, (.066+span)*side))
    panel.box(low+.058,low+.105,a,c,z+.026,head-.055,"wood")
    n=(.066+span-.123)*side
    for x in (low+.032,low+.122):
        panel.tube([(x,n,z+1.003),(x,n+.083*side,z+1.003)],.011,"metal",10)
        panel.tube([(x,n,z+.976),(x,n,z+1.031)],.018,"metal",10)
    return panel.transformed(frame)


def wall(building, level, name, axis, offset, low, high, *, doors=(), finish="plaster", thickness=.134):
    z=b.LEVELS[level]
    head=b.next_level(level)-.238
    frame=wall_frame(axis,offset)
    slots=[(center-width/2,center+width/2,z,z+height) for center,width,height,direction in doors]
    solid=pierced_wall(frame,low,high,-thickness/2,thickness/2,z,head,slots,finish,finish)
    options=dict(level=level,interior=True,walk="obstacle",sources=("DESIGN-351",))
    building.mesh(f"{level}/partition.{name}", f"{level} {name} 室内隔墙", "wall", solid, **options)
    if doors:
        openings=Parts()
        for (_,_,_,side),(a,c,sill,top) in zip(doors,slots):
            openings.join(leaf(frame,a,c,sill,top,side))
        building.mesh(f"{level}/door.{name}", f"{level} {name} 门框、门扇及执手", "door", openings, **options)


def seat(building, room, level, label, parts, role="furniture", sources=("DESIGN-351",)):
    name=label.rsplit("/",1)[-1]
    building.mesh(f"{room}/{label}", name, role, parts, room=room, level=level, interior=True,
                  sources=sources, walk="obstacle")


def waypoint(building, room, xy, level, clearance=.22):
    z=b.LEVELS[level]
    building.room_routes.append({"room_id":room,"clearance_m":clearance,"level":level,
                                 "points_local":[(x,y,z) for x,y in xy]})


def dormitories(building, level, bays):
    z = b.LEVELS[level]
    prefixes = {"N":"北翼外侧", "NW":"北翼内侧西", "NE":"北翼内侧东", "S":"南翼"}
    for bay in bays:
        sign=bay.outside
        name=f"{bay.wing}.{bay.number:02}"
        rid=building.room(f"{level}-{name}",level,f"{prefixes[bay.wing]} {bay.number:02} 住室","dorm_room")
        wash=building.room(rid+"-WC",level,f"{prefixes[bay.wing]} {bay.number:02} 独卫","private_bathroom")
        # Distinct rooms use distinct openings while shared wall ends meet the masonry face.
        wall(building,level,name+".hall","x",bay.corridor_wall,bay.x0,bay.x1,
             doors=((bay.door_x,1.036,2.135,sign),))
        low,high=sorted((bay.corridor_wall+sign*.066,bay.balcony_line-sign*.14))
        wall(building,level,name+".party","y",bay.x1,low,high,thickness=.128)

        left=bay.x1-1.72
        near,far=sorted((bay.corridor_wall+sign*.074,bay.corridor_wall+sign*2.19))
        bath_door=bay.corridor_wall+sign*1.06
        wall(building,level,name+".bath-door","y",left,near,far,
             doors=((bath_door,.843,2.075,-1),),finish="tile",thickness=.106)
        wall(building,level,name+".bath-return","x",bay.corridor_wall+sign*2.143,left+.053,bay.x1-.064,
             finish="tile",thickness=.101)
        bx0,bx1=left+.058,bay.x1-.068
        by0,by1=sorted((bay.corridor_wall+sign*.114,bay.corridor_wall+sign*2.088))
        building.box(f"{rid}/bath.complete_floor",f"{level} {name} 独卫止水面层","finish",
                     (bx0,bx1,by0,by1,z,z+.012),"tile",level=level,interior=True,walk="support")

        f.dorm_finish(building,level,bay,rid,wash)
        boundary=bay.corridor_wall
        room_path=[(bay.door_x,boundary-sign*.56),(bay.door_x,boundary-sign*.04),
                   (bay.door_x,boundary+sign*.51),(bay.x0+1.54,boundary+sign*.83),
                   (bay.x0+1.54,boundary+sign*1.16)]
        waypoint(building,rid,room_path,level,.23)
        wash_path=[*room_path[:-1],(bay.x0+1.54,bath_door),(left-.24,bath_door),
                   (left+.014,bath_door),(left+.24,bath_door)]
        waypoint(building,wash,wash_path,level,.16)


def core_details(building,level):
    z=b.LEVELS[level]
    ztop=b.next_level(level)
    lift=building.room(f"{level}-LIFT",level,"西侧电梯等候及楼层设备","circulation")
    if level != "B1":
        wall(building,level,"lift.north","x",25.69,11.08,14.42,thickness=.218)
        wall(building,level,"lift.south","x",20.64,11.08,14.42,thickness=.209)
        wall(building,level,"lift.back","y",11.22,20.74,25.62,thickness=.217)
        frame=wall_frame("y",14.40)
        aperture=(22.33,23.83,z,z+2.20)
        strip=pierced_wall(frame,20.73,25.61,-.10,.10,z,ztop-.235,(aperture,),"ivory","plaster")
        building.mesh(f"{level}/lift.wall", "电梯井壁、门框预留洞和门前空间", "wall", strip,
                      level=level,interior=True,walk="obstacle",sources=("LIFT-351","DESIGN-351"))
        landing=Parts().box(14.29,14.55,22.276,22.34,z,z+2.25,"aluminum")
        landing.box(14.29,14.55,23.819,23.883,z,z+2.25,"aluminum")
        landing.box(14.29,14.55,22.337,23.823,z+2.196,z+2.25,"aluminum")
        landing.box(14.401,14.460,22.34,23.078,z+.012,z+2.198,"metal")
        landing.box(14.403,14.464,23.095,23.82,z+.012,z+2.198,"metal")
        landing.box(14.478,14.507,24.00,24.16,z+1.08,z+1.35,"dark")
        landing.tube([(14.508,24.081,z+1.19),(14.528,24.081,z+1.19)],.024,"light",12)
        seat(building,lift,level,"电梯层门及呼梯按钮",landing,"equipment",("LIFT-351","DESIGN-351"))
        if level=="L1":
            cab=Parts().box(11.82,14.30,21.25,24.98,z+.017,z+.088,"stone")
            cab.box(11.86,14.20,21.24,21.30,z+.078,z+2.29,"metal")
            cab.box(11.86,14.20,24.96,25.02,z+.078,z+2.29,"metal")
            cab.box(11.79,11.85,21.29,24.97,z+.078,z+2.29,"metal")
            cab.tube([(12.07,21.43,z+.985),(11.965,21.51,z+.99),(11.961,24.67,z+.99),
                      (12.075,24.78,z+.985)],.023,"metal",12)
            cab.box(12.15,13.93,22.203,24.03,z+2.26,z+2.311,"light")
            seat(building,lift,level,"轿厢、灯顶和靠壁扶手",cab,"equipment",("LIFT-351","DESIGN-351"))

    waste=Parts().box(18.13,18.60,29.15,29.47,z,z+.72,"dark")
    waste.box(18.10,18.63,29.12,29.50,z+.72,z+.797,"aluminum")
    waste.box(17.56,17.66,30.57,31.18,z+.40,z+1.33,"ivory")
    waste.box(17.66,17.678,30.60,31.16,z+.46,z+1.275,"metal")
    waste.tube([(17.704,31.06,z+.82),(17.704,31.06,z+.968)],.015,"metal",10)
    waste.cylinder(17.97,32.08,z+.028,z+.535,.137,"red",14)
    waste.tube([(17.97,32.08,z+.525),(17.97,32.08,z+.631),(18.04,32.10,z+.653),
                (18.085,32.12,z+.57)],.016,"rubber",10)
    seat(building,lift,level,"无障通行边的回收、配电与灭火设施",waste,"equipment")


FLEX = {
    "B1": ("设备及后勤间","service"),
    "L1": ("宿舍公共等候间","lounge"),
    "L2": ("洗衣间","laundry"),
    "L3": ("公共自习室","study"),
    "L4": ("公共自习室","study"),
    "L5": ("洗衣间","laundry"),
    "L6": ("公共自习室","study"),
    "L7": ("公共自习室","study"),
    "L8": ("洗衣间","laundry"),
    "L9": ("公共自习室","study"),
}


def flex_room(building,level):
    z=b.LEVELS[level]
    label,use=FLEX[level]
    room=building.room(f"{level}-EAST-FLEX",level,label,use)
    wall(building,level,"east-flex","y",31.51,18.95,27.25,doors=((26.04,1.18,2.155,-1),))
    if use=="laundry":
        equipment=Parts()
        for i in range(5):
            x=32.21+i*1.15
            f.chamfer_box(equipment,x,x+.80,19.37,20.12,z,z+1.12,.038,"white")
            equipment.tube([(x+.4,20.121,z+.52),(x+.4,20.163,z+.52)],.262,"aluminum",18)
            equipment.tube([(x+.4,20.164,z+.52),(x+.4,20.176,z+.52)],.207,"glass",18)
            equipment.box(x+.10,x+.722,20.121,20.16,z+.918,z+1.024,"dark")
        f.counter(equipment,36.82,39.19,22.28,23.04,z)
        seat(building,room,level,"洗衣机成组及折叠台",equipment,"equipment")
    else:
        tables=Parts()
        for yy in (20.28,22.65):
            for xx in (32.53,35.66):
                f.tabletop(tables,xx,yy,z,1.80,.73)
                for px in (xx+.464,xx+1.33):
                    f.chair(tables,px,yy-.36,z)
                    f.chair(tables,px,yy+1.04,z, facing=-1)
        seat(building,room,level,"工作桌椅和端部靠座",tables)
    cabinet=Parts()
    f.cabinet(cabinet,37.93,39.15,24.66,25.31,z,1.62)
    f.vending(cabinet,37.21,23.71,z)
    seat(building,room,level,"物品柜及设备角",cabinet,"equipment")
    waypoint(building,room,[(29.77,26.04),(31.12,26.04),(31.68,26.04),(32.73,26.04)],level,.22)


def retail(building):
    level="L1"
    z=b.LEVELS[level]
    shop=building.room("L1-SHOP",level,"顺客隆 · 主营业区","supermarket","documented")
    storage=building.room("L1-STOCK",level,"超市收货和商品补给","storage")
    staff=building.room("L1-STAFF",level,"超市操作与员工间","retail_support")
    service=building.room("L1-SERVICE",level,"超市与宿舍分隔的后勤服务间","service")
    wall(building,level,"retail-south-separation","y",22.40,-.93,18.67)
    wall(building,level,"retail-north-separation","y",22.40,27.41,36.70)
    wall(building,level,"residence-hall-east","y",22.40,36.70,46.22)
    wall(building,level,"residence-hall-west","y",19.62,37.32,45.42)
    wall(building,level,"north-dorm-stair-vestibule","x",46.22,.32,8.35,doors=((2.43,3.64,2.22,-1),))
    wall(building,level,"north-dorm-separated-hall","x",46.22,8.35,17.33)
    wall(building,level,"north-dorm-east-end","y",27.43,47.90,57.77)
    wall(building,level,"retail-stock-east","y",8.32,36.84,45.08,doors=((41.70,1.29,2.23,1),))
    wall(building,level,"retail-stock-north","x",45.08,4.52,8.40)
    wall(building,level,"retail-staff-south","x",54.96,43.34,49.58,doors=((45.53,1.04,2.10,1),))
    wall(building,level,"retail-staff-east","y",49.58,54.96,57.74)
    wall(building,level,"retail-staff-west","y",43.34,54.96,57.74)
    wall(building,level,"rear-service-west","y",25.51,-.92,1.92)
    wall(building,level,"rear-service-east","y",29.62,-.92,1.92)
    wall(building,level,"rear-service-door","x",1.92,25.51,29.62,doors=((27.29,1.14,2.21,-1),))

    shelf_lines=((39.80,10.28,9.12,4),(39.80,22.63,16.27,6),(43.112,10.00,9.40,4),
                 (43.112,22.63,16.97,6),(49.18,28.18,24.8,10),(52.71,28.18,24.8,10))
    for number,(y,start,size,count) in enumerate(shelf_lines,1):
        shelf=Parts()
        for i in range(count):
            xx=start+i*(size/count)
            f.rack(shelf,xx,y,z,size/count-.08,.99)
        seat(building,shop,level,f"aisle-{number}/分列商品货架 {number}",shelf,sources=("SHOP-351","JOURNEY-2024","DESIGN-351"))

    cold=Parts()
    for i in range(4):
        case=Parts()
        f.cold_case(case,0,0,z)
        x=28.70+i*3.16+2.64
        cold.join(case.transformed(lambda a,c,h:(x-a,57.62-c,h)))
    for i in range(4):
        case=Parts()
        f.cold_case(case,0,0,z)
        x=31.23+i*3.13+2.64
        cold.join(case.transformed(lambda a,c,h:(x-a,7.03-c,h)))
    seat(building,shop,level,"cold/沿墙低温柜与冷藏陈列",cold,"equipment",("JOURNEY-2024","DESIGN-351"))

    fruit=Parts()
    for x,y in ((41.23,39.3),(44.50,39.3),(47.79,39.3),(45.13,.10),(49.45,.10),(49.45,5.64)):
        f.tabletop(fruit,x,y,z,2.39,.91)
        for i in range(5):
            xx=x+.08+.45*i
            f.chamfer_box(fruit,xx,xx+.428,y+.079,y+.819,z+.75,z+.829,.044,"woodlight")
            for j in range(3):
                for k in range(2):
                    fruit.cylinder(xx+.081+j*.127,y+.24+k*.25,z+.829,z+.929+(i%3)*.016,
                                   .067,f.PACKAGES[(i+k)%len(f.PACKAGES)],9)
    seat(building,shop,level,"produce/生鲜台、分格托盘与商品",fruit,"equipment",("JOURNEY-2024","DESIGN-351"))

    tills=Parts()
    for x,y in ((46.92,44.87),(48.91,1.89),(45.89,5.05)):
        f.checkouts(tills,x,y,z)
        f.chair(tills,x+2.18,y+.97,z)
    f.counter(tills,49.55,52.00,45.34,46.06,z,"green")
    seat(building,shop,level,"checkout/成组收银台、传送带、终端和服务柜",tills,"equipment",("SHOP-351","DESIGN-351"))
    racks=Parts()
    for x in (26.64,30.06,33.48,36.90,40.32):
        f.rack(racks,x,4.87,z,2.69,.93)
        if x>30:
            f.rack(racks,x,.51,z,2.69,1.06)
    seat(building,shop,level,"south-shelves/入口近侧的日用货架",racks,"equipment",("SHOP-GROUND-2019","SHOP-351","DESIGN-351"))
    waypoint(building,shop,[(54.72,b.SHOP_DOOR_Y),(53.50,b.SHOP_DOOR_Y),(46.37,b.SHOP_DOOR_Y),
                           (37.18,3.63),(23.57,3.63),(23.57,37.77),(34.19,37.77)],level,.31)

    cases=Parts()
    for y in (37.34,39.77,43.58):
        f.rack(cases,4.76,y,z,2.66,.76)
    f.pallet(cases,6.60,37.43,z,.88,.70)
    seat(building,storage,level,"架库周转和补货托盘",cases,"equipment")
    waypoint(building,storage,[(9.02,41.70),(8.33,41.70),(7.42,41.70)],level,.21)

    workers=Parts()
    f.counter(workers,43.76,45.05,56.68,57.39,z)
    f.cabinet(workers,47.84,49.27,56.31,56.78,z)
    f.tabletop(workers,46.59,55.80,z,1.09,.54)
    f.chair(workers,47.11,55.43,z)
    seat(building,staff,level,"员工用操作台、柜、桌椅",workers)
    waypoint(building,staff,[(45.53,54.32),(45.53,54.96),(45.53,55.88)],level)

    supplies=Parts()
    f.rack(supplies,25.74,-.69,z,2.07,.62,product=False)
    f.pallet(supplies,28.17,-.61,z,.96,.66)
    f.counter(supplies,25.75,26.55,.53,1.19,z)
    seat(building,service,level,"后勤货架、工作台及周转箱",supplies,"equipment")
    waypoint(building,service,[(27.29,2.46),(27.29,1.92),(27.29,.83)],level)

    desk_room=building.room("L1-RECEPTION",level,"宿舍值班与门厅","reception")
    wall(building,level,"reception-east","y",19.83,-.97,3.87,doors=((1.46,.981,2.16,1),))
    wall(building,level,"reception-north","x",3.87,17.62,19.83)
    desk=Parts()
    f.counter(desk,17.81,19.48,2.68,3.31,z)
    f.chair(desk,18.64,3.53,z,facing=-1)
    f.cabinet(desk,17.78,19.22,-.60,.02,z,h=1.54)
    seat(building,desk_room,level,"值班台、靠背椅及钥匙柜",desk)
    waypoint(building,desk_room,[(20.43,1.46),(19.85,1.46),(19.31,1.46)],level,.20)


def basement(building):
    level="B1"
    z=b.LEVELS[level]
    parcel=building.room("B1-PARCEL",level,"校园快递服务与领取大厅","parcel_pickup","documented")
    water=building.room("B1-WATER",level,"桶装饮用水周转间","beverage_storage","documented")
    sort=building.room("B1-SORT",level,"包裹整理和员工交接","parcel_sorting")
    returns=building.room("B1-RETURNS",level,"未领取件和退件暂存","parcel_storage")
    utility=building.room("B1-WEST-STORE",level,"物业维修和周转材料间","storage")
    wall(building,level,"parcel-divider","y",17.67,36.95,54.22,doors=((42.22,1.45,2.22,-1),))
    wall(building,level,"parcel-back","x",54.22,.32,17.76,doors=((14.47,1.08,2.11,1),))
    wall(building,level,"returns-east","y",17.67,54.22,57.74)
    wall(building,level,"parcel-sort","x",52.35,20.26,28.56)
    wall(building,level,"water-room","y",20.24,37.07,52.35,doors=((46.78,1.42,2.14,-1),))
    wall(building,level,"sort-door","y",20.24,52.35,57.78,doors=((54.91,1.271,2.16,-1),))
    wall(building,level,"water-south","x",37.08,20.24,28.56)
    wall(building,level,"property-store","y",17.22,19.21,25.78,doors=((23.67,1.28,2.19,1),))
    wall(building,level,"property-end","x",25.78,11.11,17.22)

    units=Parts()
    for y in (37.69,39.20,45.17,47.41,49.51,51.59):
        for x in (2.48,5.76,9.03,12.25):
            f.rack(units,x,y,z,2.17,.776,levels=4,product=False)
            for n in range(4):
                h=z+.162+n*.407
                for j in range(5):
                    px=x+.14+j*.373
                    wide=.197+(j%2)*.068
                    units.box(px,px+wide,y+.113,y+.417,h,h+.213-(j%3)*.037,"card" if j%4 else "white")
    seat(building,parcel,level,"实体条架及不同规格纸件",units,"equipment",("POST-351","JOURNEY-2024","DESIGN-351"))

    service=Parts()
    f.counter(service,1.17,3.58,43.33,43.96,z,"post")
    f.counter(service,3.67,5.91,43.33,43.96,z,"post")
    service.box(3.07,3.45,43.38,43.74,z+1.046,z+1.112,"aluminum")
    service.box(3.10,3.41,43.41,43.71,z+1.112,z+1.126,"dark")
    for x in (2.27,4.59):
        f.chair(service,x,44.35,z,facing=-1)
    seat(building,parcel,level,"快递窗口、电子秤与作业席",service,"equipment",("POST-351","DESIGN-351"))
    waypoint(building,parcel,[(.40,42.22),(1.7,42.22),(5.50,42.22),(9.28,42.22)],level,.32)

    drums=Parts()
    for start in (38.14,40.96,43.64,49.0):
        for x in (21.05,22.74,24.43,26.12):
            f.pallet(drums,x,start,z,1.15,.93,stack=0)
            for dx,dy in ((.23,.23),(.65,.23),(.23,.63),(.65,.63)):
                drums.tube([(x+dx,start+dy,z+.138),(x+dx,start+dy,z+.25),
                            (x+dx,start+dy,z+.54),(x+dx,start+dy,z+.697),
                            (x+dx,start+dy,z+.749)],[.141,.156,.156,.079,.058],"water",12)
                drums.cylinder(x+dx,start+dy,z+.739,z+.787,.059,"white",12)
    seat(building,water,level,"桶装水、脚托和栈板",drums,"equipment",("SHOP-351","DESIGN-351"))
    waypoint(building,water,[(19.49,46.78),(20.25,46.78),(21.15,46.78)],level,.23)

    stations=Parts()
    f.tabletop(stations,21.04,56.38,z,3.09,.88)
    f.tabletop(stations,24.67,56.38,z,2.77,.88)
    for x in (24.29,26.64):
        f.pallet(stations,x,52.67,z,1.09,.86)
    trolley=Parts()
    trolley.box(25.0,26.02,54.55,55.19,z+.108,z+.163,"metal")
    trolley.tube([(25.075,54.61,z+.142),(25.075,54.61,z+.873),(25.097,54.71,z+.937),
                  (25.097,55.04,z+.937),(25.075,55.136,z+.875),(25.075,55.136,z+.142)],.023,"metal",12)
    for xx in (25.13,25.88):
        for yy in (54.69,55.05):
            trolley.tube([(xx,yy-.017,z+.067),(xx,yy+.027,z+.067)],.066,"rubber",14)
            trolley.cylinder(xx,yy,z+.086,z+.122,.031,"metal",10)
    seat(building,sort,level,"分拣桌、实转轮搬运车与备件",stations.join(trolley),"equipment")
    waypoint(building,sort,[(19.53,54.91),(20.24,54.91),(21.45,54.91)],level,.21)

    assigned=Parts()
    for x in (1.41,4.68,7.97,11.17):
        f.rack(assigned,x,56.45,z,2.53,.726,product=False)
    f.counter(assigned,15.34,16.86,55.90,56.61,z)
    seat(building,returns,level,"退件分格架及登记台",assigned,"equipment")
    waypoint(building,returns,[(14.47,53.52),(14.47,54.22),(14.47,55.08)],level,.21)

    gear=Parts()
    for y in (19.62,21.32):
        f.rack(gear,11.73,y,z,3.59,.77,product=False)
    f.counter(gear,11.63,15.13,24.50,25.11,z)
    seat(building,utility,level,"材料架、维修台和底托",gear,"equipment")
    waypoint(building,utility,[(18.1,23.67),(17.24,23.67),(16.29,23.67)],level,.23)


def corridor_lights(building):
    for level,z in b.LEVELS.items():
        high=b.next_level(level)-.239
        lighting=Parts()
        ceiling_coords=[(b.CORRIDOR_X,y) for y in (9.71,15.61,23.64,29.72)]
        if level in b.UPPER:
            ceiling_coords.extend((x,47.41) for x in (6.51,13.7,21.62,29.11,36.93,44.25,51.19))
            ceiling_coords.extend((x,b.HALL_TAIL) for x in (28.0,35.11,42.29,49.19))
        elif level=="L1":
            ceiling_coords.extend((x,y) for x in (7.87,15.38,22.9,30.62,38.13,45.72,52.83)
                                  for y in (39.59,44.00,48.4,52.81,56.87))
        else:
            ceiling_coords.extend((x,y) for x in (2.78,7.51,12.19,16.34) for y in (39.02,43.16,48.45,52.44))
        for x,y in ceiling_coords:
            lighting.box(x-.64,x+.64,y-.075,y+.075,high-.088,high+.015,"white")
            lighting.box(x-.61,x+.61,y-.058,y+.058,high-.091,high-.086,"light")
        if level=="L1":
            for x in (34.87,38.29,41.71,45.13,48.55,51.97,54.08):
                for y in (2.08,5.36):
                    lighting.cylinder(x,y,high-.035,high+.008,.081,"white",14)
                    lighting.cylinder(x,y,high-.038,high-.034,.065,"light",14)
        building.mesh(f"{level}/circulation.light",f"{level} 公共空间照明罩与吊顶接触", "equipment", lighting,
                      level=level,interior=True,sources=("DESIGN-351",))


def build(building, data):
    for level,z in b.LEVELS.items():
        key=level if level in ("B1","L1") else "upper"
        board=Parts().slab(data["slabs"][key],z-.235,z,"tile","concrete")
        building.mesh(f"{level}/floor",f"{level} 实体楼板及梯井留洞","floor",board,
                      level=level,interior=True,walk="support",sources=("AIR-2021","DESIGN-351"))
        building.room(f"{level}-CIRCULATION",level,"室内走廊、门厅及分流","circulation")
        flex_room(building,level)
        core_details(building,level)
    basement(building)
    retail(building)
    dormitories(building,"L1",b.L1_DORMS)
    for level in b.UPPER:
        dormitories(building,level,b.UPPER_DORMS)
    corridor_lights(building)
