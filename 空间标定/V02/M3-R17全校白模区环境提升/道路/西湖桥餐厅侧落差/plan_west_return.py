"""Sew the captured live shoulder and old stone edging from their world-space edges."""

import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OLD = "E-02 N-02 · 接地与绿地"
RING = "R171/609/WESTLAKE/FRONTAGE-WATER/CONTINUOUS-SHOULDER"
WATER = "R171/609/WESTLAKE/FRONTAGE-WATER"
PATCH = "R171/609/WESTLAKE/SOUTH-RETURN/BANK-CLOSURE"
FACING = "R171/609/WESTLAKE/SOUTH-RETURN/WET-STONE-FACING"
SECONDARY = "R171/609/WESTLAKE/SOUTH-RETURN/OLD-SLOPE-TO-SOIL-SEAM"
OPEN = {
    "W09": [[458,332],[458,334],[460,330],[460,332],[460,334],[462,326],[462,328],[462,330],
            [462,332],[462,334],[464,322],[464,324],[464,326],[464,328],[464,330],[464,332],[464,334],[466,330]],
    "W10": [[723,349],[723,351],[725,347],[725,349],[725,351]],
}
NEIGHBOR = {"W09": ("left_grey", "beside_columns", "lake_near"),
            "W10": ("water_below", "right_bank")}
REFACING = {"W09":("mid_grey","far_grey"),"W10":("middle_bank","middle_bank_foot")}
HAIRLINE = {"W09":((437,328),(441,322),(447,314)),"W10":()}


def read(name):
    return json.loads((HERE/name).read_text(encoding="utf-8"))


def points(mesh, faces, xys):
    vertices = np.array([p for i in faces for p in mesh["candidate_faces"][str(i)]["world_vertices"]])
    rail = []
    for q in xys:
        nearest = vertices[np.linalg.norm(vertices-q, axis=1).argmin()]
        assert np.linalg.norm(nearest-q) < .001, (nearest,q)
        rail.append(nearest.tolist())
    return rail


def at_z(rail, z):
    for top,bottom in zip(rail,rail[1:]):
        if top[2]+1e-9 >= z >= bottom[2]-1e-9:
            t=(top[2]-z)/(top[2]-bottom[2])
            return [top[k]+(bottom[k]-top[k])*t for k in range(2)]+[z]
    raise ValueError(z)


def at_x(rail, x):
    for left,right in zip(rail,rail[1:]):
        if left[0]-1e-9 <= x <= right[0]+1e-9:
            t=(x-left[0])/(right[0]-left[0])
            return [x]+[left[k]+(right[k]-left[k])*t for k in range(1,3)]
    raise ValueError(x)


def camera_ray(camera, px):
    w,h=camera["resolution"]
    lens=camera["actual_property_lens_mm"]*w/36
    x,y=px
    m=np.array(camera["camera_world_matrix"])
    ray=m[:3,:3]@np.array([(x+.5-w/2)/lens,(h/2-y-.5)/lens,-1.])
    return m[:3,3],ray/np.linalg.norm(ray)


def first_on_triangles(vertices, faces, eye, ray):
    triangle=np.array(vertices)[faces]
    a,b,c=np.moveaxis(triangle,1,0)
    e1,e2=b-a,c-a
    p=np.cross(ray,e2)
    det=np.einsum("ij,ij->i",e1,p)
    delta=eye-a
    cross=np.cross(delta,e1)
    with np.errstate(divide="ignore",invalid="ignore"):
        u=np.einsum("ij,ij->i",delta,p)/det
        v=(cross@ray)/det
        t=np.einsum("ij,ij->i",e2,cross)/det
    good=(abs(det)>1e-10)&(u>=-1e-7)&(v>=-1e-7)&(u+v<=1.0000001)&(t>0)
    return (eye+ray*min(t[good])).round(5).tolist() if np.any(good) else None


def clip(points, axis, limit, direction):
    output=[]
    if not points:
        return output
    previous=points[-1]
    previous_delta=(previous[axis]-limit)*direction
    for current in points:
        delta=(current[axis]-limit)*direction
        if (delta>=0)!=(previous_delta>=0):
            output.append(previous+(current-previous)*(previous_delta/(previous_delta-delta)))
        if delta>=0:
            output.append(current)
        previous,previous_delta=current,delta
    return output


