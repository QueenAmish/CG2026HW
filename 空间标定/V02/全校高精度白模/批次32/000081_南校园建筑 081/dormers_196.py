"""North-facing dormers with glazed openings and clipped main roof deck."""

from math import ceil, cos, pi, sin

import bpy
from mathutils import Vector

from envelope_501 import Opening, running_bond
from geometry_501 import CENTRE, D, EAVE, L, MATRIX, RIDGE, Mesh, Side, opening_checks, world
from north_196 import LIMITS, PHOTO, voussoirs


EDGE=D+.10
PITCH=(RIDGE-EAVE)/(D/2+.10)
DORMER_X=(
    ("west",CENTRE-10.67,1.46,"inferred"),
    ("centre",CENTRE,2.225,"photo_estimated"),
    ("east",CENTRE+10.67,1.46,"inferred"),
)
FRONT=10.455
ROOF_FRONT=FRONT+.317
ROOF_BACK=6.09
FRONT_EAVE=29.446
FRONT_RIDGE=30.284
REAR_EAVE=27.946
fall=(FRONT_EAVE-REAR_EAVE)/(ROOF_FRONT-ROOF_BACK)


def cross_slope(front_height,y):
    return front_height+fall*(y-ROOF_FRONT)


def roof_joint_y(front_height):
    return (EAVE+EDGE*PITCH-front_height+fall*ROOF_FRONT)/(PITCH+fall)


def levels_for(half):
    magnitude=.0 if half>2 else -.391
    return FRONT_EAVE+magnitude, FRONT_RIDGE+magnitude


def primary_z(y):
    return EAVE+(EDGE-y)*PITCH


def apply_dormer_openings(roof):
    bases=Mesh()
    for _name, center, half, _state in DORMER_X:
        bases.box(center-half+.31,center+half-.31,7.83,10.19,EAVE-.2,FRONT_RIDGE+.6,"roof_tile")
    data=bpy.data.meshes.new("temporary dormer cut volumes")
    data.from_pydata(bases.verts,[],bases.faces)
    block=bpy.data.objects.new(data.name,data)
    bpy.context.scene.collection.objects.link(block)
    block.matrix_world=MATRIX
    modifier=roof.modifiers.new("three dormer roof voids","BOOLEAN")
    modifier.operation="DIFFERENCE"
    modifier.solver="EXACT"
    modifier.object=block
    bpy.context.view_layer.update()
    bpy.context.view_layer.objects.active=roof
    roof.select_set(True)
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    for polygon in roof.data.polygons:
        polygon.material_index=0
    for i in range(len(roof.data.materials)-1,0,-1):
        roof.data.materials.pop(index=i)
    roof.select_set(False)
    bpy.data.objects.remove(block,do_unlink=True)
    bpy.data.meshes.remove(data)


def should_skip_primary_tile(code,x,y):
    return code=="N" and 7.66<y<10.36 and any(abs(x-cx)<w-.11 for _,cx,w,_ in DORMER_X)


def rolled_rib(tiles, start, stop, r, material= "roof_tile"):
    a,b=Vector(start),Vector(stop)
    forward=(b-a).normalized()
    side=forward.cross(Vector((0,0,1))).normalized()
    up=side.cross(forward)
    ring=[r*(cos(j*pi/7)*side+sin(j*pi/7)*up) for j in range(8)]
    if (ring[1]-ring[0]).cross(ring[2]-ring[1]).dot(forward)<0:
        ring.reverse()
    tiles.cyclic_sweep((a,b),(ring,ring),material)


