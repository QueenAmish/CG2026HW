"""Build the 550 display geometry, vertical circulation and localized grade."""
import gzip,json,sys
from math import ceil,cos,pi,sin
from pathlib import Path

import bpy
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from decks_267 import plates,surface_tree,section_height
from facade_550 import build_elevations,emit
from interior_550 import fitout
from metric_geometry import Builder,Face,MeshBuffer,Port,basic_rails,materials
from plan_550 import CAP,ENTRY,FLOORS,L,ROOMS,STAIRS,TRANSFORM,W,WEST_DOOR,label,world


def partitions(b,n,used,rect,door,key):
    x,X,y,Y=rect
    z=FLOORS[n]
    ceiling=FLOORS.get(n+1,CAP)-.214
    ring=[(x,y),(X,y),(X,Y),(x,Y)]
    for i,(a,c) in enumerate(zip(ring,ring[1:]+ring[:1])):
        if a[1]<.4 and c[1]<.4 or a[1]>14.50 and c[1]>14.50 or a[0]>58.86 and c[0]>58.86:
            continue
        unique=tuple(sorted((a,c)))
        if unique in used:
            continue
        used.add(unique)
        f=Face(a,c)
        origin=(door[0]-a[0],door[1]-a[1])
        s=origin[0]*f.u[0]+origin[1]*f.u[1]
        matches=abs(origin[0]*f.n[0]+origin[1]*f.n[1])<1e-5 and 0<s<f.length
        port=Port(s-.68,s+.68,z,z+2.18) if matches else None
        output=f.wall(z,ceiling,.125,[port] if port else [])
        emit(b,f"{key}-partition-{i}",f"550 brick service partition {key}",output,"wall",n=n,walk="obstacle")
        door_geo=MeshBuffer()
        for u,v in ([(0,f.length)] if not port else [(0,port.left),(port.right,f.length)]):
            f.band(door_geo,u,v,z+.016,z+.122,-.031,.019,"wood_panel")
        if port:
            p=port
            for l,r in [(p.left-.037,p.left+.078),(p.right-.078,p.right+.037)]:
                f.band(door_geo,l,r,z,z+2.219,-.037,.177,"steel_frame")
            f.band(door_geo,p.left-.039,p.right+.039,z+2.111,z+2.223,-.039,.179,"steel_frame")
            def basis(x,y,d): return f.p(p.left+.09+x*.186+d*.983,y,.135+x*.983-d*.186)
            w=p.right-p.left-.18
            for u,v,l,h in [(0,.092,.03,2.092),(w-.092,w,.018,2.091),(.092,w-.092,.017,.177),(.09,w-.092,1.962,2.09)]:
                door_geo.prism([(u,z+l),(v,z+l),(v,z+h),(u,z+h)],-.034,.034,"wood_frame",matrix=basis,flip=True)
            door_geo.prism([(.094,z+.179),(w-.092,z+.179),(w-.092,z+1.957),(.094,z+1.957)],-.023,.025,"wood_panel",matrix=basis,flip=True)
            door_geo.prism([(.28,z+1.22),(w-.29,z+1.22),(w-.29,z+1.792),(.28,z+1.792)],-.025,.025,"glass_light",matrix=basis,flip=True)
            door_geo.tube([basis(w-.141,z+1.025,-.06),basis(w-.141,z+1.179,-.06)],.016,"metal",13)
        emit(b,f"{key}-trim-{i}",f"550 interior skirting or open door {key}",door_geo,"door" if port else "moulding",n=n,walk="obstacle")


