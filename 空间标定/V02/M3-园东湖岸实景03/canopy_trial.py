"""Optional local shade geometry informed by canopy zones and protected walk surfaces."""

import gzip
import json
from math import cos, sin, pi
from pathlib import Path

import numpy as np
from pyproj import Transformer
import rasterio
from shapely.geometry import Point, shape
import shapely as sh

from polish_geometry import ROOT, V02, PREFIX, load, terrain, normalize
from compose_terrain import Output
from extract_readback import top_at


DATASET=V02/"M2-B3-B1"/"数据"/"原生栅格"
ORIGIN=Transformer.from_crs(4326,32649,always_xy=True).transform(113.2925,23.0996)


def tube(mesh, points, radii, sides, phase=0.):
    frames=[]
    for center, direction, radius in zip(points,np.gradient(points,axis=0),radii):
        tangent=normalize(direction)
        v=np.array([1.,0.,0.]) if abs(tangent[2])>.85 else np.array([0.,0.,1.])
        normal=normalize(np.cross(tangent,v))
        cross=normalize(np.cross(tangent,normal))
        frames.append([
            center+radius*(normal*cos(j*2*pi/sides+phase)+cross*sin(j*2*pi/sides+phase))
            for j in range(sides)
        ])
    for a,b in zip(frames,frames[1:]):
        for j in range(sides):
            k=(j+1)%sides
            mesh.add([a[j],a[k],b[k]],0)
            mesh.add([a[j],b[k],b[j]],0)
    for center,ring in ((points[0],frames[0][::-1]),(points[-1],frames[-1])):
        for j in range(sides):
            mesh.add([center,ring[j],ring[(j+1)%sides]],0)


def spline(a,b,c,d,count):
    t=np.linspace(0.,1.,count)[:,None]
    return a*(1-t)**3+3*b*(1-t)**2*t+3*c*(1-t)*t*t+d*t**3


def broadleaf(mesh, center, length, spread, angle, inclination):
    direction=normalize(np.array([cos(angle),sin(angle),inclination]))
    cross=np.array([-sin(angle),cos(angle),.0])
    lengthwise=direction*length
    half=spread*.5*cross
    bend=np.array([0.,.0,.14*spread])
    base=center-lengthwise*.54
    neck=center-lengthwise*.27+bend
    b1=neck-half*.67
    b2=neck+half*.67
    m1=center-half
    m2=center+half
    tip=center+lengthwise*.48-bend*.70
    mesh.add([base,b1,neck],0)
    mesh.add([base,neck,b2],0)
    mesh.add([neck,b1,m1],0)
    mesh.add([neck,m1,center+bend],0)
    mesh.add([neck,center+bend,m2],0)
    mesh.add([neck,m2,b2],0)
    mesh.add([center+bend,m1,tip],0)
    mesh.add([center+bend,tip,m2],0)


def foliage(stem, h, reach, index, corridor):
    rng=np.random.default_rng(12126+index*397)
    wood, crown, deep = Output(), Output(), Output()
    z_axis=np.array([0.,0.,1.])
    base=stem-.068*z_axis
    sway=rng.normal(0.,1.,3)
    sway[2]=0.
    sway=normalize(sway)
    lean=rng.uniform(.11,.28)
    upper=stem+h*.84*z_axis+lean*reach*sway
    trunk=spline(base,stem+h*.22*z_axis-.14*reach*sway,stem+h*.59*z_axis+.19*reach*sway,upper,16)
    r0=.029*h+.045
    tube(wood,trunk,r0*np.geomspace(1.28,.13,len(trunk)),13,.19)
    for k in range(4):
        a=k*2*pi/4.+rng.uniform(-.29,.29)
        dig=np.array([cos(a),sin(a),0.])
        start=stem+dig*r0*.33+.11*z_axis
        end=stem+dig*r0*(1.23+rng.random()*.73)-.087*z_axis
        root=spline(start,start+dig*r0*.43,end+.070*z_axis,end,8)
        tube(wood,root,np.geomspace(.52*r0,.065*r0,len(root)),10,.21)

    laid=0
    crown_cap=stem[2]+h+.30
    clearance=stem[2]+2.64
    for arm in range(9):
        azimuth=arm*2*pi/9+rng.uniform(-.32,.32)
        radial=np.array([cos(azimuth),sin(azimuth),0.])
        tangent=np.array([-sin(azimuth),cos(azimuth),0.])
        root=trunk[7+arm%6]
        finish=stem+radial*reach*rng.uniform(.50,.97)+z_axis*h*rng.uniform(.65,.89)+sway*reach*.13
        branch=spline(root,root+radial*reach*.29+z_axis*h*.035,finish-z_axis*h*.085,finish,13)
        tube(wood,branch,np.geomspace(r0*rng.uniform(.32,.45),.016,len(branch)),10,.33)
        for side_index in range(6):
            start=branch[5+side_index]
            side=tangent*(1 if side_index%2 else -1)
            bud=start+side*reach*rng.uniform(.18,.37)+radial*reach*rng.uniform(.12,.27)+z_axis*h*rng.uniform(.06,.14)
            bud[2]=min(bud[2],crown_cap-.38)
            branchlet=spline(start,start+radial*reach*.10,bud-z_axis*.28,bud,6)
            tube(wood,branchlet,np.geomspace(.034,.0035,len(branchlet)),7,.61)
            # Layer the high crown with leaf clusters at different depths and sizes.
            radii=reach*np.array([rng.uniform(.12,.23),rng.uniform(.13,.24),rng.uniform(.095,.165)])
            for leaf_i in range(137):
                phi=leaf_i*2.399963+rng.uniform(-.20,.20)
                z_dir=rng.uniform(-.76,1.)
                r_dir=np.sqrt(1.-z_dir*z_dir)
                offset=np.array([cos(phi)*r_dir,sin(phi)*r_dir,z_dir])
                p=branchlet[-1]+offset*radii*rng.uniform(.36,1.17)
                if p[2]>crown_cap or (p[2]<clearance and corridor.covers(Point(*p[:2]))):
                    continue
                broadleaf(deep,p,rng.uniform(.23,.36),rng.uniform(.105,.178),phi+rng.uniform(-.5,.5),
                          rng.uniform(-.43,.42))
                laid+=1
            for cluster in range(3):
                core=branchlet[3+cluster]+side*(cluster-1)*.2
                step=reach*rng.uniform(.15,.28)
                for _ in range(54):
                    vector=normalize(rng.normal(0.,1.,3))*rng.random()**.41
                    p=core+vector*np.array([step,step,.70*step])
                    if p[2]>crown_cap:
                        continue
                    if p[2]<clearance and corridor.covers(Point(*p[:2])):
                        continue
                    broadleaf(crown,p,rng.uniform(.155,.285),rng.uniform(.075,.141),
                              rng.uniform(0.,2*pi),rng.uniform(-.55,.48))
                    laid+=1
    return wood,crown,deep,laid


