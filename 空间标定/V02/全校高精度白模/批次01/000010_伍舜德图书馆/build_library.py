"""伍舜德图书馆白模。世界坐标、外面、地面和几何交付入口。"""

import gzip
import json
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import transform, unary_union


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[2]
sys.path.insert(0, str(V02/"格兰堂高精度白模"))
sys.path.insert(0, str(V02/"M2-B3-B1"))
from model_mesh import cuboid, eased_box, elliptical_arch, loft, prism, ring_segment, tube
from terrain_surface import HeightField, mesh_on_ground, projected_mesh_area


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2)+"\n", encoding="utf-8")


class Library:
    def __init__(self, campus, terrain):
        self.campus = campus
        a,b,d,c = [np.asarray(campus["frozen_plan"]["coordinates"][0][i]) for i in (1,2,0,4)]
        self.width, self.depth = np.linalg.norm(b-a), np.linalg.norm(d-a)
        self.origin = a
        self.east = (b-a)/self.width
        self.north = np.array([-self.east[1], self.east[0]])
        local = np.asarray(terrain["vertices"])
        xx,yy = self.to_local(local[:,0],local[:,1])
        self.field=HeightField(np.column_stack((xx,yy,local[:,2])),[],terrain["faces"],{})
        self.entry_y=self.depth*.50
        self.step_outer_x=self.width+3.91
        self.entry_grade=self.field.z_mapping((self.step_outer_x,self.entry_y))[0]
        self.f1=self.entry_grade+1.53
        self.story_z=[self.f1 + dz for dz in (-3.12,0,3.40,6.59,9.78,13.01)]
        self.top=self.f1+16.23
        self.story_ids=("B1","L1","L2","L3","L4","L5")
        self.geometry={}
        self.paths=[]
        self.contact=[]
        self.rooms=[]
        self.cameras=[]
        self.controls=[]
        self.sign={}

    def to_local(self,x,y):
        dx,dy=x-self.origin[0],y-self.origin[1]
        return (dx*self.east[0]+dy*self.east[1],dx*self.north[0]+dy*self.north[1])

    def world(self,x,y,z):
        return [float(self.origin[0]+x*self.east[0]+y*self.north[0]),
                float(self.origin[1]+x*self.east[1]+y*self.north[1]),float(z)]

    def component(self,label,role,ids,state="inferred",group="Facade",walk=None,room=None):
        def add(mat, part, smooth=False):
            key=label+"/"+mat
            out=self.geometry.setdefault(key,{"id":key,"role":role,"source_ids":list(ids),"state":state,"group":group,
                                             "walk":walk,"room":room,"mat":mat,"vertices":[],"faces":[],"smooth":smooth})
            off=len(out["vertices"])
            out["vertices"].extend(self.world(*pt) for pt in part["vertices"])
            out["faces"].extend([off+i for i in face] for face in part["faces"])
        return add

    def camera(self, name, position, target, scale=None, cut=None):
        self.cameras.append({"name":name,"position":self.world(*position),"target":self.world(*target),"scale":scale,"cut_level":cut})


def pane(add, opening, plane, loc, sign, columns, floors, door=False):
    inside=opening.buffer(-.068,quad_segs=8)
    x0,z0,x1,z1=opening.bounds
    add("frame",prism(opening.difference(inside),-.027,.049,plane,loc,sign))
    if door:
        # Leave a clear full-height entrance within the center frame.
        inside=inside.difference(box((x0+x1)/2-1.26,z0-.05,(x0+x1)/2+1.26,z0+2.57))
    if not inside.is_empty:
        add("glass",prism(inside,-.022,-.009,plane,loc,sign))
    divisions=[box(x-.023,z0,x+.023,z1) for x in np.linspace(x0,x1,columns+2)[1:-1]]
    divisions.extend(box(x0,z-.023,x1,z+.023) for z in floors if z0+.03<z<z1-.03)
    bars=unary_union(divisions).intersection(inside)
    if bars.area>1e-8:
        add("frame",prism(bars,-.005,.058,plane,loc,sign))
    trim=box(x0-.093,z0-.086,x1+.093,z0+.027)
    add("trim",prism(trim,-.124,.111,plane,loc,sign))


