"""Four inhabited floorplates, two stair cores and one continuous horizontal L1."""

import math

import numpy as np
from shapely.geometry import Polygon,box
from shapely.ops import unary_union

from design import A,B,BODY,LANDINGS,L1,L4,TOP_BODY,Z
from fixtures import cabinet,chair,monitor,room_furniture,table
from kit import Plane,cube,eased,prism,rod


STAIR_CENTRES=(-14.45,14.45)
HALF=1.512
D0,TURN,D1=1.733,4.815,6.095
CORRIDOR=1.091
FURN_REFS=("JH-02","JH-15","JH-16","JH-17","JH-18")


def comp(g,id,description,role,level,refs=FURN_REFS,state="inferred",walk="obstacle",room=None,group=None):
    return g.component(id,description,role,level,group or level,state,refs,walk=walk,room=room)


def floorplates(g):
    shafts=unary_union([box(x-HALF,-D1,x+HALF,-D0) for x in STAIR_CENTRES])
    maps={}
    for k,z in Z.items():
        if k=="L1":
            P=unary_union([BODY.buffer(-.017),*LANDINGS])
        else:
            # The slab bears inside the wall core. Its vertical edges must not
            # share the exterior backing plane, which is visible next to the plaque.
            P=(TOP_BODY if k=="L4" else BODY).buffer(-.017).difference(shafts)
        maps[k]=P
        add=comp(g,"floor-"+k,k+"连续有厚度楼面及真实洞口","floor",k,("JH-01","JH-02","JH-06"),walk="support")
        add("stone_soft" if k=="L1" else "wall",prism(P,z-.225,z))
    rim=g.component("L4-surrounding-soffit","上层退进外墙旁的带滴水实体窄盖","roof","L4","Exterior","inferred",
                    ("JH-02","JH-04","JH-12"))
    rim("stone",prism(BODY.difference(TOP_BODY),L4-.036,L4+.105))
    return maps


def wall(add,p,q,low,high,entries=(),thick=.145):
    p,q=np.asarray(p),np.asarray(q)
    axis=(q-p)/np.linalg.norm(q-p)
    normal=(axis[1],-axis[0])
    frame=Plane(tuple(p),tuple(axis),normal)
    span=float(np.linalg.norm(q-p))
    holes=unary_union([box(x-w/2,low-.048,x+w/2,low+h) for x,w,h in entries])
    body=box(0,low-.018,span,high)
    add("wall",frame.extrude(body.difference(holes),-thick*.5,thick*.5))
    stripe=box(0,low+.019,span,low+.102).difference(holes)
    add("stone",frame.extrude(stripe,-thick*.5-.014,-thick*.5+.01))
    add("stone",frame.extrude(stripe,thick*.5-.01,thick*.5+.014))
    for x,w,h in entries:
        for s in (-1,1):
            m=x+s*w/2
            add("wood",frame.block(m-.039,low+.02,m+.039,low+h,-.093,.090))
        add("wood",frame.block(x-w/2,low+h-.066,x+w/2,low+h+.031,-.092,.092))


