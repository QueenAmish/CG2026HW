"""Use same-site photo landmarks to size the planting and the visible garden frontage."""
import math
import numpy as np
import shapely
from shapely.geometry import Point
from camera_fit152 import camera_vectors
from site152 import DATA, R151, read, write


def run():
    site=shapely.from_wkb((DATA/"草地有效范围.wkb").read_bytes())
    records=read(R151/"复核/R15.1装配记录.json")["landscape"]["trees"]
    moves={35:(1.7,.9),36:(3.8,-.6),135:(-3.1,.1),137:(-1.7,.8),140:(-3.65,.35),145:(3.2,.48)}
    edits=[]
    for t in records:
        x,y=t["xy"]
        axis=167.4+(y-629.)*.233
        if not (t["zone"]=="北门广场" and 678.<y<727. and abs(x-axis)<26.):
            continue
        idx=int(t["id"].split("/")[-1])
        dx,dy=moves.get(idx,(0.,0.))
        candidates=[(x+dx*f,y+dy*f) for f in (1.,.8,.6,.4,.2,0.)]
        xy=next((list(p) for p in candidates if site.covers(Point(p)) and site.boundary.distance(Point(p))>.64),[x,y])
        height=min(t["height_m"],12.4+1.4*math.sin(idx*2.14)+(.74 if abs(x-axis)>19. else 0.))
        width=min(1.,.83 if idx in moves else .95)
        edits.append({"id":t["id"],"xy":xy,"original_xy":[x,y],"height":height,
                      "scale_z":height/t["height_m"],"scale_xy":width,
                      "radii_m":[v*width for v in t["radii_m"]]})
    # The public photograph shows lower, rounded canopy near the north end of the lake.
    little=[]
    for x,y,h,r in [(160.7,654.5,8.7,4.6),(164.7,659.,7.5,3.9),(157.7,659.8,7.,4.3),
                    (188.6,652.2,8.2,4.5),(190.0,661.,7.1,4.4),(193.2,655.7,8.0,3.9)]:
        offsets=[(a,b) for a in (0.,1.,-1.,2.,-2.) for b in (0.,1.,-1.,2.,-2.)]
        pts=[(x+u,y+v) for u,v in sorted(offsets,key=lambda q:math.hypot(*q))]
        xy=next((list(p) for p in pts if site.covers(Point(p)) and site.boundary.distance(Point(p))>.64),None)
        if xy:
            little.append({"id":f"R152/NORTH/ROUNDED-TREE/{len(little)+1:02}","xy":xy,"height":h,"radius":r})
    fit=read(DATA/"校方北湖照片机位.json")
    eye=np.array(fit["eye_xyz"])
    east,up,forward=camera_vectors(fit["yaw_east_of_north_deg"],fit["pitch_deg"])
    f=fit["lens_36mm_sensor_mm"]*1000/36
    node=np.array([181.4456679,644.7704487])
    normal=np.array([.1952,.9808]);across=np.array([normal[1],-normal[0]])
    piers=[]
    for i,(u,v) in enumerate([(426.9,265.7),(461.4,264.6),(517.2,265.8),(553.3,264.2)]):
        ray=forward+east*(u-500.)/f+up*(333.5-v)/f
        p=eye+ray*(np.dot(node-eye[:2],normal)/np.dot(ray[:2],normal))
        sideways=np.dot(p[:2]-node,across)
        # Retain the established through-walk on the east gap between posts.
        if 0<sideways<2.55:
            p[:2]+=across*(2.55-sideways)
        piers.append({"xy":p[:2].tolist(),"visible_cap_z_m":float(p[2]),"photo_top_px":[u,v]})
    write(DATA/"北端近景判读.json",{"basis":"north-facing public photograph; entrance node/9223895764; R15 inferred garden groups",
         "documented_form":"front garden piers, low planting and main arch in different depth planes",
         "status":"approximate positions and sizes, no as-built survey","crown_edits":edits,"low_canopy":little,"piers":piers})
    print("north garden",len(edits),len(little))


if __name__=="__main__":
    run()
