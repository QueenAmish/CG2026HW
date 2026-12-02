"""实体楼板、内廊、楼梯与伍舜德图书馆的各层功能空间。"""

import math

import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from model_mesh import cuboid, eased_box, loft, prism, tube, turned


WEST=(.48,8.5,17.0,29.90,37.4)
EAST=(.48,9.9,16.46,28.46,35.55)
LX,RX=9.05,25.95
SY,NY=10.65,35.55

USES={
    "B1":[["maintenance","stair","staff_lounge","stair","gym"],["archive","changing","staff_lounge","service","gym"],
          ["service","archive"],["gym","changing"],["设备维修间","南梯","职工小家茶叙","北梯","自由重量区","馆藏整理","更衣存物","职工休息厅","服务用房","有氧与力量区","南侧机电","暂存资料","有氧活动厅","北更衣间"]],
    "L1":[["public_study","stair","service","stair","public_study"],["public_study","reading","lobby","reading","public_study"],
          ["archive","service"],["public_study","meeting"],["西南静读区","南梯","一楼咨询与流通","北梯","西北研读厅","东南公共自习大厅","东窗报刊阅览","三门前厅","东窗安静读室","公共阅览北厅","新书库","水房及清洁","综合自习厅","协作小室"]],
    "L2":[["carrels","stair","meeting","stair","archive"],["carrels","meeting","carrels","meeting","carrels"],
          ["coffee","service"],["archive","meeting"],["202博士自习","南梯","研究讨论室","北梯","西北科研资料","213博士自习","导师研修室","博士生独立卡位","小组研讨","科研阅览","休息咖啡室","教学保障","开放科研书架","联合讨论室"]],
    "L3":[["carrels","stair","reading","stair","office"],["public_study","meeting","carrels","reading","public_study"],
          ["archive","service"],["meeting","public_study"],["拔尖班西南自习","南梯","经济学阅读带","北梯","助教与办公","拔尖班东南自习","拔尖班讨论室","拔尖班独立卡位","文献研习室","联组自习厅","专题书柜","清洁与饮水","课堂研讨","北向协作桌"]],
    "L4":[["carrels","stair","archive","stair","office"],["carrels","meeting","reading","meeting","carrels"],
          ["office","service"],["archive","meeting"],["硕士自习西区","南梯","经济管理书库","北梯","资料办公","硕士自习东区","方案研讨室","安静论文研读","案例小组教室","论文自习北区","文献管理","服务点","合订资料室","硕士研讨厅"]],
    "L5":[["office","stair","archive","stair","reading"],["office","office","meeting","reading","archive"],
          ["meeting","service"],["reading","archive"],["研究资料办公","南梯","专题档案","北梯","西北阅读室","501研究办公","502研究办公","研究会议厅","高窗阅读","经济研究资料","研究讨论间","屋面检修服务","安静研读","专题资料库"]],
}


def place(mesh, x, y, z, angle=0):
    c,s=math.cos(angle),math.sin(angle)
    return {"vertices":[(x+u*c-v*s,y+u*s+v*c,z+h) for u,v,h in mesh["vertices"]],"faces":mesh["faces"]}


def desk(add,x,y,z,width=1.70,depth=.73,h=.753,glass=False):
    add("white",eased_box(x-width/2,y-depth/2,x+width/2,y+depth/2,z+h-.04,z+h,.018))
    for sign in (-1,1):
        dx=x+sign*(width*.5-.12)
        beam=[(dx,y-depth*.40,z+.022),(dx,y-depth*.42,z+h-.115),
              (dx,y-depth*.34,z+h-.069),(dx,y+depth*.34,z+h-.069),
              (dx,y+depth*.42,z+h-.115),(dx,y+depth*.40,z+.022)]
        add("frame",tube(beam,.024,12),True)
    add("stone",cuboid(x-width*.42,y-.073,x+width*.42,y-.042,z+h-.195,z+h-.055))
    if glass:
        add("stone",eased_box(x-width/2+.06,y+depth*.43,x+width/2-.06,y+depth*.48,z+h,z+h+.44,.014))
        add("trim",eased_box(x-width/2+.048,y+depth*.41,x+width/2-.049,y+depth*.49,z+h+.43,z+h+.452,.006))


