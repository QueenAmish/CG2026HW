"""Check seating, aisle travel, equipment seats and window light paths from the final model."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
from inspect536 import *
def room_traces():
    d,stamp=read_all('model.blend')
    rooms={r['id']:r for r in meta['rooms']}
    ob={o['component_id']:o for o in bpy.data.collections['Campus_Model'].all_objects}
    gear={k:v for k,v in ob.items()if v.get('room_id')and v['role']in ('furniture','equipment')}
    plates=index([d[k]for k,v in ob.items()if v['role']in ('stair','floor')])
    body=index([d[k]for k,v in ob.items()if v['role']in ('wall','window','furniture','equipment','door','rail','stair','trim')])
    def route(label,key,uv):
        z=rooms[key]['display_floor_z_m'];count=0;min_head=30.;max_gap=0.
        flags=[]
        for a,b in zip(uv,uv[1:]):
            sign=np.subtract(b,a);side=np.array([-sign[1],sign[0]])/np.linalg.norm(sign)
            for u,v in np.linspace(a,b,1+math.ceil(math.dist(a,b)/.049)):
                for delta in [-.214,0.,.214]:
                    x,y=np.array([u,v])+delta*side
                    h=down(plates,x,y,z+.067,.137);max_gap=max(max_gap,abs(h-z))
                    hit=body.ray_cast((x,y,h+.035),(0.,0.,1.),3.)
                    head=hit[3]+.035 if hit[0]!=None else 3.035
                    if head<1.985:flags.append([x,y,h,head])
                    min_head=min(min_head,head);count+=1
        return dict(title=label,room=key,points_world=world([[x,y,z]for x,y in uv]).tolist(),station_count=count,
            minimum_head_m=min_head,maximum_delta_m=max_gap,blocks=flags)
    cases=[route('208 大桌周边及投影屏前','L2-208',[(-13.498,0.),(-13.498,-5.058),(-14.397,-5.058),(-14.397,-7.222),(-24.345,-7.222),(-24.345,-2.708),(-13.498,-2.708)]),
           route('312 双组座椅中间及后部','L3-312',[(5.068,0.),(5.068,-3.165),(6.464,-3.165),(6.464,-5.143),(16.223,-5.143)]),
           route('312 讲台后操作位','L3-312',[(6.464,-5.143),(6.464,-6.389),(6.133,-6.389)]),
           route('109 窗边光学实验台前','L1-109',[(5.252,0.),(5.252,-3.496),(7.681,-3.496),(7.681,-4.879),(12.918,-4.879)])]
    report0={}
    for key,p in gear.items():
        v=d[key][0];floor=rooms[p['room_id']]['display_floor_z_m'];bottom=v[:,2].min()
        if abs(bottom-floor)>.10:continue
        feet=v[v[:,2]<bottom+.0005]
        entry=[abs(h-down(plates,x,y,h+.053,.183))for x,y,h in feet]
        report0[key]=dict(points=len(entry),max_error_m=float(max(entry)))
    seating={}
    for key,prefix in [('L2-208','L2-208.exchange.'),('L3-312','L3-312.row.')]:
        keys=[k for k in gear if k.startswith(prefix)]
        bboxes={k:(d[k][0].min(0),d[k][0].max(0))for k in keys}
        cross=[]
        for i,k in enumerate(keys):
            for u in keys[:i]:
                h=np.minimum(bboxes[k][1],bboxes[u][1])-np.maximum(bboxes[k][0],bboxes[u][0])
                if np.all(h>.001):cross.append([k,u])
        gap=None
        if key=='L3-312':
            ycentres=sorted({round(float((a[1]+b[1])/2),3)for a,b in bboxes.values()})
            lower=[b[1]for a,b in bboxes.values()if (a[1]+b[1])/2<-5.142]
            upper=[a[1]for a,b in bboxes.values()if (a[1]+b[1])/2>-5.142]
            gap=float(min(upper)-max(lower))
        seating[key]=dict(chairs=len(keys),bbox_overlaps=cross,central_aisle_m=gap,inferred=True)
    print('aisles',[(p['room'],p['station_count'],p['minimum_head_m'],len(p['blocks'])) for p in cases],seating,flush=True)
    print('floor sets',len(report0),max(q['max_error_m'] for q in report0.values()),flush=True)
    report('室内通道与陈设脚点.json',dict(source=stamp['sha256'],traces=cases,seating=seating,footprints=report0))
    assert not any(p['blocks']for p in cases)and not any(p['bbox_overlaps']for p in seating.values())
    assert max(q['max_error_m']for q in report0.values())<.03
if __name__=='__main__':room_traces()