def scored_elevation(add, profile, location, axis, sign, spacing=.215):
    x,z0,high,z1=profile.bounds
    strips=[]
    for i in range(math.ceil((z1-z0)/spacing)):
        z=z0+i*spacing
        segment=profile.intersection(box(x,z,high,z+.009))
        if segment.area>1e-7:
            strips.append(segment)
    if strips:
        add("shadow",prism(unary_union(strips),.002,.006,axis,location,sign))


def east_face(b):
    w,d=b.width,b.depth
    z0=b.story_z[0]-.34
    first=b.f1
    zt=b.top
    cast=b.component("east/stone_shell","wall",("WU-02","WU-03"),"photo_estimated",walk="obstacle")
    glaze=b.component("east/rebated_frames","window",("WU-02",),"photo_estimated",walk="obstacle")
    trim=b.component("east/trim_and_entablature","trim",("WU-02",),"photo_estimated")
    door=b.component("east/three_portals","door",("WU-02",),"photo_estimated",walk="obstacle")
    yc=d*.5
    upper=[elliptical_arch(yc+(i-2)*6.26,1.61,first+3.56,zt-1.68,.90,count=64) for i in range(5)]
    entries=[box(yc+i*4.93-2.16,first-.018,yc+i*4.93+2.16,first+2.87) for i in (-1,0,1)]
    sides=[box(y-.73,first+.89,y+.73,first+2.65) for y in [3.46,5.29,7.12,9.03,d-9.03,d-7.12,d-5.29,d-3.46]]
    lower=[]
    for y in (5.5,10.5,35.1,40.1):
        bottom=max(z0+1.18,b.field.z_mapping((w+.03,y))[0]+.19)
        if bottom<first-.62:
            lower.append(box(y-.7,bottom,y+.7,first-.37))
    surface=box(0,z0,d,zt).difference(unary_union(upper+entries+sides+lower))
    cast("stucco",prism(surface,-.425,0,"yz",w,1))
    scored_elevation(trim,surface,w,"yz",1)
    for i,opening in enumerate(upper):
        pane(glaze,opening,"yz",w-.185,1,2,np.arange(first+3.72,zt-.62,1.39))
        rim=ring_segment(yc+(i-2)*6.26,zt-1.68,1.61,.90,.095,0,math.pi,steps=51)
        trim("trim",prism(rim,-.053,.074,"yz",w,1))
        for y in (opening.bounds[0]-.07,opening.bounds[2]):
            trim("trim",prism(box(y,opening.bounds[1]-.04,y+.069,zt-1.68),-.027,.059,"yz",w,1))
    for i,entry in enumerate(entries):
        pane(door,entry,"yz",w-.08,1,3,[first+2.21],door=i==1)
    for opening in sides+lower:
        pane(glaze,opening,"yz",w-.139,1,2,[opening.bounds[3]-.39])
    fascia=box(0,first+2.83,d,first+3.69)
    trim("stone",prism(fascia,-.12,.66,"yz",w,1))
    trim("trim",prism(box(.03,first+3.63,d-.03,first+3.71),.12,.74,"yz",w,1))
    # Solid jamb edges around the three pairs leave the opening unobstructed.
    for y in (yc-7.34,yc-2.47,yc+2.47,yc+7.34):
        trim("stone",eased_box(w-.27,y-.196,w+.23,y+.196,first,first+2.91,edge=.018))
    b.sign={"position":b.world(w+.667,yc,first+3.26),"east":b.east.tolist(),"north":b.north.tolist(),"width":13.4}