def layout(k):
    ends=(18.55,6.448) if k=="L4" else (19.08,7.218)
    xlim,vlim=ends
    span=(-xlim,-16.04,-13.66,-7.35,-2.94,2.94,7.35,13.66,16.04,xlim)
    N0=[("仪器支撑与备件","prep"),("公共收纳","storage"),("西入口门厅","foyer_w"),
        ("教师会客","office"),("科研与接待值班","office"),("资料工作间","prep"),
        ("东入口门厅","foyer_e"),("辅助借用","service"),("东翼办公","office")]
    N1=[("共享教师办公","office"),("资料保管","storage"),("西翼研究生工位","graduate"),
        ("小组交流","meeting"),("教师科研办公","office"),("阅览与讨论","meeting"),
        ("研究生分组办公","graduate"),("档案与设备","service"),("联合科研办公","office")]
    N2=[("个人科研办公","office"),("设备保管","storage"),("长桌研讨","meeting"),
        ("科研小室","office"),("联合科研工作间","graduate"),("三楼科研办公室","office"),
        ("光学计量和准备","optics"),("资料设备","service"),("学生项目讨论","meeting")]
    N3=[("日常科研办公","office"),("上层柜库","storage"),("高层研究生工位","graduate"),
        ("资料阅读","office"),("组内研究讨论","meeting"),("联合办公","office"),
        ("科研数据工作间","graduate"),("上层供给","service"),("上层教员办公","office")]
    S=[
       [("西侧维护间","storage"),("资料和仪器整理","prep"),("入楼后公共办公室","office"),
        ("接待讨论","meeting"),("设备拆箱与准备","prep"),("卫生配套","wash")],
       [("西侧配套","storage"),("研究工位","graduate"),("学院项目交流","meeting"),
        ("教师科研室","office"),("图表和器材整理","prep"),("卫生配套","wash")],
       [("辅助资料存档","storage"),("简短访客讨论","meeting"),("研讨工作室","meeting"),
        ("计算和资料","graduate"),("研究生助理准备","prep"),("卫生配套","wash")],
       [("上层周转","service"),("老师办公","office"),("小组项目空间","meeting"),
        ("实验文档与计算","graduate"),("靠檐资料整理","prep"),("卫生配套","wash")],
    ]
    n=(N0,N1,N2,N3)[list(Z).index(k)]
    south_j=S[list(Z).index(k)]
    sw0,sw1=STAIR_CENTRES[0]-HALF,STAIR_CENTRES[0]+HALF
    se0,se1=STAIR_CENTRES[1]-HALF,STAIR_CENTRES[1]+HALF
    south_spans=[(-xlim,sw0),(sw1,-6.40),(-6.40,-.05),(-.05,6.22),(6.22,se0),(se1,xlim)]
    cases=[]
    for sign,intervals,labels,ch in ((1,list(zip(span,span[1:])),n,"N"),(-1,south_spans,south_j,"S")):
        for i,((a,b),(title,use)) in enumerate(zip(intervals,labels)):
            v0,v1=((CORRIDOR+.065,vlim) if sign>0 else (-vlim,-CORRIDOR-.065))
            x=(a+b)*.5
            if use.startswith("foyer"):
                x=-10.50 if use.endswith("w") else 10.50
            cases.append({"id":f"{k.lower()}-{ch}{i+1:02}","name":title,"kind":use,
                          "bounds":[a,v0,b,v1],"door_x":x,"side":sign,"state":"inferred"})
    return cases,ends


def graduate(add,row,z):
    a,v0,b,v1=row["bounds"]
    side=row["side"]
    diameter=b-a
    p=(a+b)/2
    n=2 if diameter<4.6 else 3
    for j,x in enumerate(np.linspace(a+diameter/(2*n),b-diameter/(2*n),n)):
        for q,v in enumerate((side*3.22,side*5.18)):
            width=min(.90+(j%2)*.14,diameter/n-.31)
            table(add,x,v,z,width,.65,.77)
            monitor(add,x,v,z+.77,fac=side)
            chair(add,x,v-side*.655,z,math.pi if side>0 else 0.)
            if q==1:
                add("paper",eased(x-.279,v-.212,x+.159,v+.028,z+.774,z+.798,.007))
    if diameter>4.2:
        rear=v1 if side>0 else v0
        cabinet(add,p,rear-side*.256,z,min(diameter-.40,2.78),.381,1.196)


def foyer(add,row,z):
    a,_,b,v1=row["bounds"]
    w=row["door_x"]
    near=w+(-1.69 if w<0 else 1.69)
    far=w+(1.61 if w<0 else -1.65)
    table(add,near,4.44,z,1.40,.64,.83)
    monitor(add,near,4.47,z+.831)
    chair(add,near,3.76,z,math.pi)
    cabinet(add,far,5.70,z,1.41,.47,1.367)
    for i in (-1,1):
        chair(add,far+i*.28,3.72,z,math.pi*.5)
    for v in (6.43,6.91):
        u=near-.24
        add("wood_light",eased(u-.14,v-.20,u+.15,v+.20,z+.07,z+1.067,.023))
    face=Plane((a+.09,0),(0,1),(1,0))
    paper=box(2.19,z+1.14,4.73,z+2.37)
    add("wood",face.extrude(paper.difference(paper.buffer(-.055,join_style=2)),.005,.057))
    add("paper",face.extrude(paper.buffer(-.057,join_style=2),.01,.024))
    for v in (2.61,3.35,4.01):
        for q in range(4):
            a=z+1.35+q*.17
            add("book_2",face.block(v-.219,a,v+.282,a+.035,.024,.032))


def office_plus(add,row,z):
    room_furniture(add,row,z)
    x0,v0,x1,v1=row["bounds"]
    side=row["side"]
    if x1-x0>4.65:
        shelf_x=x1-.74
        table(add,shelf_x,side*2.97,z,.83,.682,.77)
        monitor(add,shelf_x,side*2.97,z+.77,fac=side)
        chair(add,shelf_x,side*2.28,z,0 if side<0 else math.pi)


def luminaire(add,x,v,width,head,beams):
    for u in beams:
        if abs(x-u)<.215:
            x=u+(.245 if x>=u else -.245)
    body=box(x-.086,v-width*.5,x+.086,v+width*.5) if len(beams) else box(x-width*.5,v-.086,x+width*.5,v+.086)
    u,w,U,W=body.bounds
    add("metal",prism(body,head-.084,head+.002))
    add("fixture_light",eased(u+.015,w+.015,U-.015,W-.015,head-.092,head-.069,.01))
    for n in (u+.027,U-.027):
        add("wood",cube(n-.009,w+.011,n+.009,W-.011,head-.096,head-.075))


