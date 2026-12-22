"""Extract orthographic sections directly from the final saved Blender geometry."""
import argparse
import gzip
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def clip_face(points,values,station):
    points=list(points)
    visible=[]
    cut=[]
    for p,q in zip(points,points[1:]+points[:1]):
        a,b=values(p)-station,values(q)-station
        if a>=0:
            visible.append(p)
        if (a>=0)!=(b>=0):
            t=a/(a-b)
            meet=tuple(x+(y-x)*t for x,y in zip(p,q))
            visible.append(meet)
            cut.append(meet)
    return visible,cut


def clipped_loops(steps):
    def key(p):
        return tuple(round(x,4) for x in p)
    neighbors={}
    for u,v in steps:
        a,b=key(u),key(v)
        if a!=b:
            neighbors.setdefault(a,set()).add(b)
            neighbors.setdefault(b,set()).add(a)
    visited=set()
    for a in sorted(neighbors):
        if a in visited or len(neighbors[a])!=2:
            continue
        loop=[]
        prev=None
        current=a
        while current not in visited and len(neighbors[current])==2:
            visited.add(current)
            loop.append(current)
            n=next(x for x in neighbors[current] if x!=prev)
            prev,current=current,n
        if current==a and len(loop)>=3:
            yield loop


def css_color(rgba,sun):
    return [round(max(0,min(1.,rgb*sun+.05))*255) for rgb in rgba[:3]]


def export_layer(objects,frame,axis,station,limits):
    origin=Vector(frame["origin_xy"])
    ux=Vector(frame["u"])
    uy=Vector(frame["v"])
    image=[]
    if axis=="floor":
        xy=lambda p:(p[0],p[1])
        distance=lambda p:-p[2]
        shade=(0,0,1)
    elif axis=="south":
        xy=lambda p:(p[0],p[2])
        distance=lambda p:p[1]
        shade=(0,-1,.31)
    else:
        xy=lambda p:(p[1],p[2])
        distance=lambda p:p[0]
        shade=(-1,0,.29)
    lo,hi,bot,top=limits
    for obj in objects:
        if obj.type!="MESH":
            continue
        if obj.get("role") in {"site","foundation","landscape"} and axis=="floor":
            continue
        coords=[]
        for v in obj.data.vertices:
            p=obj.matrix_world@v.co
            pq=p.xy-origin
            coords.append((pq.dot(ux),pq.dot(uy),p.z))
        if not coords:
            continue
        distances=[distance(q) for q in coords]
        if max(distances)<station-1e-5:
            continue
        crossing=min(distances)<station-1e-5
        pads=[]
        mat=obj.data.materials
        for f in obj.data.polygons:
            patch=[coords[i] for i in f.vertices]
            if crossing:
                patch,slice_points=clip_face(patch,distance,station)
                if len(slice_points)==2:
                    pads.append(tuple(slice_points))
            if len(patch)<3:
                continue
            xys=[xy(p) for p in patch]
            if (max(p[0] for p in xys)<lo or min(p[0] for p in xys)>hi or
                max(p[1] for p in xys)<bot or min(p[1] for p in xys)>top):
                continue
            doubled=abs(sum(x*v-y*u for (x,y),(u,v) in zip(xys,xys[1:]+xys[:1])))
            if doubled<.00021:
                continue
            fno=f.normal
            world=obj.matrix_world.to_3x3()@fno
            n=(world.xy.dot(ux),world.xy.dot(uy),world.z)
            diffuse=max(.08,sum(a*b for a,b in zip(n,shade)))
            color=css_color(mat[f.material_index].diffuse_color,.75+.20*diffuse) if mat else (187,183,177)
            depth=-sum(distance(p) for p in patch)/len(patch)
            px=[round(u,3) for point in xys for u in point]
            image.append([round(depth,4),color,px,0])
        if obj.get("role") in {"wall","floor","foundation","stair","column","roof","roof_deck","stair_structure"}:
            for loop in clipped_loops(pads):
                xys=[xy(p) for p in loop]
                color=(100,104,100) if axis=="floor" and obj.get("role") in {"column","wall"} else (155,152,143)
                image.append([round(-station+.001,4),color,
                              [round(u,3) for point in xys for u in point],1])
    image.sort(key=lambda row:row[0])
    return image


def export(root,out):
    model=json.loads((root/"model.json").read_text(encoding="utf8"))
    bpy.ops.wm.open_mainfile(filepath=str(root/"model.blend"),load_ui=False)
    schema=model["reconstruction_frame"]
    campus=bpy.data.collections["Campus_Model"]
    shots={}
    wide=model["building_number"]=="168"
    w=67.06 if wide else 48.69
    d=31.99 if wide else 25.946
    height=model["geometry_planes"]["main_roof_z_m"]
    for row in model["levels"]:
        key,z=row["id"],row["floor_z_m"]
        clip_z=z+1.27
        box=(-4.,w+4.,-3.,d+3.5)
        layer=bpy.data.collections[key]
        objects=list(layer.all_objects)
        index=int(key[1:])
        if index>1:
            below=bpy.data.collections[f"L{index-1}"]
            objects.extend(obj for obj in below.all_objects if obj.get("role") in {"stair","railing","stair_structure"})
        marks=[]
        for room in model["rooms"]:
            if room["level"]!=key:
                continue
            if room["use"] not in ("suite_living","service_lobby"):
                continue
            if room["use"]=="service_lobby":
                a,b,c,d0=room["local_room_bounds_m"]
                x,y,t=(a+c)/2,(b+d0)/2,"Hall"
            else:
                x,y=room["center_local"]
                t=f"{room['capacity']}P"
            marks.append((round(x,2),round(y,2),t))
        shots["floor_"+key]={
             "limits":box,"layers":export_layer(objects,schema,"floor",-clip_z,box),
             "labels":marks,"scale_length_m":10}
    for key,axis,plane,box in (
        ("section","south",12.79 if wide else 16.16,(-6.7,w+6.3,6.25,height+3.2)),
        ("section_stairs","west",14.33 if wide else 7.16,(-2.3,d+3.9,6.25,height+3.1)),
    ):
        shots[key]={"limits":box,"layers":export_layer(campus.all_objects,schema,axis,plane,box),
                    "labels":[],"scale_length_m":10}
    out.parent.mkdir(parents=True,exist_ok=True)
    with gzip.open(out,"wt",encoding="utf8",compresslevel=5) as f:
        json.dump(shots,f,separators=(",",":"),ensure_ascii=False)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    export(args.building.resolve(),args.output.resolve())

