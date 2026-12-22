"""Soften the exposed adjacent-site transition while keeping the two wall-foot cases isolated."""

from math import ceil

import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.interpolate import RegularGridInterpolator
from shapely.geometry import Point, box, mapping, shape
import shapely as sh

from fit_campus import palette_add, smooth, zip_compact
from mesh_fields import (
    ROOT, MAP, M2, CampusTIN, Output, append_arrays, expect_z, load, shape2d, triangles, write,
)


def run(root):
    info=load(root/"全校园空间要素.json")
    if "site_joins" in info:
        raise ValueError("地表接点已处理；从 fit_campus.py 的独立输出重新计算")
    campus=load(M2/"校内空间数据.json")
    previous=load(MAP/"地表合成记录.json")["overlapping_site_edge_gaps_over_8cm"]
    protection=sh.union_all([shape(o["shape"]) for o in campus["mass_outlines"]])
    archive=root/"全校园连续地表.npz"
    with np.load(archive) as acc:
        source=CampusTIN({"vertices":acc["vertices"],"faces":acc["faces"],"materials":info["surface_palette"]})
    revisions=[]
    terrain=[]
    masks=[]
    code=palette_add(info["surface_palette"],"建筑场地间 · 干侧地形过渡","#a4ad97")
    for row in previous:
        xy=np.asarray(row["xy_m"])
        distance=protection.distance(Point(xy))
        entry=row|{"distance_to_existing_outline_m":distance,"state":"preserve_existing_wall_foot_level_pending"}
        if distance<9.0:
            revisions.append(entry)
            continue
        radius=6.3
        region=Point(xy).buffer(radius,quad_segs=24)
        field=source.surface(region,margin=3.5)
        x0,y0,x1,y1=region.bounds
        spacing=.36
        x=np.linspace(x0-2.,x1+2.,ceil((x1-x0+4.)/spacing)+1)
        y=np.linspace(y0-2.,y1+2.,ceil((y1-y0+4.)/spacing)+1)
        terrain_grid=np.array([[expect_z(field,(a,b)) for b in y] for a in x])
        blend_grid=gaussian_filter(terrain_grid,sigma=3.15,mode="nearest")
        gradient=RegularGridInterpolator((x,y),blend_grid,bounds_error=True)
        samples={}

        def elevation(p):
            key=(round(p[0],6),round(p[1],6))
            if key not in samples:
                z=expect_z(field,p)
                weight=smooth((radius-np.linalg.norm(np.asarray(p)-xy))/2.68)
                target=float(gradient([p])[0])
                samples[key]=(z,z+(target-z)*weight)
            return samples[key][1]

        model=Output()
        used=[]
        fill=0.
        cut=0.
        for a in np.arange(x0,x1,.34):
            for b in np.arange(y0,y1,.34):
                cell=shape2d(region.intersection(box(a,b,a+.34,b+.34)))
                for tri in triangles(cell):
                    z=[elevation(p) for p in tri]
                    diff=np.asarray(z)-np.asarray([expect_z(field,p) for p in tri])
                    area=Polygon_area(tri)
                    model.add([(*p,c) for p,c in zip(tri,z,strict=True)],code)
                    used.extend(diff)
                    fill+=area*np.maximum(diff,0.).mean()
                    cut+=area*np.maximum(-diff,0.).mean()
        if max(abs(min(used)),max(used))>.37:
            raise ValueError("开敞处接地补片超出试显幅度")
        controls=[]
        adjacent=[]
        for direction in np.eye(2):
            a,b=xy-.08*direction,xy+.08*direction
            za,zb=elevation(a),elevation(b)
            adjacent.append(abs(za-zb))
            for p,z in ((a,za),(b,zb)):
                controls.append({"name":"激光光学大楼与陆佑堂之间的开敞地面","kind":"site_join",
                                 "xyz":[*p,z]})
        if max(adjacent)>.075:
            raise ValueError("开敞区的接地试显仍不连续")
        info["controls"].extend(controls)
        entry.update({"state":"independent_display_grade_transition",
                      "area_m2":region.area,"max_display_fill_m":max(0.,max(used)),
                      "max_display_cut_m":max(0.,-min(used)),"approx_fill_m3":fill,"approx_cut_m3":cut,
                      "across_diagnostic_at_16cm_m":adjacent,"edit_polygon":mapping(region)})
        revisions.append(entry)
        masks.append(region)
        terrain.append(model)
    if masks:
        verts,faces,remainder=source.outside(masks)
        for layer in [remainder,*terrain]:
            verts,faces=append_arrays(verts,faces,layer.vertices,layer.faces)
        verts,faces=zip_compact(verts,faces)
        np.savez_compressed(archive,vertices=verts.astype(np.float32),faces=faces.astype(np.int32))
        info["terrain_vertices"],info["terrain_faces"]=len(verts),len(faces)
    info["site_joins"]=revisions
    write(root/"全校园空间要素.json",info)
    write(root/"建筑外场接地复核.json",revisions)
    print([(r["part_id"],r["state"]) for r in revisions],flush=True)


def Polygon_area(points):
    a,b,c=np.asarray(points)
    d,e=b-a,c-a
    return abs(d[0]*e[1]-d[1]*e[0])*.5


if __name__=="__main__":
    run(ROOT)
