"""Fit two honest display options: local earth relief and a single lowered West Lake."""

from collections import defaultdict
import math
import numpy as np
import shapely as sh
from shapely.geometry import LineString,Point,Polygon,box,mapping
from dining_shore_data import DATA,DIAG,GROUND_ID,MASK,PLAN,PLANTS,TABLE,TREES,read,write,xy,uv


ORIGINAL_Z=12.901601644735088
TRIAL_Z=11.78
LOWER_FOOT=11.61
P=Polygon([(-.42,11.2),(22.45,10.82),(24.05,12.52),(23.5,16.6),(21.7,18.2),
           (17.5,18.43),(11.,18.65),(4.5,18.9),(.02,18.83),(-.45,17.0)])
BAY=Polygon([(0.45,19.95),(0.22,14.2),(1.06,12.18),(5.5,12.15),(11.8,12.04),
             (18.5,12.06),(22.62,12.28),(23.18,13.15),(22.80,15.95),
             (20.1,19.55),(19.05,20.95),(1.6,20.95)])


def polygons(g):
    if g.geom_type=="Polygon":
        if g.area>1.e-8:
            yield g
    elif hasattr(g,"geoms"):
        for p in g.geoms:
            yield from polygons(p)


def world(geometry):
    return sh.transform(geometry,lambda a:np.asarray([xy(u,v) for u,v in a]))


def profile(points,a):
    n=np.cross(a[1]-a[0],a[2]-a[0])
    if abs(n[2])<1e-10:
        raise ValueError("已选岸体有垂直三角")
    return a[0,2]-(points-a[0,:2])@(n[:2]/n[2])


def window_grid(g,spacing):
    a,b,c,d=g.bounds
    for u in np.arange(spacing*math.floor(a/spacing),c,spacing):
        for v in np.arange(spacing*math.floor(b/spacing),d,spacing):
            q=sh.intersection(g,box(u,v,u+spacing,v+spacing),grid_size=.000001)
            yield from polygons(q)


def tris(geometry,spacing=None):
    items=window_grid(geometry,spacing) if spacing else polygons(geometry)
    for patch in items:
        for t in polygons(sh.constrained_delaunay_triangles(patch)):
            if t.area>2e-8:
                yield np.asarray(sh.orient_polygons(t).exterior.coords)[:3]


def weight(distance,wide):
    p=np.minimum(1.,np.maximum(0.,distance/wide))
    return p*p*(3.-2.*p)


def relief(xy_,old,mode,cut,extra):
    d=sh.distance(sh.points(xy_),cut.boundary)
    u,v=xy_.T
    old_foot=11.641+.00026*(u-2.14)-.024*(v-13.27)
    if mode=="low":
        in_wet=sh.distance(sh.points(xy_),extra.boundary)
        w1=weight(in_wet,1.12)*sh.contains_xy(extra,u,v)
        w0=weight(d,1.36)
        w=np.maximum(w0,w1)
        target=np.minimum(old_foot,LOWER_FOOT+.021*np.clip((v-15.5),0,3))
        return old+(target-old)*w
    target=old_foot+np.maximum(0,v-15.0)*.23
    return old+(target-old)*weight(d,1.35)


def hold_face(raw):
    shape=Polygon(raw[:,:2])
    return shape if shape.is_valid and shape.area>1e-8 else None


def changed_earth(a,r,cut,extra,mode):
    k=r["key"]
    xyz,ids,idx=a[k],a[k+"_face"],a[k+"_code"]
    selection=np.isin(idx,[0,142] if mode=="local" else [0,142,143])
    xyz,ids,idx=xyz[selection],ids[selection],idx[selection]
    bbox=sh.polygons(xyz[:,:,:2])
    mask=sh.intersects(bbox,cut)&(sh.area(bbox)>1.e-10)
    prepared=[]
    material_loss={}
    total_area=volume=0.
    for original,face,code in zip(xyz[mask],ids[mask],idx[mask]):
        tp=hold_face(original)
        if tp is None:
            continue
        inside=sh.intersection(tp,cut,grid_size=.000001)
        if inside.area<1e-7:
            continue
        outside=sh.difference(tp,cut,grid_size=.000001)
        new=[]
        for selected,spacing in ((outside,None),(inside,.66)):
            for q in tris(selected,spacing):
                base=profile(q,original)
                heights=relief(q,base,mode,cut,extra) if spacing else base
                if spacing:
                    local_area=Polygon(q).area
                    total_area+=local_area
                    volume+=float((base-heights).mean()*local_area)
                    material_loss[int(code)]=material_loss.get(int(code),0)+local_area
                new.append(np.column_stack((q,heights)))
        if new:
            prepared.append({"face":int(face),"original":np.round(original,7).tolist(),
                             "new":np.round(new,7).tolist(),"code":int(code)})
    if len({p["face"] for p in prepared})!=len(prepared):
        raise ValueError("岸体发生相同源面多次切分")
    return prepared,{"area_m2":round(total_area,4),"cut_m3":round(volume,3),"by_code":material_loss}