def other_faces(b):
    w,d=b.width,b.depth
    ext=[("South","xz",0.,-1,w,((3.05,13.5),(14.5,23.55),(24.6,32.7)),("WU-03",)),
         ("North","xz",d,1,w,((2.75,11.17),(12.1,22.3),(23.4,32.6)),("WU-03","WU-05")),
         ("West","yz",0.,-1,d,((2.6,8.46),(10.9,16.7),(19.4,25.5),(28.7,34.5),(37.2,42.4)),("WU-03","WU-12"))]
    for name,axis,loc,sign,width,bays,ids in ext:
        walls=b.component(name+"/wall","wall",ids,"photo_estimated" if name=="South" else "inferred",walk="obstacle")
        sash=b.component(name+"/sash","window",ids,"photo_estimated" if name=="South" else "inferred",walk="obstacle")
        aux=b.component(name+"/construction_lines","trim",ids)
        hits=[]
        for nr,z in enumerate(b.story_z):
            for q0,q1 in bays:
                sill=z+.92
                if nr==0:
                    if name=="South":
                        continue
                    xy=((q0+q1)/2,loc+sign*.10) if axis=="xz" else (loc+sign*.10,(q0+q1)/2)
                    sill=max(sill,b.field.z_mapping(xy)[0]+.33)
                head=z+(2.46 if nr else 2.55)
                if head-sill<.39:
                    continue
                adj=.45 if nr==0 else 0
                hits.append((box(q0+adj,sill,q1-adj,head),nr))
        bound=box(0,b.story_z[0]-.34,width,b.top)
        plane=bound.difference(unary_union([p for p,i in hits]))
        walls("stucco",prism(plane,-.415,0,axis,loc,sign))
        scored_elevation(aux,plane,loc,axis,sign,spacing=.250)
        for p,nr in hits:
            height=p.bounds[3]-p.bounds[1]
            pane(sash,p,axis,loc-sign*.15,sign,round((p.bounds[2]-p.bounds[0])/1.28),[p.bounds[1]+height*.64])
        for z in b.story_z[1:]:
            aux("trim",prism(box(0,z+.12,width,z+.25),-.021,.123,axis,loc,sign))
        for x in (.23,width-.22):
            aux("stone",prism(box(x-.105,b.story_z[0]-.19,x+.109,b.top-.08),-.04,.138,axis,loc,sign))


def roof(b,atrium):
    roof=b.component("roof/parapet_roof_and_box","roof",("WU-03",),"photo_estimated")
    tx,ty,ex,ey=atrium.bounds
    level=b.top
    edge=box(0,0,b.width,b.depth)
    roof("roof",prism(edge.difference(atrium),level-.31,level))
    roof("stone",prism(edge.difference(edge.buffer(-.27)),level-.01,level+.62))
    border=edge.buffer(.059,join_style=2).difference(edge.buffer(-.32,join_style=2))
    roof("trim",prism(border,level+.57,level+.704))
    curb=atrium.buffer(.14,join_style=2).difference(atrium)
    roof("trim",prism(curb,level,level+.24))
    glass=b.component("roof/raised_ridge_skylight","roof",("WU-03",),"photo_estimated")
    center=(tx+ex)/2
    for lo,hi,s in ((tx,center,1),(center,ex,-1)):
        height=lambda x:level+.268+.89*(x-lo)/(hi-lo) if s==1 else level+1.158-.89*(x-lo)/(hi-lo)
        grid=[[ (x,y,height(x)) for x in (lo,hi)] for y in (ty,ey)]
        panels={"vertices":[*grid[0],*grid[1]],"faces":[(0,1,3,2)]}
        glass("glass",panels)
        for y in np.linspace(ty,ey,21):
            glass("frame",tube([(lo,y,height(lo)),(hi,y,height(hi))],.026,10),True)
        for x in np.linspace(lo,hi,5):
            glass("frame",tube([(x,ty,height(x)),(x,ey,height(x))],.023,11),True)
    for y in (ty,ey):
        tri=Polygon([(tx,level+.22),(ex,level+.22),(center,level+1.16)])
        glass("glass",prism(tri,y-.018,y+.017,"xz"))
    equip=b.component("roof/ventilation_and_access_box","equipment",("WU-03",))
    equip("stone",eased_box(1.0,6.4,5.2,13.3,level,level+1.39,.028))
    for dx,dy in ((3.88,15.2),(8.1,19.8),(7.95,35.5),(27.3,36.1),(27.1,8.8)):
        equip("trim",eased_box(dx-.44,dy-.26,dx+.44,dy+.26,level,level+.44,.019))
        for z in np.linspace(level+.12,level+.35,5):
            equip("frame",cuboid(dx-.40,dy-.274,dx+.40,dy-.258,z,z+.012))