def stone_facing(source):
    """Hold a thin stone outline to the adjacent original shoulder triangles."""
    limits=[(0,-460.55,1),(0,-458.275,-1),(1,-403.32,1),(1,-401.61,-1),
            (2,11.744,1),(2,12.64,-1)]
    base=[]
    locations={}
    faces=[]
    reference_faces=[]
    for index,row in source["candidate_faces"].items():
        normal=row["normal"]
        if not (.46<normal[1] and .15<normal[2]<.75):
            continue
        points=[np.array(p) for p in row["world_vertices"]]
        for axis,limit,direction in limits:
            points=clip(points,axis,limit,direction)
        unique={tuple(p.round(6)):p for p in points}
        if len(unique)<3:
            continue
        indices=[]
        for key in unique:
            if key not in locations:
                locations[key]=len(base)
                base.append(key)
            indices.append(locations[key])
        for i in range(1,len(indices)-1):
            triangle=(indices[0],indices[i],indices[i+1])
            a,b,c=np.array(base)[list(triangle)]
            if np.linalg.norm(np.cross(b-a,c-a))>1e-8:
                faces.append(triangle)
        reference_faces.append(int(index))
    edge_counts={}
    for face in faces:
        for a,b in zip(face,face[1:]+face[:1]):
            key=tuple(sorted((a,b)))
            if key not in edge_counts:
                edge_counts[key]=[0,a,b]
            edge_counts[key][0]+=1
    def ramp(v,span):
        return np.clip(v/span,0.,1.)

    skin=[]
    blend=[]
    direction=np.array((-.155,.979,.13))
    for point in base:
        x,y,z=point
        f=float(ramp(min(x+460.55,-458.275-x),.28)*ramp(12.64-z,.22))
        skin.append((np.array(point)+direction*(.005+f*.010)).round(6).tolist())
        blend.append(round(f,6))
    boundaries=[(a,b) for count,a,b in edge_counts.values() if count==1]
    backs={}
    for a,b in boundaries:
        for k in (a,b):
            if k not in backs:
                backs[k]=len(skin)
                skin.append((np.array(base[k])-direction*.003).round(6).tolist())
                blend.append(0.)
        faces.extend(((b,a,backs[a]),(b,backs[a],backs[b])))
    return {"component_id":FACING,"vertices":skin,"faces":faces,"blend":blend,"signed_contact":base,
            "input_faces_in_df346c":reference_faces}


def old_slope_seam(source):
    """Sew the independent hairline between two real edges of the old terrain tile."""
    stone=points(source,[32780,27474,32831,27476,32898],[[-457.657105,-406.540680,12.89612],
        [-457.281128,-406.405273,12.62099],[-457.236359,-406.389160,12.56143],
        [-457.019012,-406.310883,12.23708],[-456.851135,-406.250427,11.98175],[-456.614532,-406.165253,11.69003]])
    ground=points(source,[32330,32340,32350],[[-457.657105,-406.540649,12.89612],
        [-457.387238,-406.443481,12.74483],[-457.236359,-406.389160,12.56143],[-456.614532,-406.165253,11.69003]])
    xs=sorted({p[0] for p in stone+ground})
    # The two signed lines cross locally. Insert the crossing to avoid folding back over the old finish.
    rows=[]
    for x0,x1 in zip(xs,xs[1:]):
        a0,b0=at_x(stone,x0),at_x(ground,x0)
        rows.append((a0,b0))
        a1,b1=at_x(stone,x1),at_x(ground,x1)
        dz0,dz1=a0[2]-b0[2],a1[2]-b1[2]
        if dz0*dz1<0:
            x=x0+(x1-x0)*dz0/(dz0-dz1)
            rows.append((at_x(stone,x),at_x(ground,x)))
    rows.append((stone[-1],ground[-1]))
    vertices=[p for r in rows for p in r]
    faces=[]
    for i in range(0,len(vertices)-2,2):
        for face in ((i,i+1,i+2),(i+2,i+1,i+3)):
            a,b,c=np.array(vertices)[list(face)]
            normal=np.cross(b-a,c-a)
            if np.linalg.norm(normal)>5e-6:
                faces.append(face if normal[1]>0 else face[::-1])
    return {"component_id":SECONDARY,"vertices":vertices,"faces":faces,"blend":[.40]*len(vertices),
            "anchors":stone+ground}


