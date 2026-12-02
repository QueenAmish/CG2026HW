"""Generate the working four-floor building plan, apertures, trim and stairs."""

import math

import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from build_fixtures import bench, framed, placed, room_fixtures, sun_bust
from model_mesh import cuboid, eased_box, elliptical_arch, prism, relief_bricks, ring_segment, tube, turned


def corridor_door(room):
    x0,y0,x1,y1=room["bounds"]
    z=room["z"]
    if room["mode"]=="foyer":
        return [(-3.53,-1.04,2.73), (1.04,3.53,2.73)]
    if room["id"]=="GH-L2-N03":
        return [(-3.98,-1.32,2.42),(1.32,3.98,2.42)]
    mid=(x0+x1)*.50
    if room["mode"]=="intro":
        breadth=1.12
    elif room["mode"]=="stair":
        breadth=.91
    else:
        breadth=min(.90,(x1-x0)*.22)
    return [(mid-breadth,mid+breadth,min(room["head"]-z-.19,2.33))]


def assign_rooms(config,site):
    a=site["width"]/2-.52
    end=site["depth"]-.52
    low,high=config["corridor_y_m"]
    result=[]
    for floor in config["levels"]:
        no=floor["level"]
        z=site["floors"][no-1]
        head=z+floor["clear_height_m"]
        layer=f"L{no} / Rooms"
        for section,xblocks in (("south",(-a,-10.15,-4.54,4.54,10.15,a)),("north",(-a,-13.23,-4.93,4.93,13.23,a))):
            for idx,(label,mode) in enumerate(floor[section]):
                i,j=xblocks[idx:idx+2]
                ext=2.38 if no in (2,3) and 0<idx<4 else .55
                y0,y1=(ext,low-.12) if section=="south" else (high+.12,end)
                evidence="documented_program_designed_layout" if mode in {"intro","documents","reading","storage","collection","orbits","satellite","ship","subsea"} else "design_inference"
                if mode=="foyer":
                    evidence="photo_form_dimension_estimated"
                room={"id":f"GH-L{no}-{section[0].upper()}{idx+1:02d}","name":label,"mode":mode,"section":section,"level":no,
                      "layer":layer,"bounds":[i+.12,y0,j-.12,y1],"z":z,"head":head,"evidence":evidence}
                room["doors"]=corridor_door(room)
                result.append(room)
        result.append({"id":f"GH-L{no}-C01","name":"贯通展览与楼梯的内廊" if no>1 else "文献与馆务内廊",
                       "mode":"corridor","section":"core","level":no,"layer":layer,"bounds":[-a,low+.12,a,high-.12],
                       "z":z,"head":head,"evidence":"design_inference","doors":[]})
    return result


def painted_tiles(add,area,z,span=.33):
    x0,y0,x1,y1=area.bounds
    for i in range(math.ceil((x1-x0)/span)):
        for j in range(math.ceil((y1-y0)/span)):
            left,bottom=x0+i*span+.003,y0+j*span+.003
            right,top=min(x1-.001,left+span-.006),min(y1-.001,bottom+span-.006)
            if (right-left)*(top-bottom)<.0007 or right<=left or top<=bottom:
                continue
            tile=box(left,bottom,right,top)
            if area.covers(tile):
                add("tile_dark" if (i+j)%2 else "tile_light",cuboid(left,bottom,right,top,z-.018,z))


def doorframe(add,x0,x1,y,z,head,open_arch=False):
    if open_arch:
        center=(x0+x1)/2
        band=ring_segment(center,z+head-.40,(x1-x0)/2,.40,.10,.0,math.pi,72)
        add("trim",prism(band,y-.20,y+.20,"xz"))
    for face in (y-.164,y+.133):
        for x in (x0-.054,x1):
            add("sash",eased_box(x,face,x+.054,face+.033,z,z+head-(.40 if open_arch else -.06),.011))
        if not open_arch:
            add("sash",eased_box(x0-.056,face,x1+.059,face+.033,z+head,z+head+.055,.011))
    add("stone",eased_box(x0,y-.164,x1,y+.166,z-.020,z+.009,.005))


