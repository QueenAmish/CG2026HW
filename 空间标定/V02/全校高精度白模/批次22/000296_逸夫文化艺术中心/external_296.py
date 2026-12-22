import math
from pathlib import Path

import bpy

from geometry_296 import Parts, WallLine, headers, hole, rail, rect, wall_line
from eaves_296 import deep_eaves
from round_296 import START,END,ring as curve_ring,round_roof,round_walls,xy as arc_xy
from structure_296 import LOWER_EAST, SITE_FOOTPRINT, UPPER_EAST


EXTERIOR="02 外围护及开洞"
ROOFS="03 屋面及檐线"
EXT_IDS=["S-MAP24","S-ENTRY23","S-BASE"]
EAST=["S-ENTRY23","S-ENTRY14","S-MAP24","S-EXAM"]
SOUTH=["S-AIR24","S-MAP24","S-EXAM"]
WEST=["S-AIR24","S-MAP24","S-EXAM"]
NORTH=["S-ENTRY23","S-GOOGLE","S-ESRI","S-EXAM","S-TEACH"]


def straight_base_edges():
    round_arc=set(LOWER_EAST[2:-1])
    return [(a,b) for a,b in zip(SITE_FOOTPRINT,SITE_FOOTPRINT[1:]+SITE_FOOTPRINT[:1]) if not (a in round_arc and b in round_arc)]


def trim_line(parts, sector, z, span, finish="lime", out=.07):
    sector.strip(parts,0,sector.length,z-span*.5,z+span*.5,finish,
                 (-sector.thickness*.5-out,-sector.thickness*.5+.016))


def finish_zone(builder,level,z):
    shade=Parts()
    for a,b in straight_base_edges():
        line=WallLine(a,b,.37)
        line.strip(shade,.0,line.length,z-.18,z+.11,"concrete",(-.239,-.16))
    curve_ring(shade,START,END,.16,.239,z-.18,z+.11,"concrete",True)
    builder.mesh("494.L1.PlasterSkirtCap",shade,EXTERIOR,"moulding","inferred",EXT_IDS,level=level)


def outer_foundation(builder,z):
    foundation=Parts()
    for a,b in straight_base_edges():
        segment=WallLine(a,b,.41)
        segment.strip(foundation,0.,segment.length,13.12,z-.025,"concrete")
    curve_ring(foundation,START,END,-.205,.205,13.12,z-.025,"concrete",True)
    builder.mesh("494.L1.FootingAndBase",foundation,EXTERIOR,"wall","inferred",EXT_IDS,walk="obstacle",level="L1")
    finish_zone(builder,"L1",z)