def front_wall(center, half, side):
    base=primary_z(FRONT)-.077
    eave,ridge=levels_for(half)
    spring_top=cross_slope(eave,FRONT)-.02
    opening=Opening("dormer-opening",center,2.265 if half>2 else 1.56,
                    base+.244,28.843 if half>2 else 28.399,.104)
    shell=Mesh()
    # Masonry keys below the slope and the eaves, leaving the actual arched window.
    a0,a1=center-half,center+half
    wall_material="brick_mortar"
    left,right=opening.ends
    side.box(shell,a0,left,-.26,0,base,spring_top,wall_material)
    side.box(shell,right,a1,-.26,0,base,spring_top,wall_material)
    side.box(shell,left,right,-.26,0,base,opening.sill,wall_material)
    side.panel(shell,opening.top_curve()+[(right,spring_top),(left,spring_top)],
               -.26,0,wall_material)
    peak=cross_slope(ridge,FRONT)-.127
    side.panel(shell,[(a0,spring_top),(a1,spring_top),(center,peak)],-.262,0,wall_material)
    running_bond(shell,side,a0,a1,base,spring_top,[opening])
    for j in range(ceil((peak-spring_top)/.078)):
        low=spring_top+j*.078+.002
        high=min(peak-.002,low+.071)
        length=half*(peak-high)/(peak-spring_top)
        if length<.012:
            continue
        row_n=max(1,ceil(length*2/.246))
        for k in range(row_n):
            u0=center-length+2*length*k/row_n
            u1=center-length+2*length*(k+1)/row_n
            side.box(shell,u0+.004,u1-.004,-.008,.012,low,high,"brick")
    join=roof_joint_y(eave)-.04
    for x, thickness in ((a0,1),(a1,-1)):
        poly=[(x,FRONT,base),(x,join,primary_z(join)-.11),
              (x,join,cross_slope(eave,join)+.002),(x,FRONT,cross_slope(eave,FRONT)+.002)]
        shell.prism(poly,[(xx+thickness*.24,y,z) for xx,y,z in poly],"brick")
    return shell,opening


def dormer_glazing(center, opening, side, key, state, sources):
    lo,hi=opening.ends
    frame=Mesh()
    side.box(frame,lo-.064,hi+.064,-.278,.084,opening.sill-.093,opening.sill,"stone")
    side.box(frame,lo,hi,-.226,-.079,opening.sill,opening.sill+.058,"wood_red")
    spring=opening.head-opening.rise
    for a,b in ((lo,lo+.065),(hi-.065,hi)):
        side.box(frame,a,b,-.226,-.072,opening.sill+.053,spring+.019,"wood_red")
    profile=opening.top_curve(24)
    side.panel(frame,profile+[(x,z-.062) for x,z in reversed(profile)],
               -.226,-.063,"wood_red")
    for k in (1,2,3):
        xp=lo+opening.width*k/4
        side.box(frame,xp-.036,xp+.036,-.224,-.061,opening.sill+.052,
                 opening.head_at(xp)-.043,"wood_red")
    separate=opening.sill+(spring-opening.sill)*.56
    side.box(frame,lo+.062,hi-.062,-.223,-.064,separate-.028,separate+.028,"wood_red")
    voussoirs(frame,side,opening,.041,.155,count=24)
    frame.object(key+"-red-sash","山花窗红木窗框、砖券和石台","window","roof",sources,state)
    glass=Mesh()
    for j in range(4):
        a=lo+j*opening.width/4+.034
        b=lo+(j+1)*opening.width/4-.034
        curve=[(a+(b-a)*k/6,opening.head_at(a+(b-a)*k/6)-.029) for k in range(7)]
        side.panel(glass,[(a,opening.sill+.034),(b,opening.sill+.034)]+list(reversed(curve)),
                   -.151,-.125,"window_glass")
    glass.object(key+"-glass","山花窗实厚玻璃","glazing","roof",sources,state)


