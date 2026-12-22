"""Fit the replacement exterior apron to the signed R06 paving and actual soil."""

import numpy as np
from shapely.geometry import Polygon,mapping
from analyze_l02 import Surface,TERRAIN_ID,PAVING
from l02_data import APRON,BANK,HERE,read,write
TOE=-2.8061
TOE_Z=17.2265
WEST_EDGE=-7.44
EAST_EDGE=7.44


def parameter(u,surface):
    # The accepting piece remains around original s=0, with a 1.2mm joint from the extant grid.
    samples=np.linspace(-.034,.136,86)
    chosen=[(float(s),surface.heads(s,u,PAVING)) for s in samples]
    reads=[(s,actual[0][0]) for s,actual in chosen if actual and 17.18<actual[0][0]<17.30]
    if reads:
        s,z=reads[0]
        return s-.0012,z
    return -.026,17.223


def main():
    surface=Surface({PAVING,TERRAIN_ID})
    u=np.linspace(WEST_EDGE,EAST_EDGE,131)
    found=np.asarray([parameter(p,surface) for p in u])
    # Isolated narrow voids at a paving joint must not take over the adjacent whole apron edge.
    t=np.asarray([np.median(found[max(0,k-2):k+3],axis=0) for k in range(len(u))])
    t[:,0]=np.clip(t[:,0],-.039,.046)
    t[:,1]=np.clip(t[:,1],17.211,17.236)
    bed=[]
    for s in (-2.78,-2.34,-1.45,-.65,-.18):
        for p in np.linspace(-7.36,7.36,17):
            hit=surface.heads(s,p,TERRAIN_ID)
            if hit:
                bed.append({"s":s,"u":p,"actual_z":hit[0][0]})
    if len(bed)<72:
        raise ValueError("可用场地支承点不足")
    phase={"toe":TOE,"toe_grade_z":TOE_Z,"bottom_z":round(min(r["actual_z"] for r in bed)-.037,5),
           "u_bounds":[WEST_EDGE,EAST_EDGE],"join":[[p,*x] for p,x in zip(u,t)],
           "substrate_supports":bed,"source":"CAMPUS/R06/ENTRY/000291",
           "profile_status":"photo_estimated with signed landing"}
    axis=read(BANK)["axis"]
    xyz=np.asarray(axis["toe"])+np.asarray([[TOE,WEST_EDGE],[TOE,EAST_EDGE],
                                           *np.c_[t[:,0],u][::-1].tolist()])@np.asarray([axis["s"],axis["u"]])
    area=Polygon(xyz)
    write(APRON,phase)
    write(HERE/"一教新平坪保持通行域.geojson",{"type":"FeatureCollection","coordinates":"V01 local XY metres",
          "features":[{"id":"R171/000291/L02/APRON","type":"Feature","geometry":mapping(area),
                       "properties":{"kind":"paving","source_component":"CAMPUS/R06/ENTRY/000291",
                                     "area_m2":round(area.area,2)}}]})
    print("L02_APRON",area.area,phase["bottom_z"],len(bed),
          [round(float(t[:,0].min()),5),round(float(t[:,0].max()),5)],flush=True)


if __name__=="__main__":
    main()
