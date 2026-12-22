"""V01 survey lines of the actual west stair, recessed south lecture entrance and adjoining plaza."""
import sys,json,numpy as np,math
from pathlib import Path
P=Path(__file__).resolve().parent
R=P.parents[2]/'M3-R17全校白模区环境提升'
sys.path.insert(0,str(R));sys.argv+=['current']
import floor_after171 as F
F.set_mode(False)
def get(path):return json.loads(path.read_text('utf8'))
def save(path,d):path.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
site=F.Ground([[157,141],[220,201]])
b=get(P/'campus_input.json')
outline=np.array(b['frozen_plan']['coordinates'][0][:-1])
c=outline.mean(0);u=outline[1]-outline[0];u/=np.linalg.norm(u)
a=np.array([u,[-u[1],u[0]]])
dx=8.41;dy=3.71;z1=19.908
def world(x,y):return c+a[0]*x+a[1]*y
def pt(x,y,z=None):
 q=world(x,y)
 if z is None:z=site.sample(q)[0][0]
 return [float(i) for i in [*q,z]]
def polygon(pts):
 return [world(*v).tolist() for v in pts+[pts[0]]]
def rect(x1,x2,y1,y2):
 return polygon([[x1,y1],[x2,y1],[x2,y2],[x1,y2]])
saxis=3.559;sfront=-5.103;sw=1.97
waxis=-9.102;wfront=-.428;ww=1.308
main=[[-13.567,-6.087],[-10.391,-6.538],[-6.219,-6.618],[-1.156,-7.223],[3.559,-7.283]]
west=[[-12.884,-1.455],[-10.555,-1.721],[-9.102,-1.638]]
def contact(trail,axis,front,width,zfirst,grade,steps,run,landing,threshold):
 lower=[pt(axis+v*width,front)for v in [-.5,-.25,0,.25,.5]]
 def first(x):return zfirst+(x-axis)*grade
 contact=[]
 for v,s in zip(lower,[-.5,-.25,0,.25,.5]):
  z=first(axis+s*width);contact.append(dict(bottom=v,top=[*v[:2],z],rise_m=z-v[2]))
 return dict(road=pt(*trail[0]),turns=[pt(*row)for row in trail[1:]],axis=lower[2],west=lower[0],east=lower[4],
   approach_edges=[pt(axis+s*width,front-.12)for s in [-.5,.5]],first_step=contact,first_step_z_m=zfirst,
   threshold=pt(*threshold,z1),stair_width_m=width,step_run_m=run,apron_m=landing,risers=steps)
def report():
 trees=np.load(R/'全图推进/乔冠与场地过渡/现行实例树位.npz');arr=trees['plants']
 mask=(arr[:,0]>168)&(arr[:,0]<203)&(arr[:,1]>157)&(arr[:,1]<183)
 return dict(code='000039',number=340,ground=F.probe.INDEXED['parent'],crs='V01 local EPSG:32649 EGM2008 project display',center_xy=c.tolist(),basis_uv=a.tolist(),
   **contact(main,saxis,sfront,sw,19.444,.018,4,.344,.361,[saxis,-1.872]),
   west_entry=contact(west,waxis,wfront,ww,19.055,.096,7,.306,1.736,[-8.41,2.283]),
   shell_outline=rect(-dx,dx,-dy,dy),projected_roof=rect(-9.431,9.431,-4.623,4.623),
   south_stair_outline=rect(2.574,4.544,-5.103,-3.71),west_stair_outline=rect(-9.756,-8.41,-.428,3.144),
   # Redundant presentation of raised planter outlines for the public-surface integrator.
   raised_planters=[rect(-8.161,2.49,-4.441,-3.776),rect(4.633,8.266,-4.441,-3.776)],
   proposed_hard_area=polygon([[-14.336,-7.467],[-12.43,-3.438],[-8.486,-3.438],[-8.486,-3.768],[8.527,-3.768],[9.16,-6.25],[9.24,-10.67],[-13.88,-10.47],[-15.677,-9.515]]),
   west_walk_margin=polygon([[-13.68,-5.4],[-10.1,-5.4],[-8.41,-3.64],[-8.41,-.448],[-9.778,-.448],[-9.778,3.23],[-12.415,3.23]]),
   public_tree_candidates=[dict(near='R17_CHM_19619',xy=pt(-3.87,-8.68),tree_well='可作为实拍 1 西南斜向前景老树的模型候选，不能据此确认同一株。保留硬地内方池。'),
       dict(near='R17_CHM_FILL_0567_1209',xy=pt(.5,-5.78),tree_well='近首级西侧，树荫候选。保持主通路，避开长花池。'),
       dict(near='R17_CHM_19620',xy=pt(5.79,-7.13),tree_well='东侧树冠候选，注意勿堵台阶。')],
   active_tree_points={str(k):v[:3].tolist()for k,v in zip(trees['id'][mask],arr[mask])},
   high_risk_trunk='R17_CHM_FILL_0561_1197 靠西南角，冠下须留西阶步行净空',
   note='深门厅向南。西侧另有向南落地、折东上西门的小阶，两个首级脚均留原公共面。大面硬地由总图负责人布置，外轮廓为影像与路线推定，禁止将铺装抬过首级，建议海拔沿原面贴铺不高于 0.02 m。')
if __name__=='__main__':
 r=report();save(P/'contacts_R172.json',r)
 for a in [r,r['west_entry']]:
  print(a['road'],a['axis'],a['threshold'],[round(k['rise_m'],3)for k in a['first_step']],site.obj[site.sample(a['road'][:2])[1][0]])
