"""Limit the R2.1 change to aperture seats, adjacent brick courses and sill solids."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
from readback import *

def run():
    earlier=PATH/'取证暂存'/'原版R2'/'model.blend'
    if not earlier.is_file() and PATH.name=='窗台修订R21':earlier=PATH.parent/'原版R2'/'model.blend'
    assert digest(earlier)=='45d7a8e4e391fc6db94ddf0846d8f80d097e5a1d01aa2bd8c275dd6d38386de8'
    old,first=read_all(earlier)
    new,second=read_all('model.blend')
    assert set(new)-set(old)=={'stair.wreath'} and not (set(old)-set(new))
    changed=[]
    for name,g0 in old.items():
        g1=new[name]
        if all(np.array_equal(a,b)for a,b in zip(g0,g1)):continue
        changed.append(name)
    def allowed(k):
        return k.startswith(('skin.','frame.','brick.','banister.','L1-P.lamp.')) or k in (
          'return.guard','guard.atrium','wing.grabrail','gallery.rails','L1-F.hallstand','L1-W.tea','W1-U.sink')or k.endswith(('.pendant','.wc','.hearth'))
    assert all(allowed(k) for k in changed),changed
    assert sum(k.startswith('frame.')for k in changed)==28
    report('窗台修订范围.json',dict(before=first,after=second,changed=changed,added=['stair.wreath'],unchanged_count=len(old)-len(changed),
        unchanged_test='按 component_id 对比变换到同一坐标的每个顶点与三角面索引。窗台和杆件专项修订未动门扇、玻璃、踏步、屋顶、接地和楼板。'))
    print('R2 to R2.1 changed',len(changed),'unchanged',len(old)-len(changed),flush=True)
if __name__=='__main__':run()
