"""Generate the independent V01-coordinate white model of SYSU Zijingyuan 259."""
from __future__ import annotations

import json
from pathlib import Path
import sys

import bpy
from mathutils import Quaternion, Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from zijing_geometry import Solid, SOURCES, collection, materials, world

BASES=(16.26,20.02,23.14,26.26,29.38)
WEST_TOP=32.54
SOUTH_DEPTH=11.78
SOUTH_LENGTH=42.19
WEST_TALL=22.92
EXT_D=16.35
EAST=30.75
NORTH=35.48
N_END=44.43
THICKNESS=.24
WEST_BAY=(-1.75,8.15,.50,12.88)
BAY_CAP=32.57
SOUTH_ANNEX=(-.22,-18.15,6.45,.25)
WEST_RESTAURANT_ROOM=(.48,16.35,7.75,19.72)
WEST_RESTAURANT_ROOF=(.32,11.78,7.92,19.89)
WEST_STAIR_WELL=(.48,16.25,9.15,18.35)
WEST_RESTAURANT_TOP=25.37

FOOT=[(0,0,SOUTH_LENGTH,SOUTH_DEPTH),(.48,SOUTH_DEPTH,SOUTH_LENGTH,EXT_D),
      (EAST,EXT_D,SOUTH_LENGTH,NORTH),(-.78,NORTH,SOUTH_LENGTH,N_END),SOUTH_ANNEX,WEST_RESTAURANT_ROOM]
SECOND=FOOT[:3]+[WEST_RESTAURANT_ROOM]
UPPER=[FOOT[0]]
TOP_WING=[(0,0,WEST_TALL,SOUTH_DEPTH)]
WIDE_VOID=(8.35,7.47,13.16,11.58)
REAR_VOID=(33.00,.48,38.26,4.68)
TIMBER_BANDS=(0,5.60,9.96,14.60,18.80,22.92,27.28,31.45,38.45,42.19)
NORTH_BANDS=(0,6.95,13.16,17.40,21.56,25.72,29.88,34.04,38.16,42.19)
CAMPUS=json.loads((ROOT/"campus_input.json").read_text(encoding="utf-8"))
sys.modules["build_zijing"]=sys.modules[__name__]


