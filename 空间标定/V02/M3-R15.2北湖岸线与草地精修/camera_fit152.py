"""Estimate the source-photo view from the archived gate and the two water edges."""
import math

import numpy as np
from scipy.optimize import least_squares
from shapely.geometry import shape

from site152 import CHECK, DATA, DISPLAY_Z, V02, read, write


def camera_vectors(yaw,pitch):
    a,b=np.radians([yaw,pitch])
    return (np.array([math.cos(a),-math.sin(a),0.]),
            np.array([-math.sin(a)*math.sin(b),-math.cos(a)*math.sin(b),math.cos(b)]),
            np.array([math.sin(a)*math.cos(b),math.cos(a)*math.cos(b),math.sin(b)]))


def project(world,eye,yaw,pitch,f):
    east,up,fwd=camera_vectors(yaw,pitch)
    d=np.asarray(world)-eye
    depth=d@fwd
    with np.errstate(divide="ignore",invalid="ignore"):
        return np.stack([500+f*(d@east)/depth,333.5-f*(d@up)/depth],axis=-1)


def fit():
    cfg=read(V02/"M3-北门广场精修R07/北门参数.json")
    gate=np.array(cfg["photo_constrained_gate_center_xy_m"])
    across=np.asarray(cfg["across_east"])
    across=across/np.linalg.norm(across)
    axis=np.array([-across[1],across[0]])
    positions=[]
    target=np.array([[445.9,243.2],[462.3,240.6],[483.3,236.1],[511.8,235.2],[532.7,239.4]])
    for u,z in zip(cfg["column_axes_m"][:5],cfg["column_finial_heights_m"][:5]):
        xy=gate+u*across-1.55*axis
        positions.append([*xy,z+cfg["arch_footing_display_z_m"]])
    shore=shape(read(DATA/"北湖岸线版本.geojson")["features"][2]["geometry"])
    sides=[]
    for y in (515.,601.):
        from shapely.geometry import LineString
        cut=LineString([(90,y),(224,y)]).intersection(shore)
        side=sorted([z for z in cut.coords])
        sides.append([[*side[0],DISPLAY_Z],[*side[-1],DISPLAY_Z]])
    sides=np.array(sides)
    measured=[np.array([[18,334],[160,319],[287,307]]),
              np.array([[984,329],[838,315],[707,305]])]
    south=np.array([(127.1119+161.5827)/2.,(490.6821+483.8453)/2.])
    def frame(v):
        side,back,h,yaw,pitch,f=v
        eye=np.r_[south+across*side-axis*back,DISPLAY_Z+h]
        return eye,yaw,pitch,f
    def residual(v):
        eye,yaw,pitch,f=frame(v)
        p=project(positions,eye,yaw,pitch,f)
        out=list((p-target).ravel())
        for i in range(2):
            a,b=project(sides[:,i,:],eye,yaw,pitch,f)
            t=b-a
            n=np.array([-t[1],t[0]])/np.linalg.norm(t)
            out.extend((measured[i]-a)@n)
        # Soft eye-height and shore-side priors resolve photographic depth ambiguity.
        out.extend([(v[2]-1.65)/.32,(v[1]-1.15)/1.2])
        return np.array(out)
    result=least_squares(residual,[0.,1.2,1.65,10.2,-2.72,1000],
                         bounds=([-4.,.15,1.25,6.,-5.,710.],[4.,4.1,2.15,15.,-.7,1260.]),
                         loss="soft_l1",f_scale=1.8)
    eye,yaw,pitch,f=frame(result.x)
    east,up,forward=camera_vectors(yaw,pitch)
    receipt={"reference_size_px":[1000,667],"eye_xyz":eye.tolist(),"aim_xyz":(eye+forward*150.).tolist(),
             "yaw_east_of_north_deg":yaw,"pitch_deg":pitch,"lens_36mm_sensor_mm":f*36/1000,
             "input_gate_pixels":target.tolist(),"projected_gate_pixels":project(positions,eye,yaw,pitch,f).tolist(),
             "water_edge_input_px":[p.tolist() for p in measured],"position_status":"photo_estimated",
             "landmark_rmse_px":float(np.sqrt(np.mean(residual(result.x)[:-2]**2)))}
    write(DATA/"校方北湖照片机位.json",receipt)
    print(receipt)


if __name__=="__main__":
    fit()
