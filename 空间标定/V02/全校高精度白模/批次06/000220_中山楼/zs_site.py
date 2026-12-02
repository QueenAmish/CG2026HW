"""Campus display terrain and the independently supported 474 site structures."""

from __future__ import annotations

import gzip
import json

import numpy as np
from shapely import constrained_delaunay_triangles
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from zs_common import (EAST_WALL, FRONT_REFS, HERE, L1, N_DOOR_U, NORTH_WALL, PORTAL_CENTRE, PORTAL_END,
                       PORTAL_HI, PORTAL_LO, S_DOOR_U, SOUTH_WALL, STRUCTURE_REFS, TERRAIN_LIMITS,
                       add_box, loft, pieces, prism, rail, slope_slab, stair_strip)
from terrain_surface import HeightField


def load_surface(hall):
    with gzip.open(HERE/"terrain_input.json.gz","rt",encoding="utf-8") as f:
        data=json.load(f)
    return HeightField(np.asarray([hall.local(v) for v in data["vertices"]]),np.empty((0,3)),data["faces"],{})


def emit_ground(hall,field,cut_mask):
    view=box(*TERRAIN_LIMITS)
    remaining=view.difference(cut_mask)
    coords,faces,index=[],[],{}
    for face in sorted(field.tree.query(view,predicate="intersects")):
        for fragment in pieces(field.regions[face].intersection(remaining)):
            for t in constrained_delaunay_triangles(fragment).geoms:
                points=list(t.exterior.coords)[:-1]
                indices=[]
                for x,y in points:
                    k=(round(x,7),round(y,7))
                    if k not in index:
                        index[k]=len(coords)
                        coords.append((x,y,field.z_mapping((x,y),int(face))[0]))
                    indices.append(index[k])
                a,b,c=points
                cross=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
                if len(set(indices))==3 and abs(cross)>1e-10:
                    faces.append(indices if cross>0. else indices[::-1])
    put=hall.component("site.context","site",STRUCTURE_REFS,level="site",walk="support",group="site_ground")
    put("ground",{"vertices":coords,"faces":faces})
    hall.anchor("site.context",12)
    return len(faces),len(coords)


def faceted_surface(put,material,geometry,field,thickness,offset=0.):
    for i in sorted(field.tree.query(geometry,predicate="intersects")):
        for fragment in pieces(field.regions[i].intersection(geometry)):
            if fragment.area<1e-9:
                continue
            put(material,slope_slab(fragment,lambda u,v:field.z_mapping((u,v),int(i))[0]+offset,thickness))


def paving(hall,key,extent,refs,*,stripe=None):
    """Follow the preserved slope. Recess the close joints above an independent bed."""
    u0,v0,u1,v1=extent.bounds
    xs=np.linspace(u0,u1,max(2,int((u1-u0)/1.75)+1))
    ys=np.linspace(v0,v1,max(2,int((v1-v0)/1.37)+1))
    put=hall.component(key,"site",refs,level="site",state="photo_estimated" if stripe is None else "inferred",
                       walk="support",group="site_hardscape")
    for a,b in zip(xs,xs[1:]):
        for c,d in zip(ys,ys[1:]):
            pad=box(a+.005,c+.005,b-.005,d-.005).intersection(extent)
            faceted_surface(put,"paver",pad,hall.field,.058)
        bed=box(a,v0,b,v1).intersection(extent)
        faceted_surface(put,"stone",bed,hall.field,.093,-.011)


def context_roads(hall,blocked):
    refs=("ZS-ROADS24","ZS-R001","V01/校园显示地形")
    occupied=unary_union(blocked)
    added=[]
    sizes={"way/300949478":4.8,"way/300949481":5.0,"way/301016492":5.3}
    for r in hall.campus["nearby_roads"]:
        k=r["osm_id"]
        line=LineString([hall.local((*p,0.))[:2] for p in r["geometry_local"]["coordinates"]])
        band=line.buffer(sizes[k]*.5,quad_segs=12).intersection(box(*TERRAIN_LIMITS)).difference(occupied)
        if band.is_empty:
            continue
        name="site.road."+k.split("/")[-1]
        put=hall.component(name,"site",refs,level="site",state="inferred",walk="support",group="site_hardscape",
                           extra={"source_centerline":k,"width_preview_m":sizes[k]})
        faceted_surface(put,"road",band,hall.field,.091)
        added.append(band)
        occupied=occupied.union(band)
    return added