def main():
    source=read("破口两侧现存边线与局部网格.json")["meshes"]
    baseline=read("原双机位像素首击与反射复核.json")
    shoulder_faces=[2535,2537,2553,2555,2547,2538,2544,2552,2550,2548,2541,2588]
    old_faces=[36124,36126,36128]
    shoulder=points(source[RING],shoulder_faces,[
        [-458.151398,-403.146271,12.898602],[-458.158569,-403.127075,12.892408],
        [-458.253601,-402.873047,12.129804],[-458.254395,-402.870636,12.120999],
        [-458.254913,-402.868134,12.112295],[-458.255157,-402.865601,12.103798],
        [-458.255157,-402.863068,12.095610],[-458.254913,-402.860535,12.087830],
        [-458.254395,-402.858032,12.080456],[-458.253632,-402.855591,12.073657],
        [-458.252625,-402.853241,12.067425],[-458.225494,-402.798065,11.934643],[-458.144653,-402.633667,11.732],
    ])
    edging=points(source[OLD],old_faces,[[-458.127869,-403.137787,12.908600],
                     [-458.018585,-403.098450,12.468891],[-457.830414,-403.030670,11.662000]])
    old_slope_faces=[30834,30848,30851,35786]
    old_slope=points(source[OLD],old_slope_faces,[[-458.206757,-403.166199,12.563770],
        [-458.031555,-403.103088,12.288124],[-457.926575,-403.065277,12.113719],
        [-457.919040,-403.062560,12.10126],[-457.601560,-402.948270,11.644600]])
    high_tie_1=points(source[RING],[2535],[[-458.206757,-403.166199,12.898602]])[0]
    high_tie_2=points(source[OLD],[36124],[[-458.206757,-403.166199,12.908600]])[0]
    common=sorted({p[2] for p in shoulder+edging if shoulder[0][2]>=p[2]>=shoulder[-1][2]},reverse=True)
    vertices=[xyz for z in common for xyz in (at_z(shoulder,z),at_z(edging,z))]
    faces=[]
    for i in range(0,len(vertices)-2,2):
        faces.extend(((i,i+1,i+2),(i+2,i+1,i+3)))
    lo=len(vertices)-2
    top=len(vertices)
    vertices.extend((high_tie_1,high_tie_2,edging[0],edging[-1]))
    faces.extend(((0,top,top+1),(0,top+1,top+2),(0,top+2,1),(lo,lo+1,top+3)))

    # The old cut also has a shorter lip opening on the east side of its trim.
    # Between the signed trim and slope boundary, continue the narrow stone face.
    def height_delta(x):
        return at_x(old_slope,x)[2]-at_x(edging,x)[2]

    x0,x1=edging[1][0],old_slope[2][0]
    d0,d1=height_delta(x0),height_delta(x1)
    crossing=x0+(x1-x0)*(-d0)/(d1-d0)
    strip_start=len(vertices)
    vertices.append(at_x(edging,crossing))
    for p in old_slope[2:-1]+[at_x(old_slope,edging[-1][0])]:
        vertices.extend((at_x(edging,p[0]),p))
    strip_end=len(vertices)-2
    faces.append((strip_start,strip_start+1,strip_start+2))
    for i in range(strip_start+1,strip_end,2):
        faces.extend(((i,i+1,i+2),(i+2,i+1,i+3)))
    vertices.append(old_slope[-1])
    faces.append((strip_end,strip_end+1,len(vertices)-1))
    for i, face in enumerate(faces):
        a,b,c=np.array(vertices)[list(face)]
        if np.cross(b-a,c-a)[1]<0:
            faces[i]=face[::-1]

    facing=stone_facing(source[RING])
    secondary=old_slope_seam(source[OLD])
    cameras={}
    for name, audit in baseline["views"].items():
        camera={k:audit[k] for k in ("resolution","camera_world_matrix","actual_property_lens_mm")}
        camera["previously_unobstructed"]=[{
            "pixel":p,"target_world":first_on_triangles(vertices,faces,*camera_ray(camera,p))
        } for p in OPEN[name]]
        camera["untouched"]=[{"pixel":audit["named_samples"][s]["pixel"],
                               "original":audit["named_samples"][s]["along"][0]}
                              for s in NEIGHBOR[name] if audit["named_samples"][s]["along"]]
        camera["refinished"]=[]
        for label in REFACING[name]:
            bank=audit["named_samples"][label]
            p=bank["pixel"]
            target=first_on_triangles(facing["vertices"],facing["faces"],*camera_ray(camera,p))
            if target is None:
                camera["untouched"].append({"pixel":p,"original":bank["along"][0]})
            else:
                camera["refinished"].append({"pixel":p,"target_world":target,"old_world":bank["along"][0]["xyz"]})
        camera["secondary_unobstructed"]=[{"pixel":list(p),"target_world":first_on_triangles(
            secondary["vertices"],secondary["faces"],*camera_ray(camera,p))} for p in HAIRLINE[name]]
        assert all(x["target_world"] is not None for x in camera["secondary_unobstructed"])
        cameras[name]=camera
        print(name,"joined",sum(x["target_world"] is not None for x in camera["previously_unobstructed"]),
              "of",len(OPEN[name]),"unresolved",[x["pixel"] for x in camera["previously_unobstructed"] if x["target_world"] is None])
    plan={"parent_sha256":baseline["signed_surface_sha256"],"source_mesh_ids":{"public_land":"CAMPUS/TERRAIN/-2/-2/0",
          "new_shoulder":RING,"water":WATER},"component_id":PATCH,"water_z":11.780,
          "anchors":{OLD: [high_tie_2]+edging+old_slope+secondary["anchors"], RING: [high_tie_1]+shoulder,
                     WATER: [[-458.127869,-403.137787,11.780],[-457.84793,-403.88599,11.780]]},
          "vertices":vertices,"faces":faces,"facing":facing,"secondary":secondary,"views":cameras}
    (HERE/"西湖桥南岸收口.json").write_text(json.dumps(plan,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
