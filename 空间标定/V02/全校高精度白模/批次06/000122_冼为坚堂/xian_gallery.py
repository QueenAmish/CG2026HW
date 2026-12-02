"""First-floor exhibition hall, real-object bust, separate stone seat and photographed raised map."""

import gzip
import json

import numpy as np
from shapely.affinity import affine_transform
from shapely.geometry import shape

from xian_base import ENTRY, FLOORS, HERE, S, flat_skin, load, loft, rectangle

BUST_X,BUST_Y=-18.35,-2.37
DISPLAY_H=.613
MEMORIAL=("XW-YANG-PHOTO","XW-YANG-ARCH","XW-PED","XW-MEMORIAL")


def standing_part(h):
    z=FLOORS["L1"]
    room="L1-FOYER"
    fixtures=h.group("gallery.architecture_and_lighting","equipment",("XW-ENT25","XW-INNER","XW-HISTORY"),
                    room=room,level="L1",walk="obstacle")
    for p in (-21.69,-8.46):
        rectangle(fixtures,"limestone",(p-.046,S+.28,p+.052,-1.47),z,z+3.206)
    for x in np.linspace(-20.24,-9.53,8):
        for y in (-4.72,-1.186):
            rectangle(fixtures,"plaster",(x-.491,y-.088,x+.49,y+.084),z+3.032,z+3.198,.012)
            rectangle(fixtures,"light",(x-.454,y-.058,x+.453,y+.059),z+3.017,z+3.033,.011)
    for x,v in ((-11.01,-4.837),(-9.85,-3.52)):
        rectangle(fixtures,"oak",(x-.53,v-.39,x+.53,v+.391),z+.016,z+.93,.023)
        rectangle(fixtures,"warm_stone",(x-.62,v-.419,x+.62,v+.422),z+.917,z+.978,.026)
        rectangle(fixtures,"wall_band",(x-.46,v+.395,x+.461,v+.432),z+.203,z+.817,.006)
        rectangle(fixtures,"paper",(x-.192,v-.254,x+.195,v+.18),z+.977,z+.993,.014)
    for x in (-11.49,-10.87,-10.25):
        rectangle(fixtures,"upholstery",(x-.296,-2.215,x+.288,-1.635),z+.393,z+.498,.035)
        rectangle(fixtures,"upholstery",(x-.296,-1.731,x+.288,-1.641),z+.452,z+.798,.025)
        for u in (x-.113,x+.112):
            rectangle(fixtures,"metal",(u-.028,-2.172,u+.027,-1.677),z,z+.405,.009)
    h.path("gallery_to_reception","L1",[(ENTRY,-4.2,z),(-13.22,-4.20,z),(-12.02,-3.68,z)],.224)
    plinth=h.group("gallery.yang.stone_plinth","furniture",MEMORIAL,room=room,level="L1",walk="obstacle",state="photo_estimated")
    x,y=BUST_X,BUST_Y
    tiers=[(0,.335,.289),(.026,.327,.279),(.952,.239,.220),(.980,.230,.215),
           (1.003,.219,.202),(1.136,.211,.183),(1.155,.199,.176)]
    plinth("limestone",loft([[(x+a,y+b,z+u) for a,b in ((-w,-d),(w,-d),(w,d),(-w,d))] for u,w,d in tiers]))
    rectangle(plinth,"stone",(x-.183,y-.142,x+.183,y+.142),z+1.153,z+1.190,.010)
    label=h.group("gallery.yang.photographed_plate","sign",MEMORIAL,level="L1",state="photo_estimated")
    face=y-.236
    rectangle(label,"relief",(x-.144,face-.017,x+.145,face+.020),z+.686,z+.798,.006)
    h.label("gallery.yang.bilingual.chinese","楊振寧像",(x,face-.020,z+.759),.034,"S",MEMORIAL,"L1",state="photo_estimated")
    h.label("gallery.yang.bilingual.english","CHEN NING YANG",(x,face-.022,z+.727),.023,"S",MEMORIAL,"L1",state="photo_estimated")
    backing=h.group("gallery.yang.pacific_relief","trim",MEMORIAL,level="L1",state="photo_estimated",walk="obstacle")
    wall_y=-1.52
    rectangle(backing,"plaster",(x-2.783,wall_y,x+2.769,wall_y+.121),z-.002,z+3.205,.011)
    rectangle(backing,"stone",(x-2.777,wall_y-.025,x+2.765,wall_y+.014),z-.002,z+.071,.005)
    outlines=load(HERE/"实拍地图浮雕.json")
    for feature in outlines["regions"]:
        geometry=affine_transform(shape(feature),[2.64,0,0,1.76,x-1.32,z+.477])
        flat_skin(backing,geometry,.001,.034,"xz",wall_y-.001,-1,"masonry_edge")
    h.path("approach_to_memorial","L1",[(ENTRY,-4.20,z),(-17.17,-4.22,z),(x,-3.21,z)],.214)
    mesh=HERE/"Tripo原始/杨振宁_校正后面片.json.gz"
    if mesh.is_file():
        with gzip.open(mesh,"rt",encoding="utf-8") as file:
            payload=json.load(file)
        scale=DISPLAY_H/payload["size_m"][2]
        coords=[(x+u*scale,y+v*scale,z+1.189+w*scale) for u,v,w in payload["vertices"]]
        ob=h.group("gallery.yang.actual_campus_bust","sculpture",MEMORIAL+("XW-TRIPO",),room=room,level="L1",
                   state="photo_estimated",walk="obstacle")
        key=ob("sculpture",{"vertices":coords,"faces":payload["faces"]},True)
        h.anchors(key,(0,))
        h.inventory["Yang"]={"source_mesh_sha256":payload["sha256"],"job_id":payload["job"],
                             "display_height_m":DISPLAY_H,"pose_status":"inferred_from_identical_photograph",
                             "placement_status":"ground_floor_exact_room_unverified","approximate_local_world_xy":h.apply(x,y,0)[:2],
                             "join_plane_display_z_m":z+1.190,"mesh_faces":len(payload["faces"])}
    h.room(room,"L1","首层会务、学术陈列与休息","lobby","documented")
    h.camera("yang_front",(x+.135,-4.36,z+1.47),(x,y,z+1.00),2.16,technical=True,res=(1050,1100))
    h.camera("yang_side",(x+1.32,-3.417,z+1.545),(x,y,z+1.11),2.11,technical=True,res=(1080,1000))