def chair(add,x,y,z,angle=0):
    for s in (-1,1):
        dx=s*.177
        tube_frame=[(dx,-.215,.021),(dx,-.159,.411),(dx,.151,.415),(dx,.195,.019)]
        add("frame",place(tube(tube_frame,.018,11),x,y,z,angle),True)
        rear=[(dx,.145,.407),(dx*.981,.175,.60),(dx*.925,.201,.806)]
        add("frame",place(tube(rear,.018,11),x,y,z,angle),True)
    add("white",place(eased_box(-.216,-.198,.216,.180,.421,.467,.025),x,y,z,angle))
    rings=[[(u,.168+r,h) for u,r in ((-ww,0),(ww,0),(ww,.041),(-ww,.041))]
           for ww,h in ((.186,.590),(.207,.618),(.215,.76),(.182,.815))]
    add("white",place(loft(rings),x,y,z,angle),True)


def display(add,x,y,z):
    add("frame",eased_box(x-.226,y-.095,x+.226,y-.042,z+.062,z+.381,.013))
    add("glass",eased_box(x-.206,y-.100,x+.206,y-.091,z+.082,z+.361,.011))
    add("stone",tube([(x,y-.042,z+.215),(x+.015,y+.012,z+.163),(x+.015,y+.078,z+.023)],.021,12),True)
    add("frame",eased_box(x-.146,y-.031,x+.158,y+.149,z+.005,z+.025,.009))


def shelving(add,x,y,z,length,depth=.43,books=True):
    ht=2.05
    add("stone",cuboid(x,y,x+length,y+.041,z+.072,z+ht-.03))
    divs=math.ceil(length/.94)
    for k in range(divs+1):
        q=x+k*(length-.051)/divs
        add("trim",eased_box(q,y,q+.051,y+depth,z+.058,z+ht,.011))
    for level in (.17,.54,.91,1.28,1.65,2.0):
        add("white",eased_box(x,y+.01,x+length,y+depth+.015,z+level,z+level+.039,.009))
        if books and level<1.98:
            for ix in range(math.floor((length-.12)/.098)):
                xx=x+.069+ix*.096
                bh=.190+(ix*31%11)*.009
                add("stone" if ix%4==1 else "white",eased_box(xx,y+.121,xx+.059+(ix%3)*.008,y+depth-.041,z+level+.04,z+level+bh,.008))


def lockers(add,x,y,z,length):
    n=max(1,int(length/.43))
    for q in range(n):
        l=x+q*.423
        add("stone",eased_box(l,y,l+.415,y+.405,z+.04,z+1.84,.015))
        for lvl in range(4):
            base=z+.079+lvl*.423
            add("white",eased_box(l+.018,y+.401,l+.397,y+.429,base,base+.399,.012))
            add("frame",tube([(l+.076,y+.429,base+.160),(l+.076,y+.462,base+.17),
                              (l+.076,y+.462,base+.237),(l+.076,y+.429,base+.247)],.012,11),True)