def floor_and_partitions(builder,config,site,rooms,stairs_outline):
    a=site["width"]/2
    end=site["depth"]
    low,high=config["corridor_y_m"]
    floor_area={}
    for i,z in enumerate(site["floors"],1):
        rs=[r for r in rooms if r["level"]==i]
        lid=rs[-1]["head"]
        add=builder.sub(f"L{i} / Floor", "贯通楼板和楼梯洞口")
        plan=box(-a+.15,.0,a-.15,end-.15)
        if i==2:
            plan=plan.difference(stairs_outline)
        if i==3:
            plan=plan.difference(box(-9.43,-.05,9.43,2.332))
        if i>1:
            plan=plan.difference(unary_union([box(r["bounds"][0]+.20,10.855,r["bounds"][2]-.20,15.54)
                                             for r in rs if r["mode"]=="stair"]))
        floor_area[i]=plan
        add("concrete",prism(plan,z-.245,z-.017))
        tiled_rooms=[r for r in rs if i==2 and r["mode"] in {"foyer","intro"}]
        tiled=unary_union([box(*r["bounds"]) for r in tiled_rooms])
        add("stone",prism(plan.difference(tiled),z-.017,z))
        for room in tiled_rooms:
            tiles=builder.sub("L2 / Floor",room["name"]+" · 有缝拼砖", "photo_form_dimension_estimated")
            painted_tiles(tiles,box(*room["bounds"]),z,.338)
        wall=builder.sub(f"L{i} / Partitions","贯通隔墙、门洞与门套")
        for section, line in (("south",low),("north",high)):
            row=[r for r in rs if r["section"]==section]
            arcs=[]
            for r in row:
                for l,h,dz in r["doors"]:
                    arch = i==2 and section=="north" and r["mode"]=="documents"
                    arcs.append(elliptical_arch((l+h)/2,(h-l)/2,z-.025,z+dz-.4,.4,70) if arch else box(l,z-.025,h,z+dz))
                    doorframe(wall,l,h,line,z,dz,arch)
                    marker=builder.sub(f"L{i} / Partitions",r["id"]+" · 门楣铭板")
                    yy=line + (.143 if section=="south" else -.172)
                    marker("case",eased_box((l+h)/2-.23,yy,(l+h)/2+.23,yy+.026,z+dz+.088,z+dz+.197,.012))
            panel=box(-a+.15,z,a-.15,lid+.03).difference(unary_union(arcs))
            wall("wall",prism(panel,line-.125,line+.125,"xz"))
            if i==2:
                for s in (-1,1):
                    relief_bricks(wall,panel,"xz",line+s*.126,s,course=.133,length=.296,rise=.006)
            for left,right in zip(row,row[1:]):
                xl=(left["bounds"][2]+right["bounds"][0])/2
                y0=min(left["bounds"][1],right["bounds"][1])
                y1=max(left["bounds"][3],right["bounds"][3])
                if i==2 and section=="south" and left["mode"]=="foyer":
                    wall("wall",cuboid(xl-.12,y0,xl+.12,4.729,z,lid))
                    wall("wall",cuboid(xl-.12,6.705,xl+.12,y1,z,lid))
                    wall("wall",cuboid(xl-.12,4.729,xl+.12,6.705,z+2.70,lid))
                else:
                    wall("wall",cuboid(xl-.12,y0,xl+.12,y1,z,lid))
                for s in (-1,1):
                    wall("trim",cuboid(xl+s*.123-.015,y0+.01,xl+s*.123+.015,
                                       4.729 if i==2 and section=="south" and left["mode"]=="foyer" else y1-.01,z+.031,z+.137))
        if i==2:
            # A real portal inside the central recess continues the outer door opening.
            support=box(-9.42,z,9.42,lid).difference(box(-1.471,z-.025,1.471,z+2.66))
            for c in (-6.18,6.18):
                support=support.difference(box(c-1.96,z+.175,c+1.96,z+3.13))
            wall("wall",prism(support,1.997,2.302,"xz"))
            doorframe(wall,-1.476,1.476,2.17,z,2.658)
        if i==3:
            back=box(-9.42,z,9.42,lid)
            wall("wall",prism(back,2.333,2.546,"xz"))
    return floor_area


