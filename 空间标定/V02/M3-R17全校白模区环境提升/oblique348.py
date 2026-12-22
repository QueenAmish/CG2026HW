"""Resolve photographic alignment with both physical neighbours present."""
from resection348 import *
def fit2():
    original=np.r_[p0,tar(f0),record['roll_rad'],record['lens_35_mm']]
    nosing=[.300,.280,.09058]
    geo=np.load(PLAN/'一教及餐厅实障.npz')['tri0']
    side=geo.reshape(-1,3)
    side=side[(side[:,1]>239.85)&(side[:,0]<134.)&(side[:,2]<23.)]
    g=sh.convex_hull(sh.multipoints(side[:,:2])).simplify(.018)
    pts=np.array(g.exterior.coords);sil=np.concatenate([np.c_[pts,np.full(len(pts),z)]for z in [17.,18.,19.,20.,21.5]])
    def cost(x):
        v=np.r_[x,nosing]
        p,b,sl,m,st,en=derive(v)
        c,d,proj=view(v);uv=proj(sil)
        col=(p-pixel)/4.1
        stand=proj(np.array([[129.,247.5,17.5],[130.8,245.7,17.56]]))
        return np.r_[col.ravel(),(b-V)/[20.,9.],(sl-(V[1]+(390.-V[0])*slopes))/3.,
            max((922.-uv[:,0].min())/3.,.0),(stand[0,0]-35)/112.,(stand[1,0]-830)/90.,
            (x[2]-18.87)/.39,(x[5]-original[5])/.021,(x[6]-71.57)/18.]
    lo=[124.3,238.,18.40,.29,.024,-.037,44.];hi=[130.,243.6,19.55,.56,.097,.045,86.]
    seeds=[[127.6,239.6],[127.8,240.3],[128.31,241.20]]
    q=[]
    for pt in seeds:
        guess=original.copy();guess[:2]=pt
        res=least_squares(cost,guess,bounds=(lo,hi))
        z=np.r_[res.x,nosing]
        eye_,d,project=view(z)
        packet=report(z)
        packet.update(clearance_px=float(np.min(project(sil)[:,0])-900),on_ground=Walk('348').query(*(eye_[:2])),
                   left_and_right=project(np.array([[129.,247.5,17.5],[130.8,245.7,17.56]])),fit_cost=res.cost)
        q.append(packet)
    r=min(q,key=lambda x:x['fit_cost'])
    write(VER/'一教两楼联立视向.json',r)
    print('constrained', {k:np.round(v,4).tolist() for k,v in r.items() if k in ['eye','target','lens','roll_deg','projection_rmse','ris er_line_rms'.replace(' ',''),'clearance_px','left_and_right']})
    print('on ground',r['on_ground'])
if __name__=='__main__':fit2()