def approach(b):
    w,d=b.width,b.depth
    z=b.f1
    yc=b.entry_y
    bottom=min(b.field.z_mapping((b.step_outer_x,yc+t))[0] for t in (-9.7,0,9.7))-.26
    steps=b.component("entry/ten_stair_and_stone_cheeks","stair",("WU-02","WU-12"),"photo_estimated",walk="support")
    main=box(w,yc-9.1,w+.84,yc+9.1)
    steps("stone",prism(main,bottom,z))
    strips=[main]
    walk=[]
    stride=(b.step_outer_x-w-.84)/9
    for i in range(9):
        front=b.step_outer_x-i*stride
        back=front-stride
        top=b.entry_grade+(i+1)*.17
        width=9.48-(i*.033)
        plan=box(back,yc-width,front,yc+width)
        strips.append(plan)
        steps("stone",prism(plan,bottom,top-.028))
        steps("trim",prism(plan,top-.028,top))
        steps("trim",tube([(front-.010,yc-width,top-.012),(front-.010,yc+width,top-.012)],.013,11),True)
        walk.append(((front+back)/2,yc,top))
    for side in (-1,1):
        lo,hi=sorted((yc+side*9.06,yc+side*9.69))
        ring=Polygon([(w-.08,bottom),(b.step_outer_x,bottom),(b.step_outer_x,b.entry_grade+.25),(w+.81,z+.64),(w-.08,z+.64)])
        steps("stone",prism(ring,lo,hi,"xz"))
        cap=Polygon([(w-.08,z+.64),(w+.81,z+.64),(b.step_outer_x,b.entry_grade+.25),
                     (b.step_outer_x,b.entry_grade+.319),(w+.81,z+.725),(w-.08,z+.725)])
        steps("trim",prism(cap,lo-.057,hi+.057,"xz"))
        strips.append(box(w-.082,lo,b.step_outer_x,hi))
    ground=b.component("site/world_display_surface","site",("WU-12",),walk="support")
    frame=box(-11,-11,w+11,d+11)
    exterior=frame.difference(unary_union([box(0,0,w,d),unary_union(strips)]))
    plaza=box(w+.08,yc-10.8,w+8.1,yc+10.8).intersection(exterior)
    perimeter=[]
    for material,shape in (("site",exterior.difference(plaza)),("paving",plaza)):
        if not shape.is_empty:
            surface=mesh_on_ground(b.field,[shape])
            ground(material,surface)
            perimeter.extend(surface["vertices"])
    skirt=b.component("site/context_perimeter_cut","site",("WU-12",),group="ContextSkirt")
    bottom=min(b.story_z[0]-.52,min(p[2] for p in perimeter)-.52)
    x0,y0,x1,y1=frame.bounds
    for i,value,reverse in ((0,x0,True),(0,x1,False),(1,y0,False),(1,y1,True)):
        spans={round(v[1-i],7):v for v in perimeter if abs(v[i]-value)<1e-6}
        top=[spans[k] for k in sorted(spans,reverse=reverse)]
        n=len(top)
        skirt("stone",{"vertices":top+[(x,y,bottom) for x,y,z in top],"faces":[(j,j+n,j+1+n,j+1) for j in range(n-1)]})
    # A stepped stone stem follows the existing terrain around the building envelope.
    plinth=b.component("site/closed_stone_base","site",("WU-12","WU-02"))
    outline=box(-.012,-.012,w+.012,d+.012)
    edge=outline.exterior.segmentize(.39)
    points=list(edge.coords)[:-1]
    bottom_z=min(b.story_z[0]-.6,*(b.field.z_mapping(p)[0]-.14 for p in points))
    outer=[(x,y,max(b.story_z[0]-.15,b.field.z_mapping((x,y))[0]+.036)) for x,y in points]
    inner=[(.20+(w-.4)*x/w,.21+(d-.42)*y/d,z) for x,y,z in outer]
    plinth("stone",loft([[(x,y,bottom_z) for x,y,z in outer],outer,inner,[(x,y,bottom_z) for x,y,z in inner]],closed=False))
    for cid, x,y in (("SW",-.09,.24),("NW",-.10,d-.24),("SE",w+.10,.22),("NE",w+.10,d-.24),("入口阶下",b.step_outer_x+.12,yc)):
        b.contact.append({"id":cid,"xyz":b.world(x,y,b.field.z_mapping((x,y))[0])})
    first=[(x,yc,b.field.z_mapping((x,yc))[0]) for x in (w+8.42,w+6.2,b.step_outer_x+.112)]
    return first+walk+[(w+.69,yc,z),(w+.32,yc,z),(w+.05,yc,z),(w-.12,yc,z),
                       (w-.264,yc,z),(w-.46,yc,z),(w-.64,yc,z),(w-2.7,yc,z)]


