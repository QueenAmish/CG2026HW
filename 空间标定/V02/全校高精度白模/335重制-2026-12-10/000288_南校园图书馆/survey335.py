"""Read-only registration of the library's guide against campus coordinates.
The 23 GCPs exclude both entrances. No previous building geometry is used.
Run with Python 3, numpy, scipy, pyproj and Pillow. Graphical output is original linework.
"""
from pathlib import Path
import json, math, hashlib
import numpy as np
from scipy.optimize import least_squares
from pyproj import Transformer
P=Path(__file__).resolve().parent
D=P/'preflight'
D.mkdir(exist_ok=True)
source=P/'campus_input.json'
if not source.exists(): raise SystemExit("Missing frozen campus_input.json")
c=json.loads(source.read_text('utf8'))
plan=c['frozen_plan']['coordinates']
O=np.array(plan[0][23])
E=np.array(plan[0][22])-O
E/=np.linalg.norm(E)
F=np.array([E,[-E[1],E[0]]])
angle=math.degrees(math.atan2(*E[::-1]))
def to_uv(xy): return (np.asarray(xy)[...,:2]-O)@F.T
def to_xy(uv): return np.asarray(uv)[...,:2]@F+O
outer,inner=[to_uv(q) for q in plan]
# Equal image coordinates do not imply equal metres. The guide depicts a 3D wall rim.
OBS=[
('N-W',4,2,350),('N-E',5,79,183),('N-end',6,129,183),('N-elbow',12,248,183),
('lecture-NE',13,260,129),('southern-wing-SE',20,612,142),('southern-wing-SW',21,671,319),
('west-gable-SE',22,722,319),('SW',23,771,444),('W-stack',28,377,444),
('W-stack-E',29,377,326),('approach-tower',30,342,326),('drum-centre',-1,326,326),
('N-inner',43,320,246),('N-return',0,169,246),('N-west-end',3,147,350),
('court-W',100,579,319),('court-S',102,580,295),('court-SE',103,561,155),
('court-NE',104,437,155),('court-step-n',105,440,225),('court-step-s',106,488,224),('court-NW',107,498,319)]
def sample(i):return np.array([24,78.5]) if i==-1 else (inner[i-100] if i>=100 else outer[i])
targets=np.array([sample(i) for _,i,_,_ in OBS]); pixels=np.array([r[2:] for r in OBS])
def warp(H,xy):
    xy=np.atleast_2d(xy)
    a=np.c_[xy,np.ones(len(xy))]@H.T
    return a[:,:2]/a[:,2,None]
def solve(sel):
    f=lambda p:(warp(np.r_[p,1].reshape(3,3),pixels[sel])-targets[sel]).ravel()
    return np.r_[least_squares(f,[0,-.22,100,-.2,0,145,0,0],loss='soft_l1').x,1].reshape(3,3)
H=solve(slice(None)); fit=warp(H,pixels); err=np.linalg.norm(fit-targets,axis=1)
gates={'west':[664,444],'east':[378,129]}
checks={k:warp(H,v)[0] for k,v in gates.items()}
leave=np.array([warp(solve(np.arange(len(OBS))!=j),list(gates.values())) for j in range(len(OBS))])
cam_data=[('W26a',113.293717,23.100247,97.42308),('W26b',113.293861,23.100211,97.89738),('W21',113.294219,23.100308,None),('E21',113.294960,23.100458,None)]
T=Transformer.from_crs(4326,32649,always_xy=True)
ori=c['coordinates']['origin_v01']
cams={}
for key,lon,lat,br in cam_data:
    xy=np.array(T.transform(lon,lat))-[ori['easting_m'],ori['northing_m']]
    u,v=to_uv(xy)
    cams[key]={'lon_lat':[lon,lat],'heading_deg':br,'V01':xy.tolist(),'uv':[u,v],
        'heading_ray_v_at_u0_approx':v-u*math.tan(math.radians(90-br-angle)) if br else None}
w0,w1=[np.array(cams[k]['uv']) for k in ['W26a','W26b']]
lineV=lambda u:w1[1]+(u-w1[0])*(w1[1]-w0[1])/(w1[0]-w0[0])
# R03 is used only to report differences. Its saved manifest supplies these sampled points.
old_probe={'west':[177.99503312929187,81.92542938605774],'east':[260.7770310002991,95.71815313753477]}
old={k:to_uv(v).tolist() for k,v in old_probe.items()}
W=18.35
A=68.50
axes={'west':(3.85,W),'east':(74.0,A)}
audit={'part_id':c['part_id'],'frozen_input_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
       'frame':{'origin':O.tolist(),'east_axis_angle_deg':angle,'uv_to_xy_rows':F.tolist()},
       'image':{'source':'P1','size_px':[780,502],'orientation':'up=east side, left=north wing. No printed geographic north arrow.', 'controls_independent_of_gates':True},
       'homography_px_to_uv':H.tolist(),'fit':'soft_l1, 1 m scale; wall tops and roof outline differ',
       'controls':[{'id':n,'guide_px':[x,y],'frozen_index':j,'target_uv_m':targets[i].tolist(),'fit_uv_m':fit[i].tolist(),'residual_m':float(err[i])} for i,(n,j,x,y) in enumerate(OBS)],
       'residual_summary_m':{'median':float(np.median(err)),'RMS':float(np.sqrt(np.mean(err**2))),'max':float(err.max())},
       'cameras':cams,'west_motion_line_v_at_u0_m':lineV(0),
       'warning':'Camera travel extrapolation is an independent plausibility check, not an optical axis. Device GPS and compass have unknown errors. Leave-one-out ranges test point influence only.',
       'gate_checks':{k:{'guide_px':gates[k],'estimated_uv':checks[k].tolist(),'leave_one_out_v_range_m':[float(leave[:,i,1].min()),float(leave[:,i,1].max())],
                         'R03_manifest_site_contact_xy':old_probe[k],'R03_axis_probe':old[k],'proposal_screen_uv':list(axes[k]),
                         'proposal_V01_xy':to_xy(axes[k]).tolist(),'delta_v_m':axes[k][1]-old[k][1],'state':'photo_estimated'} for i,k in enumerate(gates)},
       'emergency_markers':[{'px':p,'guide_projected_uv':warp(H,p)[0].tolist(),'status':'guide icon not a surveyed threshold'} for p in [[116,168],[185,273],[362,336],[541,122]]]}
if __name__=='__main__':
    (D/'registration.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n','utf8')
    print(audit['residual_summary_m'],audit['gate_checks'],lineV(0))

