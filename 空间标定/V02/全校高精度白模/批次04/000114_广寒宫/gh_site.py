"""Land, separate elevated podium and the three physically joined exterior stair runs."""

import gzip
import json
import math

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
from shapely.ops import unary_union

from gh_common import (BASEMENT, BODY, EAST_PORCH, H, HERE, LEVELS, NORTH_STAIR, SITE_REFS, WEST_PORCH,
                       TERRACE, XE, XW, YN, YS, cuboid, dump, eased_box, loft, polygons, prism, tube, turned)
from terrain_surface import HeightField, mesh_on_ground

EAST_RUN=(22.53,-1.438,26.34,1.438)
WEST_RUN=(-26.34,-1.46,-22.53,1.46)
BOUNDARY=(-42.25,-32.2,43.91,32.91)


def frozen_surface(hall):
    with gzip.open(HERE/"terrain_input.json.gz","rt",encoding="utf-8") as stream:
        report=json.load(stream)
    vertices=np.array([hall.local(p) for p in report["vertices"]])
    return HeightField(vertices,[],report["faces"],{})


def gentle(t):
    f=min(1.,max(0.,t))
    return f*f*f*(f*(6.*f-15.)+10.)


def setout(x,y,z,toes):
    # Broad site contours survive. Toe corrections fade over two to four metres.
    target=z
    for key,(u,v,h,along,half) in toes.items():
        along_dist=abs((x-u) if along==0 else (y-v))
        across=abs((y-v) if along==0 else (x-u))
        weight=(1.-gentle(along_dist/(2.4 if along==0 else 3.67)))*(1.-gentle(max(0.,across-half)/2.04))
        target+=weight*(h-z)
    return target


def subdivide(vertices,faces):
    vertices=list(map(tuple,vertices))
    for _ in range(2):
        midpoint={}
        out=[]

        def edge(a,b):
            key=(min(a,b),max(a,b))
            if key not in midpoint:
                midpoint[key]=len(vertices)
                vertices.append(tuple((x+y)*.5 for x,y in zip(vertices[a],vertices[b],strict=True)))
            return midpoint[key]

        for a,b,c in faces:
            i,j,k=edge(a,b),edge(b,c),edge(c,a)
            out.extend(((a,i,k),(i,b,j),(k,j,c),(i,j,k)))
        faces=out
    return vertices,faces


def volume_at_side(p,sign):
    clip=[]
    for a,b in zip(p,p[1:]+p[:1],strict=True):
        da,db=sign*a[2],sign*b[2]
        if da>=0:
            clip.append(a)
        if (da<0)!=(db<0):
            t=da/(da-db)
            clip.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]),0.))
    if len(clip)<3:
        return 0.
    result=0.
    a=clip[0]
    for b,c in zip(clip[1:],clip[2:]):
        area=.5*abs((b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]))
        result+=area*sign*(a[2]+b[2]+c[2])/3.
    return result


