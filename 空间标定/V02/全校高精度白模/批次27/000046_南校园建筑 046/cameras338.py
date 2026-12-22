"""Three independent camera estimates from manually read correspondences on 058, 059 and 273.
Do not move any mesh, alter an image or write geometry. Inputs use local axes and V01 Z.
"""
from pathlib import Path
import math,json
from scipy.optimize import least_squares
import numpy as np
P=Path(__file__).parent
shots=json.loads((P/'机位.json').read_text(encoding='utf8'))
record={}
def match(key,size,pts,initial,lower,upper,normal='west'):
    w,h=size
    p=np.array(pts,dtype=float)
    def basis(v):
        x,y,z,a,b,f=v
        front=np.array([-1,a,b]) if normal=='west' else np.array([a,1,b])
        front/=np.linalg.norm(front)
        right=np.cross(front,[0,0,1]);right/=np.linalg.norm(right)
        up=np.cross(right,front)
        return np.array([x,y,z]),front,right,up
    def error(v):
        eye,front,right,up=basis(v)
        pp=p[:,:3]-eye
        uv=(pp@np.array([right,-up]).T)/(pp@front)[:,None]*v[5]/36.*max(w,h)+[w/2,h/2]
        return (uv-p[:,3:]).ravel()
    res=least_squares(error,initial,bounds=(lower,upper),loss='soft_l1',f_scale=9)
    eye,front,*_=basis(res.x)
    err=error(res.x).reshape(-1,2)
    dims=[int(1.5*w),int(1.5*h)] if w>h else [w,h]
    spec=dict(eye=eye.tolist(),focus=(eye+front*8).tolist(),lens=float(res.x[5]),dims=dims,ortho=0)
    shots[key]=spec
    record[key]=dict(points='local x, local y, world z, image u, image v',observations=pts,
       rmse_uv_px=float(np.sqrt(np.mean(np.sum(err*err,1)))),residuals_px=err.tolist(),
       camera=spec,source_image_wh=size,state='photo_estimated')
    print(key,record[key]['rmse_uv_px'],spec)
# East frontage, left half occluded. The wall corners, not the leaves of the trees, are control features.
match('east058',(960,720),[
 (12.19,7.426,24.7,938,546),(12.192,7.426,27.96,922,320),
 (12.15,-3.854,27.586,164,338),(12.15,4.221,27.586,683,337),(12.15,6.038,27.586,810,336),
 (12.15,-3.854,25.532,160,479),(12.15,4.221,25.532,684,477),(12.15,6.038,25.532,811,477),
 (12.192,-.685,27.365,353,352),(12.192,2.841,27.365,585,350),
 (11.234,.172,24.7,412,537),(11.234,1.984,24.7,526,537),
 (11.234,1.078,27.401,469,359),(13.318,1.078,24.527,469,559),
 (13.378,1.078,28.266,468,272),(9.3085,4.4885,30.415,638,191),
 (9.3085,-6.352,30.522,144,190)
],[22.355,1.078,25.278,0.,.163,26],[19.18,-.78,24.61,-.16,.043,17],[32,2.673,26.41,.16,.311,49])
match('entry059',(960,1280),[
 (11.234,.172,24.7,266,924),(11.234,1.984,24.7,693,924),
 (11.234,.172,27.28,260,284),(11.234,1.984,27.28,697,284),
 (11.234,1.078,27.401,474,254),(11.234,1.078,26.85,476,417),
 (11.754,1.078,27.455,468,162),(12.192,-.685,24.7,24,1032),
 (12.192,2.841,24.7,947,1032),(12.895,1.078,24.7,467,1167),
 (12.192,-.685,27.367,6,162),(12.192,2.841,27.367,954,172)
],[15.66,1.08,26.011,0.,-.02,29],[14.25,.915,25.79,-.073,-.181,16],[18.711,1.215,26.58,.073,.124,57])
match('court273',(960,720),[
 (-9.3085,-6.352,30.522,112,244),(9.3085,-6.352,30.522,763,246),
 (-5.385,1.53537,24.7,299,463),(5.385,1.53537,24.7,608,464),
 (-5.385,1.53537,27.269,299,387),(5.385,1.53537,27.269,609,387),
 (-2.984,1.53537,25.533,362,440),(0,1.53537,25.533,453,440),(2.984,1.53537,25.533,543,441),
 (0,1.53537,27.479,454,387),(0,.417,28.265,454,371),(0,4.489,30.414,454,309),
 (7.583,-5.197,25.662,694,453),(7.583,-5.197,27.596,694,379),
 (10.489,-7.426,26.882,830,405),(10.489,-7.426,25.959,830,440),
 (6.369,-5.197,24.573,660,488),(-6.369,-5.197,24.573,215,487)
],[0,-24.028,26.01,.051,.065,27],[-2.517,-42.,25.546,-.15,-.023,15],[3.908,-15.657,26.928,.147,.154,48],'north')
shots['PBR_east']={**shots['east058'],'pbr':True}
shots['PBR_court']={**shots['court273'],'pbr':True}
shots['PBR_gate']={**shots['entry059'],'pbr':True}
shots['east_sign'].update(lens=29,focus=[11.753,2.37,26.663],dims=[1092,973])
for key in ['east058','entry059']:
    shots[key+'_closed']={**shots[key],'shut':True}
for name,d in [('机位.json',shots),('照片机位复算.json',record)]:
    (P/name).write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
