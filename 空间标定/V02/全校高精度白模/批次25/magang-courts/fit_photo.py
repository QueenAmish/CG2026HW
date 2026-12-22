"""Relative-height check from distant cameras. Center tolerance several pixels, not ground control."""
from scipy.optimize import least_squares
from reference import *
CAM=([(53,702,158),(54,657,105),(55,568,185),(56,543,126),(57,391,157),(58,401,104)],[(53,428,485),(54,467,499),(55,463,454),(56,496,474),(57,531,431),(58,555,442)])
sites={i:Site(i)for i in range(53,59)}
def project(p,xyz):
 x,y,z,az,pitch,f=p
 fr=np.array([np.sin(az)*np.cos(pitch),np.cos(az)*np.cos(pitch),-np.sin(pitch)])
 rt=np.array([np.cos(az),-np.sin(az),0])
 dn=np.cross(fr,rt);v=xyz-np.array([x,y,z])
 return np.stack((640.+v@rt*f/(v@fr),360.+v@dn*f/(v@fr)),1)
def residual(p):
 xyz=np.array([sites[n].w(0,0,h)for n,h in zip(sites,p[6:])])
 q=project(p[:6],xyz)
 return np.r_[((q-np.array(CAM[0])[:,1:])/4.2).reshape(-1), (p[6:]-[30,29.4,29.2,26.9,24.6,24.9])/[.8,.9,.8,2.5,2.5,2.5],(p[5]-940)/70]
if __name__=='__main__':
 p=least_squares(residual,[382.,430.,139.,3.1,1.0,940.,30,29.4,29.2,26.9,24.6,24.9]).x
 print(np.round(p,2))
 for n,h in zip(sites,p[6:]):
  s=sites[n];xy=np.array([s.w(x,y,h)for x,y in s.geom]);print(n,np.round(project(p[:6],xy),1).tolist())