def probe_raster(dataset, xy, radius):
    project=Transformer.from_crs(32649,dataset.crs,always_xy=True)
    x,y=xy
    vectors=[(i,j) for i in np.arange(-radius,radius+.01,.85)
             for j in np.arange(-radius,radius+.01,.85) if i*i+j*j<=radius*radius]
    cells=[project.transform(ORIGIN[0]+x+a,ORIGIN[1]+y+b) for a,b in vectors]
    return np.asarray([z[0] for z in dataset.sample(cells)])


def build():
    cfg=load(ROOT/"精修参数.json")
    geom=load(ROOT/"R03精修几何.json.gz")
    saved=load(ROOT/"R02保存版局部网格.json.gz")
    rows={r["name"]:r for r in saved["meshes"]}
    shap=geom["coverage"]
    corridor=sh.union_all([shape(shap[key]) for key in ("old_paving","main","south","north","street")])
    protected=corridor.union(shape(shap["lake"])).union(shape(shap["terrace"]))
    grounds=[terrain(r) for r in geom["replace_objects"] if rows[r["source_name"]]["role"] in {
        "local_grade","local_terrain","seam_terrain"}]
    grounds.extend(terrain(r) for r in geom["new_meshes"] if r["role"]=="local_grade")
    placements=[]
    objects=[]
    with rasterio.open(DATASET/"Canopy_B3A01.tif") as canopy, rasterio.open(DATASET/"WorldCover_B3A01.tif") as cover:
        for i,row in enumerate(cfg["canopy_trial_anchors"],1):
            xy=row["xy"]
            if Point(xy).distance(protected)<.59:
                raise ValueError(f"试配树脚与实际走廊冲突 {xy}")
            samples=probe_raster(canopy,xy,2.72)
            frac=float(np.mean(samples>=3.))
            if frac<.67:
                raise ValueError(f"树冠栅格缺少这处高度支持 {xy}")
            value=float(np.quantile(samples,.86))
            support=max((z for s in grounds if (z:=top_at(s,xy,required=False)) is not None),default=None)
            if support is None:
                raise ValueError(f"试配树脚缺少可复核地面 {xy}")
            stem=np.asarray([*xy,support])
            h=float(np.clip(value,5.1,14.6))
            area=probe_raster(cover,xy,4.0)
            cover_codes={str(int(code)):int(np.count_nonzero(area==code)) for code in np.unique(area)}
            wood,crown,inner,leaf_count=foliage(stem,h,h*row["width_ratio"],i,corridor)
            clearance=stem[2]+2.54
            low=[p for p in wood.vertices if p[2]<clearance]
            if any(corridor.covers(Point(*p[:2])) for p in low):
                raise ValueError(f"试配乔木的枝干占用步道通行带 {xy}")
            trunk_id=PREFIX+f"canopy-trial-{i:02}-trunk"
            for tag,color,mesh,key,role in (
                ("枝干","#8b856f",wood,trunk_id,"trunk"),
                ("叶片",("#8b9a73","#89986f","#8a9873")[i%3],crown,PREFIX+f"canopy-trial-{i:02}-leaf","leaf"),
                ("内层叶片","#7b8f68",inner,PREFIX+f"canopy-trial-{i:02}-groups","foliage"),
            ):
                objects.append({"id":key,"name":f"林荫试配 {i:02} · {tag}","role":"visual_canopy_"+role,
                   "source_ids":["META-WRI-CHM","PHOTO26-44","PHOTO2014"],"hex":color,
                   "vertices":mesh.vertices,"faces":mesh.faces})
            placements.append({
                "trunk_id":trunk_id,"foot_xyz":list(stem),"status":"artist_placed_canopy_trial",
                "nearest_protected_surface_m":Point(xy).distance(protected),
                "canopy_reference_p86_m":value,"canopy_design_h_m":h,"chm_samples":len(samples),
                "chm_fraction_ge_3m":frac,"worldcover_classes_at_samples":cover_codes,
                "leaf_primitives":leaf_count,
            })
    with gzip.open(ROOT/"林荫试配几何.json.gz","wt",encoding="utf-8",compresslevel=5) as stream:
        json.dump({"placements":placements,"objects":objects},stream,ensure_ascii=False,separators=(",",":"))
    (ROOT/"林荫试配记录.json").write_text(json.dumps(placements,ensure_ascii=False,indent=2)+"\n","utf-8")
    print(json.dumps({"groups":len(placements),"leaves":sum(p["leaf_primitives"] for p in placements)},ensure_ascii=False))


if __name__=="__main__":
    build()