def main_facades(builder,levels):
    zone = EXTERIOR
    outer_foundation(builder,levels["L1"])
    main_rows=list(levels.items())[:5]
    for i,(key,z) in enumerate(main_rows):
        ceiling=main_rows[i+1][1] if i<4 else 32.37
        # South elevation: broad arched vertical frames are bracketed by the outer teaching bays.
        south=WallLine((.02,.02),(54.19,.02),.37)
        arched=(20.8,25.0,29.2,33.4,37.6)
        outer=(3.70,7.20,11.15,15.5,42.04,45.85,50.28)
        specs=[]
        for pos in outer:
            top=ceiling-(.39 if i<4 else .42)
            specs.append(hole(south,(pos,.02),width=1.39 if pos!=50.28 else 1.24,low=z+(.80 if i<4 else .92),high=top,divisions=2))
        for pos in arched:
            top=ceiling-(.31 if i<4 else .43)
            specs.append(hole(south,(pos,.02),width=2.11 if i<4 else 1.64,low=z+(.48 if i<4 else .92),
                              high=top,crown=.57 if i==3 else 0.,divisions=2,priority="photo_estimated"))
        wall_line(builder,f"494.{key}.SouthBayWall",zone,south,z,ceiling,specs,sources=SOUTH,state="photo_estimated",level=key)
        belt=Parts()
        if i!=0:
            trim_line(belt,south,z+.03,.17)
        if i in (0,4):
            trim_line(belt,south,ceiling-.13,.11,"concrete",.095)
        for u in (1.39,5.65,9.12,13.34,18.66,22.91,27.11,31.31,35.51,39.72,43.94,48.05,52.6):
            div=.30 if 18<u<40 else .21
            belt.box(u-div/2,-.314,z+.017,u+div/2,-.163,ceiling-.02,"lime")
            if i in (0,3,4):
                belt.box(u-div*.68,-.363,z+.029,u+div*.68,-.304,z+.21,"lime")
                belt.box(u-div*.62,-.353,ceiling-.205,u+div*.62,-.301,ceiling-.058,"lime")
        for u in (18.91,39.44):
            belt.box(u-.16,-.37,z+.03,u+.16,-.16,ceiling-.03,"lime")
        builder.mesh(f"494.{key}.SouthStonePilastersAndBands",belt,zone,"moulding","photo_estimated",SOUTH,level=key)

        north=WallLine((54.19,40.23),(.02,40.23),.37)
        positions=(3.15,6.77,11.25,15.44,21.65,25.99,31.87,35.76,41.23,44.21,50.22)
        windows=[]
        for j,pos in enumerate(positions):
            windows.append(hole(north,(pos,40.23),width=1.23 if j in (0,1,10) else 1.68,
                low=z+(.91 if j<10 else .73),high=ceiling-.40,divisions=2 if j in (0,1,10) else 3))
        wall_line(builder,f"494.{key}.NorthClassAndStairWall",zone,north,z,ceiling,windows,sources=NORTH,state="inferred",level=key)
        north_trim=Parts()
        for u in (1.1,8.55,19.7,29.95,39.87,46.71,53.05):
            north_trim.box(u-.124,40.399,z+.024,u+.124,40.548,ceiling-.05,"lime")
            north_trim.box(u-.175,40.50,ceiling-.18,u+.175,40.598,ceiling-.045,"concrete")
        trim_line(north_trim,north,z+.08,.116,"lime",.079)
        if i==4:
            trim_line(north_trim,north,ceiling-.14,.19,"concrete",.105)
        builder.mesh(f"494.{key}.NorthSillsAndWindowBands",north_trim,zone,"moulding","inferred",NORTH,level=key)

        west=WallLine((.02,40.23),(.02,.02),.43)
        windows=[hole(west,(.02,18.72),width=2.36,low=z+.184,high=ceiling-.33,kind="open")]
        for v in (14.83,22.76):
            windows.append(hole(west,(.02,v),width=.86,low=z+.84,high=ceiling-.48,divisions=1))
        # Outer end panels are broad planes as shown from the west field. Thin return slots stay independent.
        for v in (3.24,36.80):
            windows.append(hole(west,(.02,v),width=.84,low=z+1.07,high=ceiling-.42,divisions=1))
        if i>0:
            for v in (12.23,25.12):
                windows.append(hole(west,(.02,v),width=.91,low=z,high=z+2.16,kind="door"))
        wall_line(builder,f"494.{key}.WestTowerAndBlindReturns",zone,west,z,ceiling,windows,sources=WEST,state="photo_estimated",level=key)
        stair_face=Parts()
        for v in (13.57,16.89,20.55,24.07):
            stair_face.box(-.451,v-.18,z-.109,-.181,v+.18,ceiling-.024,"lime")
            stair_face.box(-.486,v-.238,ceiling-.238,-.411,v+.238,ceiling-.092,"lime")
        for v0,v1 in ((13.24,16.89),(20.55,24.2)):
            stair_face.box(-.376,v0,z-.143,-.169,v1,z+.075,"lime")
        stair_face.box(-.433,13.23,ceiling-.22,-.168,24.27,ceiling-.045,"lime")
        builder.mesh(f"494.{key}.WestTowerStoneJambs",stair_face,zone,"pilaster","photo_estimated",WEST,level=key)
        if 1<=i<5:
            for j,(v0,v1) in enumerate(((11.13,13.36),(24.04,26.18)),1):
                step=Parts()
                step.box(-1.23,v0,z-.23,.06,v1,z,"concrete")
                step.box(-1.31,v0,z-.179,-1.23,v1,z-.035,"lime")
                builder.mesh(f"494.{key}.WestSideLanding.{j}",step,zone,"balcony","photo_estimated",WEST,walk="support",level=key)
                rail(builder,f"494.{key}.WestSideLandingGuard.{j}",zone,[(.013,v0+.035),(-1.175,v0+.035),(-1.175,v1-.037),(.013,v1-.037)],z,.94,WEST,key,"photo_estimated",.19)

        east_upper=WallLine((54.19,27.10),(54.19,40.23),.44)
        east_port=[hole(east_upper,(54.19,31.78),width=3.42,low=z,high=ceiling-.49,kind="door",divisions=3)] if key=="L2" else []
        if key=="L1":
            east_port=[hole(east_upper,(54.19,30.18),width=1.98,low=z,high=ceiling-.73,kind="door")]
        if key in ("L3","L4","L5"):
            east_port.extend(hole(east_upper,(54.19,v),width=1.15,low=z+.75,high=ceiling-.36,divisions=2) for v in (28.70,31.09))
        wall_line(builder,f"494.{key}.EastMainDoorAndNameWall",zone,east_upper,z,ceiling,east_port,sources=EAST,state="photo_estimated",level=key)
        east_s=WallLine((54.19,.02),(54.19,8.45),.34)
        east_side=[hole(east_s,(54.19,v),width=1.34,low=z+.84,high=ceiling-.42,divisions=2) for v in (2.49,5.96)]
        wall_line(builder,f"494.{key}.EastSouthReturn",zone,east_s,z,ceiling,east_side,sources=["S-AIR24","S-ESRI","S-EXAM"],state="inferred",level=key)
        entry_shape=Parts()
        east_upper.strip(entry_shape,7.08,7.41,z+.022,ceiling-.028,"lime",(-.353,-.191))
        east_upper.strip(entry_shape,12.32,12.74,z+.015,ceiling-.035,"lime",(-.312,-.191))
        if i==0:
            east_upper.strip(entry_shape,6.95,13.08,z+.22,z+.48,"lime",(-.383,-.193))
        builder.mesh(f"494.{key}.EastStairWallEdgeMoulds",entry_shape,zone,"moulding","photo_estimated",EAST,level=key)


