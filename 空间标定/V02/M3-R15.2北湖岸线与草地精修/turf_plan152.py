"""Prepare a continuous, spatially clipped short-turf distribution and habitat field."""
import math

import numpy as np
from PIL import Image
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy.ndimage import distance_transform_edt, gaussian_filter
import shapely
from shapely.geometry import box, shape

from site152 import CHECK, CTX, DATA, EXTENT, HALL, R09, R151, ROAD, WORK, read, write

STEP=.2
X0,Y0,X1,Y1=EXTENT
NROW,NCOL=round((Y1-Y0)/STEP),round((X1-X0)/STEP)
AFFINE=from_origin(X0,Y1,STEP,STEP)


def merged(polys):
    return shapely.union_all(polys,grid_size=.002)


def polygon_shapes(tri,keep):
    values=shapely.polygons(tri[keep,:,:2])
    return values[shapely.area(values)>2.e-7]


def domain():
    index=read(R151/"工作/R15真实表面索引.json")["surfaces"]
    data=np.load(R151/"工作/R15真实表面三角组.npz")
    soft=[]
    hard=[]
    mixed=[]
    rough_context=[]
    extent=box(X0,Y0,X1,Y1)
    banks=read(DATA/"北湖岸线版本.geojson")["features"]
    lake=shape(banks[3]["geometry"])
    for token,s in index.items():
        xyz=data[token]
        if s["level"] not in (0,None) or not len(xyz):
            continue
        cid=s["id"]
        if not cid.startswith("R15/") and cid not in (HALL,"SITE-graded-surface"):
            # Already refined southern scene owns the opposite side of the seam.
            continue
        m=data[token+"_material"]
        all_faces=np.ones(len(m),bool)
        if cid in (CTX,ROAD,"SITE-graded-surface"):
            slot={CTX:1,ROAD:7,"SITE-graded-surface":0}[cid]
            soft.append(merged(polygon_shapes(xyz,m==slot)))
            hard.append(merged(polygon_shapes(xyz,m!=slot)))
        elif cid.endswith("/withheld_planting"):
            soft.append(merged(polygon_shapes(xyz,all_faces)))
        elif cid.endswith("/registered_context"):
            rough_context.append(merged(polygon_shapes(xyz,all_faces)))
        elif cid in (HALL,"R15/NORTH/R07-PAVING-UNITS","R15/NORTH/PLAZA-BEARING-DECK",
                     "R15/CITY/GROUND/edge_paving","R15/CITY/GROUND/city_ground"):
            mixed.append(merged(polygon_shapes(xyz,all_faces)))
        elif cid!="R15/CONTEXT/NORTH-LAKE":
            hard.append(merged(polygon_shapes(xyz,all_faces)))
    reads=read(R151/"场地数据/北湖北门地表与冠群.geojson")["features"]
    beds=merged([shape(f["geometry"]) for f in reads if f["properties"].get("display_class") in (1,2)])
    mulch=merged([shape(f["geometry"]) for f in reads if f["properties"].get("display_class")==2])
    hardwalk=merged([shape(f["geometry"]) for f in reads if f["properties"].get("id") in
                    ("北门中轴通行","北门侧向步行带","学人馆环湖侧通路与门前铺地")])
    ref=read(R09/"冻结空间索引.json")
    buildings=merged([shape(f["shape"]).intersection(extent) for f in ref["mass_outlines"]]+
                    [shape(f["geometry"]) for f in read(R151/"../M3-园北路北门滨江衔接R15/北门/室内地表保护域.geojson")["features"]])
    water=merged([shape(f["geometry_local"]).intersection(extent) for f in ref["water"] if f["osm_id"]!="way/291549766"]+[lake])
    hard=merged(hard)
    # The mixed upper garden lies on its own deck. Subsurface tunnel triangles are excluded above.
    mixed=merged(mixed)
    main=merged(soft).difference(mixed.buffer(.006))
    # The sketched north approach is a planting guide on the deck and hotel site.
    # On the existing street mesh the actual stone and asphalt faces determine the edge.
    main=main.union(beds.intersection(mixed).difference(hardwalk)).difference(hard).difference(water).difference(buildings.buffer(.10)).intersection(extent)
    reference=merged(rough_context).difference(hard.union(water).union(buildings)).intersection(extent)
    return main,reference,mulch.intersection(main),lake


