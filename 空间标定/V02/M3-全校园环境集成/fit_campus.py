"""Prepare the campus-scale hardscape and water display geometry."""

from collections import Counter
from math import ceil, floor
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
from shapely.ops import nearest_points

from mesh_fields import (
    GRID, MAP, M2, R03, ROOT, V02, CampusTIN, Output, append_arrays, copy_area,
    curve_parts, digest, expect_z, height_at, load, polygons, put_gzip, shape2d,
    topo, trim_surface, triangles, write, xy_content,
)


PROJECT=V02.parents[1]
OSM=PROJECT/"资料"/"南校园_OSM快照_2026-11-30.json.gz"
R03_FILE=R03/"园东湖东岸_岸边与步道精修03.blend"
MASTER=MAP/"中山大学南校园_校园地图.blend"
R03_SHA="161a15bae9827af10fd26307b0dc30ad7f1a7b8854cfcee43bdc746661ee539c"
MASTER_SHA="d0db51821f337927b66a27a81f1cc856e4b441402590f51a963c976f6604e368"
ROAD_REFERENCE="SYSU-2022-YIXIAN"


def smooth(t):
    t=float(np.clip(t,0.,1.))
    return t*t*(3.-2.*t)


def accepted_width(value):
    try:
        width=float(str(value).strip().removesuffix("m"))
    except ValueError:
        return None
    return width if .55<=width<=28. else None


def palette_add(palette,name,color):
    palette.append({"name":name,"hex":color})
    return len(palette)-1


def feature(code,name,role,src,mesh,materials):
    return {"id":code,"name":name,"role":role,"sources":src,"materials":materials,
            "vertices":mesh.vertices,"faces":mesh.faces}


def footprint_mask(data):
    return shape2d(sh.union_all([shape(o["shape"]) for o in data["mass_outlines"]],grid_size=GRID))


def area_buffer(line,width):
    return shape2d(line.buffer(width/2.,cap_style="flat",join_style="round"))


def place_stones(field,shape_world,azimuth,pitch,palette,reveal,joint):
    """Cut staggered rectangular units on the exact underlying TIN plane."""
    x0,y0,x1,y1=shape_world.bounds
    guide=np.asarray(azimuth,dtype=float)
    guide/=np.linalg.norm(guide)
    base=np.array([x0,y0])
    basis=np.column_stack([guide,(-guide[1],guide[0])])
    uv=shape2d(sh.transform(shape_world,lambda v:(v-base) @ basis))
    a,b,c,d=uv.bounds
    across=pitch*.74
    jj=np.arange(floor(b/across),ceil(d/across))
    ii=np.arange(floor(a/pitch)-1,ceil(c/pitch)+1)
    i,j=np.meshgrid(ii,jj)
    shifts=(j.ravel()%2) * pitch*.5
    u=i.ravel()*pitch+shifts
    v=j.ravel()*across
    cells=sh.box(u+joint*.5,v+joint*.5,u+pitch-joint*.5,v+across-joint*.5)
    keep=sh.intersects(cells,uv)
    cut=sh.buffer(sh.intersection(cells[keep],uv,grid_size=GRID),0)
    good=sh.area(cut)>.016
    pieces=sh.transform(cut[good],lambda p:p @ basis.T+base)
    out=Output()
    plan=[]
    codes=(i.ravel()[keep][good]*3+j.ravel()[keep][good])%len(palette)
    from shapely.strtree import STRtree
    links=STRtree(pieces).query(field.xy,predicate="intersects")
    if links.size:
        parents,children=links
        overlaps=sh.intersection(pieces[children],field.xy[parents],grid_size=GRID)
        material=np.asarray(palette)[codes[children]]
        for face,tr,code in zip(overlaps,parents,material,strict=True):
            if face.area<=5e-8:
                continue
            for f in triangles(shape2d(face)):
                out.add([(*p,field.z(p,tr)+reveal) for p in f],int(code))
        # The retaining edge of a stone is modeled where the stone face opens into a joint.
        for i,poly in enumerate(pieces):
            rgba=int(palette[int(codes[i])])
            for p in polygons(poly):
                c=p.representative_point().coords[0]
                z=height_at(field,c)
                if z is not None:
                    plan.append([*c,z+reveal])
                ring=p.exterior.segmentize(pitch*.46)
                for a,b in zip(ring.coords,list(ring.coords)[1:]):
                    za=height_at(field,a); zb=height_at(field,b)
                    if za is None or zb is None:
                        continue
                    pair=[(*a,za-.004),(*b,zb-.004),(*b,zb+reveal),(*a,za+reveal)]
                    out.add(pair[:3],rgba)
                    out.add([pair[0],pair[2],pair[3]],rgba)
    return out,len(pieces),plan