def service_counter(add,x,y,z):
    add("stone",eased_box(x,y,x+1.89,y+.58,z+.08,z+.845,.017))
    basin=box(x+.22,y+.10,x+.91,y+.46)
    ledge=box(x-.018,y-.038,x+1.91,y+.62).difference(basin)
    add("trim",prism(ledge,z+.844,z+.899))
    add("white",prism(basin.buffer(.014).difference(basin.buffer(-.025)),z+.695,z+.888))
    add("white",prism(basin,z+.692,z+.712))
    add("frame",tube([(x+.56,y+.51,z+.898),(x+.56,y+.51,z+1.10),(x+.56,y+.46,z+1.13),
                      (x+.56,y+.305,z+1.125),(x+.56,y+.29,z+1.077)],.021,15),True)
    for px in (x+.11,x+1.01):
        add("white",eased_box(px,y+.554,px+.71,y+.605,z+.16,z+.77,.019))
        add("frame",tube([(px+.46,y+.612,z+.617),(px+.46,y+.65,z+.619),
                          (px+.61,y+.65,z+.619),(px+.61,y+.611,z+.617)],.011,11),True)
    add("stone",eased_box(x+1.23,y+.10,x+1.78,y+.53,z+.901,z+1.37,.023))
    add("frame",eased_box(x+1.29,y+.519,x+1.72,y+.545,z+1.09,z+1.30,.009))
    for dx in (1.43,1.57):
        add("trim",turned(x+dx,y+.467,[(z+.909,.045),(z+.922,.051),(z+1.006,.045)],19),True)


def maintenance_panel(add,x,y,z):
    add("stone",eased_box(x,y,x+1.14,y+.62,z+.035,z+1.83,.020))
    add("white",eased_box(x+.067,y+.579,x+1.073,y+.652,z+.17,z+1.758,.021))
    for j in (0,1,2):
        for k in range(7):
            h=z+.33+j*.41+k*.035
            add("frame",eased_box(x+.149,y+.635,x+.698,y+.659,h,h+.012,.004))
    for hh in (.78,1.48):
        add("frame",tube([(x+.928,y+.655,z+hh-.066),(x+.928,y+.701,z+hh-.06),
                          (x+.928,y+.701,z+hh+.074),(x+.928,y+.653,z+hh+.081)],.015,12),True)


def gym(add,x,y,z):
    add("stone",eased_box(x-.99,y-.45,x+.99,y+.44,z+.05,z+.17,.045))
    add("frame",eased_box(x-.82,y-.29,x+.73,y+.28,z+.168,z+.181,.006))
    for t in (-1,1):
        pts=[(x+.63,y+t*.34,z+.121),(x+.58,y+t*.36,z+1.06),(x+.46,y+t*.35,z+1.114),(x+.045,y+t*.35,z+1.114)]
        add("frame",tube(pts,.037,16),True)
    add("stone",eased_box(x+.417,y-.345,x+.817,y+.347,z+1.111,z+1.248,.028))
    add("glass",eased_box(x+.472,y-.259,x+.724,y+.242,z+1.244,z+1.259,.018))
    j=x+2.8
    for by in (y-.52,y+.51):
        add("frame",tube([(j-.44,by,z+.06),(j+.47,by,z+.06),(j+.48,by,z+2.04)],.046,13),True)
        add("trim",tube([(j-.44,by,z+.06),(j-.44,by,z+2.04),(j+.48,by,z+2.04)],.043,13),True)
        direction=1 if by<y else -1
        for ix in (j-.44,j+.48):
            for ht in np.arange(z+.29,z+1.90,.084):
                add("shadow",tube([(ix,by+direction*.034,ht),(ix,by+direction*.047,ht)],.010,13),True)
            add("frame",eased_box(ix-.055,by-.053,ix+.054,by+.053,z+.045,z+.074,.010))
        for ht in (z+.44,z+1.44):
            add("stone",tube([(j-.47,by,ht),(j-.34,by+direction*.103,ht+.06)],.026,13),True)
    add("frame",tube([(j-.44,y-.53,z+2.043),(j-.44,y+.526,z+2.043)],.038,15),True)
    add("trim",tube([(j+.48,y-.53,z+2.043),(j+.48,y+.526,z+2.043)],.038,15),True)
    add("frame",tube([(j+.46,y-.55,z+1.494),(j+.46,y+.55,z+1.494)],.018,13),True)
    for i in range(7):
        yy=y+i*.050-.24
        add("stone",tube([(j+.456,yy,z+1.494),(j+.456,yy+.036,z+1.494)],.141-i*.003,21),True)
    add("white",eased_box(j-.76,y-.19,j+.34,y+.19,z+.424,z+.504,.024))
    for jx in (j-.55,j+.13):
        add("frame",tube([(jx,y-.18,z+.061),(jx,y,z+.421),(jx,y+.18,z+.061)],.026,12),True)


