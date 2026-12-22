"""Fit a reference camera with surveyed-photo ties and existing floor heights."""

import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

HERE=Path(__file__).resolve().parent
model=json.loads((HERE/"model.json").read_text(encoding="utf-8"))
front=model["envelope"]["depth_m"]-.36
center=model["envelope"]["width_m"]/2
ties=[
    ("east-jamb-threshold",center+1.03,front-.15,16.17,563,904),
    ("west-jamb-threshold",center-1.02,front-.15,16.17,732,905),
    ("east-jamb-head",center+1.03,front-.15,18.503,567,722),
    ("west-jamb-head",center-1.02,front-.15,18.503,731,722),
    ("L2-centre-east-sill",center+.949,front-.137,20.272,570,580),
    ("L2-centre-west-sill",center-.949,front-.137,20.272,719,580),
    ("L2-centre-east-head",center+.949,front-.137,21.864,569,470),
    ("L2-centre-west-head",center-.949,front-.137,21.864,720,466),
    ("L3-centre-east-sill",center+.949,front-.137,23.506,577,375),
    ("L3-centre-west-sill",center-.949,front-.137,23.506,714,373),
    ("L3-centre-east-head",center+.949,front-.137,25.125,575,282),
    ("L3-centre-west-head",center-.949,front-.137,25.125,714,278),
    ("north-eave-centre",center,front+.460,26.34,644,166),
    ("left-ground-window-sill",center+3.39,front-.110,17.05,345,827),
    ("left-ground-arch-crown",center+3.39,front-.092,18.65,346,724),
    ("right-ground-window-sill",center-3.39,front-.110,17.05,935,837),
    ("right-ground-arch-crown",center-3.39,front-.092,18.65,932,721),
]


def orientation(yaw,pitch,roll):
    forward=np.array((math.sin(yaw)*math.cos(pitch),-math.cos(yaw)*math.cos(pitch),math.sin(pitch)))
    right=np.array((-math.cos(yaw),-math.sin(yaw),0))
    up=np.cross(right,forward)
    desired_right=right*math.cos(roll)+up*math.sin(roll)
    desired_up=up*math.cos(roll)-right*math.sin(roll)
    return desired_right,desired_up,forward


def project(params):
    x,y,z,f,yaw,pitch,roll=params
    b,c,d=orientation(yaw,pitch,roll)
    world=np.asarray([p[1:4] for p in ties])
    delta=world-np.asarray((x,y,z))
    denom=delta@d
    return np.column_stack((640+f*(delta@b)/denom,480-f*(delta@c)/denom))


def fit():
    observed=np.asarray([p[4:] for p in ties])
    def residual(p):
        prior=np.array(((p[0]-17.7945)*3.1,(p[1]-22.1278)*3.4,
                        (p[2]-17.90)*4,(p[3]-886)*.033,(p[-1]+.01)*45))
        return np.append((project(p)-observed).flatten(),prior)

    options=([16.0,19.1,16.71,650,-.17,.02,-.07],
             [21.9,25.3,19.65,1100,.145,.70,.07])
    result=least_squares(residual,[18.8,22.1,17.8,886,.075,.28,-.009],
                         bounds=options,loss="huber",f_scale=10)
    x,y,z,f,yaw,pitch,roll=result.x
    right,up,forward=orientation(yaw,pitch,roll)
    projected=project(result.x)
    summary={
        "camera_state":"photo_estimated",
        "local_eye":[x,y,z],
        "local_right":right.tolist(),"local_up":up.tolist(),"local_forward":forward.tolist(),
        "image_size":[1280,960],"focal_px":f,"blender_lens_mm_at_sensor36":f*36/1280,
        "reference_EXIF_loc":[17.7945,22.1278],
        "angular_and_perspective_ties":[{"name":p[0],"uv_source":p[4:],
             "uv_model":projected[i].round(2).tolist()} for i,p in enumerate(ties)],
        "pixel_rms":float(np.sqrt(np.mean((projected-observed)**2))),
        "notes":"三层既有楼板高、取证遮挡和源照片焦距上限共同约束。摄影机为用于同物比较的估算机位。"
    }
    (HERE/"R19.6_北面同机位.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",
                                               encoding="utf-8")
    print(json.dumps({key:summary[key] for key in ("local_eye","blender_lens_mm_at_sensor36","pixel_rms")}))

    return summary


if __name__=="__main__":
    fit()

