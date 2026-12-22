from stage23 import *
from stones23 import plate23
from greenplan23 import protection
from interface22 import triindex,trun
def run():
 r=read(QA/'广场与短路方案.json')
 old=geo('plaza')
 r['prior_m2']=old.area
 r['plaza']=plaza()
 p=geo('plaza');r['filled_notch_m2']=p.difference(old).area
 print('filled',r['filled_notch_m2'],'taken',old.difference(p).area,flush=True)
 assert old.difference(p).area<.15
 write(QA/'广场与短路方案.json',r)
 protection()
 data=read(QA/'树位与影像.json')
 rawgreen=np.load(WORK/'registered.npz')['spawn']
 a=local(rawgreen)
 is_tree=rawgreen[:,3]>=20
 grass=(abs(a[:,0])<19.65)&(a[:,1]>10.0)&(a[:,1]<40.)
 remove=(grass | sh.contains_xy(p.buffer(.52),*rawgreen[:,:2].T))
 assert int((is_tree&remove).sum())==1
 fresh=rawgreen[~remove]
 T=raw(126)[0];idx=triindex(solid(T))
 plant=xy([[-17.73,5.21]])
 distance=float(p.distance(Point(plant[0])))
 assert distance>.82,distance
 z=trun(idx,plant);assert z[0]>16.
 replacement=[*plant[0],z[0],20,1.07,1.09,2.173,1]
 new=np.vstack([fresh,replacement])
 assert not sh.contains_xy(p,new[:,0],new[:,1]).any()
 np.savez_compressed(WORK/'finalplants.npz',spawn=new)
 for q in data['placements']:
    if q['group']==1 and local(np.asarray(q['candidate'][:2]))[1]>10:
        q['old_candidate']=q['candidate'];q['candidate']=replacement[:3];q['status']='oblique_reference'
 for q in data['halls']:
    q[-1]=float(tolocal(p).exterior.distance(Point(q[2],q[3])))
 data['front_observations']=dict(changed='依据 2024 正面和斜向照片，入口前的弧边保持连续，西侧树冠位于楼侧种植区。',new=plant.tolist(),old_omissions=2,understory_held=int(sum(remove))-1,clearance_m=distance)
 write(QA/'树位与影像.json',data);plate23()
if __name__=='__main__':run()