def remove_old_vertical_reveal(raw,record,bay):
    """Submerge the original 52 mm vertical toe where the newly wetted bay crosses it."""
    token=record["key"]
    xyz,ids,code=raw[token],raw[token+"_face"],raw[token+"_code"]
    altered=[]
    for tri,face in zip(xyz[code==143],ids[code==143]):
        if Polygon(tri[:,:2]).area>1e-10:
            continue
        ends=np.unique(np.round(tri[:,:2],8),axis=0)
        if len(ends)!=2:
            continue
        anchor,tail=ends
        unit=tail-anchor
        length=float(np.linalg.norm(unit))
        segment=LineString(ends)
        crossing=segment.intersection(bay)
        if crossing.length<.025:
            continue
        unit/=length
        profile=Polygon(np.column_stack(((tri[:,:2]-anchor)@unit,tri[:,2])))
        cut_points=[0.,length]
        cut_points.extend(float((p-anchor)@unit) for p in sh.get_coordinates(crossing))
        cut_points.extend(np.arange(.20,length,.20))
        cuts=np.unique(np.clip(cut_points,0,length))
        new=[]
        for left,right in zip(cuts[:-1],cuts[1:]):
            clip=profile.intersection(box(left,11.,right,14.))
            for part in tris(clip):
                pos=anchor+part[:,0,None]*unit
                active=sh.contains_xy(bay,pos[:,0],pos[:,1])
                reach=sh.distance(sh.points(pos),bay.boundary)
                blend=active*weight(reach,.29)
                underwater=LOWER_FOOT+np.maximum(0.,part[:,1]-12.8566)
                z=part[:,1]+(underwater-part[:,1])*blend
                new.append(np.column_stack((pos,z)))
        if new:
            altered.append({"face":int(face),"original":np.round(tri,7).tolist(),
                            "new":np.round(new,7).tolist(),"code":143})
    return altered


def stage_water(a,records):
    water=[]
    ids={}
    for r in records:
        if not r["id"].endswith("/0"):
            continue
        k=r["key"]
        mats=a[k+"_mat"]
        include=np.array(["园西湖" in r["mats"][int(i)] for i in mats])&(a[k+"_code"]==141)
        if not include.any():
            continue
        t=a[k][include]
        f=a[k+"_face"][include]
        water.extend(sh.polygons(t[:,:,:2]))
        ids[r["id"]]=[{"face":int(h),"original":np.round(x,7).tolist(),
                       "new":[np.round(np.column_stack((x[:,:2],np.full(3,TRIAL_Z))),7).tolist()],"code":141}
                      for x,h in zip(t,f)]
        if np.max(abs(t[:,:,2]-ORIGINAL_Z))>.001:
            raise ValueError("原园西湖平水登记不一致")
    contour=sh.union_all(water,grid_size=.00001)
    return contour,ids


def support_feet(a,records,water):
    r=next(r for r in records if r["id"].endswith("/BRIDGE/WESTLAKE/BODY"))
    z=a[r["key"]]
    bottom=z[:,:,2].min()
    feet=sh.union_all(sh.polygons(z[z[:,:,2].max(1)<bottom+.006,:,:2]),grid_size=.00004)
    controls=[]
    for bank in polygons(feet):
        if bank.intersection(water).area>.97*bank.area:
            controls.append({"outline":list(bank.exterior.coords),"height_z":float(bottom+.002),
                             "bed_z":TRIAL_Z-.18,"area_m2":round(bank.area,5)})
    return controls