def run():
    from layout_library import layout

    campus=load(HERE/"campus_input.json")
    with gzip.open(HERE/"terrain_input.json.gz","rt",encoding="utf-8") as st:
        ground=json.load(st)
    b=Library(campus,ground)
    east_face(b)
    other_faces(b)
    start=approach(b)
    atrium,areas=layout(b,start)
    roof(b,atrium)
    w,d=b.width,b.depth
    zl=(b.top+b.story_z[0])*.5
    for key,camera,scale in (("south",(w/2,-61,zl),54),("north",(w/2,d+61,zl),54),
                             ("east",(w+64,d/2,zl),60),("west",(-64,d/2,zl),60)):
        b.camera(key,camera,(w/2,d/2,zl),scale)
    b.camera("exterior",(w+45,-43,b.top+12),(w*.52,d*.47,b.f1+6.05),75)
    b.camera("wall_site",(w+8.6,d*.5-15,b.f1+3.28),(w+1.49,d*.5-6.9,b.f1-.4),13.8)
    b.camera("section",(w+30,-26,b.top+26),(w*.53,d*.49,b.f1+5.7),55,"open_section")
    b.camera("interior",(w-4.07,2.68,b.f1+1.79),(w-5.6,14.0,b.f1+1.68))
    b.camera("conditioning",(w-7.12,d-2.19,b.story_z[0]+1.66),(w-4.41,d-7.55,b.story_z[0]+1.56))
    b.camera("entry_inside",(w-2.88,b.entry_y+.14,b.f1+1.71),(w+3.6,b.entry_y,b.f1+.50))
    for prefix, level in zip(b.story_ids,b.story_z,strict=True):
        b.camera("floor_"+prefix,(w+17,-14,level+65),(w*.50,d*.50,level+.42),58,prefix)
    mesh=[x for x in b.geometry.values() if x["vertices"] and x["faces"]]
    for row in (next(x for x in mesh if x["id"]=="east/stone_shell/stucco"),
                next(x for x in mesh if x["id"]=="South/wall/stucco"),
                next(x for x in mesh if x["id"]=="roof/parapet_roof_and_box/stone")):
        b.controls.append({"component_id":row["id"],"vertex_index":0,"expected_xyz":row["vertices"][0]})
    requested={k:campus[k] for k in ("entity_id","part_id","geometry_revision")}
    meta={**requested,"scene":"伍舜德图书馆 · 576栋","collection":"Campus_Model",
          "levels":[{"id":id,"floor_z_m":num,"state":"inferred","display_floor_area_m2":areas[id]}
                    for id,num in zip(b.story_ids,b.story_z,strict=True)],"rooms":b.rooms,"paths":b.paths,
          "control_points":b.controls,"site_contacts":b.contact,"height_status":"display_design_not_as_built",
          "historic_area_comparison_m2":5000,"frozen_plan_area_m2":campus["frozen_plan_area_m2"],
          "site_preserves_frozen_outer_display_terrain":True,"east_entrance_display_z_m":b.f1,
          "total_display_floor_area_m2":sum(areas.values())}
    save(HERE/"model.json",meta)
    data={"meshes":mesh,"model":meta,"cameras":b.cameras,"sign":b.sign,"frame":{"u":b.east.tolist(),"v":b.north.tolist()},"dimensions":[b.width,b.depth]}
    payload=json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode("utf-8")
    (HERE/"geometry.json.gz").write_bytes(gzip.compress(payload,compresslevel=5,mtime=0))
    print(f"{len(mesh)} actual mesh groups, {len(b.rooms)} rooms, {len(b.paths)} routes")


if __name__=="__main__":
    run()