def field(g):
    return rasterize([(g,1)],out_shape=(NROW,NCOL),transform=AFFINE,dtype=np.uint8).astype(bool)


def bins(x,y):
    col=np.clip(np.floor((x-X0)/STEP).astype(int),0,NCOL-1)
    row=np.clip(np.floor((Y1-y)/STEP).astype(int),0,NROW-1)
    return row,col


def shade_grid():
    c=np.zeros((NROW,NCOL),np.float32)
    trees=read(R151/"复核/R15.1装配记录.json")["landscape"]["trees"]
    for q in trees:
        x,y,z=q["xyz_m"]
        a,b=q["radii_m"]
        limit=max(a,b)*1.3
        r0,u0=bins(x-limit,y+limit)
        r1,u1=bins(x+limit,y-limit)
        yy=Y1-(np.arange(r0,r1+1)[:,None]+.5)*STEP-y
        xx=X0+(np.arange(u0,u1+1)[None,:]+.5)*STEP-x
        ang=math.radians(q["bearing_deg"])
        d=((xx*np.cos(ang)+yy*np.sin(ang))/a)**2+((-xx*np.sin(ang)+yy*np.cos(ang))/b)**2
        weight=np.clip(1.-.72*d,0,1)*(.48 if q["habit"]=="palm" else .84)
        reg=c[r0:r1+1,u0:u1+1]
        np.copyto(reg,1.-(1.-reg)*(1.-weight))
    return c


def make_field(g,ref,soil,shore):
    stand,muted=field(g),field(ref)
    area=stand|muted
    tree=shade_grid()
    humus=gaussian_filter(field(soil).astype(np.float32),4)
    dist=distance_transform_edt(~field(shore))*STEP
    wet=np.exp(-dist/3.8).astype(np.float32)
    yy,xx=np.indices(stand.shape,sparse=True)
    xm=X0+(xx+.5)*STEP
    ym=Y1-(yy+.5)*STEP
    climate=.44+.17*np.sin(xm*.47+ym*.15)+.16*np.cos(ym*.73-xm*.23)+.13*np.sin(xm*1.13+ym*.29)
    # A brighter, densely planted margin in the photograph, with dry litter behind deeper canopy.
    habitat=np.clip(.67*tree+.45*humus+.12*climate-.17*wet,0,1)
    pixels=np.stack((area,habitat,wet),axis=2)
    Image.fromarray(np.uint8(np.clip(pixels,0,1)*255)).save(DATA/"短草根层与环境分区.png")
    return stand,habitat,dist