def supply_routes(b,n):
    line=FLOORS[n]
    register=lambda name,pts:b.path(f"550-L{n}-{name}",label(n),[(x,y,line) for x,y in pts],.153)
    if n==2:
        register("passage-between-both-stairs",[(6.033,12.81),(6.033,8.41),(13.50,8.41),(13.50,10.30),(48.032,10.30),(48.032,12.81)])
        register("east-stair-to-east-meeting",[(48.032,12.81),(48.032,7.88),(51.41,7.88)])
    else:
        register("full-corridor",[(1.19,7.64),(6.033,7.64),(13.86,7.64),(29.25,7.64),(48.032,7.64),(57.84,7.64)])
        for x in (6.033,48.032):
            register(f"stair-link-{x:.2f}",[(x,7.64),(x,10.05),(x,12.81)])
    for room,name,kind,rect,door in ROOMS[n]:
        a,c,l,r=rect
        x,y=door
        if n==2 and room in {"204","219"}:
            points=[(x,y+.413),(x,y-.256)]
        elif n==2:
            points=[(x,10.30),(x,y+(.31 if y>10.3 else -.29))]
        else:
            points=[(x,7.64),(x,y+(.30 if y>7.64 else -.27))]
        register(room,points)


def interior(b,n):
    used=set()
    for k,name,kind,rect,door in ROOMS[n]:
        key=f"550-L{n}-{k}"
        source="550-lecture" if kind=="hall" else "550-open" if kind in ("vacuum","gallery") else "550-platform" if kind=="lab" else "550-design"
        b.room(key,label(n),name,kind,rect,"documented_use_approximate_location" if kind in ("hall","vacuum") else "inferred")
        partitions(b,n,used,rect,door,key[4:])
        fitout(b,n,key,kind,rect,source)
    supply_routes(b,n)
    q=MeshBuffer()
    z=FLOORS.get(n+1,CAP)-.215
    for i in range(18):
        x=1.63+i*3.17
        y=7.63 if n!=2 or x<13.5 or x>48.05 else 10.29
        q.box(x-.49,x+.49,y-.107,y+.107,z-.076,z-.015,"equipment")
        q.box(x-.463,x+.474,y-.084,y+.084,z-.094,z-.065,"light")
    emit(b,f"lights-{n}",f"550 independent shared passage lights L{n}",q,"lighting",n=n)

def stair(b,name,geom,n):
    left,right,lo_y,hi_y,x1,x2,y1,y2=geom
    z,t=FLOORS[n],FLOORS[n+1]
    middle=(z+t)/2
    half=.617
    count=ceil((t-z)/.351)
    q,guards=MeshBuffer(),MeshBuffer()
    start=left-.318
    route=[(start,y1,z)]
    for i,(start_x,end_x,low,hi,y) in enumerate([(x1,x2,z,middle,y1),(x2,x1,middle,t,y2)]):
        dx=(end_x-start_x)/count
        for step in range(count):
            a=start_x+step*dx
            c=a+dx
            h=low+(hi-low)*(step+1)/count
            q.box(min(a,c),max(a,c),y-half,y+half,h-.20,h,"stone_light")
            q.box(a-.022,a+.010,y-half,y+half,h-.032,h-.011,"stone_dark")
            route.append(((a+c)/2,y,h))
        q.prism([(start_x,low-.067),(end_x,hi-.090),(end_x,hi-.252),(start_x,low-.239)],y-half+.02,y+half-.023,
                "stone",matrix=lambda x,h,d:(x,d,h),flip=True)
        for v in (y-half+.028,y+half-.028):
            for k in range(16):
                a=k/15
                x=start_x+(end_x-start_x)*a
                h=low+(hi-low)*a
                guards.tube([(x,v,h+.052),(x,v,h+.98)],.015,"metal",10)
            guards.tube([(start_x,v,low+.98),(end_x,v,hi+.98)],.034,"wood_frame",14)
        if i==0:
            landing=x2+(right-x2)*.47
            q.box(x2-.01,right+.016,y1-half,y2+half,middle-.223,middle,"stone")
            route.extend([(landing,y1,middle),(landing,y2,middle)])
    q.box(left-.13,x1+.016,y1-half,y1+half,z-.196,z,"stone")
    q.box(left-.13,x1+.016,y2-half,y2+half,t-.196,t,"stone")
    basic_rails(guards,(right-.062,y1-half),(right-.062,y2+half),middle,.985,.142)
    basic_rails(guards,(x2+.047,y1+half),(x2+.047,y2-half),middle,.985,.142)
    route.append((start,y2,t))
    emit(b,f"{name}-stair-{n}",f"550 {name} continuous staircase {n}–{n+1} with bearing landing",q,"stair",n=n,walk="support")
    emit(b,f"{name}-step-guard-{n}",f"550 {name} railing with actual tread support",guards,"railing",n=n,walk="obstacle")
    b.path(f"550 {name} whole stairs from L{n} to L{n+1}",label(n+1),route,.161)


