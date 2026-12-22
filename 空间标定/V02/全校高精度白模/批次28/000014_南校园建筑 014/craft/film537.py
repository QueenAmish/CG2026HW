"""V01 metric camera test, with 121 positions per shot and independent clearance probes."""
from pathlib import Path
import sys,math,json,hashlib
import numpy as np,bpy
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
import audit as a
from mathutils import Vector
R=a.root
s=a.data('R17原位设计.json');v=a.data('机位.json');B=np.array(s['basis']);c=np.array(s['center'])
def world(p):return [*(np.array(p[:2])@B+c).tolist(),p[2]]
bpy.ops.wm.open_mainfile(filepath=str(R/'scene.blend'),load_ui=False);bpy.context.view_layer.update()
a.objects={o['component_id']:o for o in bpy.context.scene.objects}
a.coords={k:a.vertices(o)for k,o in a.objects.items()}
owners=[];T=a.bvh(a.objects,owners)
shots=[]
for k,duration,reference,purpose in [
 ('north',9,['NORTH','HIST','CAD'],'从北侧草坪方向看三老虎窗、门匾与两侧拱窗。前景叠化旧照时自行确认许可。'),
 ('corridor',8,['DETAIL'],'沿东西长廊向东，经过梯口与木门牌，转入现代课堂。'),
 ('lecture',7,['ROOM300','COUNCIL'],'穿中道看讲台与幕布。报告厅布置为用途推定，不宣称历史原貌。')]:
    a0=v[f'film_{k}_in'];a1=v[f'film_{k}_out'];starts=[world(q['eye'])for q in [a0,a1]]
    targets=[world(q['focus'])for q in [a0,a1]]
    gaps=[];first=[];strokes=0
    for t in np.linspace(0,1,121):
        eye=np.array(starts[0])*(1-t)+np.array(starts[1])*t
        at=np.array(targets[0])*(1-t)+np.array(targets[1])*t
        g=T.find_nearest(eye);gaps.append(g[-1])
        front=at-eye;front/=np.linalg.norm(front)
        right=np.cross(front,[0,0,1]);right/=np.linalg.norm(right)
        up=np.cross(right,front)
        for side in (-1,0,1):
            for fy in (-1,0,1):
                hit=T.ray_cast(eye,front+(right*side+up*fy*.5)*18/a0['lens'],.2)
                if hit[0]:strokes+=1
        q=T.ray_cast(eye,front,100.)
        if q[0]:first.append(owners[q[2]])
    shots.append(dict(id='537_'+k,seconds=duration,source_ids=reference,purpose=purpose,
       start_eye=starts[0],end_eye=starts[1],start_target=targets[0],end_target=targets[1],lens_mm=a0['lens'],
       samples=121,near_rays=1089,near_hits=strokes,min_camera_clearance_m=min(gaps),first_hit_classes=sorted(set(first)),
       path_length_m=math.dist(*starts),passed=bool(not strokes and min(gaps)>.19)))
r=dict(sha256=a.digest(R/'scene.blend'),building='537 十友堂',aspect='2:1',sensor_width_mm=36,
    axis='EPSG:32649 V01 East North Up, m',interpolation='t=3u²−2u³, eye and target linearly interpolated by t. Camera aims -Z, Y up.',
    scope='两组 R172 本楼实网。整图草坡、树冠、路灯和人群由总装在同坐标再验。',shots=shots,passed=all(s['passed'] for s in shots))
print([(s['id'],s['min_camera_clearance_m'],s['near_hits'])for s in shots])
(R/'宣传片机位与净空.json').write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n','utf8')
assert r['passed']