def east_entry(hall):
    ref=FRONT_REFS+("ZS-R001",)
    toe=33.10
    apron=PORTAL_END
    portal_plan=box(EAST_WALL-.30,PORTAL_LO,apron,PORTAL_HI).difference(hall.footprint)
    front=hall.component("site.east.stone_threshold_and_portico","site",ref,level="site",walk="support",state="photo_estimated",
                         group="site_hardscape")
    for g in pieces(portal_plan):
        front("stone",prism(g,15.91,L1))
    stair=hall.component("site.east.full_centre_steps","stair",ref,level="site",walk="support",state="photo_estimated",
                         group="site_hardscape")
    low=hall.z_at(toe,PORTAL_CENTRE)
    tread=stair_strip(stair,"x",toe,apron,(PORTAL_LO,PORTAL_HI),low,L1,7,body_depth=.53,to_grade=True)
    trim=hall.component("site.east.terrace_low_edgings","site",ref,level="site",group="site_hardscape",walk="obstacle")
    for j,v in enumerate((PORTAL_LO-.42,PORTAL_HI+.42)):
        frames=[]
        for u in np.linspace(apron-.15,toe+.08,25):
            r=np.clip((toe-u)/(toe-apron),0.,1.)
            # Curved cheeks recede at the toe, on the same slope as the upper landing.
            s=v+(.52*(1-r)**2)*(1 if j else -1)
            z=low+(L1-low)*r+.24*r+.033
            frames.append([(u,s-.22,hall.z_at(float(u),s)-.14),(u,s+.22,hall.z_at(float(u),s)-.14),
                           (u,s+.22,z-.035),(u,s-.22,z)])
        trim("stone",loft(frames))
    structures=[portal_plan,box(apron,PORTAL_LO,toe,PORTAL_HI)]
    # The divided approaches in the photograph have separate side flights and recesses.
    for key,lo_v,hi_v in (("south",-27.50,-11.85),("north",15.21,31.29)):
        centre=(lo_v+hi_v)*.5
        lower=hall.z_at(toe,centre)
        side=hall.component("site.east.side_approach."+key,"stair",ref,level="site",state="photo_estimated",walk="support",
                            group="site_hardscape")
        foot=28.82
        run=stair_strip(side,"x",toe,foot,(lo_v,hi_v),lower,L1,7,body_depth=.51,to_grade=True)
        p=box(EAST_WALL-.36,lo_v,foot,hi_v).difference(hall.footprint)
        for g in pieces(p):
            side("stone",prism(g,min(lower,15.83),L1))
        structures.extend((p,box(foot,lo_v,toe,hi_v)))
        hall.contact("east_side_landing_"+key,(27.82,centre,L1))
        hall.stairs.append(dict(id="site.east.side_approach."+key,from_z=lower,to_z=L1,treads=len(run),state="photo_estimated"))
    plaza=box(toe,-28.85,41.1,32.78)
    paving(hall,"site.east.drafted_paving_and_approach_plaza",plaza,ref)
    structures.append(plaza)
    hall.entry_routes["east"]=[(u,PORTAL_CENTRE,hall.z_at(u,PORTAL_CENTRE)) for u in (45.31,42.65,40.04,37.73,35.50,33.75)]+tread+[
        (29.52,PORTAL_CENTRE,L1),(28.82,PORTAL_CENTRE,L1),(27.1,PORTAL_CENTRE,L1),(25.40,PORTAL_CENTRE,L1)]
    hall.contact("east_outer_grade",(40.04,PORTAL_CENTRE,hall.z_at(40.04,PORTAL_CENTRE)))
    hall.contact("east_landing",(27.4,PORTAL_CENTRE,L1))
    hall.stairs.append(dict(id="site.east.full_centre_steps",from_z=low,to_z=L1,treads=len(tread),state="photo_estimated"))
    hall.site["east_step_toe_z_m"]=low
    hall.site["east_step_rise_m"]=(L1-low)/7.
    hall.anchor("site.east.stone_threshold_and_portico",3)
    return structures