def roof(b):
    q,tiles,soffit=MeshBuffer(),MeshBuffer(),MeshBuffer()
    edge=[(-.254,-.64), (L+.246,-.64),(L+.246,W+.64),(-.254,W+.64)]
    ent=[(.846,2.55),(L-.826,2.55),(L-.826,W-2.34),(.846,W-2.34)]
    zn=33.331
    zs=32.436
    q.box(ent[0][0],ent[1][0],ent[0][1],ent[2][1],CAP-.024,zn,"roof")
    for i,(a,c) in enumerate(zip(edge,edge[1:]+edge[:1])):
        p,r=ent[i],ent[(i+1)%4]
        d=(((c[0]-a[0])**2+(c[1]-a[1])**2)**.5)
        def station(s,t):
            xx=(a[0]*(1-s)+c[0]*s)*(1-t)+(p[0]*(1-s)+r[0]*s)*t
            yy=(a[1]*(1-s)+c[1]*s)*(1-t)+(p[1]*(1-s)+r[1]*s)*t
            zz=zs+(zn-zs)*t**1.23+.033*abs(2*s-1)**5*(1-t)
            return xx,yy,zz
        n,steps=max(2,ceil(d/.67)),9
        vs=[station(j/n,k/steps) for k in range(steps+1) for j in range(n+1)]
        polygons=[(k*(n+1)+j,k*(n+1)+j+1,(k+1)*(n+1)+j+1,(k+1)*(n+1)+j) for k in range(steps) for j in range(n)]
        count=len(vs)
        perimeter=list(range(n+1))+[k*(n+1)+n for k in range(1,steps+1)]+[steps*(n+1)+j for j in range(n-1,-1,-1)]+[k*(n+1) for k in range(steps-1,0,-1)]
        shell=polygons+[tuple(a+count for a in reversed(f)) for f in polygons]
        shell.extend((i,j,j+count,i+count) for i,j in zip(perimeter,perimeter[1:]+perimeter[:1]))
        q.add(vs+[(x,y,z-.104) for x,y,z in vs],shell,"roof")
        for j in range(ceil(d/.262)):
            fraction=(j+.5)/ceil(d/.262)
            v=[(x,y,z+.027) for x,y,z in [station(fraction,k/14) for k in range(15)]]
            tiles.tube(v,.049,"tile",10)
            x,y,z=v[0]
            X,Y,_=station(fraction,.041)
            dd=((x-X)**2+(y-Y)**2)**.5
            tiles.tube([(x,y,z),(x+(x-X)*.083/dd,y+(y-Y)*.083/dd,z-.004)],.052,"ridge",14)
        x,y,_=station(.5,0)
        X,Y,_=station(.5,.10)
        mag=((X-x)**2+(Y-y)**2)**.5
        un=((X-x)/mag,(Y-y)/mag)
        for offset,z,radius,k in [(.018,zs-.066,.061,"stone_dark"),(.112,zs-.149,.049,"wood_frame"),
                              (.186,zs-.201,.043,"stone")]:
            points=[(a[0]+(c[0]-a[0])*f+offset*un[0],a[1]+(c[1]-a[1])*f+offset*un[1],z) for f in (0,1.)]
            soffit.tube(points,radius,k,16)
        for j in range(ceil(d/.56)):
            x,y,z=station((j+.5)/ceil(d/.56),0)
            soffit.tube([(x+.078*un[0],y+.078*un[1],z-.161),(x+.72*un[0],y+.72*un[1],CAP-.099)],.035,"wood_frame",12)
        f=Face(p,r)
        f.band(soffit,0,f.length,zn-.015,zn+.37,-.094,.09,"stone")
        f.band(soffit,0,f.length,zn+.371,zn+.436,-.137,.145,"ridge")
    emit(b,"roof-slab-and-aprons","550 partially level roof with separate tapering tiled eave perimeter",q,"roof","550-ortho",status="photo_estimated")
    emit(b,"roof-tile-courses","550 glazed barrel surfaces and drip ends",tiles,"roof_tile","550-her",status="photo_estimated")
    emit(b,"roof-return-and-underedge","550 eave boards, returns, rafters and upper coping",soffit,"roof_detail","550-her",status="photo_estimated")
    q=MeshBuffer()
    for i,x in enumerate((7.33,14.48,23.40,29.06,34.25,41.33,47.87,54.92)):
        y=(W*.54 if i%2 else W*.42)
        q.box(x-.39,x+.407,y-.35,y+.38,zn-.011,zn+.442,"equipment")
        q.box(x-.484,x+.485,y-.428,y+.426,zn+.422,zn+.503,"stone_light")
        if i in (0,4,5,6):
            q.lathe(x+.1,y+.17,[(zn+.50,.142),(zn+.67,.121),(zn+.69,.192),(zn+.754,.185)],"metal",20)
    emit(b,"roof-equipment","550 service vents arranged from roof reference",q,"roof_equipment","550-ortho",status="photo_estimated")


