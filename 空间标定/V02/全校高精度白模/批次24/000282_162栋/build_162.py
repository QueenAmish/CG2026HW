"""按已审 162 栋独立骨架生成可编辑白模。"""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geo162 import (AERIAL,DRAFT,INPUT,LEVELS,LIFT_CENTERS,LIFT_STARTS,ROOF,ROOT,SPEC,U0,U1,V0,V1,Building,
                    MeshParts,clipped_plate,strip_open,swing_door,world)
from site162 import Terrain, basement
from circulation162 import W,build_stairs,slab_holes
from lodging162 import upper
from community162 import first_floor

def slabs(b):
    voids=[(-6.68,10.75,6.68,12.2),(-6.68,-12.2,6.68,-11.7)]
    shaft_slots=[(u-.91,v+.095,u+.91,v+1.92) for u in LIFT_CENTERS for v in LIFT_STARTS]
    for n in range(1,14):
        level=f"L{n}"
        z=LEVELS[level]
        mesh=MeshParts()
        clipped_plate(mesh,(U0,V0,U1,V1),z-.22,z,slab_holes(level)+shaft_slots+(voids if n>1 else []))
        b.new(level+"-FLOOR-PLATE",mesh,"floor",level,
              walk="both",sources=(DRAFT,"D162-REFIT-L1"))
        if n in (1,7,13):
            b.anchor(level+"-FLOOR-PLATE",(U0,V0,z-.22))
    roof_slab=MeshParts()
    clipped_plate(roof_slab,(U0,V0,U1,V1),ROOF-.22,ROOF,slab_holes("RF")+voids,"concrete")
    b.new("RF-WINGS-MAIN-PLATE",roof_slab,"roof","ROOF",sources=(AERIAL,DRAFT),
          walk="both",evidence="inferred")
    b.anchor("RF-WINGS-MAIN-PLATE",(U0,V0,ROOF-.22))

def roof_guard_segment(mesh,start,end):
    x,y=start
    X,Y=end
    length=math.hypot(X-x,Y-y)
    if length<.1:
        return
    theta=math.atan2(Y-y,X-x)
    mesh.rotated_box((x+X)/2,(y+Y)/2,ROOF,length,.205,ROOF+.39,theta,"cladding")
    mesh.rotated_box((x+X)/2,(y+Y)/2,ROOF+.39,length,.255,ROOF+.453,theta,"stone")
    cells=math.ceil(length/2.35)
    for i in range(cells):
        a=i/cells
        A=(i+1)/cells
        for f in (a,a+.48/cells):
            mesh.cylinder((x+(X-x)*f,y+(Y-y)*f,ROOF+.44),(x+(X-x)*f,y+(Y-y)*f,ROOF+1.07),.018,"hardware",8)
        body=length/cells
        f=(a+A)/2
        mesh.rotated_box(x+(X-x)*f,y+(Y-y)*f,ROOF+.497,body-.06,.034,ROOF+1.024,theta,"glazing_high")
    mesh.cylinder((x,y,ROOF+1.056),(X,Y,ROOF+1.056),.031,"frame",10)