def east_annex(builder,levels,site):
    rows=list(levels.items())[:5]
    low_s=LOWER_EAST
    for i,(level,z) in enumerate(rows):
        ceiling=rows[i+1][1] if i<4 else 32.31
        pts=low_s if i<2 else UPPER_EAST
        pairs=list(zip(pts,pts[1:]))
        for j,(a,b) in enumerate(pairs):
            if i<2 and 2<=j<=10:
                continue
            wl=WallLine(a,b,.31 if i<2 else .36)
            fitted=[]
            if i<2 and j in (0,len(pairs)-1):
                fitted=[hole(wl,wl.length*f,width=1.70,low=z+.62,high=ceiling-.40,divisions=2) for f in (.22,.46,.73)]
            elif i>=2:
                fitted=[hole(wl,wl.length*f,width=2.18,low=z+.68,high=ceiling-.36,divisions=3) for f in (.19,.47,.76)]
            material="lime" if i<2 and j==len(pairs)-1 else "wall"
            wall_line(builder,f"494.{level}.Annex.CurveOrReturn{j+1:02d}",EXTERIOR,wl,z,ceiling,fitted,
                      sources=["S-ENTRY23","S-MAP24","S-AIR24"],state="photo_estimated" if i<2 else "inferred",finish=material,level=level)
        if i<2:
            round_walls(builder,level,z,ceiling)
    columns=Parts()
    for angle in (-1.66,-.95,-.42,.213,.574):
        u,v=arc_xy(angle,.377,True)
        base=site.z((u,v))
        columns.box(u-.205,v-.205,base-.13,u+.205,v+.205,base+.12,"lime")
        columns.tube((u,v,base+.10),(u,v,levels["L2"]-.07),.157,"lime",16,.143)
        columns.tube((u,v,levels["L2"]-.19),(u,v,levels["L2"]-.01),.179,"concrete",16,.211)
    builder.mesh("494.Entry.ArcadeRoundColumns",columns,EXTERIOR,"column","photo_estimated",EAST,walk="obstacle",level="L1")


def chinese_inscription(builder):
    source=Path("C:/Windows/Fonts/msyh.ttc")
    if not source.exists():
        return
    font=bpy.data.fonts.load(str(source),check_existing=True)
    mesh=Parts()
    for idx,char in enumerate("逸夫文化艺术中心"):
        data=bpy.data.curves.new("name-source",type="FONT")
        data.font=font
        data.body=char
        data.align_x="CENTER"
        data.align_y="CENTER"
        data.size=.78
        data.extrude=.020
        obj=bpy.data.objects.new("glyph",data)
        builder.diag.objects.link(obj)
        deps=bpy.context.evaluated_depsgraph_get()
        evaluated=obj.evaluated_get(deps)
        outline=evaluated.to_mesh()
        verts=[(54.455+v.co.z,36.75+v.co.x,30.99-.858*idx+v.co.y) for v in outline.vertices]
        polygons=[tuple(p.vertices) for p in outline.polygons]
        mesh.add(verts,polygons,"lime")
        evaluated.to_mesh_clear()
        bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.curves.remove(data)
    if mesh.faces:
        builder.mesh("494.East.InscribedChineseCharacters",mesh,EXTERIOR,"inscription","documented",["S-ENTRY23","S-ENTRY14"])


def hipped(builder,label,bounds,eave,ridge_z,ridge_lo,ridge_hi,source_ids,*,finish="roof"):
    u0,v0,u1,v1=bounds
    cross_v=(v0+v1)*.5
    cross_u=(u0+u1)*.5
    vertices=[(*p,eave) for p in rect(u0,v0,u1,v1)]
    if u1-u0>=v1-v0:
        vertices.extend([(ridge_lo,cross_v,ridge_z),(ridge_hi,cross_v,ridge_z)])
        top=[(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4)]
    else:
        vertices.extend([(cross_u,ridge_lo,ridge_z),(cross_u,ridge_hi,ridge_z)])
        top=[(0,1,4),(1,2,5,4),(2,3,5),(3,0,4,5)]
    solid=Parts()
    solid.add(vertices+[(u,v,z-.202) for u,v,z in vertices],
              top+[tuple(reversed(tuple(p+6 for p in face))) for face in top]+[(j,j+6,(j+1)%4+6,(j+1)%4) for j in range(4)],finish)
    builder.mesh(label,solid,ROOFS,"roof","photo_estimated",source_ids,walk="obstacle")
    deep_eaves(builder,label,bounds,eave,vertices[4:],[*source_ids,"S-ENTRY23","S-ENTRY14"])


