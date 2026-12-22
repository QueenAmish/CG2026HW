"""Blend the documented courtyard entry into the V01 display terrain."""
import gzip
import json
import math

from mathutils import Vector
from mathutils.bvhtree import BVHTree
from geometry_572 import Mesh

SITE="B572-SITE"
PORCH="B572-PORCH"


def smoothstep(value):
    v=min(1,max(value,0))
    return v*v*(3-2*v)


def build_site(model,root,first,x_entry,facade,doors,vestibule,hall):
    raw=json.loads(gzip.decompress((root/"terrain_input.json.gz").read_bytes()).decode("utf-8"))
    terrain=BVHTree.FromPolygons([Vector(v) for v in raw["vertices"]],raw["faces"])
    def ray(tree,x,y):
        hit=tree.ray_cast(Vector(model.world((x,y,40))),Vector((0,0,-1)),55)[0]
        if hit is None:
            raise ValueError(f"572 site station ({x}, {y}) outside coverage")
        return hit.z

    outer_x=(-4.02,47.46)
    outer_y=(-9.02,23.81)
    bottom=first-.66
    toe=facade-1.404
    def native(x,y):
        return ray(terrain,x,y)

    def grade(x,y,frozen):
        axis=smoothstep((y-1.45)/(toe-1.45))
        shoulder=smoothstep((5.05-abs(x-x_entry))/3.22)
        toe_return=smoothstep((facade+.83-y)/.62)
        return frozen+(bottom-frozen)*axis*shoulder*toe_return

    def subdivision(lo,hi,count,extra):
        return sorted({*(lo+(hi-lo)*i/count for i in range(count+1)),*extra})

    bend_x=(x_entry-1.65,x_entry+1.65,18.70,26.88,0,11.03,34.62,44.665)
    bend_y=(toe,facade,-.475,.20,20.4,1.45,6.70,8.40,0.)
    xs=subdivision(*outer_x,126,bend_x)
    ys=subdivision(*outer_y,102,bend_y)
    nx=len(xs)
    site=Mesh()
    vertices=[]
    dz=[]
    for y in ys:
        for x in xs:
            z=native(x,y)
            proposed=grade(x,y,z)
            vertices.append((x,y,proposed))
            dz.append(proposed-z)
    faces=[]
    tags=[]
    for j in range(len(ys)-1):
        for i in range(nx-1):
            k=j*nx+i
            x,y=(xs[i]+xs[i+1])/2,(ys[j]+ys[j+1])/2
            paved=(abs(x-x_entry)<1.651 and -7.85<y<toe) or (18.70<x<26.88 and 6.70<y<8.40)
            material="road" if y< -7.83 or y>22.83 else "paver" if paved else "ground"
            faces.extend(((k,k+1,k+nx+1),(k,k+nx+1,k+nx)))
            tags.extend((material,material))
    site.add(vertices,faces,"ground",True)
    site.tags=tags
    obj=model.emit("site-local-south-courtyard-and-road-shoulders",site,"site",source=SITE,walk="support",
                   group="572 · 校道和场地")
    tree=BVHTree.FromPolygons([v.co for v in obj.data.vertices],[tuple(f.vertices) for f in obj.data.polygons])
    def support(x,y):
        return ray(tree,x,y)

    stairs=Mesh()
    x0,x1=x_entry-1.58,x_entry+1.58
    step=(facade-toe)/4
    stair_path=[]
    for i in range(4):
        a,b=toe+i*step,toe+(i+1)*step
        z=bottom+(i+1)*(first-bottom)/4
        stairs.box(x0,x1,a,b,first-.88,z,"stone")
        stairs.box(x0+.056,x1-.056,a+.029,a+.056,z-.025,z-.009,"plinth")
        stair_path.append((x_entry,(a+b)/2,z))
    model.emit("L1-court-entry-four-solid-risers",stairs,"stair","L1",PORCH,"photo_estimated","both")
    start,end=toe-.119,facade+.234
    lip=first-.211
    crest=first+.194
    for side,a,b in (("west",x0-.527,x0),("east",x1,x1+.527)):
        cheek=Mesh()
        cheek.prism([(start,first-.88),(end,first-.88),(end,crest),(start,lip)],a,b,"stone",
                    lambda y,z,x:(x,y,z))
        cheek.prism([(start-.044,lip-.010),(end+.043,crest-.011),(end+.043,crest+.084),(start-.044,lip+.085)],
                    a-.032,b+.012,"stone_light",lambda y,z,x:(x,y,z))
        state="photo_estimated" if side=="west" else "inferred"
        model.emit("L1-court-entry-"+side+"-solid-stone-cheek",cheek,"stair_cheek","L1",PORCH,state,"obstacle")
    southroad=-8.91
    prior=[(x_entry,y,support(x_entry,y)) for y in
           (southroad,-7.91,-6.65,-5.40,-4.22,-3.07,-1.84,-.68,.72,2.18,3.52,4.65,5.82,6.94,7.84,toe-.10)]
    route_to_porch=prior+stair_path+[(x_entry,facade+.43,first),(x_entry,11.20,first)]
    for i,door in enumerate(doors,1):
        route=route_to_porch+[(door,11.20,first),(door,vestibule+.62,first),(door,hall,first)]
        model.path(f"campus-south-road-to-L1-porch-door-{i}","L1",route,.22)

    relations=[
        ("west-wall",-.144,4.15),("east-wall",44.81,4.82),("north-west-wall",3.40,20.58),
        ("north-east-wall",39.85,20.59),("south-west-wing",5.25,.065),("south-east-wing",38.91,-.609),
        ("south-notched-west-wall",11.14,7.23),("south-notched-east-wall",34.48,7.03),
        ("front-stair-toe",x_entry,toe-.10),("porch-threshold-left",doors[0],vestibule+.03),
        ("porch-threshold-right",doors[1],vestibule+.03),
        ("pier-1-floor",20.91,facade+.16),("pier-2-floor",24.63,facade+.16),
    ]
    contacts=[]
    for name,x,y in relations:
        z=first if name.startswith(("porch-threshold","pier-")) else support(x,y)
        contacts.append({"id":name,"xyz":model.world((x,y,z)),"local_xy":[x,y]})
    cut,fill=0.,0.
    for face in faces:
        a,b,c=[vertices[k] for k in face]
        area=abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/2
        delta=sum(dz[k] for k in face)/3
        if delta>0:
            fill+=area*delta
        else:
            cut-=area*delta
    profiles=[]
    for name,x in (("courtyard-on-entry-axis",x_entry),("east-outer-wall",44.81),("west-outer-wall",-.144)):
        stations=[]
        for k in range(65):
            y=outer_y[0]+.001+(outer_y[1]-outer_y[0]-.002)*k/64
            stations.append({"station_y_m":y,"frozen_z_m":native(x,y),"display_z_m":support(x,y)})
        profiles.append({"id":name,"axis_x_m":x,"samples":stations})
    report={"grade_scope":"推定场地，冻结网格为参照。补片边界采用现地 TIN 采样，筏板支承下伸。",
            "display_patch_local_rectangle":[list(outer_x),list(outer_y)],
            "distribute_patch":"整校用本栋场地补片替换其局部显示面，保留源地形作为独立参考。",
            "patch_vertices":len(vertices),"patch_faces":len(faces),"estimated_net_cut_m3":cut,
            "estimated_net_fill_m3":fill,"min_delta_m":min(dz),"max_delta_m":max(dz),
            "estimated_hardscape":"南支路至南院步道及入口平台","original_context":raw["kind"],
            "shortest_local_gap_to_east_road_m":2.27,"profiles":profiles,
            "entry":{"local_xy":[x_entry,facade],"display_ffl_m":first,"toe_target_z_m":bottom,
                     "toe_from_surface_z_m":support(x_entry,toe-.10),"riser_count":4,"riser_height_m":.165,
                     "tread_run_m":step,"interior_door_lines_y_m":vestibule}}
    return contacts,report
