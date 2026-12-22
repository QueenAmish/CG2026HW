"""Second, independently tested commuter layout referenced to the user-supplied 348 photo.
A parked vehicle and its colour are always editorial choices, never a historical ground marker.
"""
from pathlib import Path
import bpy,numpy as np,sys,math
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
import cycles348_171 as c
from ground17 import pull
from north_io17 import get_xyz
NEAR=TEMP/'一教西廊通勤车布局R2.blend'
LED=VER/'一教通勤车视线再核.json'
CURRENT=[
 (-1.823, 6.781, 11.0,.904,'lime',  False,1, 1),
 (-1.713, 5.785,  4.0,.922,'coral', True, 0,-1),
 (-1.861, 4.595, 23.5,.888,'sky',   False,1, 1),
 (-1.893,-4.236,-22.4,.930,'navy',  True, 0,-1),
 (-1.824,-5.346,-27.6,.930,'cobalt',False,1, 1),
 (-1.926,-6.461,-31.3,.897,'jet',   False,1,-1),
 (-2.036,-11.376,-66.8,.858,'ivory',False,2,-1),
 (-2.174,-14.022,-80.7,.910,'jet', False,1, 1)]
def use(s):
    with bpy.data.libraries.load(str(c.ed.l02_finish.ASSET),link=False)as(a,d):d.collections=[c.ed.l02_finish.GROUP]
    s.collection.children.link(d.collections[0])
    with bpy.data.libraries.load(str(NEAR),link=False)as(a,d):d.collections=[c.G]
    s.collection.children.link(d.collections[0]);s.view_layers[0].update()
def refresh(p):
    g=c.make(p)
    # The small step-through commuter has a compact front basket, low foot-board and a luggage deck.
    if p.get('variant')=='step_through'and p['stand_side']==-1:
        g.box((-.097,0.,.338),(.258,.103,.145),'black',.018,.30,None,4)
        g.box((-.071,0.,.407),(.228,.111,.024),'cream_paint',.007,.26,None,3)
        for i in range(5):g.box((-.156+.043*i,0,.42),(.003,.098,.003),'rubber',.001,.23)
        for j in (-1,1):
            g.tube([(-.512,.06*j,.353),(-.621,.088*j,.68),(-.176,.093*j,.681)],.0087,'black',10,.27)
        g.box((-.438,0,.724),(.311,.162,.068),'rubber',.024,.30,None,5)
        g.box((-.621,0,.671),(.024,.102,.047),'reflector',.009,.21)
    return g
def measure(s):
    result=c.review(s)
    assert result['passed'],result['invalid']
    items={cid(o):o for o in s.collection.children[c.G].objects}
    stock=[k for k in items if 'BIKE/'in k or k.endswith('RAILS')]
    mesh={k:c.bvh(items[k])for k in stock};clashes=[];imgs=[]
    m=read(VER/'一教两楼联立视向.json');photo=read(STATIC/'复核前记录/L25_493fc1b5.json')
    W=np.asarray(photo['projection'])
    track=[]
    for j,k in enumerate(stock):
        o=items[k];xl=get_xyz(o)
        for other in stock[j+1:]:
            if mesh[other].overlap(mesh[k]):clashes.append([k,other])
        if 'BIKE/'not in k:continue
        low=(xl[:,:2]-c.O)@c.Q.T
        tracks=xl[list(o['r171_wheel_and_stand'])][:2]
        ground=(tracks[:,:2]-c.O)@c.Q.T
        x=(xl-W[:3,3])@W[:3,:3];v=np.c_[450.-x[:,0]*m['lens']*25./x[:,2],299.+x[:,1]*m['lens']*25./x[:,2]]
        imgs.append(dict(id=k,world_wheelbase_m=float(np.linalg.norm(tracks[1]-tracks[0])),
            bounding_projection_900_598=np.r_[v.min(0),v.max(0)],s_u_limits=np.r_[low.min(0),low.max(0)],contacts=ground))
    result['projection']=imgs;result['collisions']=clashes
    assert not clashes,clashes
    return result
def apply(s):
    assert digest(NEAR)==read(LED)['package']
    if s.collection.children.get(c.G)is None:
        with bpy.data.libraries.load(str(NEAR),link=False)as(a,d):d.collections=[c.G]
        s.collection.children.link(d.collections[0]);s.view_layers[0].update()
    return review(s)
def review(s):
    observed=c.review(s)
    observed['arrangement']=s.collection.children[c.G].get('r171_parking_retake')
    observed['passed']=observed['passed'] and observed['arrangement']=='R2'
    return observed
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    helper=c.make
    def enrich(p):
        c.make=helper
        try:return refresh(p)
        finally:c.make=enrich
    c.make=enrich
    c.D['parked']=CURRENT
    try:g=c.install(s)
    finally:c.make=helper
    g['r171_parking_retake']='R2'
    for ob in g.objects:
        ob['geometry_revision']='L25-COURT-V2'
        ob['r171_inference']='通勤车位按西廊原照片比例和现行通行余量作可逆重排，非车辆测绘。'
    first=measure(s)
    bpy.data.libraries.write(str(NEAR),{g},fake_user=True,compress=True)
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;use(s)
    result=measure(s)
    assert result['passed']and abs(result['stance_error_m']-first['stance_error_m'])<.00001
    result.update(package=digest(NEAR),prior=digest(c.ASSET),photo=c.D['source'],placement=CURRENT,stage='inferred',
        trace='按原图远端小车组、中段车篮和近处侧停轮廓重新排放。原廊柱、门前公共面、树和六条踏鼻不随取景移动。')
    write(LED,result)
    print('passed',result['stance_error_m'],[(r['id'][-2:],np.round(r['bounding_projection_900_598']).tolist())for r in result['projection']],flush=True)
if __name__=='__main__':build()