def terrain(hall,frozen,toes):
    domain=polygons(box(*BOUNDARY).intersection(unary_union(frozen.regions)))
    cutouts=BASEMENT.union(box(*NORTH_STAIR)).union(box(*EAST_RUN)).union(box(*WEST_RUN))
    exterior=polygons(domain.difference(cutouts))
    paving_main=Polygon(((-4.29,13.440),(4.29,13.440),(4.52,29.50),(-4.69,29.50)))
    side_walk=[LineString([(22.18,-.30),(33.25,-.28),(42.45,1.17)]).buffer(1.24),
               LineString([(-22.05,0.),(-33.13,.73),(-40.31,3.36)]).buffer(1.20)]
    nearby=[LineString([hall.local((*p,0.))[:2] for p in shape(item["geometry_local"]).coords]).buffer(
                     .84 if item["osm_id"]=="way/638998129" else 1.64) for item in hall.campus["nearby_roads"]]
    fieldmask=unary_union([paving_main,*side_walk,*nearby])
    main,faces,indices=[],[],[]
    keys={}
    totals=[0.,0.]
    maxima=[0.,0.]
    for index,region in enumerate((exterior.difference(fieldmask),exterior.intersection(fieldmask))):
        rough=mesh_on_ground(frozen,[polygons(region)])
        points,rings=subdivide(rough["vertices"],rough["faces"])
        modified=[(x,y,setout(x,y,z,toes)) for x,y,z in points]
        diffs=[b[2]-a[2] for a,b in zip(points,modified,strict=True)]
        for tri in rings:
            values=[(*points[i][:2],diffs[i]) for i in tri]
            totals[0]+=volume_at_side(values,-1.)
            totals[1]+=volume_at_side(values,1.)
        maxima[0]=max(maxima[0],-min(diffs))
        maxima[1]=max(maxima[1],max(diffs))
        remap=[]
        for p in modified:
            key=tuple(round(d,7) for d in p)
            if key not in keys:
                keys[key]=len(main)
                main.append(p)
            remap.append(keys[key])
        faces.extend(tuple(remap[i] for i in f) for f in rings)
        indices.extend([index]*len(rings))
    hall.add("site.context","ground",{"vertices":main,"faces":faces},"site",SITE_REFS,level="site",walk="support",smooth=True)
    hall.meshes["site.context"]["materials"]=["ground","path"]
    hall.meshes["site.context"]["face_materials"]=indices
    current=HeightField(np.array(main),[],faces,{})

    def point(x,y):
        return (x,y,current.z_mapping((x,y))[0])

    rx=[]
    for id,coords in (("north_entrance",[(0,float(y)) for y in np.linspace(6.4,29.1,136)]),
                     ("east_west_side",[(float(x),0.) for x in np.linspace(-34,35,157)])):
        data=[]
        for x,y in coords:
            z=frozen.z_mapping((x,y))[0]
            clipped=not exterior.covers(Point(x,y))
            data.append({"u_m":x,"v_m":y,"frozen_z_m":z,"adjusted_z_m":None if clipped else point(x,y)[2],
                         "cutout":clipped})
        rx.append({"id":id,"samples":data})
    dump("接地计算.json",{"terrain_area_m2":exterior.area,"cut_preview_m3":totals[0],"fill_preview_m3":totals[1],
          "max_cut_m":maxima[0],"max_fill_m":maxima[1],"old_mesh_triangles":len(frozen.regions),
          "site_face_count":len(faces),"extent":mapping(domain),"profiles":rx,"stair_toes":toes,
          "volume_scope":"本栋外露显示地面差值。历史基座及石阶实体另列"} )
    return point


def shaped_steps(a,b,lo,hi,count,depth):
    edges=np.linspace(a,b,count+1)
    d=(hi-lo)/count
    top=[]
    for i in range(count):
        v=hi-i*d
        top.extend(((float(edges[i]),v),(float(edges[i+1]),v)))
    profile=Polygon([*top,(b,depth),(a,depth)])
    return profile,[(float((x+y)*.5),hi-i*d) for i,(x,y) in enumerate(zip(edges[:-1],edges[1:],strict=True))]


def stone_course(add,x,y,z,scale=1.):
    a=.115*scale
    add("stone",cuboid(x-a,y-a,x+a,y+a,z,z+.742*scale))
    add("stone_light",eased_box(x-a-.023,y-a-.023,x+a+.023,y+a+.023,z+.701*scale,z+.771*scale,.017))
    add("stone",turned(x,y,[(z+.765*scale,.086*scale),(z+.826*scale,.107*scale),
        (z+.884*scale,.078*scale),(z+.923*scale,.047*scale)],23),True)