def ceiling_items(add,row,z,head,beams):
    a,b,c,d=row["bounds"]
    width=min(1.22,(c-a)*.58)
    x=(a+c)*.5
    number=2 if c-a>3.85 else 1
    for v in np.linspace(b+(d-b)*.28,d-(d-b)*.28,number):
        luminaire(add,x,v,width,head,beams)
    if row["kind"] in {"graduate","meeting"}:
        # The door's side partition gives a continuous solid support for the
        # writing board without obscuring the exterior glazing.
        mid_v=(b+d)*.5+.29*row["side"]
        anchor=(a+.067,1) if c>18.3 else (c-.067,-1)
        clip=Plane((anchor[0],0),(0,1),(anchor[1],0))
        card=box(mid_v-.72,z+1.33,mid_v+.72,z+2.17)
        add("wood",clip.extrude(card.difference(card.buffer(-.055,join_style=2)),.002,.049))
        add("paper",clip.extrude(card.buffer(-.054,join_style=2),.013,.043))
        for t in ((z+1.63,z+1.79,z+1.97) if row["kind"]=="graduate" else ()):
            add("book_2",clip.block(mid_v-.42,t,mid_v+.38,t+.021,.045,.054))
        if row["kind"]=="meeting":
            add("metal",clip.block(mid_v-.59,z+1.32,mid_v+.59,z+1.354,.020,.102))


def rooms(g):
    out={}
    levels=list(Z)
    for i,k in enumerate(levels):
        z=Z[k]
        r,ends=layout(k)
        out[k]=r
        xlim,vlim=ends
        head=27.51 if k=="L4" else Z[levels[i+1]]-.219
        walls=comp(g,k.lower()+"-partition-shell","等高真实内墙、门洞及木收口","wall",k)
        lamps=comp(g,k.lower()+"-corridor-fluorescents","通廊线灯、灯座及水平接边","fixture",k)
        leaves=comp(g,k.lower()+"-open-program-doors","楼层房门可编辑开启扇与合页","door",k)
        beams=np.arange(-xlim+.69,xlim-.48,2.54) if k=="L4" else ()
        for x in np.arange(-xlim+1.27,xlim-1.05,2.77):
            luminaire(lamps,x,0,1.106,head,beams)
        if k=="L4":
            lid=comp(g,"l4-overhead-ceiling","四层顶板、梁档与屋架服务带","ceiling","L4")
            lid("plaster",prism(TOP_BODY.buffer(-.105),head,head+.073))
            for u in beams:
                lid("wood_light",cube(u-.062,-vlim,u+.062,vlim,head-.102,head+.029))
        for side in (-1,1):
            a=[row for row in r if row["side"]==side]
            entries=[(row["door_x"]+xlim,1.52 if row["kind"].startswith("foyer") else 1.093,2.145) for row in a]
            if side<0:
                entries.extend((p+xlim,2.83,2.18) for p in STAIR_CENTRES)
            wall(walls,(-xlim,side*CORRIDOR),(xlim,side*CORRIDOR),z,head,entries)
            edges={x for row in a for x in (row["bounds"][0],row["bounds"][2])}
            for x in sorted(edges):
                if abs(x)<xlim-.019:
                    wall(walls,(x,side*(CORRIDOR+.069)),(x,side*vlim),z,head)
            for row in a:
                u=row["door_x"]
                if row["kind"].startswith("foyer"):
                    continue
                y0,y1=sorted((side*(CORRIDOR+.16),side*(CORRIDOR+.94)))
                hinge=u+.499
                leaves("wood",eased(hinge-.029,y0,hinge+.030,y1,z+.025,z+2.079,.01))
                for s in (1,-1):
                    y=side*(CORRIDOR+.76)
                    loc=hinge+s*.031
                    leaves("metal",rod([(loc,y,z+1.037),(loc+s*.033,y+.077,z+1.037)],.012,12))
        if k in ("L1","L2","L3"):
            for s in (-1,1):
                # Existing outer corridor wall joints are real cavity edges, not decals.
                q=Plane((s*xlim,0),(0,s),(-s,0))
                for y in (CORRIDOR+.051,-CORRIDOR-.067):
                    lamps("stone",q.block(y-.078,z+.027,y+.078,z+2.07,-.023,.054))
        for row in r:
            id=row["id"]
            use=row["kind"]
            key=id+"-fixture"
            text=next((v for k0,v in (("graduate","组合办公桌、电脑、键盘和活动椅"),
                                       ("foyer_w","门厅的接待桌、公告框与等候座"),
                                       ("foyer_e","门厅的接待桌、公告框与等候座")) if k0==use),
                      "台椅、柜体与室内功能陈设")
            add=comp(g,key,row["name"]+"｜"+text,"equipment" if use in ("optics","prep") else "furniture",k,room=id)
            if use=="graduate":
                graduate(add,row,z)
            elif use.startswith("foyer"):
                foyer(add,row,z)
            elif use=="office":
                office_plus(add,row,z)
            else:
                room_furniture(add,row,z)
            ceiling_items(add,row,z,head,beams)
            g.room(id,k,row["name"],"reception" if use.startswith("foyer") else use,"inferred",[key])
        g.room(k+"-connection",k,k+"公共通廊与两端楼梯","circulation","inferred")
    return out