def set_room(b,id,level,box_xy,mode,name,access_axis,location,span):
    z=b.story_z[b.story_ids.index(level)]
    state="inferred"
    ids=("WU-05", "WU-12")
    if mode in {"public_study", "carrels", "reading"}:
        ids=("WU-04","WU-05","WU-06")
    elif mode=="gym":
        ids=("WU-05",)
    elif level=="L5" and name.startswith(("501","502")):
        ids=("WU-07",)
    x0,y0,x1,y1=box_xy
    mid=(span[0]+span[1])/2
    entry=(location,mid,z) if access_axis=="x" else (mid,location,z)
    if mode=="stair":
        b.rooms.append({"id":id,"level":level,"name":name,"use":"stairwell","state":state,"fixture_ids":[],"door":list(entry),
                        "center_xyz":b.world((x0+x1)/2,(y0+y1)/2,z)})
        return
    group="Rooms/"+level
    desk_parts=b.component(id+"/space_specific_contents","furniture",ids,state,group,walk="obstacle",room=id)
    if mode in {"public_study","reading","carrels"}:
        # Furniture is arranged in paired banks and leaves the room entrance axis clear.
        side=(x1-x0)>(y1-y0)*1.43
        if side:
            ys=np.arange(y0+1.01,y1-.98,1.63)
            xs=np.arange(x0+1.06,x1-1.05,2.20)
            if access_axis=="y":
                xs=[x for x in xs if abs(x-mid)>1.37]
        else:
            ys=np.arange(y0+1.17,y1-1.00,1.72)
            xs=np.arange(x0+1.23,x1-1.14,2.19)
            if access_axis=="x":
                ys=[y for y in ys if abs(y-mid)>1.04]
        for x in xs:
            for y in ys:
                desk(desk_parts,x,y,z,1.62 if mode=="carrels" else 1.86,glass=mode=="carrels")
                chair(desk_parts,x-.41,y-.58,z,math.pi)
                chair(desk_parts,x+.41,y-.58,z,math.pi)
        if mode=="carrels":
            lockers(desk_parts,x0+.34,y1-.60,z,min(5.9,x1-x0-1.00))
        elif mode=="reading":
            back_y=y1-.61

            def facing_entry(mat,mesh,smooth=False):
                reflected=[(x,2*back_y+.44-y,h) for x,y,h in mesh["vertices"]]
                desk_parts(mat,{"vertices":reflected,"faces":[f[::-1] for f in mesh["faces"]]},smooth)

            if id=="L1-E02":
                lockers(facing_entry,x0+.64,back_y,z,min(6.4,x1-x0-1.1))
            else:
                shelving(facing_entry,x0+.26,back_y,z,min(6.4,x1-x0-.8))
    elif mode in {"office","meeting"}:
        x=(x0+x1)/2
        y=(y0+y1)/2+.82
        desk(desk_parts,x,y,z,3.38 if mode=="meeting" else 1.95,1.03,.758)
        for dx in ((-1.15,0,1.15) if mode=="meeting" else (-.63,.61)):
            chair(desk_parts,x+dx,y-.79,z,math.pi)
            chair(desk_parts,x+dx,y+.79,z)
        if mode=="office":
            display(desk_parts,x+.12,y,z+.77)
        shelving(desk_parts,x0+.28,y1-.56,z,min(6.1,x1-x0-.76))
        if mode=="meeting":
            desk_parts("frame",eased_box(x-1.05,y0+.15,x+1.05,y0+.26,z+1.18,z+2.32,.03))
            desk_parts("white",eased_box(x-.992,y0+.254,x+.992,y0+.285,z+1.257,z+2.244,.02))
    elif mode in {"archive","changing"}:
        for y in (y0+.28,y1-.70):
            shelving(desk_parts,x0+.29,y,z,min(6.,x1-x0-.75),.56) if mode=="archive" else lockers(desk_parts,x0+.28,y,z,min(6.,x1-x0-.75))
        middle=(y0+y1)/2-.93
        if mode=="changing":
            desk(desk_parts,x0+2.3,middle,z,2.,.57,.49)
        else:
            desk(desk_parts,x0+2.3,middle,z,2.0,.89)
            chair(desk_parts,x0+2.3,middle-.68,z,math.pi)
    elif mode=="gym":
        gym(desk_parts,x0+1.51,y0+1.72,z)
        if y1-y0>6.4:
            gym(desk_parts,x0+1.51,y1-1.96,z)
        for dx in np.arange(x0+.88,x1-1.,.52):
            for yy in (y1-.51,y1-.66):
                desk_parts("frame",tube([(dx-.11,yy,z+.651),(dx+.11,yy,z+.651)],.020,14),True)
                for q in (-.08,.08):
                    desk_parts("stone",tube([(dx+q-.029,yy,z+.651),(dx+q+.029,yy,z+.651)],.063,17),True)
        desk_parts("frame",eased_box(x0+.65,y1-.73,x1-.7,y1-.36,z+.51,z+.6,.016))
    elif mode=="lobby":
        lockers(desk_parts,x0+.85,y0+.68,z,min(4.0,x1-x0-1.))
        desk(desk_parts,x0+2.55,y1-1.33,z,3.04,.94,.98)
        display(desk_parts,x0+2.12,y1-1.42,z+1.0)
        chair(desk_parts,x0+2.18,y1-.69,z)
        stand=x1-1.40
        t=y0+1.08
        desk_parts("stone",eased_box(stand-.52,t-.41,stand+.52,t+.41,z+.016,z+1.94,.04))
        desk_parts("glass",eased_box(stand-.435,t+.392,stand+.38,t+.439,z+.38,z+1.82,.024))
        for hh in (.59,.92,1.28,1.605):
            desk_parts("white",cuboid(stand-.407,t+.31,stand+.37,t+.418,z+hh,z+hh+.021))
    else:
        for x in (x0+1.19,x1-1.19):
            y=y0+1.02
            desk(desk_parts,x,y,z,1.48,.68,.857)
            chair(desk_parts,x,y-.56,z,math.pi)
        if mode in {"staff_lounge","coffee"}:
            for x in (x0+1.78,x1-1.62):
                y=y1-1.21
                desk(desk_parts,x,y,z,1.02,.74,.70)
                for q in (-.63,.63): chair(desk_parts,x,y+q,z,math.pi if q<0 else 0)
        else:
            lockers(desk_parts,x0+.28,y1-.65,z,min(x1-x0-.75,6.2))
        if mode in {"coffee","service"}:
            service_counter(desk_parts,x1-2.48,y0+.46,z)
        elif mode=="maintenance":
            maintenance_panel(desk_parts,x1-2.24,(y0+y1)*.5-1.59,z)
    b.rooms.append({"id":id,"level":level,"name":name,"use":mode,"state":state,
                    "fixture_ids":[key for key,row in b.geometry.items() if row["room"]==id],"door":list(entry),
                    "center_xyz":b.world((x0+x1)/2,(y0+y1)/2,z)})


