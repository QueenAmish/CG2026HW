"""Coordinate frame, room metadata, mesh attributes and geometry helpers."""

import json
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import box
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
V02 = HERE.parents[2]
sys.path.insert(0, str(V02 / "格兰堂高精度白模"))
sys.path.insert(0, str(V02 / "M2-B3-B1"))
from model_mesh import cuboid, eased_box, ellipse, loft, prism, relief_bricks, sphere, tube, turned
from terrain_surface import HeightField, mesh_on_ground

NORTH = (-37.15, 27.55, -8.73, 43.55)
SOUTH = (-28.75, -8.53, 0.012, 8.54)
SERVICE = (-43.98, -5.21, -28.75, 9.95)
VESTIBULE = (-37.16, 8.54, -26.16, 27.55)
FOOTPRINTS = {"N": box(*NORTH), "S": box(*SOUTH), "SW": box(*SERVICE), "F": box(*VESTIBULE)}
PLAN = unary_union(list(FOOTPRINTS.values()))
FLOORS = dict(zip(("L1", "L2", "L3", "L4", "L5", "L6"), (12.13, 16.08, 19.61, 23.13, 26.65, 30.17)))
SLOPE_START = 11.677
SLAB = .218
N_ROOF, S_ROOF, SW_ROOF, F_ROOF = 33.69, 30.17, 19.61, 19.78
P_N, P_S = 34.73, 31.23
ENTRY_X = -35.08
ENTRY_Y = 18.54
EAST_DOOR = -26.16
FROZEN_SITE = "V01/校园显示地形"
DOOR_ZONE_W = (-35.55, -34.739)
DOOR_ZONE_E = (-26.56, -25.995)
DOOR_Y = (16.570, 20.510)
LIONS = ((-40.05, 12.70, SLOPE_START), (-39.96, 23.66, SLOPE_START))

PALETTE = {
    "brick": (.735,.726,.697), "mortar": (.837,.824,.784), "stone": (.808,.793,.750),
    "lintel": (.886,.865,.815), "stone_dark": (.685,.664,.628), "frame": (.452,.476,.469),
    "glass": (.675,.753,.733), "frost": (.586,.668,.650), "metal": (.599,.617,.575),
    "column": (.679,.665,.604), "wall": (.878,.866,.825), "floor": (.752,.743,.699),
    "ceiling": (.901,.896,.852), "panel": (.800,.777,.719), "screen": (.925,.921,.872),
    "seat": (.724,.710,.670), "desk": (.789,.774,.718), "edge": (.616,.633,.603),
    "device": (.706,.728,.694), "shadow": (.485,.511,.485), "terrain": (.761,.766,.696),
    "path": (.794,.786,.731), "paving": (.836,.817,.760), "roof": (.773,.768,.733),
    "sculpt": (.814,.794,.732), "relief": (.781,.764,.715), "sign": (.569,.565,.509),
}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def poly(spec):
    geometries = spec.geoms if spec.geom_type == "GeometryCollection" else [spec]
    return unary_union([g for g in geometries if g.geom_type in {"Polygon","MultiPolygon"} and g.area>1e-9])


def move(mesh, xyz, rotation=0.0, mirror=False):
    x,y,z=xyz
    c,s=math.cos(rotation),math.sin(rotation)
    verts=[]
    for a,b,h in mesh["vertices"]:
        a=-a if mirror else a
        verts.append((x+a*c-b*s,y+a*s+b*c,z+h))
    return {"vertices":verts,"faces":[f[::-1] for f in mesh["faces"]] if mirror else mesh["faces"]}


class Model:
    def __init__(self):
        self.data = load(HERE/"campus_input.json")
        evidence = load(HERE/"evidence.json")
        self.refs = {a["id"] for a in evidence["records"]} | set(self.data["frozen_source_ids"])
        basis=evidence["geometry_basis"]
        self.origin,self.east,self.north=map(np.array,(basis["origin_xy"],basis["u_east"],basis["v_north"]))
        self.meshes={}
        self.rooms={}
        self.anchors=[]
        self.paths=[]
        self.contacts=[]
        self.thresholds=[]
        self.guardians=[]
        self.expected_assets={}

    def world(self, p):
        x,y,z=p
        xy=self.origin+x*self.east+y*self.north
        return [float(xy[0]),float(xy[1]),float(z)]

    def inside(self, p):
        delta=np.asarray(p[:2])-self.origin
        return [float(delta@self.east),float(delta@self.north),float(p[2])]

    def add(self, key, material, mesh, role, refs, *, state="inferred", level="shell",
            room=None, walk=None, smooth=False, extras=None):
        if not mesh["faces"]:
            return
        if not refs or set(refs)-self.refs:
            raise ValueError((key,refs))
        if material not in PALETTE:
            raise ValueError((key, material))
        row=self.meshes.setdefault(key,{"id":key,"material":material,"role":role,"state":state,"sources":list(refs),
                                        "room":room,"level":level,"walk":walk,"smooth":smooth,"vertices":[],"faces":[],
                                        "extras":extras or {}})
        if row["role"]!=role or row["material"]!=material or row["room"]!=room:
            raise ValueError(f"Inconsistent component attributes {key}")
        off=len(row["vertices"])
        row["vertices"].extend(mesh["vertices"])
        row["faces"].extend(tuple(i+off for i in f) for f in mesh["faces"])
        row["smooth"]|=smooth

    def group(self, name, role, refs, **kwargs):
        def add(material, mesh, smooth=False):
            self.add(f"{name}.{material}",material,mesh,role,refs,smooth=smooth,**kwargs)
        return add

    def room(self, name, floor, role, label, bounds, refs, state="inferred"):
        if name in self.rooms:
            raise ValueError(name)
        row={"id":name,"level":floor,"name":label,"use":role,"local_bounds_m":list(bounds),
             "state":state,"layout_state":"inferred","sources":list(refs),"fixture_ids":[]}
        self.rooms[name]=row
        return row

    def fixture(self, name, room, asset, refs=None, role="furniture", *, state=None, **extra):
        r=self.rooms[room]
        prefix=f"{room}.{name}"
        meta={"fixture_id":prefix,"asset_type":asset,**extra}
        group=self.group(prefix,role,refs or r["sources"],state=state or "inferred",
                         level=r["level"],room=room,walk="obstacle",extras=meta)

        def register(material,mesh,smooth=False):
            group(material,mesh,smooth)
            ident=prefix+"."+material
            if ident not in r["fixture_ids"]:
                r["fixture_ids"].append(ident)
        return register

    def path(self, name, level, coords, clearance=.17):
        self.paths.append({"id":name,"level":level,"points":[self.world(p) for p in coords],
                           "clearance_m":clearance})

    def anchor(self, component, index=0):
        self.anchors.append({"component_id":component,"vertex_index":index,
                             "expected_xyz":self.world(self.meshes[component]["vertices"][index])})

    def contact(self, name, p):
        self.contacts.append({"id":name,"xyz":self.world(p)})