def side_entry(hall,key,u0,u1,wall,top,foot,station_u,count,refs):
    datum=hall.z_at(station_u,foot)
    route=hall.component(f"site.{key}.stairs_and_landing","stair",refs,level="site",state="photo_estimated",
                         walk="support",group="site_hardscape")
    steps=stair_strip(route,"y",foot,top,(u0,u1),datum,L1,count,body_depth=.57,to_grade=True)
    a,b=sorted((wall,top));q=box(u0,a,u1,b).difference(hall.footprint)
    for g in pieces(q):
        route("stone",prism(g,datum-.45,L1))
    direction=1. if key=="north" else -1.
    rail_ext=hall.component("site."+key+".handrails","rail",refs,level="site",walk="obstacle",group="site_hardscape")
    for x in (u0+.10,u1-.10):
        rail(rail_ext,[(x,foot,datum),(x,(foot+top)*.5,(datum+L1)*.5),(x,top,L1)],.86)
    # The source step helper returns the full width midpoint. Reuse its exact tread elevations
    # along the actual candidate doorway axis, with the same recorded treads.
    hall.entry_routes[key]=[(station_u,foot+direction*v,hall.z_at(station_u,foot+direction*v)) for v in (1.92,1.08,.33)]+[
        (station_u,y,z) for _,y,z in steps]+[(station_u,(top+wall)*.5,L1),(station_u,wall+direction*.11,L1)]
    hall.contact(key+"_landing",(station_u,(top+wall)*.5,L1))
    hall.contact(key+"_near_grade",(station_u,foot+direction*1.25,hall.z_at(station_u,foot+direction*1.25)))
    hall.stairs.append(dict(id="site."+key+".stairs_and_landing",from_z=datum,to_z=L1,treads=len(steps),state="photo_estimated"))
    return [q,box(u0,min(foot,top),u1,max(foot,top))]


def courtyard_and_parking(hall):
    ref=("ZS-ORTHO25","ZS-L1-CAD21","ZS-ECO21")
    west=box(-42.3,-3.03,6.65,6.94).difference(hall.footprint)
    paving(hall,"site.west.open_courtyard_paving",west,ref,stripe="proposed_pedestrian_path")
    hall.entry_routes["courtyard"]=[(u,2.16,hall.z_at(u,2.16)) for u in np.linspace(-40.9,5.6,37)]
    hall.contact("west_open_court",(-22.1,2.16,hall.z_at(-22.1,2.16)))
    parking=box(-33.21,-39.86,20.88,-34.68)
    paving(hall,"site.south.outdoor_ecological_bays",parking,ref,stripe="outdoor_parking")
    lines=hall.component("site.south.ecological_bay_edge_guide","site",ref,level="site",state="photo_estimated",group="site_hardscape")
    for u in np.linspace(-33.04,20.70,19):
        p=box(u-.026,-39.67,u+.026,-34.93)
        lines("trim",slope_slab(p,lambda x,y:hall.z_at(x,y)+.003,.013))
    return [west,parking]


def build_site(hall):
    field=load_surface(hall)
    hall.field=field
    hall.z_at=lambda u,v:field.z_mapping((u,v))[0]
    outer=east_entry(hall)
    outer+=side_entry(hall,"north",-14.53,3.74,NORTH_WALL,34.13,38.0,N_DOOR_U,4,("ZS-ROADS24","ZS-R001","ZS-ORTHO25"))
    outer+=side_entry(hall,"south",-.97,3.45,SOUTH_WALL,-30.11,-32.50,S_DOOR_U,6,("ZS-L1-CAD21","ZS-ECO21","ZS-R001"))
    outer+=courtyard_and_parking(hall)
    roads=context_roads(hall,[hall.footprint,*outer])
    ntri,nv=emit_ground(hall,field,unary_union([hall.footprint,*outer,*roads]))
    hall.entry_routes["north"]=[(N_DOOR_U,y,hall.z_at(N_DOOR_U,y)) for y in (42.03,41.02)]+hall.entry_routes["north"]
    hall.contact("north_road",(N_DOOR_U,42.03,hall.z_at(N_DOOR_U,42.03)))
    hall.site.update(dict(geographic_terrain_unchanged=True,edited_site_earthwork_fill_m3=0.,edited_site_earthwork_cut_m3=0.,
                          terrain_triangles=ntri,terrain_vertices=nv,site_material_boundary_area_m2=unary_union(outer).area,
                          terrain_profile="Exact planar facets at every patch of the retained frozen triangles",
                          roads_preview_count=len(roads),stairs_and_supports="Local paving and context roads follow native facets. Stairs use independent closed support pieces.",
                          outside_parking_geometry="outside_only_ground_deck_and_bay_division"))