def sheet(g,z,spacing=None):
    return [np.round(np.column_stack((t,np.broadcast_to(z(t),(3,)))),7).tolist() for t in tris(g,spacing)]


def main():
    r=read(TABLE)["records"]
    raw=np.load(DATA)
    ground=next(x for x in r if x["id"]==GROUND_ID)
    water,low=stage_water(raw,r)
    road=sh.union_all([p for x in r if x["id"].endswith("/1")
                       for p in sh.polygons(raw[x["key"]][:,:,:2])],grid_size=.001)
    canopies=[Point(uv(*row["xyz_m"][:2])).buffer(.72) for row in read(TREES)["trees"]]
    shrubs=[]
    for row in read(PLANTS)["planting"]:
        radius=row.get("ground_reserved_radius",row.get("radius",.38))
        pt=Point(uv(*row["xyz"][:2])).buffer(max(.29,radius)+.09)
        if pt.distance(P)<1.1:
            shrubs.append(pt)
    guard=sh.union_all([road.buffer(.22),*canopies,*shrubs],grid_size=.00001)
    cut=sh.difference(sh.difference(P,water,grid_size=.00001),guard,grid_size=.00001)
    bay=sh.difference(BAY,guard,grid_size=.00001)
    bay_new=sh.difference(bay,water,grid_size=.00001)
    # The former wet edge is now inside the return. Do not taper earth back up along it.
    test_cut=sh.difference(sh.union(cut,bay.buffer(.52),grid_size=.00001),guard,grid_size=.00001)
    local,stats=changed_earth(raw,ground,cut,bay_new,"local")
    layer,stats_low=changed_earth(raw,ground,test_cut,bay,"low")
    low[GROUND_ID].extend(layer)
    dry_reveal=remove_old_vertical_reveal(raw,ground,bay)
    low[GROUND_ID].extend(dry_reveal)
    if len({q["face"] for q in low[GROUND_ID]})!=len(low[GROUND_ID]):
        raise ValueError("609同面同时被认作湿底和岸面")
    ring_width=.48
    ring=sh.difference(water,water.buffer(-ring_width),grid_size=.00001)
    ring=sh.difference(ring,bay.buffer(.025),grid_size=.00001)
    ring=sh.difference(ring,sh.union_all(canopies),grid_size=.00001)
    def bank_z(t):
        d=sh.distance(sh.points(t),water.boundary)
        return ORIGINAL_Z-.003-(ORIGINAL_Z-TRIAL_Z+.045)*weight(d,ring_width)
    generated={"returned_water":sheet(bay_new,lambda _:TRIAL_Z,.82),
               "whole_lake_retreat":sheet(ring,bank_z,.48),
               "bridge_feet":support_feet(raw,r,water)}
    footprints=[]
    old_earth=sh.difference(test_cut,water,grid_size=.00001)
    for mode,polygon in (("local_shore",cut),("low_shore",old_earth),("low_water_preview",sh.union(water,bay_new))):
        footprints.append({"type":"Feature","geometry":mapping(world(polygon)),
                           "properties":{"id":mode,"kind":"earth" if "shore" in mode else "water",
                                         "area_m2":round(polygon.area,3)}})
    deltas={"old_water_z":ORIGINAL_Z,"low_water_z":TRIAL_Z,
            "old_area_m2":round(water.area,3),"new_wet_reach_m2":round(bay_new.area,3),
            "old_water_faces":{x:sum(v["code"]==141 for v in values) for x,values in low.items()},
            "receded_ring_area_m2":round(ring.area,3),"bridge_footprints":generated["bridge_feet"],
            "column_visible_height_if_wet_m":round(12.962-TRIAL_Z,4),
            "plants_near_cut_guarded":len(shrubs),"old_vertical_toe_faces_in_return":len(dry_reveal)}
    write(PLAN,{"local":{GROUND_ID:local},"low":low,"added_low_pieces":generated,
                "statistics":{"local":stats,"low":stats_low,"comparison":deltas}})
    write(MASK,{"type":"FeatureCollection","reference":"V01 local east X north Y metres",
                "features":footprints})
    write(DIAG,{"local":stats,"low":stats_low,"comparison":deltas})
    print("SHORE_PLAN",stats,stats_low,deltas,flush=True)


if __name__=="__main__":
    main()
