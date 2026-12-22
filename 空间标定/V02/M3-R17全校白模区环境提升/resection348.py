"""Join portal landmarks to the six photographed nosing lines; pose is not surveyed."""
from walk171 import *
from scipy.optimize import least_squares
record=read(ROOT/'建筑/一教实景核准/西廊补图复核/新图取景候选.json')
p0=np.array(record['position']);f0=np.array(record['look_unit']);up=np.array([0.,0.,1.])
T=np.r_[record['frame']['north'],0];X=np.r_[record['frame']['east'],0]
a=np.array([135.885409,254.370654,17.77]);b=np.array([138.502887,269.018643,17.77])
pts=np.array([v['point']for v in record['anchors']]);pixel=np.array([q['pixel']for q in record['anchors']])
slopes=np.array([.160,.184,.209,.236,.262,.299])
V=np.array([26.7,415.95])
def tar(f):
    return math.atan2(f[0],f[1]),math.asin(f[2])
def view(x):
    eye=x[:3];p,e,r,mm=x[3:7]
    d=np.array([math.sin(p)*math.cos(e),math.cos(p)*math.cos(e),math.sin(e)])
    u=np.cross(d,up);u/=np.linalg.norm(u);v=np.cross(u,d)
    mat=np.array([u*math.cos(r)+v*math.sin(r),u*math.sin(r)-v*math.cos(r),d])
    def proj(q,absolute=True):
        p=(q-eye if absolute else q)@mat.T
        return p[...,:2]/p[...,2:3]*mm*25+np.array([450.,299.])
    return eye,d,proj
def derive(q):
    gap,run,rise=q[7:10]
    eye,d,project=view(q);local=project(pts);vp=project(T,False)
    noses=np.array([a-X*(gap+j*run)-up*rise*j for j in range(6)])
    start=project(noses);stop=project(noses+b-a)
    m=(start-vp)[:,1]/(start-vp)[:,0];sl=vp[1]+(390.-vp[0])*m
    return local,vp,sl,m,start,stop
def residual(x,held=False):
    q,v,slope,m,start,stop=derive(x)
    priors=np.array([(x[3]-tar(f0)[0])/.08,(x[4]-tar(f0)[1])/.03,(x[5]-record['roll_rad'])/.024,(x[6]-record['lens_35_mm'])/22.,
                     (x[8]-.33)/.047,(x[7]-.53)/.23,(x[9]-.108)/.023])
    if held:priors[-1]=(x[9]-.09066)/.0008
    return np.r_[((q-pixel)/3.5).ravel(),(v-V)/[8.,3.],(slope-(V[1]+(390.-V[0])*slopes))/2.45,priors]
def report(x):
    q,v,s,m,st,en=derive(x);pos,dir_,proj=view(x)
    return dict(eye=pos,target=pos+dir_*28,roll_deg=np.degrees(x[5]),lens=x[6],projection_rmse=np.sqrt(np.mean(np.sum((q-pixel)**2,axis=1))),
        riser_line_rms=np.sqrt(np.mean((s-(V[1]+(390-V[0])*slopes))**2)),gap=x[7],run=x[8],rise=x[9],down_from_slab=x[7]+5*x[8],
        m=m,vanishing=v,front=st,end=en)
def fit():
    init=np.r_[p0,tar(f0),record['roll_rad'],record['lens_35_mm'],.54,.318,.10]
    low=np.array([118.,224.,18.,.24,.013,-.026,40.,.29,.262,.077])
    hi=np.array([134.,246.,20.1,.62,.113,.03,105.,.98,.435,.153])
    locked=least_squares(lambda x:residual(x,True),init,bounds=(low,hi)).x
    free=least_squares(lambda x:residual(x),init,bounds=(low,hi)).x
    packet={'status':'photo_estimated','source':record['local_reference_sha256'],'original':report(np.r_[init[:7],1.781,.545,.0906]),'on_grade':report(locked),'variable_foot':report(free)}
    write(VER/'一教西阶柱线联合反投影.json',packet)
    for k,w in list(packet.items())[2:]:
        print(k)
        for name,value in w.items():
            if name not in ['front','end']:print(name,np.round(value,4),end=' ')
        print(np.round(w['front'][-1],2),np.round(w['end'][-1],2))
if __name__=='__main__':fit()