def dormer_roof(center,half,key,state,sources):
    a,b=center-half-.304,center+half+.304
    y0,y1=ROOF_BACK,ROOF_FRONT
    low,high=levels_for(half)
    body=Mesh()
    profile=[(a,low),(center,high),(b,low),(b,low-.134),(center,high-.134),(a,low-.134)]
    rear=[(x,y0,cross_slope(z,y0)) for x,z in profile]
    front=[(x,y1,z) for x,z in profile]
    body.prism(rear,front,"roof_tile")
    tiles=Mesh()
    flashing=Mesh()
    for x0,x1,z0,z1 in ((a,center,low,high),(center,b,high,low)):
        run=ceil((y1-y0)/.177)
        for j in range(run):
            y=y1-(j+.5)*(y1-y0)/run
            first,last=cross_slope(z0,y),cross_slope(z1,y)
            if primary_z(y)>max(first,last)+.055:
                continue
            if y<FRONT-.16 and max(first,last)>primary_z(y)>min(first,last):
                q=(primary_z(y)-first)/(last-first)
                if z0<z1:
                    start=(x0+(x1-x0)*q,y,first+(last-first)*q)
                    stop=(x1,y,last)
                else:
                    start=(x0,y,first)
                    stop=(x0+(x1-x0)*q,y,primary_z(y))
            else:
                start=(x0,y,first)
                stop=(x1,y,last)
            if (Vector(stop)-Vector(start)).length>.17:
                rolled_rib(tiles,(start[0],start[1],start[2]-.015),
                           (stop[0],stop[1],stop[2]-.015),.046)
        py0,py1=roof_joint_y(z0),roof_joint_y(z1)
        seam_a=(x0,py0,cross_slope(z0,py0)+.012)
        seam_b=(x1,py1,cross_slope(z1,py1)+.012)
        rolled_rib(flashing,seam_a,seam_b,.035,"roof_ridge")
    ridge_end=roof_joint_y(high)-.066
    rolled_rib(tiles,(center,y1+.01,high),(center,ridge_end,cross_slope(high,ridge_end)),.086,"roof_ridge")
    body.object(key+"-roof","山花窗双坡闭合屋面","roof","roof",sources,state)
    tiles.object(key+"-tiles","山花窗实体瓦排与小纵脊","roof","roof",sources,state)
    flashing.object(key+"-valleys","山花与主屋坡边缘泛水","roof","roof",sources,state)

    eaves=Mesh()
    for x0,x1,z0,z1 in ((a,center,low,high),(center,b,high,low)):
        front=[(x0,y1+.001,z0-.016),(x1,y1+.001,z1-.016),
               (x1,y1+.001,z1-.132),(x0,y1+.001,z0-.132)]
        eaves.prism(front,[(x,y-.105,z) for x,y,z in front],"wood_red")
    for i in range(11):
        x=a+.081+i*(b-a-.162)/10
        relief=high-(high-low)*abs(x-center)/(b-center)
        eaves.box(x-.047,x+.047,FRONT-.297,y1-.073,relief-.209,relief-.112,"wood")
    for side in (-1,1):
        x=center+side*(half+.027)
        eaves.box(x-.049,x+.049,FRONT-.136,y1-.088,low-.512,low-.130,"wood")
        eaves.box(x-.075,x+.075,FRONT-.202,FRONT-.004,low-.557,low-.447,"wood")
    eaves.object(key+"-braced-eaves","山花木椽、红檐板和实榫托木","trim","roof",sources,state)

    trimmer=Mesh()
    for x in (center-half+.221,center+half-.221):
        u0,u1=x-.059,x+.059
        coords=[(u0,7.78,primary_z(7.78)-.167),(u1,7.78,primary_z(7.78)-.167),
                (u1,10.24,primary_z(10.24)-.167),(u0,10.24,primary_z(10.24)-.167)]
        trimmer.prism(coords,[(u,v,z+.114) for u,v,z in coords],"wood")
    trimmer.object(key+"-trimmer","屋坡实洞两侧木过口梁","trim","roof",sources,state)


def build_dormers():
    side=Side("N",FRONT)
    for label,center,half,state in DORMER_X:
        key="north-dormer-"+label
        sources=PHOTO if state=="photo_estimated" else PHOTO+LIMITS
        shell,opening=front_wall(center,half,side)
        shell.object(key+"-brick-shell","山花砖壁与真实拱窗洞","wall","roof",sources,state)
        dormer_glazing(center,opening,side,key,state,sources)
        dormer_roof(center,half,key,state,sources)
        height=(opening.sill+opening.head)*.5
        opening_checks.append({"id":key,"axis":"N-dormer","level":"attic",
                               "outside":world((center+.128,FRONT+.20,height)),
                               "inside":world((center+.128,FRONT-.34,height))})

    nosings=Mesh()
    running=ceil(L/.174)
    ku=EAVE+.008
    for i in range(running):
        x=.083+(L-.166)*i/(running-1)
        nosings.tube((x,EDGE+.019,ku),(x,EDGE+.061,ku),.054,"roof_tile",14)
    nosings.object("north-eave-tile-noses","北檐屋面逐筒瓦当收头","roof","roof",
                   PHOTO,"photo_estimated")
