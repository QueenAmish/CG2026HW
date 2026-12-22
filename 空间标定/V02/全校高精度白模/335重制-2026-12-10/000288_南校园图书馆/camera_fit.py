"""Fit repeatable photographic stations to *design* landmarks, not to tagged camera XY.
Pixels are read in published previews, without resampling a photograph here.
"""
from survey335 import *
from math import sin,cos,radians
from scipy.optimize import least_squares
# u is absolute. v is the signed offset from the corresponding reader entrance centre.
# h is relative to the common entry threshold. Unknown optical distortion remains.
w=[('pN-base',.55,3.28,0,570,656),('pS-base',.55,-3.28,0,684,656),
   ('pN-cap',.55,3.28,4.10,571,582),('pS-cap',.55,-3.28,4.10,682,582),
   ('p2S-foot',.55,-12.16,0,839,657),('p2N-foot',.55,12.16,0,416,655),
   ('high-step-N',-1.25,5.64,0,526,662),('high-step-S',-1.25,-5.64,0,727,662),
   ('mid-N',-6.31,5.64,-2.24,512,714),('mid-S',-6.31,-5.64,-2.24,743,714),
   ('bottom-N',-12.49,6.25,-4.34,485,787),('bottom-S',-12.49,-6.25,-4.34,770,787),
   ('screen-head-N',3.85,2.67,3.91,582,600),('screen-head-S',3.85,-2.67,3.91,671,600),
   ('fold-N',.8,6.48,5.67,512,556),('fold-S',.8,-6.48,5.67,742,556)]
e=[('arch-S',79.2,-3.67,5.32,317,263),('arch-N',79.2,3.67,5.32,609,263),
   ('apex',79.2,0,6.28,465,225),('extrados',79.2,0,7.01,465,195),
   ('column-S',79.2,-4.17,0,286,495),('column-N',79.2,4.17,0,640,494),
   ('screen-S',74,-3.60,0,357,477),('screen-N',74,3.60,0,593,478),
   ('transom-S',74,-3.60,2.23,358,405),('transom-N',74,3.60,2.23,593,406),
   ('screen-fascia-S',74,-3.6,5.36,360,309),('screen-fascia-N',74,3.6,5.36,592,309),
   ('overhang-S',79.27,-3.66,8.52,314,142),('overhang-N',79.27,3.66,8.52,620,142)]
def fit_view(label,records,size,f35,outside,init,uv0):
    sensor=math.hypot(36,24)
    pixels=math.hypot(*size)*f35/sensor
    measured=np.array([r[4:] for r in records],float)
    pos=np.array([r[1:4] for r in records]);pos[:,1]+=uv0
    def project(params,ret_axes=False):
        x,y,z,pan,pitch,roll=params
        yaw=radians(pan)+(math.pi if outside>0 else 0);t=radians(pitch);r=radians(roll)
        fwd=np.array([cos(yaw)*cos(t),sin(yaw)*cos(t),sin(t)])
        ex=np.array([sin(yaw),-cos(yaw),0.0]);up=np.cross(ex,fwd)
        right=ex*cos(r)+up*sin(r);up=-ex*sin(r)+up*cos(r)
        if ret_axes:return [fwd.tolist(),right.tolist(),up.tolist()]
        rel=pos-[x,y,z]
        return measured*0+np.c_[rel@right,-rel@up]/(rel@fwd)[:,None]*pixels+np.asarray(size)*.5
    def f(p):
        pix=((project(p)-measured)/3.0).ravel()
        return np.r_[pix,p[5]/1.2,(p[2]-init[2])/.22]
    params=least_squares(f,init,loss='soft_l1',bounds=([-200,0,init[2]-.26,-8,-5,-3],[200,140,init[2]+.26,8,25,3])).x
    calc=project(params);err=np.linalg.norm(calc-measured,axis=1)
    return {'source':label,'reference_px':size,'equiv_35mm_mm':f35,'projection_focal_px':pixels,'blender_lens_at_sensor_width_36mm':pixels*36/size[0],
     'position_uv_height_relative_to_threshold':params[:3].tolist(),'angles_in_local_frame_deg':params[3:].tolist(),'look_right_up':project(params,True),
     'rmse_px':float(np.sqrt(np.mean(err**2))),'max_px':float(max(err)),'residuals':[{'target':r[0],'uvh':pos[j].tolist(),'read_px':measured[j].tolist(),'projected_px':calc[j].tolist(),'delta_px':err[j]} for j,r in enumerate(records)]}
if __name__=='__main__':
    results=[fit_view('W26a',w,[1280,960],24,-1,[-48,W,-2.8,0,14,0],W),fit_view('E21',e,[960,720],23,1,[94,A,1,0,8,0],A)]
    d={'method':'Robust pinhole resection using candidate building dimensions. Human-readable study, no surveyed camera implied. EXIF focal length applies to the full diagonal. GPS excluded. W26a assumed same 24 mm equivalent as the near photo.','views':results}
    for v in results:print(v['source'],v['position_uv_height_relative_to_threshold'],v['angles_in_local_frame_deg'],v['rmse_px'],v['max_px'])
    (D/'camera_fit.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')