def placement(geom,lawn,habitat,dist):
    rng=np.random.default_rng(152314)
    sep=.455
    y=Y0+np.arange(math.ceil((Y1-Y0)/(sep*.8660254)))*sep*.8660254
    x=X0+np.arange(math.ceil((X1-X0)/sep))*sep
    x,y=np.meshgrid(x,y)
    x+=((np.arange(len(x))%2)*sep*.5)[:,None]
    x+=rng.uniform(-sep*.095,sep*.095,x.shape)
    y+=rng.uniform(-sep*.095,sep*.095,y.shape)
    x,y=x.ravel(),y.ravel()
    good=shapely.intersects_xy(geom,x,y)
    x,y=x[good],y[good]
    r,c=bins(x,y)
    cl=distance_transform_edt(lawn)*STEP
    # Only edge candidates pay the cost of an exact vector distance.
    safe=cl[r,c].copy()
    edge=safe<1.
    simple=geom.boundary
    tree=shapely.STRtree(shapely.get_parts(shapely.segmentize(simple,max_segment_length=1.2))
                          if simple.geom_type=="LineString" else list(simple.geoms))
    if edge.any():
        sequence,dd=tree.query_nearest(shapely.points(x[edge],y[edge]),return_distance=True,all_matches=False)
        safe[np.flatnonzero(edge)[sequence[0]]]=dd
    # Dense, overlapping feathered round seed patches in the interior. Two smaller sizes
    # populate the thin border that a full-width patch cannot safely occupy.
    keep=safe>=.245
    xx,yy,rad=[a[keep] for a in (x,y,np.minimum(.465,safe-.018))]
    outline=geom.boundary
    rows=[]
    for line in (list(outline.geoms) if hasattr(outline,"geoms") else [outline]):
        if line.length<.20:
            continue
        stations=np.arange(.05,line.length,.153)
        p=shapely.get_coordinates(shapely.line_interpolate_point(line,stations))
        q=shapely.get_coordinates(shapely.line_interpolate_point(line,np.minimum(stations+.025,line.length)))
        tang=q-p
        mag=np.linalg.norm(tang,axis=1)
        norm=np.column_stack((-tang[:,1],tang[:,0]))/np.maximum(mag[:,None],1e-8)
        direction=np.where(shapely.intersects_xy(geom,*(p+norm*.023).T),1.,-1.)
        for shift,spread in ((.092,.069),(.228,.122)):
            pos=p+norm*(direction*(shift+rng.uniform(-.011,.011,len(q))))[:,None]
            rows.append(np.column_stack((pos,np.full(len(pos),spread))))
    if rows:
        candidates=np.vstack(rows)
        pts=shapely.points(candidates[:,:2])
        ids,dd=tree.query_nearest(pts,return_distance=True,all_matches=False)
        valid=(dd>candidates[ids[0],2]+.006)&shapely.intersects_xy(geom,*candidates[ids[0],:2].T)
        border=candidates[ids[0][valid]]
        xx=np.r_[xx,border[:,0]]; yy=np.r_[yy,border[:,1]]; rad=np.r_[rad,border[:,2]]
    r,c=bins(xx,yy)
    shade=habitat[r,c]
    wet=np.exp(-dist[r,c]/3.9)
    form=rng.random(len(xx))
    style=np.where(form<.86*shade,1,np.where(form>.86+.1*wet,2,0))
    rotation=.95*np.sin(xx*.63+yy*.32)+1.7*np.cos(yy*.23-xx*.13)+rng.normal(0,.58,len(xx))
    factor=np.clip(.93+.23*shade+.15*wet+.14*np.sin(xx*.89+yy*.21)+rng.normal(0,.11,len(xx)),.59,1.46)
    # Four editable variants per habitat with a stable, position-specific direction.
    short=rad<.18
    index=style*4+rng.integers(0,4,len(rad))
    np.savez_compressed(DATA/"短草连续分布.npz",xy=np.column_stack((xx,yy)).astype("f"),
        radius=rad.astype("f"),style=style.astype("i1"),index=index.astype("i1"),orientation=rotation.astype("f"),
        height=factor.astype("f"),seed=rng.random(len(xx)).astype("f"))
    return {"mature_patch_centres":int((~short).sum()),"fine_border_centres":int(short.sum()),
            "patch_count":len(xx),"annotated_lawn_area_m2":round(geom.area,1)}


def run():
    g,ref,mulch,lake=domain()
    for geom in (g,ref):
        assert geom.is_valid
    (DATA/"草地有效范围.wkb").write_bytes(shapely.to_wkb(g))
    field0,shade,dist=make_field(g,ref,mulch,lake)
    stats=placement(g,field0,shade,dist)
    stats.update({"display_PBR_only_context_area_m2":round(ref.area,2),"dense_shade_bed_m2":round(mulch.area,2),
                  "original_patch_centres":22616+3534,"distribution":"feathered overlapping shoots on triangular spacing plus exact polygon border distances"})
    write(CHECK/"短草连续覆盖规划.json",stats)
    print(stats,flush=True)


if __name__=="__main__":
    run()