def roof_heads(b):
    positions=(("CENTRAL",SPEC["roofs"]["center_head_uv_m"],SPEC["central_head_top_z_m"],(-1.3,.36)),
               ("WEST",SPEC["roofs"]["west_head_uv_m"],56.31,(-41.07,-39.52)),
               ("EAST",SPEC["roofs"]["east_head_uv_m"],56.39,(33.18,34.57)))
    for tag,(a,v,A,V),top,door in positions:
        walls=MeshParts()
        d=MeshParts()
        equipment=MeshParts()
        roof=MeshParts()
        room=f"RF-{tag}-PLANT"
        ident="RF-"+tag
        b.room(room,"RF",{"CENTRAL":"中央设备机房","WEST":"西机房与屋面梯口","EAST":"东设备机房"}[tag],"mechanical",
               [a,v,A,V],sources=(AERIAL,DRAFT))
        for x in (a,A):
            walls.box(x-.117,v,ROOF,x+.117,V,top-.15,"cladding")
        walls.box(a+.117,V-.215,ROOF,A-.117,V,top-.15,"cladding")
        strip_open(walls,"u",(a+.117,A-.117),(v-.102,v+.117),ROOF,top-.15,
                   [(door[0],door[1],ROOF,ROOF+2.084)],"cladding")
        swing_door(d,"u",*door,v,ROOF,ROOF+2.084,1,leaf=False)
        roof.box(a-.20,v-.19,top-.15,A+.199,V+.201,top,"concrete")
        roof.box(a-.211,v-.205,top,A+.214,V+.213,top+.075,"stone")
        if tag=="CENTRAL":
            for x in (a+.50,A-.501):
                roof.box(x-.10,v+.37,top,x+.10,V-.37,top+.21,"cladding")
            roof.box(a+.395,V-.47,top,A-.397,V-.27,top+.21,"cladding")
        for x in (a+.55,A-.64):
            equipment.box(x-.33,V-1.08,ROOF,x+.33,V-.36,ROOF+1.67,"equipment")
            equipment.box(x-.22,V-1.11,ROOF+.65,x+.23,V-1.071,ROOF+1.38,"screen")
        b.new(ident+"-HEAD-WALLS",walls,"wall","ROOF",sources=(AERIAL,DRAFT),walk="obstacle",room=room)
        b.new(ident+"-HEAD-DOORS",d,"door","ROOF",sources=(AERIAL,DRAFT),walk="obstacle",room=room)
        b.new(ident+"-HEAD-CAP",roof,"roof","ROOF",sources=(AERIAL,DRAFT),walk="obstacle",room=room)
        b.new(ident+"-PLANT-EQUIPMENT",equipment,"equipment","ROOF",sources=(AERIAL,DRAFT),room=room)
        door_mid=sum(door)/2
        if tag!="WEST":
            b.path(ident+"-PLANT-ACCESS","RF",[(door_mid,v-.73,ROOF),(door_mid,v+.75,ROOF)],
                   .17,kind="plant_room_access",room_id=room)
        b.facade_features.append({"component_id":ident+"-HEAD-WALLS","face":"roof","feature":"分段突出机房",
                                  "evidence":"photo_estimated"})

