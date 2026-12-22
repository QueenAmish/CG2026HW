"""Recover individually closed R07 paving units within the agreed plaza."""

import gzip
import json
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import shapely as sh
from shapely.geometry import Polygon

from prepare_north_ground import HERE,R07,Grade,SOUTH_LINK


def source_parts(row,grade,plaza,use_z=None):
    v=np.asarray(row["vertices"],dtype=np.float64)
    f=np.asarray(row["faces"],dtype=np.int32)[:,:3]
    x=f.ravel()
    y=np.roll(f,1,axis=1).ravel()
    sep,labels=connected_components(coo_matrix((np.ones(len(x)),(x,y)),shape=(len(v),len(v))),directed=False)
    keeps=sh.contains_xy(plaza,v[:,0],v[:,1])
    if use_z:
        keeps &= v[:,1]<use_z
    used=np.ones(sep,dtype=bool)
    used[labels[~keeps]]=False
    source_xy=v[:,:2]
    if use_z:
        # R07 stone edging stands 0.14 m above its old receiving grade.
        shift=np.empty(sep,dtype=np.float64)
        shift.fill(np.inf)
        ground_z=grade(source_xy)
        thickness=np.empty(sep,dtype=np.float64)
        thickness.fill(-np.inf)
        np.maximum.at(thickness,labels,v[:,2])
        np.minimum.at(shift,labels,ground_z+.14)
        v[:,2] += np.clip(shift[labels]-thickness[labels],-.045,.045)
    else:
        # Interpolate only the south interface and northern deck adjustments.
        shift=grade(source_xy)-grade.original(source_xy)
        v[:,2]+=shift
    final=f[used[labels[f[:,0]]]]
    vertices,idx=np.unique(final,return_inverse=True)
    return v[vertices],idx.reshape(-1,3),int(used.sum())


def main():
    plan=json.loads((R07/"北门广场地形与铺装.json").read_text(encoding="utf-8"))
    raw=plan["plaza_raw"]["coordinates"][0]
    outline=[*raw[:7],SOUTH_LINK[-1,:2].tolist(),raw[7],SOUTH_LINK[0,:2].tolist(),*raw[8:]]
    plaza=Polygon(outline)
    grade=Grade(raw[:2],plaza)
    with gzip.open(R07/"北门场地装配.json.gz","rt",encoding="utf-8") as f:
        cache=json.load(f)
    p,pt,p_units=source_parts(cache["objects"][0],grade,plaza.buffer(-.034))
    r,rt,r_units=source_parts(cache["objects"][1],grade,plaza.buffer(-.03),672.2)
    np.savez_compressed(HERE/"北门可复用石件.npz",paving=p,paving_faces=pt,edge=r,edge_faces=rt,
                        source_unit_counts=np.asarray([p_units,r_units],dtype=np.int32))
    print("R15 reused paving",len(p),len(pt),p_units,"curb",len(r),len(rt),r_units,flush=True)


if __name__=="__main__":
    main()