class Design:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene=bpy.context.scene
        self.scene.name="Zijingyuan_259"
        self.scene.unit_settings.system="METRIC"
        self.scene.unit_settings.scale_length=1.0
        self.scene.unit_settings.length_unit="METERS"
        self.container=collection("Campus_Model",self.scene.collection)
        for field in ("part_id","entity_id","geometry_revision"):
            self.scene[field]=self.container[field]=CAMPUS[field]
        self.scene["coordinate_datum"]="EPSG:32649 V01 / EGM2008"
        self.scene["display_revision"]="ZIJING259-EVIDENCE-R02"
        self.groups={}
        self.paints=materials()
        self.mesh=Solid(self.container,self.paints)
        self.paths=[]
        self.rooms=[]
        self.site_contacts=[]
        self.stairs={}
        self.control=[]
        self.level=1

    def switch(self,name,level=None):
        if name not in self.groups:
            self.groups[name]=collection(name,self.container)
        self.mesh.group=self.groups[name]
        self.mesh.current_level=level

    @property
    def base(self):
        return BASES[self.level-1]

    @property
    def top(self):
        return BASES[self.level] if self.level<5 else WEST_TOP

    @staticmethod
    def xyz(point):
        return tuple(round(v,6) for v in world(point))

    def control_point(self,key,index,point):
        self.control.append({"component_id":key,"vertex_index":index,"expected_xyz":list(self.xyz(point))})

    def path(self,key,points,clearance=.20,level=None):
        self.paths.append({
            "id":key,"level":f"L{level or self.level}","points":[list(self.xyz(p)) for p in points],
            "clearance_m":clearance,
        })

    def contact(self,key,point):
        self.site_contacts.append({"id":key,"xyz":list(self.xyz(point))})

    def inner_wall(self,key,axis,start,end,position,doors=(),base=None,top=None,thickness=.12):
        z0=self.base if base is None else base
        z1=self.top-.18 if top is None else top
        holes=[(a,b,z0,z0+h) for a,b,h in doors]
        return self.mesh.wall(key,axis,start,end,position,thickness,z0,z1,holes,"plaster",
                              source=SOURCES["rooms"],walk="obstacle")

    def add_door(self,key,axis,center,wall,width=.93,direction=1,height=2.10):
        a,b=center-width/2,center+width/2
        return self.mesh.swing_door(key,axis,a,b,wall,self.base,direction=direction,height=height)

    def facade(self,key,axis,start,end,position,outward,openings,source,
               paint="stucco",top=None,state="photo_estimated"):
        base=self.base
        top=self.top-.19 if top is None else top
        raw=[(a,b,base+c,base+d) for a,b,c,d,*_ in openings]
        ob=self.mesh.wall(key,axis,start,end,position,THICKNESS,base,top,raw,paint,
                          source=source,state=state,walk="obstacle")
        outside=position+outward*.12
        for i,(a,b,low,high,kind,count) in enumerate(openings,1):
            code=f"{key}-opening-{i:02d}"
            low,high=base+low,base+high
            if kind in {"hotel","restaurant"}:
                self.public_door(code,axis,(a,b),position,low,high,source,kind,outward)
            elif kind in {"door","service"}:
                self.mesh.swing_door(code,axis,a,b,position,low,height=high-low,direction=-outward if kind=="door" else outward,
                                     source=source,state=state,glass=kind=="door")
            elif kind=="porch":
                self.mesh.side_box(f"{code}-recess-head",axis,a,b,position-.15,position+.13,high-.028,high+.037,
                                   "trim","finish",source=source,state=state)
            elif kind=="vent":
                for n in range(5):
                    zz=low+.065+(high-low-.13)*n/5
                    q=outside-outward*.04
                    self.mesh.side_box(f"{code}-slat-{n}",axis,a+.042,b-.042,q-.04,q+.04,zz,zz+.037,
                                       "metal","window",source=source,state=state)
            else:
                p=position-outward*.033
                self.mesh.glazing(code,axis,a,b,p,low,high,count,source=source,state=state,
                                  shade=kind in {"ribbon","hotelwindow"})
                border=.067 if kind in {"ribbon","stairs"} else .093
                n0,n1=sorted((outside-outward*.024,outside+outward*.049))
                for tag,l,r,z0,z1 in [
                    ("sill",a-.065,b+.065,low-.076,low+.021),
                    ("head",a-.024,b+.024,high-.006,high+border),
                    ("left",a-border,a+.01,low+.020,high-.006),
                    ("right",b-.01,b+border,low+.020,high-.006),
                ]:
                    self.mesh.side_box(f"{code}-stone-{tag}",axis,l,r,n0,n1,z0,z1,"trim","finish",
                                       bevel=.008,source=source,state=state)
                if kind=="ribbon" and i%2==0:
                    self.ac_unit(code,axis,b-.37,outside,low+.035,outward,source)
        return ob

    def public_door(self,key,axis,bounds,position,base,top,source,kind,outward):
        a,b=bounds
        opening_top=base+2.20
        self.mesh.glazing(key+"-transom",axis,a,b,position,opening_top,top,3,
                          transom=False,source=source,role="door")
        leaf_width=.79 if kind=="restaurant" else .96
        for n,p in enumerate((a+.030,b-.058)):
            low,high=sorted((position,position-outward*leaf_width))
            self.mesh.side_box(f"{key}-leaf-{n}",axis,p,p+.045,low,high,base+.018,opening_top-.06,
                               "glass","door",source=source,state="photo_estimated",walk="obstacle")
            slot=(low+high)*.5
            self.mesh.side_box(f"{key}-pull-{n}",axis,p-.019,p+.062,slot-.018,slot+.018,base+.77,base+1.23,
                               "metal","door",source=source,state="photo_estimated")
        n0,n1=sorted((position+outward*.09,position+outward*.155))
        for name,l,r,z0,z1 in [
            ("left-casing",a-.18,a+.021,base,top),
            ("right-casing",b-.021,b+.18,base,top),
            ("head-casing",a-.18,b+.18,top-.018,top+.145),
        ]:
            self.mesh.side_box(f"{key}-{name}",axis,l,r,n0,n1,z0,z1,"stone","finish",
                               source=source,state="photo_estimated",bevel=.012)

    def ac_unit(self,key,axis,middle,outside,z,outward,source):
        p=outside+outward*.2
        opts={"source":source,"state":"photo_estimated"}
        self.mesh.side_box(key+"-ac-unit",axis,middle-.31,middle+.31,p-.14,p+.14,z,z+.41,
                          "appliance","equipment",**opts)
        casing=p+outward*.145
        for n in range(6):
            q=z+.071+n*.057
            self.mesh.side_box(f"{key}-ac-louvre-{n}",axis,middle-.24,middle+.24,casing-.013,casing+.013,
                               q,q+.018,"metal","equipment",**opts)
        for n in (-1,1):
            mid=middle+n*.21
            lo,hi=sorted((outside-outward*.010,p+outward*.12))
            self.mesh.side_box(f"{key}-ac-bracket-{n}",axis,mid-.026,mid+.026,lo,hi,z-.075,z-.002,
                               "metal","finish",**opts)

    def manifest(self,terrain):
        return {
            **{key:CAMPUS[key] for key in ("part_id","entity_id","geometry_revision")},
            "display_revision":"ZIJING259-EVIDENCE-R02",
            "scene":self.scene.name,"collection":"Campus_Model","coordinates":CAMPUS["coordinates"],
            "levels":[{"id":f"L{i+1}","floor_z_m":z,"state":"inferred","source_ids":["ZJ-DESIGN-LEVELS"]}
                      for i,z in enumerate(BASES)],
            "rooms":self.rooms,"paths":self.paths,"site_contacts":self.site_contacts,
            "control_points":self.control,"terrain_adjustment":terrain,
            "scope":"evidence_constrained_and_inferred_white_model",
            "modelled_address":"广州市海珠区新港西路135号中山大学南校园东南区259栋",
            "footprint_reference":CAMPUS["frozen_plan"],
            "footprint_display_basis":"V01 frozen main outline with documented west facade and inferred low annex kept as a distinct display revision",
            "candidate_occupied_plan_local_uv_m":FOOT,
            "candidate_upper_west_bay": {"part_of":"main building","levels":["L2","L3","L4","L5"],"projection_local_uv_m":WEST_BAY,"coping_display_z_m":BAY_CAP,"state":"photo_estimated"},
            "ground_south_annex": {"projection_local_uv_m":SOUTH_ANNEX,"level":"L1","verified_front":"west glazing and fascia continuation, 2022 road-underlay alignment","back_and_south_edges":"evidence-constrained candidate"},
            "west_restaurant_foyer":{"extended_plan_local_uv_m":WEST_RESTAURANT_ROOM,"high_frontage_roof_display_z_m":WEST_RESTAURANT_TOP,"state":"photo_estimated"},
        }


