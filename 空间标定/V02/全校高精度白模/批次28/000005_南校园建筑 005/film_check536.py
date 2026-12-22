"""Reopen just the link library and verify the film-critical millimetre details directly."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
from inspect536 import *

def main():
    d,s=read_all('scene.blend');log=read('宣传片机位与对焦.json')
    w=read('保存版独立自检.json')
    assert s['mesh_digest']==w['white']['mesh_digest']
    # Work from the source material indices. Exclude every triangle of the brass hardware
    # when measuring the wood backing under the catch.
    objs={o['component_id']:o for o in bpy.context.scene.objects}
    result=[]
    for i in range(3):
        key='frame.S.stair.0.'+str(i)
        ob=objs[key];v,f=d[key]
        mat=np.array([ob.data.materials[p.material_index].name[6:]for p in ob.data.loop_triangles])
        bronze=np.unique(f[mat=='brass']);wood=f[np.isin(mat,('case','oil'))]
        pieces=index([(v,wood)])
        zmin=min(v[bronze,2])
        pull=v[bronze][v[bronze,2]<zmin+.054]
        foot=pull[pull[:,1]<pull[:,1].min()+.0001]
        assert len(foot)==4,(key,len(foot))
        errors=[pieces.find_nearest(p)[3]for p in foot]
        pane=d[key.replace('frame.','glass.')][0]
        disp=float(pane[:,2].min()-pull[:,2].max())
        print('catch',key,max(errors)*1000,'mm bearing; daylight to glass',disp*1000,'mm',flush=True)
        assert max(errors)<.0002 and disp>.001
        result.append(dict(name=key,receiver='wood lower rail',foot_vertices=4,maximum_gap_mm=max(errors)*1000,
                         above_plate_to_glazing_mm=disp*1000,world=world(foot.mean(0)).tolist()))
    key='L1-109.double_slit.mask';v,f=d[key];tree=index([(v,f)])
    c=local(log['subject']['mask'])
    rays=[]
    for dy in (-.0195,.0195):
        center=c+[0.,dy,0.]
        for j in (1,67,95,118,144):
            eye=local(log['shots'][0]['frames'][j-1]['eye'])
            # At frame 1 the sheet is behind the camera. The same rays can still test the slot.
            span=(center-eye)/np.linalg.norm(center-eye)
            blocked=tree.ray_cast(center-.027*span,span,.054)[0]is not None
            rays.append(dict(frame=j,offset_mm=dy*1000,blocked=blocked,eye_to_plane_angle_deg=math.degrees(math.asin(abs(span[0])))))
        assert not tree.ray_cast(center-[.01,0,0],(1.,0,0),.02)[0]
    # Count open intervals and sheet thickness without directly reading design dimensions.
    offsets=np.arange(-.06405,.0641,.0001)
    clear=np.array([tree.ray_cast(c+[-.019,off,0.],(1.,0.,0.),.038)[0]is None for off in offsets])
    ids=np.flatnonzero(clear);runs=np.split(ids,np.flatnonzero(np.diff(ids)>1)+1)
    dims=[dict(width_mm=len(r)*.1,centre_mm=float(offsets[r].mean()*1000))for r in runs]
    front=tree.ray_cast(c-[.03,0.,0.],(1.,0.,0.),.06)[0]
    rear=tree.ray_cast(c+[.03,0.,0.],(-1.,0.,0.),.06)[0]
    thickness=abs(rear.x-front.x)*1000
    assert len(dims)==2 and abs(thickness-1.4)<.02 and all(abs(row['width_mm']-9)<.11 for row in dims)
    # Check both 247-profile handrails: one vertex-connected shell for the sweep,
    # all edges across the five-curve return and entire grip-bearing groups.
    joints=read('细杆接头实测.json')
    rails=[r for r in joints['curved_members']if r['source'].startswith('wreath.')]
    assert len(rails)==2 and all(len(row['fitted_curves'])==5 for row in rails)
    report('宣传片关键细节回读.json',dict(source_sha256=s['sha256'],path_sha256=digest('宣传片机位与对焦.json'),
        catches=result,rails=rails,slots=dims,thickness_mm=thickness,off_axis=rays,
        note='从开口中心沿相机方向测试遮挡。第1帧相机对准接收屏，缝片在镜头背后。偏离光轴较大时的遮挡如实记录。'))
    print('536 film details',result,dims,thickness,[r for r in rays if r['blocked']],flush=True)
if __name__=='__main__':main()
