"""Set supported walking positions independently of diagnostic orbit views."""
from phase171 import *
from copy import deepcopy
PROOF=ROOT/'园林/西区餐厅林缘/W01机位与屋面米制核对.json'
def field(views):
    rows=read(PROOF)
    full=deepcopy(views)
    for key,token,name in [('W01','W01路侧','园南路侧 · 西区餐厅南庭'),('W07','W07侧口','餐厅入口斜向'),('W08','临湖同向','小西湖桥上看餐厅长窗')]:
        d=rows['photo_orientation_checks'][token]
        eye=d['eye']
        assert abs(eye[2]-d['surface']['z']-1.61)<.0001
        full[key]=dict(group='west_lake_gate',name=name,eye=eye,aim=d['aim'],lens=d['lens'],source='园南路与康乐园餐厅交叉复核 · 实面 + 1.61m · '+d['surface']['component'])
    full['L25']=dict(group='library_axis',name='一教西廊沿阶核图',eye=[127.02,236.82,18.66],aim=[138.53,263.38,20.51],lens=71.6,
                     roll=-.33,aspect=[900,598],source='用户现场照片 · 八控制点近似复算，镜头参数和拍摄时间待核')
    pose=read(VER/'一教两楼联立视向.json')
    full['L25'].update(eye=pose['eye'],aim=pose['target'],lens=pose['lens'],roll=pose['roll_deg'],
                      source='一教与347完整邻体、柱脚与六条踏步反投影 · 摄影近似，不同于步行眼高')
    full['F02']=dict(group='north_lakes',name='北门第六柱与东侧林缘',eye=[191.38,696.25,4.95],aim=[199.42,711.19,6.26],lens=35.,source='实际第六柱与东侧树群碰撞复查')
    full['F03']=dict(group='north_lakes',name='北湖南端西侧树脚',eye=[141.96,433.32,11.86],aim=[143.2,445.39,10.27],lens=34.,source='实网格检查机位')
    full['H10']=dict(group='heritage_axis',name='黑石屋西庭 · 伏根与旧土',eye=[137.32,-106.63,21.35],aim=[139.5,-104.9,20.85],lens=43.,source='根颈地面复查')
    full['H12']=dict(group='heritage_axis',name='黑石屋 · 西侧林下根颈',eye=[131.31,-102.43,21.53],aim=[134.12,-100.83,20.89],lens=46.,source='根颈地面复查')
    full['L26']=dict(group='library_axis',name='西廊校道向内正常眼高',eye=[126.84,246.7,19.09],aim=[138.0,261.55,19.57],lens=38.,
                      source='现状米制支持上的日常行走视线')
    # Old projected W01/T02 are preserved in the diagnostic log but excluded from the active views.
    full.pop('T02',None)
    extra=[
       ('W09','west_lake_gate','园西湖 · 走近石桥与餐厅',[-456.423,-369.535,14.939],[-458.05,-390.23,14.11],24.5),
       ('W10','west_lake_gate','隔湖看石拱和临水西翼',[-480.,-338.,14.69117],[-453.08,-386.02,14.72],48.),
       ('W11','west_lake_gate','桥顶回望餐厅窗下五柱',[-465.72864,-386.54474,16.01839],[-440.36,-407.48,12.007],42.),
       ('W12','west_lake_gate','石球帽与栏柱伏脚',[-460.965,-377.88,15.66],[-460.76,-378.81,15.12],41.),
       ('D09','east_residences','161 南门廊下收口',[665.56,313.94,11.27],[662.,318.73,10.29],32),
       ('E10','east_lake_hill','东南岸旧石脚与根系',[575.39,-113.85,16.84],[574.3,-109.58,16.04],49),
       ('E11','east_lake_hill','东南草滩接驳',[572.3,-115.51,17.19],[571.4,-111.95,16.12],42)]
    import numpy as np
    touch=ROOT/'道路/园东湖西北岸承托/园东湖后岸实面提取.npz'
    body=np.load(touch);stations=body['ruler']
    top=body['top'].reshape(len(stations),-1,3)
    def shoulder(distance,t):
        j=int(np.argmin(abs(stations-distance)))
        return top[j,t]
    for k,d,t,hh,aa,at,nm in [('E14',13.8,7,1.58,21.,3,'园东湖 · 西侧树下向北看石脚'),
                              ('E15',57.3,11,1.53,51.1,4,'园东湖 · 由北岸林带望水面'),
                              ('E16',48.4,5,.69,44.2,2,'园东湖 · 迎水石肩与林缘近查')]:
        v=shoulder(d,t);a=shoulder(aa,at)
        direction=body['norm'][int(np.argmin(abs(stations-aa)))]
        target=a+[-direction[0]*2.73,-direction[1]*2.73,.81 if hh>1. else .19]
        extra.append((k,'east_lake_hill',nm,(v+[0.,0.,hh]).tolist(),target.tolist(),32 if hh>1. else 41))
    for k,g,n,eye,target,mm in extra:
        full[k]=dict(group=g,name=n,eye=eye,aim=target,lens=mm,source='近地剖查机位，未经测量')
    for k in ['W09','W10','W11','W12']:
        full[k]['source']='康乐园 2026 同址岸桥复核。方位近似。'
    axis=read(PRE/'一教坡面与压边.json.gz')['axis']
    def su(s,u,z):
        return [*(np.asarray(axis['toe'])+np.asarray(axis['s'])*s+np.asarray(axis['u'])*u),z]
    def add(k,group,name,eye,target,lens,part,source):
        full[k]=dict(group=group,name=name,eye=list(eye),aim=list(target),lens=float(lens),source=source)
        if part:full[k]['interior']=[part]
    add('L27','library_axis','从一教西廊回看路口',su(-6.7,-.63,19.37),su(4.7,-1.8,18.73),31.,'000291','原二层门廊内回看，眼高 1.60 m')
    add('L28','library_axis','从车位侧看一教勒脚',su(-.063,-9.53,18.32),su(-4.55,-8.38,17.58),47.,None,'查看楼板南端与坡脚，诊断近景')
    add('L29','library_axis','由校道斜入西门台阶',su(5.51,-3.29,18.73),su(-5.54,.89,19.38),30.,'000291','复读的西门通行线 · 南绕挡边')
    hall=read(ROOT/'建筑/408会议厅吊装复核/同机位与吊件样张回执.json')['views']
    for no,(label,info)in enumerate(hall.items(),1):
        mat=np.array(info['camera_world_matrix']);eye=mat[:3,3];aim=eye-mat[:3,2]*5.
        add('S1'+str(no),'southern_academic',label,eye,aim,info['lens_mm'],'000284','408 栋 · 既有 124 厅实物核图位')
    def uvw(frame,p):
        x,y,z=p
        return [*(np.array(frame[0])+np.array(frame[1])*x+np.array(frame[2])*y),z]
    fr=read(HIGH/'批次22/000137_研究生宿舍/layout.json')
    d=[fr['origin'],fr['east'],fr['north']]
    add('H13','heritage_axis','488 二层双人宿舍',uvw(d,(28.01,10.55,20.81)),uvw(d,(27.94,7.15,20.72)),24,'000137','宿舍原家具、风扇和灯具读数')
    gallery=read(VER/'格兰堂原路径与实模配准.json')['routes'][0]['points']
    add('H14','heritage_axis','格兰堂正门至校史展厅',np.array(gallery[21])+[0,0,1.57],np.array(gallery[24])+[0,0,1.51],29.,'000003','根据早期实模重新配准的参观线')
    f=read(HIGH/'批次23/000113_中大科技园二期/骨架尺度与坐标.json')
    u=[f['world_origin_sw'],f['east_u_dir'],f['north_v_dir']]
    add('W13','west_lake_gate','科技园二期 B2 车坡上行',uvw(u,(17.47,19.26,8.5)),uvw(u,(25.9,19.51,9.25)),26,'000113','地库推定坡口检查，位置不代表现场车路')
    add('W14','west_lake_gate','科技园二期 B1 车坡下行',uvw(u,(40.55,19.26,11.97)),uvw(u,(28.,19.65,9.40)),26,'000113','车位白线与坡口收边检查')
    angle=np.deg2rad(5.35);dx,dy=np.cos(angle),np.sin(angle);dorm=[[647.55,374.95],[dx,dy],[-dy,dx]]
    for i,(k,w) in enumerate(read(ROOT/'道路/162地库与庭面/162庭下三站位记录.json')['cameras'].items()):
        add('D1'+str(i),'east_residences',('162 东槽顶','162 西槽顶','161 和 162 庭院')[i],
             uvw(dorm,w[0]),uvw(dorm,w[1]),w[2],'000282','双槽盖板与庭面通行')
    return full
def record(views):
    full=field(views)
    r=read(PROOF)
    write(TAGS/'正式与诊断机位.json',dict(views=full,west_adjustment=dict(input_manifest=digest(PROOF),
        prior=r['original_views'],why='航片粗描提示原 W01、T02 在疑似瓦屋上方或内部。两者退出当前步行核对。原图层和旧版保留，未经测量的轮廓不写入建筑事实。',reference=r['photo_orientation_checks'])))
if __name__=='__main__':
    from views17 import steps
    record(steps())
