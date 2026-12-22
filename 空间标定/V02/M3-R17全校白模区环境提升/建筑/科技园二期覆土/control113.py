"""Read the exact scope and model-Z cap without a Blender session or polygon indices."""

from functools import lru_cache
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent


@lru_cache(maxsize=1)
def controls():
    return json.loads((HERE/"000113-专用承托区.json").read_text(encoding="utf-8"))


def in_ring(x,y,ring):
    match=False
    for (a,b),(c,d) in zip(ring[:-1],ring[1:],strict=True):
        if (b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a:
            match=not match
    return match


def contains(x,y,region):
    data=region["coordinates"]
    rings=(data,) if region["type"]=="Polygon" else data
    return any(in_ring(x,y,p[0]) and not any(in_ring(x,y,h) for h in p[1:]) for p in rings)


def controls_at(x,y):
    """The active controls at world XY. The outer-to-core band has a mesh-specific taper."""
    response=[]
    for item in controls()["scopes"]:
        a,b,c,d=item["world_xy_bounds"]
        if not (a<=x<=c and b<=y<=d) or not contains(x,y,item["outer_world_xy"]):
            continue
        dx,dy,z0=item["target_z_equals_AX_plus_BY_plus_C"]
        response.append({"scope":item["scope"],"z_limit_m":dx*x+dy*y+z0,
                         "within_core":contains(x,y,item["inner_world_xy"])})
    return sorted(response,key=lambda r:r["z_limit_m"])


def bottom_z(x,y):
    """Return the lowest terrain ceiling target in the actual core, or None outside it."""
    return next((item["z_limit_m"] for item in controls_at(x,y) if item["within_core"]),None)
