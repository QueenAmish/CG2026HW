"""Compute a Z-only cut under the existing L1 mesh. Run with desktop Python."""
from pathlib import Path
import numpy as np
import shapely as sh

from scene_io import DATA, digest, write


def main():
    src = DATA/"善思堂首层投影源.npz"
    with np.load(src) as f:
        points, surf = f["xyz"], f["faces"]
    z = float(points[:,2].max())
    top = surf[(points[surf,2] > z-.001).all(axis=1)]
    slab = sh.union_all(sh.polygons(points[top,:2]))
    with np.load(DATA/"园路与场地.npz") as f:
        xyz, tri = f["vertices"], f["faces"][:,:3].astype(int)
    dist = sh.distance(sh.points(xyz[:,:2]), slab)
    # The grass surface is lower than the finished floor. Ease the external shoulder.
    t = np.clip((dist-.42)/2.90,0.,1.)
    dz = -np.maximum(xyz[:,2]-z+.061,0.)*(1.-t*t*(3.-2.*t))
    vertices = xyz[tri]
    mask = (vertices[:,:,2].max(axis=1) > z-.046)
    mask &= (vertices[:,:,0].min(axis=1) < slab.bounds[2]) & (vertices[:,:,0].max(axis=1)>slab.bounds[0])
    mask &= (vertices[:,:,1].min(axis=1) < slab.bounds[3]) & (vertices[:,:,1].max(axis=1)>slab.bounds[1])
    cuts = sh.intersection(sh.polygons(vertices[mask,:,:2]), slab)
    checks, base = [], []
    for indices, polygon in zip(tri[mask],cuts,strict=True):
        if polygon.area < 1.e-9:
            continue
        cell = xyz[indices]
        edge = sh.get_coordinates(polygon)
        weight = np.linalg.solve(np.column_stack((cell[:,:2],np.ones(3))).T,
                                 np.column_stack((edge,np.ones(len(edge)))).T).T
        checks.extend((indices, w) for w in weight)
        base.extend(weight @ cell[:,2])
    # Only active where a large ground triangle crosses the footprint edge.
    for indices, w in checks:
        excess = w @ (xyz[indices,2]+dz[indices]) - (z-.045)
        if excess>0:
            dz[indices] -= (excess+.00001)*w/(w@w)
    # Keep original duplicate boundary vertices at an identical elevation.
    active = np.flatnonzero(dz < -.00001)
    groups = {}
    for i in active:
        groups.setdefault(tuple(np.round(xyz[i,:2],3)),[]).append(i)
    for group in groups.values():
        dz[group] = min(dz[group])
    dz[np.abs(dz)<.00001]=0.
    ids = np.flatnonzero(dz)
    faces = np.stack([w[0] for w in checks])
    weights = np.stack([w[1] for w in checks])
    result = np.sum((xyz[faces,2]+dz[faces])*weights,axis=1)
    assert max(result)<z-.044 and -min(dz)<.35
    np.savez_compressed(DATA/"廊前调坡.npz",ids=ids,dz=dz[ids],faces=faces,weights=weights,
                        z=z,xy=xyz[ids,:2],old=xyz[ids,2])
    summary={"display_only":True,"raw_slab_hash":digest(src),"display_floor_m":z,
             "slab_area_m2":slab.area,"active_vertices":len(ids),"checks":len(checks),
             "max_intrusion_before_m":max(base)-z,"min_clearance_after_m":z-max(result),
             "max_cut_m":-min(dz),"outer_transition_m":2.90}
    write(DATA/"廊前调坡.json",summary)
    print(summary)


if __name__=="__main__":
    main()