def wall_with_portals(b, prefix, floor, axis, location, extent, openings):
    level=b.story_z[b.story_ids.index(floor)]
    index=b.story_ids.index(floor)
    high=(b.story_z+[b.top])[index+1]-.195
    side="yz" if axis=="x" else "xz"
    intervals=[box(lo,level-.027,hi,level+2.385) for lo,hi in openings]
    shell=box(extent[0],level,extent[1],high).difference(unary_union(intervals))
    walls=b.component(floor+"/partitions/"+prefix,"wall",("WU-04","WU-05","WU-12"),group="Partitions/"+floor,walk="obstacle")
    if shell.area:
        walls("stucco",prism(shell,location-.102,location+.102,side))
    jamb=b.component(floor+"/portals/"+prefix,"door",("WU-05","WU-12"),group="Partitions/"+floor,walk="obstacle")
    for lo,hi in openings:
        for p in (lo-.06,hi):
            jamb("trim",prism(box(p,level,p+.055,level+2.45),location-.128,location+.128,side))
        jamb("trim",prism(box(lo-.061,level+2.385,hi+.06,level+2.451),location-.124,location+.124,side))


def stairs(b, lower, higher, y0, y1):
    z0,z1=[b.story_z[b.story_ids.index(id)] for id in (lower,higher)]
    group="Rooms/"+lower
    xx0,xx1=7.18,2.70
    levels=math.ceil((z1-z0)*.5/.178)
    dh=(z1-z0)/2/levels
    run=.317
    x_turn=xx0-levels*run
    ym=(y0+y1)/2
    left,right=ym-1.10,ym+1.10
    step=b.component(lower+f"/stairs/{y0:.2f}","stair",("WU-04","WU-05","WU-12"),group=group,walk="support")
    rails=b.component(lower+f"/stair_rail/{y0:.2f}","railing",("WU-12",),group=group,walk="obstacle")
    route=[(8.46,ym,z0),(7.66,ym,z0),(7.66,left,z0)]
    step("stone",eased_box(xx0-.05,ym-1.91,8.92,ym+1.91,z0-.211,z0,.023))
    for j in range(levels):
        end=xx0-j*run
        here=z0+dh*(j+1)
        step("stone",cuboid(end-run,left-.817,end,left+.817,here-dh-.146,here))
        step("trim",tube([(end-.008,left-.808,here-.014),(end-.008,left+.808,here-.014)],.012,12))
        route.append((end-run*.48,left,here))
    zhalf=(z0+z1)/2
    step("stone",cuboid(xx1,ym-1.92,x_turn+.013,ym+1.92,zhalf-.23,zhalf))
    route.extend([(x_turn-.61,left,zhalf),(x_turn-.61,right,zhalf)])
    for j in range(levels):
        begin=x_turn+j*run
        here=zhalf+dh*(j+1)
        step("stone",cuboid(begin,right-.817,begin+run,right+.817,here-dh-.146,here))
        step("trim",tube([(begin+.01,right-.808,here-.014),(begin+.01,right+.808,here-.014)],.012,12))
        route.append((begin+run*.51,right,here))
    route.extend([(7.61,right,z1),(7.67,ym,z1),(8.52,ym,z1)])
    for base,turn,center,sign in ((z0,zhalf,left,-1),(zhalf,z1,right,1)):
        xfirst,xlast=(xx0,x_turn) if sign<0 else (x_turn,xx0)
        for y in (center-.783,center+.783):
            rail_points=[]
            for k in range(6):
                f=k/5
                x=xfirst+.09*sign+(xlast-xfirst-.18*sign)*f
                z=base+dh+(turn-base-dh)*f
                rail_points.append((x,y,z+.92))
                rails("frame",tube([(x,y,z),(x,y,z+.92)],.031,12),True)
            rails("frame",tube(rail_points,.038,13),True)
            rails("trim",tube([(x,y,z-.44) for x,y,z in rail_points],.018,12),True)
    return route