def terrace_rails(hall):
    add=hall.group("site.north_terrace_rail","railing",("GH-N23","GH-1936-OPEN"),level="L1",
                   state="photo_estimated",walk="obstacle")
    z=LEVELS["L1"]
    for a,b in ((-18.21,-4.28),(4.28,18.21)):
        y=9.543
        stations=np.linspace(a,b,10)
        for x in stations:
            stone_course(add,float(x),y,z)
        for x,w in zip(stations[:-1],stations[1:],strict=True):
            g=w-x
            panel=box(x+.115,z+.08,w-.115,z+.610)
            holes=[]
            for p in (1,2,3):
                u=x+g*p/4.
                holes.append(Polygon(((u-.080,z+.404),(u-.112,z+.49),(u-.064,z+.54),
                                      (u+.064,z+.54),(u+.112,z+.49),(u+.080,z+.404))))
            panel=panel.difference(unary_union(holes))
            add("stone",prism(panel,-.069,.069,"xz",y))
            middle=(x+w)*.5
            emblem=[(middle+.23*math.cos(t),y+.071,z+.266+.08*math.sin(t)) for t in np.linspace(0,math.tau,25)]
            add("stone_light",tube(emblem,.0095,8),True)
            for z1 in (z+.107,z+.582):
                add("stone_light",eased_box(x+.091,y-.089,w-.091,y+.089,z1,z1+.048,.009))
    for x in (-18.21,18.21):
        add("stone",cuboid(x-.072,6.55,x+.072,9.51,z+.066,z+.637))
        add("stone_light",eased_box(x-.091,6.55,x+.091,9.56,z+.606,z+.675,.011))


def north_approach(hall,point,toes):
    x0,y0,x1,y1=NORTH_STAIR
    z=LEVELS["L1"]
    low=toes["north"][2]
    count=H["north_main_stair_risers_candidate"]
    h=(z-low)/count
    shape,treads=shaped_steps(y0,y1,low,z,count,15.93)
    hall.add("site.north_steps","stone",prism(shape,x0,x1,"yz"),"stair",("GH-N23","GH-1936-OPEN","GH-SITE"),
             level="L1",state="photo_estimated",walk="support",extra={"visible_steps_candidate":count})
    rail=hall.group("site.north_step_balustrades","railing",NORTH_REFS_FOR_STAIRS,level="L1",
                    state="photo_estimated",walk="obstacle")
    top_run=lambda t:z+(low-z)*(t-y0)/(y1-y0)
    for x in (-4.21,4.21):
        marks=np.linspace(y0+.095,y1-.105,5)
        for y in marks:
            stone_course(rail,x,float(y),top_run(y)-.03,.944)
        for a,b in zip(marks[:-1],marks[1:],strict=True):
            baseA,baseB=top_run(a),top_run(b)
            frame=Polygon(((a+.079,baseA+.043),(b-.078,baseB+.043),
                           (b-.078,baseB+.569),(a+.079,baseA+.569)))
            hollow_pts=[(a+(b-a)*t,top_run(a+(b-a)*t)+delta)
                        for t,delta in ((.177,.326),(.260,.499),(.719,.499),(.82,.335),(.686,.312),(.316,.312))]
            rail("stone",prism(frame.difference(Polygon(hollow_pts)),x-.084,x+.084,"yz"))
            stripe=Polygon(((a,baseA+.52),(b,baseB+.52),(b,baseB+.597),(a,baseA+.597)))
            rail("stone_light",prism(stripe,x-.102,x+.102,"yz"))
    tread_points=[(0.,v,h) for v,h in reversed(treads)]
    approach=[point(0,y) for y in (25.8,22.45,19.84,17.32,15.32,14.57)]
    hall.path("north_lake_walk_steps_and_entry","L1",[ *approach,*tread_points,(0.,9.49,z),(0.,8.12,z),
                    (0.,6.57,z),(0.,5.07,z),(0.,2.39,z),(0.,.27,z)],.215,path_kind="north_exterior_entry")
    hall.contact("north_steps_toe",point(0,y1+.147))
    hall.thresholds.append({"id":"north_outer_join","axis":"y","local_split_m":y1,"center_m":0.,
        "inside_z_m":low+h,"outside_z_m":low,"inside_id":"site.north_steps","outside_id":"site.context"})


NORTH_REFS_FOR_STAIRS=("GH-N23","GH-1936-OPEN","GH-1936-YALE","GH-SITE")


