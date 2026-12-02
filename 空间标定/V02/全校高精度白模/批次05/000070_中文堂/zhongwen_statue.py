"""Construct the lettered campus pedestal and register the independent photo-derived bust."""

import gzip
import json
import numpy as np
from shapely.affinity import affine_transform
from shapely.geometry import Polygon

from zhongwen_base import HERE, angled_panel, prism, rectangle

X,Y=-22.74,-6.29
BUST_HEIGHT=1.45

# Points are read against the enlarged 219,371–359,454 crop in ZW-LX-ALT.
CAST_TITLE=(
    ([(60,280),(78,267),(139,249),(163,235),(151,216),(140,191),(147,167),(169,147),(191,136),
      (196,121),(170,113),(145,110),(138,98),(147,71),(166,44),(191,29),(213,32),(216,45),(204,63),
      (187,84),(191,95),(227,98),(245,112),(245,137),(235,151),(249,172),(249,190),(235,214),
      (250,212),(268,212),(278,224),(269,240),(244,253),(230,257),(237,273),(256,261),(271,267),
      (266,293),(273,320),(265,332),(226,338),(195,328),(182,303),(184,268),(166,271),(134,286),
      (101,300),(74,293)], [[(180,195),(181,176),(207,162),(225,163),(226,179),(217,203),(200,204)],
                            [(211,289),(226,278),(241,285),(238,302),(217,305)]]),
    ([(437,256),(448,235),(475,220),(518,225),(530,207),(513,204),(482,201),(489,188),(513,172),
      (539,149),(551,119),(568,103),(582,102),(591,120),(586,144),(577,165),(584,187),(588,206),
      (588,229),(573,249),(571,268),(558,284),(542,283),(527,274),(520,254),(501,252),(469,251),
      (472,269),(485,288),(506,304),(534,314),(575,317),(623,312),(644,318),(655,332),(644,344),
      (611,350),(548,349),(504,337),(479,323),(453,298),(442,278)], []),
)


def install(h,grade):
    sources=("ZW-LX-SYSU","ZW-LX-ALT","ZW-TRIPO")
    z=grade(X,Y)
    base=h.group("sculpture.luxun.plinth","sculpture",sources,state="photo_estimated",walk="obstacle")
    pad=h.group("sculpture.luxun.paving","site",sources,state="inferred",walk="support")
    skirt=[(X-1.12,Y-.97),(X+1.12,Y-.97),(X+1.12,Y+1.03),(X-1.12,Y+1.03)]
    # Surrounding grade stays intact; the setting pad is cast into the visible surface by 11 cm.
    angled_panel(pad,"foot_pavers",skirt,lambda x,y:grade(x,y)+.021,.11)
    bottom=min(grade(x,y) for x,y in skirt)-.13
    rectangle(base,"rough_stone",(X-.967,Y-.775,X+.967,Y+.758),bottom,z+.165,.034)
    rectangle(base,"stone",(X-.838,Y-.662,X+.839,Y+.646),z+.035,z+1.510,.022)
    rectangle(base,"limestone",(X-.824,Y-.677,X+.824,Y+.671),z+1.510,z+1.557,.011)
    for i,x in enumerate(np.linspace(X-.739,X+.739,11)):
        rectangle(base,"relief",(x-.040,Y+.643,x+.04,Y+.69),z+1.417,z+1.535,.005)
    for side in (-1,1):
        x=X+side*.774
        for q in np.linspace(z+.231,z+1.413,13):
            rectangle(base,"relief",(x-.050,Y+.642,x+.050,Y+.695),q-.037,q+.035,.005)
    cast=h.group("sculpture.luxun.handwritten_title","sign",sources,state="photo_estimated")
    for letters,counters in CAST_TITLE:
        glyph=affine_transform(Polygon(letters,counters),[-.00180,0,0,-.00156,X+.642,z+1.227])
        glyph=glyph.buffer(.005).buffer(-.005).simplify(.0013)
        cast("relief",prism(glyph,-.011,.038,"xz",Y+.648,1))
    for k in range(2):
        for j,u in enumerate(np.linspace(-.61,.61,19 if not k else 14)):
            rectangle(base,"wall_band",(X+u-.023,Y+.647,X+u+.020,Y+.682),
                      z+.475-k*.145,z+.493-k*.143,.004)
    with gzip.open(HERE/"Tripo原始/鲁迅像_按原朝向网格.json.gz","rt",encoding="utf-8") as file:
        g=json.load(file)
    ratio=BUST_HEIGHT/g["dimensions_source_units"][2]
    upper=z+1.556
    points=[(X+x*ratio,Y+y*ratio,upper+w*ratio) for x,y,w in g["vertices"]]
    piece=h.group("sculpture.luxun.campus_photo_bust","sculpture",sources,state="photo_estimated",walk="obstacle")
    key=piece("sculpture",{"vertices":points,"faces":g["faces"]},True)
    h.anchors(key,(0,))
    h.contact("sculpture_setting_pavement",X,Y+.887,grade(X,Y+.887)+.021)
    h.inventory["luxun_bust"]={"job_id":g["job_id"],"glb_sha256":g["glb_sha256"],
                             "relative_display_dimensions_m":[q*ratio for q in g["dimensions_source_units"]],
                             "sculpture_floor_z_m":upper,"pedestal_contact_z_m":z+1.557,
                             "approximate_setting_xy_m":h.apply(X,Y,0)[:2],
                             "location_status":"inferred_near_the_building_side",
                             "mesh_components":1,"source_polygon_count":len(g["faces"]),
                             "unseen_surface_status":"ai_photo_conditioned"}
    h.camera("luxun_close",(X+.35,Y+4.8,z+2.38),(X,Y,z+1.59),4.25,technical=True,res=(1150,1110))
    h.camera("luxun_back",(X+3.17,Y-4.72,z+2.43),(X,Y,z+1.66),4.53,technical=True,res=(1050,1000))
