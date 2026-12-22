"""Local form and light constraints from the trees around Magang Hall and the old service building.
Coordinates are public display choices, with reproducible support on the final triangles."""
from phase171 import *
import shapely as sh, numpy as np
from shapely.geometry import Polygon,Point,LineString,shape
from scipy.spatial import cKDTree
from collections import Counter
import math
HALL=HIGH/'批次27/000046_南校园建筑 046'
PHONE=HIGH/'批次26/000045_南校园建筑 045'
INP=read(HALL/'院台外廓与南坡控制.json')
C=np.array(INP['edge_samples'][30]['edge_xyz'][:2])
N=np.array(INP['join_normal'][:2])
A=np.array([[-N[1],N[0]],N])
# Gaps are read from the south photograph. These are constraints on generated occurrences only.
def open_glade(xy):
    # The photographs show dense crowns over an open centre, not tree trunks across the court.
    x,y=(np.array(xy)[:2]-C)@A.T
    return -.33<y<27.5 and abs(x-.08*y)<max(5.55,9.05-.145*y)
def dated_positions():
    # Existing inferred canopy centres in the photographed glade, preserved in the parent file.
    return {'R17_CHM_19830','R17_CHM_FILL_0564_1308','R17_CHM_19629','R17_CHM_20032',
            'R17_CHM_FILL_0552_1299','R17_CHM_19831','R17_CHM_FILL_0558_1302'}
def photo_trees():
    # Original 273 visual centre 480,360. Continuous terrain back-projection of the two visible necks.
    # The large old stem is cropped; choose its anchor off the near-left shoulder by silhouette.
    return [
      ('338-WEST',-4.30,8.15,'tall_broadleaf',14.87,4.21,-2.61,.031),
      ('338-EAST', 6.23,9.80,'tall_broadleaf',15.26,4.62,.18,.048),
      ('338-OLD',-3.87,11.79,'fig_forked',18.8,8.13,-2.87,.075)]
def school_mask(xy):
    x,y=((np.array(xy)[:,:2]-C)@A.T).T
    return (abs(x)<12.77)&(y>.018)&(y<22.9)
def study(put):
    rng=np.random.default_rng(338046)
    # The former random tufts at the south court are replaced by the registered living leaf bed.
    # Sloped mineral bed by the old back wall. The white bands are narrow ceramic curb units.
    info=read(PHONE/'contacts_R172.json');line=np.array(info['paths'][0]['polyline_xyz'])
    axis=np.array([.981897,-.189412]);side=np.array([.189412,.981897])
    west=np.array([118.48,187.49])
    for n in range(121):
        s=rng.uniform(0,5.28);t=rng.uniform(.32,1.82)
        pt=west+axis*s+side*t
        if t<.79:
            put(pt,'lowleaf',rng.uniform(.107,.244),rng.uniform(.105,.238),'entry346',rng.uniform(0,math.tau))
        else:
            put(pt,'rush',rng.uniform(.129,.31),rng.uniform(.123,.303),'entry346',rng.uniform(0,math.tau))
    # Opposite the title wall: several heights and a few separate feather-palm shoots.
    for k in range(4):
        t=np.array([[117.79,194.18],[120.05,193.61],[121.85,193.86],[124.06,193.52]])[k]
        put(t,'areca',.799 if k%2 else 1.052,[2.91,2.34,2.78,2.58][k],'entry346',rng.uniform(-.4,4.))
        for j in range(23):
            p=t+rng.uniform(-.97,.97,2)
            put(p,'broad'if j%3==0 else 'mottle',rng.uniform(.20,.54),rng.uniform(.36,.92),'entry346',rng.uniform(0,math.tau))
    # Pink-red seasonal low growth beside the steps in the dated photo. No signage is presumed current.
    for clump in range(6):
        start=np.array([126.81,192.85])+axis*clump*.46
        for k in range(14):
            pt=start+axis*rng.uniform(-.30,.30)+side*rng.uniform(-.14,.47)
            put(pt,'azalea',rng.uniform(.12,.227),rng.uniform(.24,.48),'bloom346',rng.uniform(0,math.tau))
def criteria():
    photo=HALL/'私有取证/273.jpg';tel=PHONE/'取证暂存/tel.jpg'
    return dict(court=dict(control=digest(photo),place='马岗堂南院',decisions='从南面外坡看到两侧翼、蓝瓦正脊和敞院，场中低叶密集，保留乔木侧向遮荫和中央空隙。'),
        phone=dict(control=digest(tel),place='原通讯楼北侧',decisions='按历史照片恢复转角树池、左侧羽叶丛、边石和阶旁低花。未确认今天的树种与当年相同。'),
        assumptions='植株形态、精确落点、尺寸和季相为建模选择。坡脚实测限于数字场景。')