def inset_ceiling(builder,room):
    mode=room["mode"]
    if mode in {"corridor","stair"}:
        return
    x0,y0,x1,y1=room["bounds"]
    z=room["head"]
    add=builder.sub(f"L{room['level']} / Ceilings",room["id"]+" · 分件顶面和灯具",room["evidence"])
    if mode=="foyer":
        lightwells=[box(-2.89,y,2.89,y+1.48) for y in (2.57,4.95)]
    else:
        cx=(x0+x1)/2
        cy=(y0+y1)/2
        lightwells=[box(cx-.23,cy-1.06,cx+.23,cy+1.06)]
    panel=box(x0,y0,x1,y1).difference(unary_union(lightwells))
    add("wall",prism(panel,z-.082,z))
    for well in lightwells:
        add("trim",prism(well.difference(well.buffer(-.081)),z-.056,z+.167))
        add("stone",prism(well.difference(well.buffer(-.173)),z+.137,z+.216))
        add("light",prism(well.buffer(-.174),z+.083,z+.112))
    for x in (x0+.388,x1-.392):
        for y in np.linspace(y0+.60,y1-.52,4):
            add("case",turned(x,y,[(z-.158,.036),(z-.141,.060),(z-.101,.060),(z-.041,.038)],16),True)


def vestibule(builder,rooms):
    room=next(r for r in rooms if r["mode"]=="foyer")
    side=next(r for r in rooms if r["mode"]=="side_foyer")
    z=room["z"]
    add=placed(builder,room,"轴心铜像与多层台座白模",0,6.342,z)
    sun_bust(add)
    arch=placed(builder,room,"内廊正脊牌位与雕槽",0,7.116,z)
    arch("stone",eased_box(-.906,-.092,.906,-.031,.31,2.66,.035))
    arch("case",eased_box(-.706,-.111,.706,-.077,.416,2.48,.023))
    for s in (-1,1):
        pilasters=placed(builder,room,"壁柱、方砖与收边",s*4.347,0,z)
        for y in (2.81,4.12,6.76):
            pilasters("wall",eased_box(-.26,y-.24,.26,y+.24,.026,3.22,.026))
            pilasters("trim",eased_box(-.31,y-.29,.31,y+.29,.06,.21,.022))
            pilasters("trim",eased_box(-.285,y-.27,.285,y+.27,2.86,3.02,.012))
    add=builder.sub(side["layer"],side["id"]+" · 右侧短梯与接续台面", "photo_form_dimension_estimated", side["id"])
    y0,y1=4.744,6.687
    for i in range(4):
        x=4.35+.283*i
        h=z+(i+1)*.142
        add("stone",eased_box(x,y0,x+.282,y1,z-.008,h,.017))
        add("trim",tube([(x+.003,y0,h-.022),(x+.003,y1,h-.022)],.016,12),True)
    add("stone",eased_box(5.479,4.74,6.38,6.69,z-.014,z+.568,.013))
    for i in range(4):
        x=6.38+.27*i
        add("tread",eased_box(x,y0,x+.269,y1,z,z+.556-i*.135,.014))
    bench(placed(builder,side,"侧厅陈列座与停留区",8.58,3.09,z),1.51,.47)
    framed(placed(builder,side,"侧厅图文框",9.86,5.29,z+1.22,-math.pi/2),.98,.89)


def hall_fittings(builder, room):
    x0,y0,x1,y1=room["bounds"]
    z=room["z"]
    for x in (x0+2.46,x1-2.46):
        bench(placed(builder,room,"窗侧休憩长凳",x,y0+.30,z),1.42,.49)
    for x in (-12.05,-4.85,3.1,11.52):
        add=placed(builder,room,"内廊吊顶照明与构架",x,8.5,z)
        # Separate trim, diffuser and end caps remain editable in the white model.
        h=room["head"]-z
        add("case",eased_box(-.76,-.116,.76,.116,h-.112,h-.028,.021))
        add("light",eased_box(-.68,-.076,.68,.076,h-.129,h-.107,.011))