def main():
    from zijing_shell import generate_shell
    from zijing_layout import generate_layout
    from zijing_site import scene_site

    obj=Design()
    generate_shell(obj)
    generate_layout(obj)
    terrain=scene_site(obj)
    for ob in obj.mesh.objects.values():
        if ob.get("role") in {"furniture","equipment"} and not ob.get("walk_role"):
            ob["walk_role"]="obstacle"
    if len(obj.control)<3:
        raise RuntimeError("Need three actual mesh controls")
    obj.scene.render.engine="BLENDER_EEVEE"
    obj.scene.render.resolution_x=1280
    obj.scene.render.resolution_y=900
    obj.scene.render.resolution_percentage=100
    obj.scene.view_settings.view_transform="AgX"
    obj.scene.world=bpy.data.worlds.new("Neutral environment")
    obj.scene.world.use_nodes=True
    obj.scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.72,.72,.68,1)
    obj.scene.world.node_tree.nodes["Background"].inputs[1].default_value=.7
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                area.spaces.active.clip_end=1500
                area.spaces.active.region_3d.view_location=Vector(world((21,21,23)))
                area.spaces.active.region_3d.view_distance=83
                area.spaces.active.region_3d.view_rotation=Quaternion((.822,.466,.166,.286)).normalized()
    bpy.context.preferences.filepaths.save_version=0
    obj.scene.cursor.location=world((0,0,BASES[0]))
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)
    (ROOT/"model.json").write_text(json.dumps(obj.manifest(terrain),ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"Built {len(obj.mesh.ids)} components, {len(obj.rooms)} rooms and {len(obj.paths)} routes")


if __name__=="__main__":
    main()
