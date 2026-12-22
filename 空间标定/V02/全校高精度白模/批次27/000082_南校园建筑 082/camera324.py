"""Fit a pinhole camera with bounded lens shift. Original image pixels are never changed."""
import numpy as np
from scipy.optimize import least_squares
from position import *
landmarks=[
    ('main.SW.foot',(-X,-Y,0),(562,423)),
    ('main.SW.verge',(-X,-Y,6.828),(562,244)),
    ('main.SE.verge',(X,-Y,6.828),(691,282)),
    ('main.SE.foot',(X,-Y,0),(687,412)),
    ('flue.W',(-7.15,-.5125,10.252),(471,151)),
    ('flue.E',(7.15,-.5125,10.252),(607,217)),
    ('casement.W.1',(-X,-2.063,1.673),(507,374)),
    ('casement.W.2',(-X,-2.063,5.033),(507,300)),
    ('wing.SW.foot',(WL,-WA,UP),(340,417)),
    ('wing.NW.foot',(WL,WA,UP),(250,414)),
    ('wing.W.verge',(WL,0.,5.144),(295,277)),
    ('wing.SW.verge',(WL,-WA,4.055),(341,321)),
    ('wing.NW.verge',(WL,WA,4.055),(249,320)),
    ('wing.SE.eave',(LINK-.125,-2.329,3.634),(459,347)),
    ('wing.window.W',(WL,-.17,2.164),(289,369)),
    ('wing.window.S1',(-11.81,-WA,2.184),(382,373)),
    ('wing.window.S2',(-9.539,-WA,2.184),(427,373)),
    ('wing.vent',(-9.55,0.,5.94),(370,242)),
    ('wash.window',(WL,3.183,2.032),(202,370))]
co=np.array([v for _,v,q in landmarks]);obs=np.array([q for _,v,q in landmarks],float)
def project(t):
    ex,ey,ez,yaw,pitch,lens,sx,sy=t
    eye=np.array([ex,ey,ez]);f=np.array([np.cos(yaw)*np.cos(pitch),np.sin(yaw)*np.cos(pitch),np.sin(pitch)])
    side=np.cross(f,[0,0,1]);side/=np.linalg.norm(side);up=np.cross(side,f)
    x=co-eye
    proj=542*lens/36*np.column_stack((x@side,-x@up))/(x@f)[:,None]
    return proj+[451-542*sx,298+542*sy]
def diff(t):
    return np.r_[(project(t)-obs).ravel(),(t[2]-1.46)*13,(t[4]-.015)*120,t[6]*110,t[7]*25]
g=least_squares(diff,[-28,-17,1.45,.73,.026,34.,.02,-.108],bounds=([-90,-90,.69,.36,-.054,16.,-.2,-.32],[-15.2,-6.9,3.,1.3,.17,130.,.2,.22]),loss='soft_l1',f_scale=10)
px=project(g.x)
print(g.x, np.linalg.norm(px-obs,axis=1).mean())
print(np.column_stack((obs,px,np.linalg.norm(px-obs,axis=1))).round(1))
ex,ey,ez,yaw,pitch,lens,sx,sy=g.x
eye=np.array([ex,ey,ez])
direction=np.array([np.cos(yaw)*np.cos(pitch),np.sin(yaw)*np.cos(pitch),np.sin(pitch)])
aim=eye+direction*(20/np.cos(yaw))
write('校史复拍相机.json',dict(
    eye=xyz(*eye),aim=xyz(*aim),lens=lens,sensor_width=36,frame=[1626,1122],
    eye_local=eye.tolist(),aim_local=aim.tolist(),shift_x=sx,shift_y=sy,
    archive_width=542,archive_bounds_px=[180,111,722,485],orientation='推定西南向东北',
    feature_ids=[t[0] for t in landmarks],landmarks_local_m=co.tolist(),
    observed=obs.tolist(),estimated=px.tolist(),residual_px=np.linalg.norm(px-obs,axis=1).tolist(),
    limit='校史图集标称建造年份。相机使用单张图像与模型推定，横移限制为画幅宽度的 20%，拟合达到此上限。黑白图无已知相机参数。'))