def stair_side(add,x,v0,v1,z0,z1,steps):
    sk=Plane((0,0),(0,-1),(1,0))
    dr=(v1-v0)/steps
    d=1 if dr>0 else -1
    outline=[(v0,z0-.234)]
    pts=[]
    for i in range(steps):
        a=v0+dr*i
        b=a+dr
        h=z0+(z1-z0)*(i+1)/steps
        outline.extend(((a,h-.035),(a-d*.013,h-.019),(a+d*.006,h),(b,h)))
        pts.append((x,-(a+b)*.5,h))
    outline.extend(((v1,z1-.231),(v0,z0-.234)))
    add("stone",sk.extrude(Polygon(outline),x-.703,x+.703))
    return pts


def railing(add,x,v0,v1,z0,z1):
    for w in np.linspace(.051,.948,8):
        v=v0+(v1-v0)*w
        z=z0+(z1-z0)*w+.085
        add("metal",rod([(x,-v,z),(x,-v,z+.837)],.013,12),True)
    add("wood",rod([(x,-v0,z0+.923),(x,-v1,z1+.923)],.027,13),True)


def staircases(g):
    ts={}
    for x in STAIR_CENTRES:
        tag="west" if x<0 else "east"
        for low,high in zip(Z,list(Z)[1:]):
            z,Z1=Z[low],Z[high]
            mid=(z+Z1)*.5
            n=9 if Z1-z>2.89 else 8
            add=comp(g,f"{tag}-flight-{low.lower()}","实体双跑、踏面口及平台","stair",low,
                     ("JH-01","JH-02","JH-06"),walk="support",group="Stair")
            u,v=x-.735,x+.735
            plus=stair_side(add,u,D0,TURN,z,mid,n)
            minus=stair_side(add,v,TURN,D0,mid,Z1,n)
            add("stone",cube(x-HALF,-D1,x+HALF,-TURN,mid-.225,mid))
            rail=comp(g,f"{tag}-handrails-{low.lower()}","楼层双扶手和转角护栏","railing",low,
                      ("JH-02","JH-06"),group="Stair")
            railing(rail,u+.643,D0+.042,TURN-.093,z,mid)
            railing(rail,v-.643,TURN-.102,D0+.052,mid,Z1)
            shelf=TURN+.981
            for m in (x-1.404,x+1.401):
                railing(rail,m,TURN+.062,shelf,mid,mid)
            rail("metal",rod([(x-1.402,-shelf,mid+.932),(x+1.404,-shelf,mid+.932)],.031,14),True)
            ts[(tag,high)]=[(u,-1.44,z),*plus,(u,-TURN-.452,mid),(v,-TURN-.452,mid),
                            *minus,(v,-1.435,Z1)]
    return ts


def routes(g,entries,stairs,area):
    R=[]
    def add(id,level,positions,shoulder=.16):
        R.append({"id":id,"level":level,"points":[g.out(*p) for p in positions],"clearance_m":shoulder})
    for key,tr in entries.items():
        x=tr[-1][0]
        cx=STAIR_CENTRES[0] if x<0 else STAIR_CENTRES[1]
        add(key+"-from-north-road-over-the-threshold-to-stair","L1",
            [*tr,(x,4.12,L1),(x,2.3,L1),(x,0.,L1),(cx-.735,0.,L1),(cx-.735,-1.40,L1)],.19)
    for (key,f),pts in stairs.items():
        a,b=pts[0],pts[-1]
        add(key+"-complete-flight-to-"+f,f,[(a[0],0,a[2]),*pts,(b[0],0,b[2])],.15)
    for k,rows in area.items():
        z=Z[k]
        add(k+"-common-corridor",k,[(-18.02,0,z),(-10.5,0,z),(0,0,z),(10.5,0,z),(18.02,0,z)],.21)
        for r in rows:
            x=r["door_x"]
            side=r["side"]
            add(r["id"]+"-door",k,[(x,0,z),(x,side*.92,z),(x,side*1.147,z),(x,side*1.69,z)],.14)
    return R