def ground_contacts(b,packet):
    z=FLOORS[1]
    g=packet["grade"]
    q=MeshBuffer()
    q.add(g["verts"],g["faces"],"site",True)
    emit(b,"grade","550 bounded transition to frozen display terrain",q,"site","550-terrain",walk="support")
    tree=surface_tree(g["verts"],g["faces"])
    raw=json.load(gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf8"))
    frozen=surface_tree(raw["vertices"],raw["faces"])
    def H(x,y):
        value=section_height(tree,x,y)
        return section_height(frozen,*world(x,y,0)[:2]) if value is None else value
    q=MeshBuffer()
    tests=[]
    ring=packet["ring"]
    for i,(a,c) in enumerate(zip(ring,ring[1:]+ring[:1])):
        f=Face(a,c)
        for j in range(ceil(f.length/.443)):
            s=f.length*j/ceil(f.length/.443)
            t=f.length*(j+1)/ceil(f.length/.443)
            h=min(z+.011,H(*f.p(s,0,-.09)[:2])-.056)
            k=min(z+.011,H(*f.p(t,0,-.09)[:2])-.056)
            for p in range(3):
                aa,bb=.333*p,.333*(p+1)
                f.prism(q,[(s,h+(z-h)*aa),(t,k+(z-k)*aa),(t,k+(z-k)*bb),(s,h+(z-h)*bb)],-.108,-.022,"stone" if j%4 else "stone_light")
            f.prism(q,[(s,h-.037),(t,k-.037),(t,z+.019),(s,z+.019)],-.026,.163,"stone")
        for fraction in (.21,.49,.78):
            a,c,_=f.p(f.length*fraction,0,-.21)
            tests.append((a,c,H(a,c)))
    emit(b,"plinth-stone-joints","550 coursed stone wall footing with sloping grade joint",q,"foundation","550-her",status="photo_estimated")
    q=MeshBuffer()
    out=-1.86
    h=H(ENTRY,out-.036)+.014
    width=2.095
    tread_n=max(2,ceil(max(0.08,z-h)/.169))
    if tread_n>4 or h>z-.051:
        raise ValueError(f"Unsupported entrance approach rise: {z-h}")
    limits=[out+(j*(.075-out)/tread_n) for j in range(tread_n+1)]
    station=[]
    for j,(a,c) in enumerate(zip(limits,limits[1:])):
        k=h+(z-h)*(j+1)/tread_n
        for x,X in [(ENTRY-width,ENTRY-.445),(ENTRY+.445,ENTRY+width)]:
            q.box(x,X,a,c,h-.151,k,"stone_light")
            q.box(x,X,a+.004,a+.040,k-.041,k-.009,"stone")
        st=(a+c)*.5
        station.append((ENTRY,st,h+(z-h)*(st-out)/(limits[-1]-out)))
    q.prism([(out,h-.149),(limits[-1],h-.149),(limits[-1],z),(out,h)],ENTRY-.445,ENTRY+.445,"stone",
            matrix=lambda y,h,x:(x,y,h),flip=False)
    emit(b,"stairs-main","550 glass lobby two-part steps and granite sill",q,"stair","550-her",1,"photo_estimated","support")
    p=MeshBuffer()
    for j in range(59):
        y=-9.90+(out+9.90)*j/59
        Y=-9.90+(out+9.90)*(j+1)/59
        for i in range(15):
            x=ENTRY-1.45+i*.193
            X=x+.193
            vertices=[(a,c,H(a,c)+.011) for a,c in [(x,y),(X,y),(X,Y),(x,Y)]]
            p.add(vertices,[(0,1,2,3)],"walk")
    emit(b,"source-path","550 south entry approach to campus path",p,"site_path","550-terrain",1,walk="support")
    lead=[(ENTRY,y,H(ENTRY,y)+.011) for y in (-9.71,-8.63,-7.35,-6.13,-4.71,-3.13,out-.065)]
    b.path("550 south main path to building and corridor","L1",lead+station+[(ENTRY,1.04,z),(ENTRY,3.01,z),(ENTRY,5.70,z),(ENTRY,7.64,z)],.23)
    tests+=lead[:1]+station
    q=MeshBuffer()
    west_base=H(-1.18,WEST_DOOR)
    q.box(-1.12,.173,WEST_DOOR-.805,WEST_DOOR+.805,min(west_base,z)-.248,z,"stone")
    q.box(-1.413,-1.119,WEST_DOOR-.855,WEST_DOOR+.855,min(west_base,z)-.235,(west_base+z)*.5,"stone_light")
    emit(b,"west-secondary-entry","550 recessed west secondary sill and two offsets",q,"stair","550-her",1,"photo_estimated","support")
    tests.extend([(-1.221,WEST_DOOR,(west_base+z)*.5),(-.632,WEST_DOOR,z)])
    q=MeshBuffer()
    q.box(ENTRY-2.161,ENTRY+2.161,-.993,.16,z+2.88,z+3.068,"stone_dark")
    q.box(ENTRY-2.241,ENTRY+2.251,-1.013,.06,z+3.059,z+3.213,"stone")
    for x in (ENTRY-1.99,ENTRY+1.99):
        q.box(x-.138,x+.138,-.789,.07,z+2.768,z+2.937,"wood_frame")
        q.prism([(x-.139,z+2.675),(x+.139,z+2.675),(x+.139,z+2.808),(x-.139,z+2.808)],-.421,.035,"wood_panel",matrix=lambda x,h,d:(x,d,h))
    q.box(-.74,.096,WEST_DOOR-.974,WEST_DOOR+.975,z+2.516,z+2.684,"stone_dark")
    for y in (WEST_DOOR-.74,WEST_DOOR+.74):
        q.tube([(-.49,y,z+2.565),(-.034,y,z+2.33)],.047,"wood_frame",13)
    emit(b,"both-entry-canopies","550 south stone hood and west door cap with bearing ends",q,"canopy","550-her",1,"photo_estimated")
    cut=fill=0.
    offsets=[a[2]-b for a,b in zip(g["verts"],g["reference"])]
    for ids in g["faces"]:
        a,c,e=[g["verts"][k] for k in ids]
        area=abs((c[0]-a[0])*(e[1]-a[1])-(c[1]-a[1])*(e[0]-a[0]))/2
        delta=sum(offsets[j] for j in ids)/3
        cut-=area*min(0.,delta)
        fill+=area*max(0.,delta)
    return [{"id":f"550-ground-{j+1:02d}","xyz":b.xyz(v)} for j,v in enumerate(tests)],dict(
        cut_approx_m3=cut,fill_approx_m3=fill,max_display_cut_m=-min(offsets),max_display_fill_m=max(offsets))


def main():
    campus=json.loads((ROOT/"campus_input.json").read_text(encoding="utf8"))
    packet=json.load(gzip.open(ROOT/"construction_550.json.gz","rt",encoding="utf8"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name="550 | 旧化学北楼"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.0
    scene.world=bpy.data.worlds.new("Neutral 550")
    mats=materials("550")
    for key,color in {"wood_frame":(.404,.405,.391),"wood_panel":(.724,.714,.674),"ceramic_trim":(.402,.434,.406),
                  "steel_frame":(.366,.38,.373),"work_surface":(.768,.764,.739),"porcelain":(.908,.912,.88),
                  "glass_dark":(.21,.231,.229),"rubber":(.24,.24,.238),"drainpipe":(.674,.667,.632)}.items():
        mat=bpy.data.materials.new(key)
        mat.diffuse_color=(*color,1)
        mats[key]=mat
    b=Builder(scene,campus,{"transformation":TRANSFORM},mats)
    for n,z in FLOORS.items():
        q=MeshBuffer()
        plates(q,packet["ground" if n==1 else "upper"],z,z-.214,"floor")
        emit(b,f"slab-{n}",f"550 solid level plate {n}",q,"floor","550-her",n,"inferred","both")
        b.control(f"550-slab-{n}",n-1)
        b.records["levels"].append(dict(id=label(n),floor_z_m=z,state="inferred",reference="550-her"))
        if n>1:
            q=MeshBuffer()
            for left,right,low,high,*_ in STAIRS.values():
                for a,c in [((left,low+.03),(right-.04,low+.03)),((right-.04,low+.03),(right-.04,high-.04)),
                            ((left,high-.04),(right-.04,high-.04)),((left,10.73),(left,12.11))]:
                    basic_rails(q,a,c,z,.995,.15)
                if n==max(FLOORS): basic_rails(q,(left,low+.03),(left,10.73),z,.995,.15)
            emit(b,f"well-guards-{n}",f"550 floor slab guardrails L{n}",q,"railing",n=n,walk="obstacle")
        interior(b,n)
        if n<max(FLOORS):
            for key,geom in STAIRS.items(): stair(b,key,geom,n)
    q=MeshBuffer()
    plates(q,packet["roof"],CAP+.012,CAP-.217,"plaster")
    emit(b,"top-ceiling","550 enclosure ceiling and roof bearing plate",q,"ceiling","550-ortho",4,walk="both")
    build_elevations(b,packet["ring"])
    site,grade=ground_contacts(b,packet)
    roof(b)
    b.control("550-south-wall-1",2)
    from render_550 import configure
    configure(scene)
    rec={k:campus[k] for k in ("part_id","entity_id","geometry_revision","coordinates","true_height_m","true_base_H_m")}
    rec.update(b.records,display_name="550 栋旧化学北楼",aliases=["南校园建筑 007","西北区550栋","化学系楼","550 栋省重室"],
      model_epoch="2026 public research use referenced",collection="Campus_Model",scene=scene.name,
      display_revision="SYSU550-R01",grade=grade,site_contacts=site,
      frozen_outline=campus["frozen_plan"],transform=TRANSFORM,level_count_state="documented_four")
    (ROOT/"model.json").write_text(json.dumps(rec,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)

if __name__=="__main__": main()