def layout(b, start):
    w,d=b.width,b.depth
    atrium=box(12.12,12.86,22.83,32.18)
    floorplans={}
    wcells=[*WEST,d-.49]
    ecells=[*EAST,d-.49]
    stair_voids=[box(2.68,(wcells[j]+wcells[j+1])/2-2.02,7.19,(wcells[j]+wcells[j+1])/2+2.02) for j in (1,3)]
    for index,(id,z) in enumerate(zip(b.story_ids,b.story_z,strict=True)):
        party=b.component(id+"/structural_slab","floor",("WU-04","WU-12"),group="Slabs/"+id,walk="support")
        layout=box(.294,.294,w-.294,d-.294)
        if id!="B1":
            layout=layout.difference(unary_union(stair_voids))
        if index>=2:
            layout=layout.difference(atrium)
        floorplans[id]=layout.area
        party("stone",prism(layout,z-.24,z-.016))
        party("white",prism(layout,z-.016,z))
        if id=="L1":
            sill=b.component(id+"/entry_threshold_slab","floor",("WU-02",),group="Slabs/"+id,walk="support")
            sill("stone",prism(box(w-.294,b.entry_y-8.93,w,b.entry_y+8.93),z-.17,z))
        left,right,south,north,names=USES[id]
        for sector,x0,x1,xp,cuts,codes,offset in (("W",.52,LX-.12,LX,wcells,left,0),("E",RX+.12,w-.52,RX,ecells,right,5)):
            doors=[]
            for j,(y0,y1) in enumerate(zip(cuts,cuts[1:])):
                name=names[offset+j]
                mode=codes[j]
                yc=b.entry_y if mode=="lobby" else (y0+y1)/2
                size=1.93 if mode=="lobby" else 1.05
                opening=(yc-size,yc+size)
                set_room(b,f"{id}-{sector}{j+1:02d}",id,(x0,y0+.15,x1,y1-.152),mode,name,"x",xp,opening)
                doors.append(opening)
                if j>0:
                    opening=[(x0+1.3,x1-1.18)] if id=="L1" and sector=="E" and j==1 else []
                    wall_with_portals(b,f"{sector}_divider_{j}",id,"y",y0,(x0-.09,x1+.10),opening)
            wall_with_portals(b,sector+"_hall",id,"x",xp,(.42,d-.42),doors)
        for sector,y0,y1,yp,codes,offset in (("S",.49,SY-.12,SY,south,10),("N",NY+.12,d-.50,NY,north,12)):
            doors=[]
            for j,(x0,x1) in enumerate(zip((LX,17.45),(17.45,RX))):
                mid=(x0+x1)*.5
                op=(mid-.93,mid+.93)
                set_room(b,f"{id}-{sector}{j+1:02d}",id,(x0+.157,y0,x1-.157,y1),codes[j],names[offset+j],"y",yp,op)
                doors.append(op)
            wall_with_portals(b,sector+"_hall",id,"y",yp,(LX+.10,RX-.1),doors)
            wall_with_portals(b,sector+"_divider",id,"x",17.45,(y0,y1),[])
        b.rooms.append({"id":id+"-P","level":id,"name":"采光环廊及公共通道","use":"circulation","state":"inferred","fixture_ids":[]})
        if index>=2:
            guard=b.component(id+"/atrium_banister","railing",("WU-03","WU-12"),group="Rooms/"+id,walk="obstacle")
            ring=list(atrium.buffer(.048,join_style=2).exterior.segmentize(.57).coords)
            guard("frame",tube([(x,y,z+.98) for x,y in ring],.035,15),True)
            guard("frame",tube([(x,y,z+.29) for x,y in ring],.018,11),True)
            for x,y in ring[:-1]:
                guard("trim",tube([(x,y,z),(x,y,z+.975)],.021,12),True)
        # Models of light housings, air returns and actual daylight cap profile in large spaces.
        service=b.component(id+"/ceiling_hardware","equipment",("WU-05","WU-06"),group="Ceilings/"+id)
        next_z=(b.story_z+[b.top])[index+1]
        for yy in np.linspace(3,d-3,11):
            for xx in (4.32,10.76,24.53,30.35):
                if index<2 and xx==10.76 and 12<yy<32:
                    continue
                service("trim",eased_box(xx-.64,yy-.13,xx+.64,yy+.13,next_z-.32,next_z-.265,.013))
                service("light",eased_box(xx-.59,yy-.087,xx+.59,yy+.087,next_z-.329,next_z-.31,.006))
        if id=="L1":
            bay=b.component("L1/reading/ceiling_and_bulkheads","equipment",("WU-05",),"photo_estimated",group="Ceilings/L1")
            outer=box(RX+.18,.42,w-.39,16.29)
            pockets=[]
            zdrop=next_z-.43
            for yi in (2.47,5.77,8.05,11.73,14.31):
                for xi in (RX+2.18,RX+6.55):
                    pockets.append(box(xi-.79,yi-.38,xi+.79,yi+.38))
            bay("white",prism(outer.difference(unary_union(pockets)),zdrop-.057,zdrop-.005))
            for index,pocket in enumerate(pockets):
                edge=pocket.difference(pocket.buffer(-.041))
                bay("trim",prism(edge,zdrop-.093,zdrop+.05))
                bay("light",prism(pocket.buffer(-.047),zdrop+.06,zdrop+.081))
            for yy in (9.68,10.08,16.1):
                bay("stone",eased_box(RX+.12,yy-.14,w-.37,yy+.16,zdrop-.39,zdrop+.09,.019))
            for y in (4.22,10.02,15.52):
                bay("stone",eased_box(w-.728,y-.25,w-.37,y+.25,z,zdrop,.015))
        if id=="B1":
            ducts=b.component("B1/exposed_supply_air_around_gym","equipment",("WU-05",),"photo_estimated",group="Ceilings/B1")
            for x in (RX+1.23,RX+5.26,w-.89):
                ducts("trim",eased_box(x-.21,35.61,x+.21,d-.43,next_z-.54,next_z-.325,.024))
                for yy in (36.47,38.79,41.31,43.71):
                    ducts("stone",eased_box(x-.26,yy-.057,x+.26,yy+.059,next_z-.592,next_z-.302,.012))
                    ducts("frame",tube([(x-.17,yy,next_z-.315),(x-.17,yy,next_z-.242)],.014,12))
            ducts("frame",tube([(33.8,35.8,next_z-.39),(33.8,40.1,next_z-.39),(33.83,41.3,next_z-.52),
                                 (34.43,42.1,next_z-.52),(34.43,44.22,next_z-.52)],.041,14),True)
    info_paths=[]
    public=[*start,(27.1,b.entry_y,b.f1),(25.42,b.entry_y,b.f1),(23.66,b.entry_y,b.f1),
            (10.68,b.entry_y,b.f1),(10.68,(wcells[3]+wcells[4])/2,b.f1),(8.53,(wcells[3]+wcells[4])/2,b.f1)]
    info_paths.append(("East_paving_to_L1","L1",public))
    for index,(lower,higher) in enumerate(zip(b.story_ids,b.story_ids[1:])):
        for j in (1,3):
            r=stairs(b,lower,higher,wcells[j],wcells[j+1])
            if j==3:
                ymid=(wcells[j]+wcells[j+1])/2
                tail=[(10.72,ymid,b.story_z[index+1]),(10.72,22.75,b.story_z[index+1])]
                if lower=="B1":
                    info_paths.append(("L1_to_B1","B1",[*reversed(r),(10.72,ymid,b.story_z[0]),(10.72,23.5,b.story_z[0])]))
                else:
                    info_paths.append((f"{lower}_to_{higher}",higher,[(10.72,ymid,b.story_z[index]),*r,*tail]))
    for id,level,points in info_paths:
        b.paths.append({"id":id,"level":level,"points":[b.world(*p) for p in points],"clearance_m":.23})
    return atrium,floorplans
