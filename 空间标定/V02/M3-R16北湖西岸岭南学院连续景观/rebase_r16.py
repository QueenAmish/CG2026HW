"""Cut the archived terrain in stable local coordinates after removing sub-millimetre slivers."""
from pathlib import Path
import sys
import numpy as np
import shapely as shp

import plan_site_r16 as site
from project_r16 import REVIEW, write


def simplify_seams(g):
    # R15.2 split its shore mesh along two independently stored float grids. A tiny
    # closing eliminates zero-width internal contours from the common support mask.
    return g.buffer(.00014,quad_segs=1,join_style="mitre").buffer(-.00014,quad_segs=1,join_style="mitre").simplify(.00012)


def cut_by_index(xyz,ids,mask):
    polygons=shp.polygons(xyz[:,:,:2])
    shp.prepare(mask)
    overlap=shp.intersects(mask,polygons)
    whole=overlap&shp.covers(mask,polygons)
    partial=np.flatnonzero(overlap&~whole)
    pieces,ix=shp.get_parts(shp.intersection(polygons[partial],mask),return_index=True)
    use=(shp.get_type_id(pieces)==3)&(shp.area(pieces)>1.e-8)
    if not use.any():return xyz[whole],ids[whole]
    triangles,ii=shp.get_parts(shp.constrained_delaunay_triangles(pieces[use]),return_index=True)
    index=partial[ix[use][ii]]
    used=(shp.area(triangles)>1.e-8)&(shp.get_type_id(triangles)==3)
    xy=shp.get_coordinates(triangles[used]).reshape(-1,4,2)[:,:3,:]
    parents=index[used]
    original=xyz[parents]
    n=np.cross(original[:,1]-original[:,0],original[:,2]-original[:,0])
    nonvertical=np.abs(n[:,2])>1.e-8
    xy=xy[nonvertical];parents=parents[nonvertical];n=n[nonvertical];original=original[nonvertical]
    z=original[:,:1,2]-np.sum((xy-original[:,:1,:2])*n[:,None,:2],axis=-1)/n[:,2,None]
    return np.concatenate([xyz[whole],np.dstack((xy,z))]),np.concatenate([ids[whole],ids[parents]])


def run():
    from plan_common import footprint
    target=REVIEW
    target.mkdir(exist_ok=True)
    site.REVIEW=target
    site.footprint=lambda xy,within=None:simplify_seams(footprint(xy,within))
    site.surface_cut=cut_by_index
    site.main()


if __name__=="__main__":
    run()