def side_run(hall,point,toes,side):
    key="east" if side>0 else "west"
    z=LEVELS["L1"]
    rect=EAST_RUN if side>0 else WEST_RUN
    start,stop=22.53,abs(toes[key][0])
    low=toes[key][2]
    count=15 if side>0 else 16
    pathshape,treads=shaped_steps(start,stop,low,z,count,15.91)
    root=hall.group("site."+key+"_steps","stair",("GH-SITE","GH-HOSPITAL","GH-1930S","GH-W-ARCH"),
                    level="L1",state="inferred",walk="support")
    transformed_shape = Polygon([(side*x,h) for x,h in pathshape.exterior.coords])
    root("stone",prism(transformed_shape,rect[1],rect[3],"xz"))
    railing=hall.group("site."+key+"_stair_rail","railing",("GH-1930S","GH-W-ARCH","GH-HOSPITAL"),level="L1",walk="obstacle")
    def zz(x):
        return z+(low-z)*(x-start)/(stop-start)
    for y in (rect[1]+.083,rect[3]-.083):
        marks=np.linspace(start+.058,stop-.062,4)
        for x in marks:
            stone_course(railing,side*float(x),y,zz(x)-.025,.804)
        for x,a in zip(marks[:-1],marks[1:],strict=True):
            p=Polygon(((side*x,zz(x)+.105),(side*a,zz(a)+.105),(side*a,zz(a)+.502),(side*x,zz(x)+.502)))
            q=p.buffer(-.104,join_style=2)
            railing("stone",prism(p.difference(q),-.057,.057,"xz",y))
            railing("stone_light",prism(Polygon(((side*x,zz(x)+.476),(side*a,zz(a)+.476),
                        (side*a,zz(a)+.545),(side*x,zz(x)+.545))),-.087,.087,"xz",y))
    approach=[point(side*x,0.) for x in (34.35,31.6,28.17,stop+.141)]
    end=[(side*22.38,0.,z),(side*21.32,0.,z),(side*20.31,0.,z),(side*18.42,0.,z)]
    hall.path(key+"_service_steps_and_historic_door","L1",[*approach,*[(side*x,0.,h) for x,h in reversed(treads)],*end],
              .194,path_kind="side_portal_display")
    hall.contact(key+"_stone_step_toe",point(side*(stop+.137),0.))
    hall.thresholds.append({"id":key+"_outer_join","axis":"x","local_split_m":side*stop,"numeric_outward_sign":side,
           "center_m":0.,"inside_z_m":low+(z-low)/count,"outside_z_m":low,
           "inside_id":"site."+key+"_steps.stone","outside_id":"site.context"})


def build_site(hall):
    old=frozen_surface(hall)
    edge=abs(H["side_stair_outer_u_abs_m"])
    toes={"north":(0.,14.39,old.z_mapping((0,14.39))[0],1,4.29),
          "east":(edge,0.,old.z_mapping((edge,0))[0],0,1.438),
          "west":(-edge,0.,old.z_mapping((-edge,0))[0],0,1.46)}
    point=terrain(hall,old,toes)
    z=LEVELS["L1"]
    for label,plan in (("north_terrace",TERRACE),("east_portico_landing",EAST_PORCH),("west_portico_landing",WEST_PORCH)):
        hall.add("site."+label,"stone",prism(plan,z-.246,z),"floor",("GH-SITE","GH-N23","GH-HOSPITAL"),
                 level="L1",walk="support",state="photo_estimated" if label=="north_terrace" else "inferred")
        hall.control("site."+label,1)
    hall.add("site.undergrade_wall_bearing","granite",prism(BASEMENT.difference(BASEMENT.buffer(-.55,join_style=2)),14.12,15.34),
             "foundation",("GH-SITE","GH-CIV"),level="site")
    terrace_rails(hall)
    north_approach(hall,point,toes)
    side_run(hall,point,toes,1)
    side_run(hall,point,toes,-1)
    for id,x,y in (("nw_wall",-20.45,6.8),("ne_wall",20.45,6.8),("se_wall",20.47,-7.21),
                   ("sw_wall",-20.47,-7.21),("rear_grade",.55,-7.39),("front_lake_walk",0.,24.8)):
        hall.contact(id,point(x,y))
    return point