def stair_link(builder,low_room,high_room):
    z0,zt=low_room["z"],high_room["z"]
    x0,_,x1,y1=low_room["bounds"]
    a,b=x0+1.13,x1-1.13
    y0=10.855
    n=math.ceil((zt-z0)*.5/.177)
    dz=(zt-z0)/(n*2)
    pitch=.267
    mid_y=y0+pitch*n
    rise_mid=z0+dz*n
    points=[[a,y0-.51,z0]]
    for flight,(center,start) in enumerate(((a,z0),(b,rise_mid))):
        add=builder.sub(low_room["layer"],low_room["id"]+f" · 上行梯段 {flight+1}",room=low_room["id"])
        for i in range(n):
            front=(y0+i*pitch) if flight==0 else (mid_y-(i+1)*pitch)
            h=start+(i+1)*dz
            add("stone",eased_box(center-.807,front,center+.807,front+pitch,h-.178,h,.016))
            q=front+(.250 if flight else .011)
            add("trim",tube([(center-.79,q,h-.028),(center+.79,q,h-.028)],.013,12),True)
            points.append([center,front+pitch/2,h])
        for x in (center-.73,center+.73):
            y_start,y_end=(y0+.076,mid_y-.05) if flight==0 else (mid_y-.06,y0+.055)
            add("concrete",tube([(x,y_start,start-.177),(x,y_end,start+dz*n-.21)],.094,12))
            for k in range(0,n,2):
                y=(y0+(k+.51)*pitch) if flight==0 else (mid_y-(k+.51)*pitch)
                h=start+(k+1)*dz
                add("sash",tube([(x,y,h),(x,y,h+.884)],.018,12),True)
            for offset in (.488,.883):
                add("sash",tube([(x,y_start,start+offset+dz*.52),(x,y_end,start+dz*n+offset)],.026 if offset>.8 else .014,16),True)
        if flight==0:
            points.extend([[a,mid_y+.47,rise_mid],[b,mid_y+.47,rise_mid]])
    landing=builder.sub(low_room["layer"],low_room["id"]+" · 中间平台与扶手",room=low_room["id"])
    landing("concrete",eased_box(x0+.15,mid_y-.025,x1-.15,15.55,rise_mid-.202,rise_mid,.022))
    for x in (x0+.19,x1-.19):
        landing("sash",tube([(x,mid_y-.048,rise_mid+.885),(x,15.54,rise_mid+.885)],.025,16),True)
        for y in np.linspace(mid_y,15.51,4):
            landing("sash",tube([(x,y,rise_mid),(x,y,rise_mid+.883)],.017,14))
    points.append([b,y0-.44,zt])
    return points


def stair_top(builder,room):
    x0,_,x1,_=room["bounds"]
    z=room["z"]
    add=builder.sub(room["layer"],room["id"]+" · 上层落地平台栏杆",room=room["id"])
    for x,lo,hi in ((x0+.193,10.90,15.52),(x1-.192,10.90,15.52),(x0+2.12,10.90,14.45)):
        for h in (.49, .923):
            add("sash",tube([(x,lo,z+h),(x,hi,z+h)],.025 if h>.8 else .013,14),True)
        for y in np.linspace(lo,hi,8):
            add("sash",tube([(x,y,z),(x,y,z+.921)],.018,12),True)
    edge=builder.sub(room["layer"],room["id"]+" · 楼梯侧梁和踏口收边",room=room["id"])
    edge("stone",eased_box(x0+.17,15.523,x1-.17,15.70,z-.138,z,.016))
    edge("trim",eased_box(x0+.17,10.73,x1-.17,10.855,z-.024,z,.010))


def interiors(builder,config,site,stairs_outline):
    rooms=assign_rooms(config,site)
    plans=floor_and_partitions(builder,config,site,rooms,stairs_outline)
    vestibule(builder,rooms)
    links=[]
    for r in rooms:
        room_fixtures(builder,r)
        inset_ceiling(builder,r)
        if r["mode"]=="corridor":
            hall_fittings(builder,r)
        if r["mode"]=="stair":
            if r["level"]>1:
                stair_top(builder,r)
            if r["level"]<4:
                u=next(room for room in rooms if room["level"]==r["level"]+1 and room["mode"]=="stair"
                       and room["bounds"][0]==r["bounds"][0])
                links.append({"from":r["id"],"to":u["id"],"points":stair_link(builder,r,u)})
    for r in rooms:
        r["assemblies"] = sorted(builder.assemblies[r["id"]])
        if len(r["assemblies"]) < 2:
            raise ValueError(f"Room {r['id']} has no meaningful furniture set")
    return rooms,links,plans