def dormer(builder,label,u,v,z,direction,source_ids):
    base=Parts()
    wall=WallLine((u-.86,v),(u+.86,v),.20)
    opening=hole(wall,.86,width=1.10,low=z+.07,high=z+.53,crown=.32,kind="window")
    wall_line(builder,label+".ArchFace",ROOFS,wall,z-.22,z+.59,[opening],sources=source_ids,state="photo_estimated",finish="lime")
    inner_v=v+1.92*direction
    base.add([(u-.98,v-.065*direction,z+.58),(u+.98,v-.065*direction,z+.58),(u,v-.065*direction,z+.786),
              (u,inner_v,z+.17),(u-.86,inner_v,z+.10),(u+.86,inner_v,z+.10)],
             [(0,2,3,4),(2,1,5,3),(0,4,5,1),(4,3,5),(0,1,2)],"roof")
    builder.mesh(label+".RoofApron",base,ROOFS,"roof","photo_estimated",source_ids)


def roof_and_pavilion(builder,levels):
    z=levels["L6"]
    src=["S-AIR24","S-GOOGLE","S-ESRI","S-ORTHO23"]
    hipped(builder,"494.Roof.NorthLongHip",(-.61,23.14,54.75,40.87),32.38,33.88,6.57,47.55,src)
    hipped(builder,"494.Roof.SouthLongHip",(-.64,-.55,54.72,13.92),32.31,33.68,6.78,47.40,src)
    hipped(builder,"494.Roof.East08Hip",(54.76,7.94,67.98,27.49),32.32,33.46,13.96,21.02,src)
    hipped(builder,"494.Roof.WestRaisedStairPavilion",(-.94,12.17,13.24,25.09),34.83,36.16,4.18,8.11,src)
    top=Parts()
    top.box(48.48,13.91,32.055,54.84,23.13,32.34,"concrete")
    top.box(49.06,14.65,32.329,52.98,22.82,32.47,"lime")
    builder.mesh("494.Roof.EastBridgeWeatherCap",top,ROOFS,"roof","photo_estimated",src)
    for j,u in enumerate((17.52,34.03),1):
        dormer(builder,f"494.Roof.SouthDormer{j}",u,2.90,32.88,1,src)
    for j,u in enumerate((17.78,33.66),1):
        dormer(builder,f"494.Roof.NorthDormer{j}",u,37.84,32.86,-1,src)
    round_roof(builder)

    support,trim=Parts(),Parts()
    sides=rect(-.57,12.63,12.78,24.66)
    for a,b in zip(sides,sides[1:]+sides[:1]):
        line=WallLine(a,b,.272)
        line.strip(support,0.,line.length,z-.116,z+.74,"lime")
        line.strip(support,0.,line.length,34.42,34.79,"concrete")
        for fraction in (0,.26,.52,.79,.985):
            s=line.length*fraction
            line.strip(support,max(0.,s-.151),min(line.length,s+.151),z+.71,34.57,"lime")
        for q in (z+.03,z-.23,z-.325):
            trim_line(trim,line,q,.124,"lime",.103)
    builder.mesh("494.L6.PavilionOpenSupports",support,"04 L6 室内","column_arcade","photo_estimated",src,walk="obstacle",level="L6")
    builder.mesh("494.L6.PavilionContinuousStoneBands",trim,"04 L6 室内","moulding","photo_estimated",src,level="L6")

    court=Parts()
    for u in [14.07+j*4.28 for j in range(9)]:
        court.box(u-.115,23.60,29.01,u+.115,23.86,32.13,"lime")
    court.beam((14.07,23.70,31.96),(48.31,23.70,31.96),.30,.29,"lime")
    court.beam((14.07,23.69,31.03),(48.31,23.69,31.03),.228,.20,"lime")
    for j in range(8):
        u=14.07+j*4.28
        court.beam((u+.39,23.74,31.93),(u+1.91,23.74,31.05),.126,.124,"lime")
        court.beam((u+2.15,23.74,31.05),(u+3.71,23.74,31.95),.123,.116,"lime")
    builder.mesh("494.L5.CourtNorthOpenBeamAndBrace",court,"04 L5 室内","column_arcade","photo_estimated",src,walk="obstacle",level="L5")