def roof(b):
    outer=MeshParts()
    boundary=[(U0,V0),(U0,V1),(-6.7,V1),(-6.7,10.74),(6.7,10.74),(6.7,V1),(U1,V1),
              (U1,V0),(6.7,V0),(6.7,-11.71),(-6.7,-11.71),(-6.7,V0),(U0,V0)]
    for a,A in zip(boundary,boundary[1:]):
        roof_guard_segment(outer,a,A)
    b.new("RF-UPSTANDS-TRANSPARENT-GUARDS",outer,"rail","ROOF",evidence="photo_estimated",
          sources=(AERIAL,DRAFT),walk="obstacle")
    roof_heads(b)
    rid="RF-WINGS"
    b.room(rid,"RF","东西屋面检修道与热水设备带","mechanical",[U0,V0,U1,V1],
           sources=(AERIAL,DRAFT),state="photo_estimated")
    tanks=MeshParts()
    for i,run in enumerate(((-36.77,-9.8),(8.7,27.3))):
        a,A=run
        count=6 if i==0 else 5
        for j in range(count):
            x=a+(A-a)*(j+.5)/count
            y=-3.56 if i==0 else -4.35
            for shift in (-.59,.59):
                tanks.box(x-.85,y+shift-.165,ROOF,x+.85,y+shift+.166,ROOF+.238,"concrete")
                tanks.cylinder((x-.72,y+shift,ROOF+.23),(x-.37,y+shift,ROOF+.67),.043,"frame")
                tanks.cylinder((x+.72,y+shift,ROOF+.23),(x+.36,y+shift,ROOF+.67),.043,"frame")
                tanks.cylinder((x-.60,y-1.05,ROOF+.66),(x+.60,y-1.05,ROOF+.66),.043,"frame")
            tanks.cylinder((x,y-1.28,ROOF+.91),(x,y+1.28,ROOF+.91),.565,"equipment",18)
            tanks.cylinder((x,y-1.32,ROOF+.91),(x,y-1.265,ROOF+.91),.472,"hardware",18)
            tanks.cylinder((x+.42,y+.77,ROOF+1.20),(x+.92,y+1.70,ROOF+1.13),.037,"hardware")
    b.new("RF-HORIZONTAL-HOTWATER-TANKS",tanks,"equipment","ROOF",evidence="photo_estimated",
          sources=(AERIAL,DRAFT),room=rid,walk="obstacle")
    array=MeshParts()
    plant=MeshParts()
    for a,A in SPEC["roofs"]["north_solar_u_m"]:
        for y in (8.1,10.15):
            n=round((A-a)/2.12)
            for j in range(n):
                x0=a+(A-a)*j/n
                x1=a+(A-a)*(j+1)/n-.068
                array.ramp(x0,y-.64,x1,y+.64,ROOF+.20,ROOF+.53,.065,"screen")
                for x in (x0+.06,x1-.06):
                    array.cylinder((x,y+.52,ROOF+.04),(x,y+.52,ROOF+.52),.024,"frame",9)
                    array.cylinder((x,y-.52,ROOF+.025),(x,y+.52,ROOF+.49),.022,"hardware",8)
                array.box(x0+.081,y+.44,ROOF,x1-.075,y+.62,ROOF+.08,"concrete")
        for j in range(9):
            x=a+(A-a)*(j+.5)/9
            y=4.18
            plant.box(x-.61,y-.41,ROOF,x+.61,y+.40,ROOF+.195,"concrete")
            plant.box(x-.52,y-.352,ROOF+.195,x+.52,y+.352,ROOF+.816,"equipment")
            plant.cylinder((x,y,ROOF+.814),(x,y,ROOF+.845),.228,"frame",16)
            for k in range(5):
                plant.box(x-.31+k*.141,y-.365,ROOF+.38,x-.24+k*.141,y-.352,ROOF+.665,"frame")
        plant.cylinder((a,4.93,ROOF+.81),(A,4.93,ROOF+.81),.067,"hardware",14)
    vents=MeshParts()
    for origin in (-52.5,45.0):
        for row in range(2):
            for j in range(3):
                x=origin+j*2.55
                v=-1.69+row*2.32
                vents.box(x-.38,v-.36,ROOF,x+.38,v+.36,ROOF+.144,"concrete")
                vents.cylinder((x,v,ROOF+.143),(x,v,ROOF+.592),.285,"equipment")
                vents.cylinder((x,v,ROOF+.571),(x,v,ROOF+.676),.396,"hardware")
    b.new("RF-NORTH-SOLAR-RACKS",array,"equipment","ROOF",evidence="photo_estimated",sources=(AERIAL,DRAFT),
          room=rid,walk="obstacle")
    b.new("RF-HEAT-PUMPS-PIPE-RUNS",plant,"equipment","ROOF",evidence="photo_estimated",sources=(AERIAL,DRAFT),
          room=rid,walk="obstacle")
    b.new("RF-ROOF-CAPPED-VENTS",vents,"equipment","ROOF",evidence="photo_estimated",sources=(AERIAL,DRAFT),
          room=rid,walk="obstacle")
    middle=MeshParts()
    middle.box(-3.8,5.4,57.425,3.4,8.25,57.57,"concrete")
    for x in (-3.01,-.88,1.52):
        middle.box(x-.42,5.45,57.57,x+.41,8.21,57.98,"frame")
    middle.box(-3.47,5.63,57.98,2.32,7.96,58.91,"equipment")
    for x in (-1.97,-.48,1.11):
        middle.box(x-.055,5.65,58.02,x+.055,5.657,58.83,"frame")
    b.new("RF-CENTRAL-HEADER-TANK",middle,"equipment","ROOF",evidence="photo_estimated",
          sources=(AERIAL,DRAFT),room=rid)
    upper_cb=((W.cross0+W.cross1)/2+.115+W.cross1-.12)/2
    b.path("RF-MAINTENANCE-WEST","RF",[(upper_cb,W.along0+.57,ROOF),(upper_cb,1.79,ROOF),
           (-36.4,1.79,ROOF),(-22.8,1.79,ROOF)],.17,kind="maintenance_route")
    b.metrics["roof_heights"]={"main_roof_z_m":ROOF,"guard_top_z_m":SPEC["parapet_z_m"],
                               "central_head_shell_z_m":SPEC["central_head_top_z_m"],
                               "apparatus_top_z_m":58.91,"all_elevation_state":"inferred"}

