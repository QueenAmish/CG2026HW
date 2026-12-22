"""Single-view fit to the school's archive print, adjusting the camera, not the photograph."""
from position import *
from scipy.optimize import least_squares
import numpy as np
def solve():
    # Coordinates relative to the unlettered frame 180..721 x 111..484. Corner ordering follows the western annex.
    pairs=[((-X,-Y,0),(562,423)),((-X,-Y,6.80),(562,245)),((X,-Y,6.80),(691,282)),((X,-Y,.0),(687,412)),
           ((-X,0,9.252),(465,181)),((-X,-.27,10.264),(471,151)),((X,-.27,10.264),(607,217)),((-X,-2.39,1.67),(508,374)),
           ((-X,-2.39,5.03),(507,300)),((WL,-WA,UP),(340,417)),((WL,WA,UP),(250,414)),((WL,.0,4.948),(295,277)),
           ((WL,-WA,3.665),(341,321)),((WL,WA,3.665),(249,320)),((-X,-WA,3.665),(459,347)),((WL,0,2.179),(289,369))]
    inputs=np.array([u for u,v in pairs]);dp=np.array([v for u,v in pairs],float)
    def project(t):
        ex,ey,ez,tx,ty,tz,lens=t
        eye=np.array([ex,ey,ez]);u=np.array([tx,ty,tz])-eye;u/=np.linalg.norm(u)
        side=np.cross(u,[0,0,1]);side/=np.linalg.norm(side);up=np.cross(side,u)
        x=inputs-eye
        projected=542*lens/36*np.column_stack((x@side,-x@up))/(x@u)[:,None]
        return projected+[451,298]
    def diff(t):
        return np.r_[(project(t)-dp).ravel(),(t[2]-1.45)*18,(t[3]+4.54)*8,(t[4]-.117)*4]
    f=least_squares(diff,[-24,-16,1.5,-4.,0.,4.81,31.],bounds=([-90,-90,.51,-8.,-5.,1.,14.],[-14.6,-7.4,3.,4.,6.,8.,135.]),loss='soft_l1',f_scale=9)
    eye=f.x[:3];at=f.x[3:6];px=project(f.x)
    note=dict(eye=xyz(*eye),aim=xyz(*at),lens=f.x[6],sensor_width=36,frame=[1192,822],eye_local=eye.tolist(),aim_local=at.tolist(),
        archive_width=542,archive_bounds_px=[180,111,722,485],orientation='推定西南朝东北',observed=dp.tolist(),estimated=px.tolist(),residual_px=np.linalg.norm(px-dp,axis=1).tolist(),
        limit='取向、比例与檐高为单张历史照片的透视近似。不是摄影测量。')
    print(f.x,round(float(np.mean(note['residual_px'])),2));print(np.c_[dp,px].round(1))
    # This was the R1 camera fit. camera324.py owns the current R2 camera.
    (HERE/'取证暂存').mkdir(exist_ok=True)
    write('取证暂存/R1初拟相机.json',note)
if __name__=='__main__':solve()