def road_nodes(line, step=40.0):
    for part in curve_parts(line):
        amount=max(1,ceil(part.length/step))
        samples=np.linspace(0,part.length,amount+1)
        for a,b in zip(samples,samples[1:]):
            p=np.array(part.interpolate(a).coords[0])
            q=np.array(part.interpolate(b).coords[0])
            v=q-p
            length=np.linalg.norm(v)
            if length>.35:
                yield p,q,v/length


def station_gate(point,forward):
    sideways=np.array([-forward[1],forward[0]])*90.
    along=160.*forward
    a,b=point-sideways,point+sideways
    return Polygon([a,b,b+along,a+along])


def new_road_surfaces(cfg,tin,geo,tags,campus,buildings,water,eastbox,palette):
    stone=palette_add(palette,"文献支持 · 花岗岩承托与缝面","#b6af9f")
    floor_colors=[("暖灰花岗岩","#ccc3b0"),("浅灰花岗岩","#c9c1ad"),("石灰灰","#cfc7b9")]
    stones=[palette_add(palette,*item) for item in floor_colors]
    concrete=palette_add(palette,"文献支持 · 混凝土校道","#b4b7b0")
    asphalt=palette_add(palette,"文献支持 · 园东路沥青","#899494")
    nominal=load(M2/"体量参数.json")["nominal_road_widths_m"]
    named={o["osm_id"]:o for o in geo["roads"] if o["name"]}
    pavement,overrides,drawn,controls=[],[],[],[]
    exclusions=shape2d(sh.union_all([eastbox,water,buildings.buffer(.11)],grid_size=GRID))
    already=exclusions
    rows=[]
    source_modes=load(M2/"全校园体量统计.json")["road_mode_counts"]
    special_specs=[
        ("way/539998329","逸仙路南端",8.5,"granite",None),
        ("way/539998327","逸仙路南段",8.5,"granite",None),
        ("way/300949482","逸仙路东西景观道",4.0,"granite",None),
        ("way/1554389150","逸仙路北湖西侧",4.0,"granite",None),
        ("way/300917758","逸仙路北湖东侧",4.0,"granite",None),
        ("way/301016481","岭南路西段",5.0,"granite",box(-900,-80,40.2,190.)),
        ("way/301016481","岭南路东段",None,"granite",box(40.2,-80,650,190.)),
        ("way/301016548","松园路",None,"granite",None),
        ("way/301016547","康乐路",None,"concrete",None),
        ("way/301016542","园东路",None,"asphalt",None),
    ]
    detailed={}
    for src,caption,official,style,bound in special_specs:
        row=named[src]
        way=shape(row["geometry_local"])
        source=tags.get(src,{})
        known=accepted_width(source.get("width"))
        width=official or known or nominal.get(source.get("highway",""),3.5)
        if bound is not None:
            way=way.intersection(bound)
        if way.is_empty:
            continue
        target=shape2d(area_buffer(way,width).intersection(campus).difference(already))
        if target.area<.10:
            continue
        field=tin.surface(target)
        # A documented road can cross an older building-site display patch. Use its saved grade
        # for the full corridor and protect the actual building footprint already cut out above.
        if official:
            hard=xy_content(field,target,lambda codes:~np.isin(codes,[3,4,5]))
        else:
            hard=xy_content(field,target,lambda codes:codes<7)
        if hard.area<.10:
            continue
        already=shape2d(already.union(hard))
        overrides.append(hard)
        shade=stone if style=="granite" else concrete if style=="concrete" else asphalt
        top=Output()
        copy_area(top,field,hard,shade)
        pavement.append(top)
        pieces,probes=[],[]
        ntiles=0
        if style=="granite":
            advance=hard
            pitch=cfg["stone_pitch_main_m"] if official==8.5 else cfg["stone_pitch_side_m"]
            frames=list(road_nodes(way,55.))
            for i,(a,b,direction) in enumerate(frames):
                plane=station_gate(a,direction)
                if i==0 or i==len(frames)-1:
                    cap_end=station_gate(b+direction*width*.35,direction)
                else:
                    cap_end=station_gate(b,direction)
                field_scope=shape2d(advance.intersection(plane.difference(cap_end)).intersection(LineString([a,b]).buffer(width)))
                if field_scope.area<.25:
                    continue
                advance=shape2d(advance.difference(field_scope))
                built,num,checks=place_stones(field,field_scope,direction,pitch,stones,cfg["paving_reveal_m"],cfg["nominal_joint_m"])
                if built.faces:
                    pieces.append((i+1,built))
                    ntiles+=num
                    probes.extend(checks[::max(1,len(checks)//4)])
            # The remaining junction areas stay well-defined smooth paving for intersecting roads.
            for local_index,piece in pieces:
                drawn.append(feature(f"CAMPUS/PAVE/{src}/{caption}/{local_index:03}",f"{caption} · 石板 {local_index:03}",
                                     "granite_slabs",[src,ROAD_REFERENCE],piece,palette))
        for p in polygons(hard):
            c=p.representative_point().coords[0]
            z=height_at(field,c)
            if z is not None:
                controls.append({"name":caption,"kind":"road_support","xyz":[*c,z]})
        controls.extend({"name":caption,"kind":"stone_surface","xyz":p} for p in probes)
        record={"name":caption,"source_id":src,"style":style,"width_m":width,
                "width_status":"documented_segment" if official else "frozen_osm_width" if known else "display_estimate",
                "centreline_length_m":way.length,"accepted_display_area_m2":hard.area,
                "excluded_area_m2":target.area-hard.area,"nominal_stone_units":ntiles,
                "source":ROAD_REFERENCE,"shape":mapping(hard)}
        detailed.setdefault(src,[]).append(record)
    for road in geo["roads"]:
        key=road["osm_id"]
        raw=tags.get(key,{})
        why="existing_grade_display_surface"
        if raw.get("area")=="yes":
            why="polygon_boundary_reference"
        elif raw.get("tunnel") not in {None,"no","false","0"} or raw.get("layer")=="-1":
            why="underground_reference"
        elif raw.get("bridge") not in {None,"no","false","0"}:
            why="independent_existing_bridge_deck"
        elif raw.get("highway")=="steps":
            why="existing_steps_plan_reference"
        elif key in detailed:
            why="road_finish_updated_from_documented_context"
        rows.append({"osm_id":key,"name":road["name"],"source_tags":raw,
                     "treatment":why,"length_m":shape(road["geometry_local"]).length,
                     "changed_segments":detailed.get(key,[])})
    return (pavement,overrides,drawn,controls,rows,source_modes)


def lake_plane(out,geometry,z,code):
    for tri in triangles(geometry):
        out.add([(*p,z) for p in tri],code)


def draw_lakes(tin,geo,footprints,eastbox,palette):
    west_blue=palette_add(palette,"人工湖 · 水面显示","#658fa0")
    soil=palette_add(palette,"湖岸 · 地表过渡","#9eaa8e")
    old=load(M2/"全校园体量统计.json")["water_modes"]
    modes={x["source_id"]:x for x in old}
    replacements,buffers,probes,index=[],[],[],[]
    for row in geo["water"]:
        code=row["osm_id"]
        name=row["name"] or "未命名水体"
        feature_shape=shape(row["geometry_local"])
        previous=modes[code]
        if code=="way/262345157":
            index.append({"id":code,"name":name,"mode":"R03_eastbank_plus_previous_water",
                          "area_m2":feature_shape.area,"display_z_m":previous["display_water_z_m"],
                          "previous_display_z_m":previous["display_water_z_m"]})
            continue
        pool=shape2d(feature_shape.difference(footprints.buffer(.22)).difference(eastbox))
        field=tin.surface(pool,margin=1.25)
        dry=[expect_z(field,ring.interpolate(s).coords[0])
             for poly in polygons(pool) for ring in [LineString(poly.exterior.coords)]
             for s in np.arange(.02,ring.length,.72)]
        if len(dry)<12:
            raise ValueError(f"水体边界采样不足 {code}")
        # The scenarios use the lower shore range and blend inside the frozen polygon.
        stage=float(np.quantile(dry,.13)-.048)
        radius=sh.maximum_inscribed_circle(pool,tolerance=.15).length
        width=float(np.clip(1.22+(float(np.quantile(dry,.93))-stage)/.61,1.15,min(8.2,radius*.43)))
        core=shape2d(pool.buffer(-width,quad_segs=8))
        if core.area<pool.area*.25:
            width*=.72
            core=shape2d(pool.buffer(-width,quad_segs=8))
        if core.is_empty:
            raise ValueError(f"无法取得连续显示水面 {code}")
        grounds=shape2d(pool.difference(core))
        rim,inner_edge=pool.boundary,core.boundary
        wet=Output()
        lake_plane(wet,core,stage,west_blue)
        skin=Output()
        ranges=[]

        def z_at(xy,z):
            p=Point(xy)
            front=p.distance(rim)
            back=p.distance(inner_edge)
            t=front/max(front+back,1e-7)
            end=stage+.008
            result=z+(end-z)*smooth(t)
            ranges.append((z,result))
            return result

        # Subdivision at the collar supplies natural grades without altering any terrain outside the source shore.
        a,b,c,d=grounds.bounds
        check=[]
        for x in np.arange(a,c,1.08):
            for y in np.arange(b,d,1.08):
                w=shape2d(grounds.intersection(box(x,y,x+1.08,y+1.08)))
                if w.area<=5e-8:
                    continue
                for tri in triangles(w):
                    original=[expect_z(field,p) for p in tri]
                    skin.add([(*p,z_at(p,z)) for p,z in zip(tri,original,strict=True)],soil)
        # The water-contact toe closes the 8 mm shore lip so reflections cannot show an exposed backface.
        for p in polygons(core):
            for ring in (p.exterior,*p.interiors):
                for a,b in zip(ring.coords,list(ring.coords)[1:]):
                    a1,b1=(*a,stage+.008),(*b,stage+.008)
                    a0,b0=(*a,stage-.040),(*b,stage-.040)
                    skin.add([a1,a0,b0],soil)
                    skin.add([a1,b0,b1],soil)
            for tri in list(triangles(p))[::8]:
                centre=np.mean(tri,axis=0)
                check.append([*centre,stage])
        buffers.extend([wet,skin])
        replacements.append(pool)
        probes.extend({"name":code,"kind":"water_surface","xyz":p} for p in check)
        raise_m=max(second-first for first,second in ranges)
        cut_m=max(first-second for first,second in ranges)
        index.append({"id":code,"name":name,"mode":"site_conditioned_horizontal_display",
                      "area_m2":feature_shape.area,"water_area_m2":core.area,"bank_band_m":width,
                      "display_z_m":stage,"previous_display_z_m":previous["display_water_z_m"],
                      "current_shore_span_m":[min(dry),max(dry)],"max_local_fill_m":max(raise_m,0.),
                      "max_local_cut_m":max(cut_m,0.),"max_land_adjustment_outside_frozen_shore_m":0.,
                      "water_outline_display":mapping(core)})
    return buffers,replacements,probes,index


def main(root):
    config=load(root/"环境配置.json")
    if digest(MASTER)!=MASTER_SHA or digest(R03_FILE)!=R03_SHA:
        raise ValueError("校园母版或 R03 输入已变化")
    raw=load(MAP/"组合地表.json.gz")
    data=load(M2/"校内空间数据.json")
    previous=load(MAP/"环境样段.json")
    tags={f"{e['type']}/{e['id']}":e["tags"] for e in load(OSM)["elements"] if e.get("tags")}
    manifest=load(MAP/"地图输入清单.json")
    campus=shape(data["terrain_clip_local_xy"])
    buildings=footprint_mask(data)
    water=shape2d(sh.union_all([shape(r["geometry_local"]) for r in data["water"]]))
    overlays=load(root/"园东湖R03保存版提取.json.gz")
    if overlays["source_sha256"]!=R03_SHA:
        raise ValueError("园东湖保存网格提取无效")
    eastpatch=box(*config["eastbank_window"])
    tin=CampusTIN(raw)
    palette=raw["materials"]
    env=[]
    roads,road_domains,stone_chunks,road_controls,road_index,road_modes=new_road_surfaces(
        config,tin,data,tags,campus,buildings,water,eastpatch,palette)
    wet,wet_domains,water_controls,water_index=draw_lakes(tin,data,buildings,eastpatch,palette)
    tile=next(o for o in overlays["records"] if o["role"]=="local_terrain")
    east=trim_surface(tile,eastpatch)
    r03_rebuilt=[row for row in overlays["records"] if row is not tile]
    for row in r03_rebuilt:
        if row["role"]=="walk_reference":
            row.update(trim_surface(row,eastpatch))
        row["sources"]=["R03-SAVED"]
        row["id"]=row.get("feature_id") or "R03-CAMPUS/"+row["name"]
        env.append(row)
    pilot_reference=load(R03/"R03精修几何.json.gz")
    # Carry the old pilot beyond the rectangle. The R03 scene supplies the inside.
    for row in previous["objects"]:
        key=row["key"]
        if key not in {"walk","square","joint"}:
            continue
        clipped=trim_surface(row,eastpatch,inverse=True) if key=="walk" else row
        env.append({"id":f"SYSU-SC/B3A-01/legacy-{key}","name":row["name"],"role":"legacy_pilot_"+key,
                    "materials":[row],"sources":previous["route_source_ids"],"vertices":clipped["vertices"],
                    "faces":clipped["faces"]})
    env.extend(stone_chunks)
    for c in pilot_reference["stone_probes"][::10]:
        road_controls.append({"name":c["id"],"kind":"r03_stone","xyz":c["xyz"]})
    for c in pilot_reference["water_probes"][::5]:
        water_controls.append({"name":"R03","kind":"water_surface","xyz":c})
    v,f,remainder=tin.outside([eastpatch,*road_domains,*wet_domains])
    for change in [remainder,*roads,*wet]:
        v,f=append_arrays(v,f,change.vertices,change.faces)
    v,f=append_arrays(v,f,east["vertices"],east["faces"])
    v,f=zip_compact(v,f)
    archive=root/"全校园连续地表.npz"
    np.savez_compressed(archive,vertices=v.astype(np.float32),faces=f.astype(np.int32))

    feature_index={
        "contract":manifest["coordinates"],"campus_area_m2":campus.area,
        "scope":mapping(campus),"map_sha256":MASTER_SHA,"r03_input_sha256":R03_SHA,
        "integration_window":config["eastbank_window"],"r03_saved_environment_objects":len(r03_rebuilt),
        "parent_library_count":len(manifest["detailed"]),"parent_massing_only":len(manifest["massing_only_ids"]),
        "roads":road_index,"base_road_modes":road_modes,"water":water_index,
        "open_spaces":[{"id":o["osm_id"],"name":o["name"],"kind":o["kind"],"osm_tags":tags.get(o["osm_id"],{}),
                        "frozen_area_m2":shape(o["geometry_local"]).area,
                        "scene_treatment":"surface_and_saved_existing_site"} for o in data["open_areas"]],
        "priority_profiles":sum(len(r["changed_segments"]) for r in road_index),
        "granite_plate_count":sum(s["nominal_stone_units"] for r in road_index for s in r["changed_segments"]),
        "terrain_vertices":len(v),"terrain_faces":len(f),"surface_palette":palette,
        "controls":[*road_controls,*water_controls],"camera_anchors":overlays["camera_anchor_world"],
    }
    put_gzip(root/"全校园环境构件.json.gz",env)
    write(root/"全校园空间要素.json",feature_index)
    print({"vertices":len(v),"faces":len(f),"roads":len(road_index),"lakes":len(water_index),
           "slabs":feature_index["granite_plate_count"],"environment_objects":len(env)},flush=True)


def zip_compact(vertices,faces):
    used,indices=np.unique(faces[:,:3].ravel(),return_inverse=True)
    return vertices[used],np.column_stack([indices.reshape(-1,3),faces[:,3]])


if __name__=="__main__":
    main(ROOT)
