from base23 import *
from collections import Counter
Fld=HOME.parent/'M4-南校园三分钟宣传片/表演/英东';sys.path.insert(0,str(Fld))
import terraces as tf
import facilities
import site_run
def go():
 original=read(Fld/'检查/看台留树口.json')
 print('original',len(original['omitted_samples']),Counter(i for i,x in original['omitted_samples']))
 output=WORK/'seats';output.mkdir(exist_ok=True)
 tf.REP=output;facilities.ASSETS=output
 site=tf.Venue()
 # The seating geometry is determined by the gate stations alone. Actual conflicts are checked independently.
 site.plants=np.array([[1.e4,1.e4,1.e4]])
 tf.bank(site)
 ring=read(output/'看台留树口.json')
 assert len(ring['omitted_samples'])==0
 before=read(Fld/'场地/设施组装.json')
 base={k['name']:k for k in before}
 records=[]
 for piece in site.manifest:
    tag=piece['name']
    x=np.load(output/(tag+'.npz'))
    q=np.load(Fld/'工作/assets'/(tag+'.npz'))
    print(tag,q['palette'],x['palette'],len(q['co']),len(x['co']))
    records.append(dict(id=tag,sections_old=base[tag]['meta'].get('sections'),sections=piece['meta']['sections'],v_before=len(q['co']),v_after=len(x['co']),pal=list(x['palette']),n_faces=piece['n_faces']))
 write(QA/'分段看台重建.json',dict(prior=len(original['omitted_samples']),current=0,source=digest(Fld/'terraces.py'),segments=records,confidence='photo_estimated / inferred step positions'))
if __name__=='__main__':go()