def elevator_shafts(b):
    shaft=MeshParts()
    toe=LEVELS["L1"]-.91
    for side,u in enumerate(LIFT_CENTERS):
        for i,v in enumerate(LIFT_STARTS):
            outside=u+(-.96 if side==0 else .96)
            shaft.box(outside-.105,v-.05,toe,outside+.105,v+2.05,ROOF,"concrete")
            shaft.box(u-.91,v-.079,toe,u+.91,v+.083,ROOF,"concrete")
            shaft.box(u-.91,v+1.93,toe,u+.91,v+2.06,ROOF,"concrete")
            shaft.box(u-.92,v+.06,toe-.19,u+.92,v+1.98,toe,"concrete")
            for y in (v+.245,v+1.737):
                shaft.box(outside-.07,y-.045,toe,outside+.071,y+.046,ROOF-.06,"hardware")
            stop=1+2*i+side
            z=LEVELS[f"L{stop}"]+.015
            cab=MeshParts()
            cab.box(u-.81,v+.15,z-.149,u+.81,v+1.84,z,"equipment")
            cab.box(u-.81,v+.15,z+2.16,u+.81,v+1.84,z+2.295,"equipment")
            back=u+(-.73 if side==0 else .73)
            cab.box(back-.065,v+.16,z,back+.065,v+1.83,z+2.16,"frame")
            cab.box(u-.73,v+.16,z,u+.73,v+.22,z+2.16,"equipment")
            cab.box(u-.73,v+1.77,z,u+.73,v+1.84,z+2.16,"equipment")
            room="L1-ATRIUM" if stop==1 else f"L{stop}-MAIN-CORRIDOR"
            b.new(f"LIFT-CAB-{side+1}-{i+1}",cab,"equipment",f"L{stop}",
                  room=room,sources=("D162-REFIT-L1",DRAFT))
    b.new("LIFT-SIX-WELLS-AND-GUIDES",shaft,"wall","SHELL",walk="obstacle",
          sources=("D162-REFIT-L1",DRAFT))
    b.metrics["elevator_documented_l1_wells"]=6

def defaults(b):
    scene=b.scene
    scene.render.engine="BLENDER_WORKBENCH"
    settings=scene.display.shading
    settings.light="STUDIO"
    settings.studio_light="studio.sl"
    settings.color_type="MATERIAL"
    settings.show_shadows=True
    settings.show_cavity=True
    settings.cavity_type="BOTH"
    scene.view_settings.view_transform="Standard"
    opts=bpy.context.preferences.filepaths
    opts.save_version=0
    camera=bpy.data.cameras.new("交付总览")
    view=bpy.data.objects.new("交付总览",camera)
    scene.collection.objects.link(view)
    view.location=world((-114,102,78))
    view.rotation_euler=(Vector(world((0,0,30)))-view.location).to_track_quat("-Z","Y").to_euler()
    camera.type="ORTHO"
    camera.ortho_scale=149.0
    camera.clip_end=510
    scene.camera=view
    scene.render.resolution_x=1600
    scene.render.resolution_y=1000
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                space=area.spaces.active
                space.region_3d.view_distance=155
                space.region_3d.view_location=world((0,0,30))
                space.region_3d.view_rotation=view.rotation_euler.to_quaternion()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=ROOT)
    argv=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    opts=parser.parse_args(argv)
    out=opts.output.resolve()
    out.mkdir(exist_ok=True,parents=True)
    b=Building()
    terrain=Terrain()
    terrain.build(b)
    terrain.entry_and_plinth(b)
    basement(b,terrain)
    slabs(b)
    first_floor(b)
    for n in range(2,14):
        level=f"L{n}"
        z=LEVELS[level]
        upper(b,level,z,LEVELS[f"L{n+1}"] if n<13 else ROOF)
    build_stairs(b)
    roof(b)
    elevator_shafts(b)
    defaults(b)
    bpy.context.view_layer.update()
    b.write_manifest(out/"model.json")
    site={"design_revision":SPEC["design_revision"],"surface_summary":terrain.integrals,
          "representative_sections":terrain.sections,"garage_ramps":b.metrics["vehicle_ramps"],
          "frozen_input_name":INPUT["context_terrain"],"datum":INPUT["coordinates"]["vertical_datum"]}
    (out/"场地挖填与剖面.json").write_text(json.dumps(site,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"model.blend"),compress=True)
    print(f"Saved 162 · {len(b.meshes)} components · {len(b.rooms)} registered spaces · {len(b.paths)} paths",flush=True)

if __name__=="__main__":
    main()
