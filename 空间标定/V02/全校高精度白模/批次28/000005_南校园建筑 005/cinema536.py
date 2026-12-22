"""Render-ready camera marks. All frames use the same world transform as scene.blend."""
from align536 import *
def ease(t):
    t=max(0.,min(1.,t));return t*t*(3.-2.*t)
def lerp(a,b,t):return [u+(v-u)*t for u,v in zip(a,b)]
def bez(a,b,c,d,t):return lerp(lerp(lerp(a,b,t),lerp(b,c,t),t),lerp(lerp(b,c,t),lerp(c,d,t),t),t)
def key(frame,e,p,f,focus):
    return dict(frame=frame,eye=xyz(*e),aim=xyz(*p),lens_mm=round(f,6),focus=xyz(*focus),focus_m=round(math.dist(e,focus),6))
def plan():
    screen=[12.97935,-5.895,20.269];mask=[11.836,-5.895,20.269]
    lights=[];stair=[]
    for frame in range(1,145):
        t=(frame-1)/143;q=.28*t+.72*ease(t)
        e=bez([12.467,-5.895,20.269],[12.35,-5.19,20.454],[11.358,-4.347,20.623],[10.424,-4.094,20.934],q)
        move=ease((t-.198)/.726)
        a=lerp(screen,[12.052,-5.895,20.279],move)
        focus=lerp(screen,mask,ease((t-.336)/.451))
        f=25.1+7.35*ease(t)
        lights.append(key(frame,e,a,f,focus))
        e=lerp([0.,1.693,20.507],[0.,-1.235,20.614],q)
        p=lerp([0.,-5.45,21.514],[0.,-5.75,22.98],q)
        stair.append(key(frame,e,p,20.4+2.6*ease(t),p))
    return dict(part_id=ID['part_id'],source='scene.blend',library=['R172_Out_000005','R172_In_000005'],
      coordinate_system='EPSG:32649 V01 local metres | EGM2008 display Z',width=1920,height=960,sensor_width_mm=36.,
      sensor_fit='HORIZONTAL',fps=24,count=144,clip_start_m=.012,track='-Z',up='Y',transform='identity',
      subject=dict(mask=xyz(*mask),screen=xyz(*screen),rail_prefix='L1-109.double_slit.',pattern='青绿色十一条纹，示教放大，非波长或实测光强'),
      insert_mask=key(1,[11.523,-5.895,20.269],mask,25.8,mask),
      shots=[
        dict(id='536_optics',title='从双缝条纹回望教室',frames=lights,source_ids=['CHEM','PHYS','LAB','DESIGN'],
           action='接 537 课堂投影的青绿色条纹。初始镜头位于缝片和屏之间，向窗内侧移、向西后拉并抬升，焦点从接收面移到缝片。可按手势逐步提高接收条纹的自发光。'),
        dict(id='536_stair',title='老砖厅与中央分跑梯',frames=stair,source_ids=['HALL','WORK'],
           action='从首层厅沿中轴缓推，视线抬向三联梯窗和上层折回的圆头扶手。侧跑可安排学生持书走下。实拍支持建筑构造，人物动作拟定。')])
if __name__=='__main__':write('宣传片机位与对焦.json',plan())
