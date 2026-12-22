"""Calibrated daytime dial, dusk/night scene switches and a common photographic response."""
from pathlib import Path
import sys,bpy,math,time,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
import sky17
from public17 import CLOCK
from weather162 import solar
import datetime
LOCAL='照明 · 日间地方时'
EV='取景 · 曝光补偿'
HOUR=14.82
WEATHER=.19
SKYFILE=EXPORT/'日照与远岸.blend'
def controls(s,default=HOUR):
    s[LOCAL]=float(default);s.id_properties_ui(LOCAL).update(min=7.75,max=16.93,default=float(default),description='10月12日校区显示时间，以北京时间输入。只在日间生效。')
    s[EV]=0.;s.id_properties_ui(EV).update(min=-2.8,max=3.,default=0.,description='静态检查的曝光补偿，EV。')
    s['照明依据']='太阳方位按项目坐标和日间地方时推算，功率、薄云和园灯状态均为显示推定。'
def wire(target,slot,expression,i=None):
    try:
        if i is None:target.driver_remove(slot)
        else:target.driver_remove(slot,i)
    except Exception:pass
    f=target.driver_add(slot) if i is None else target.driver_add(slot,i)
    d=f.driver;d.type='SCRIPTED'
    for label,key,default in [('h',LOCAL,HOUR),('p',CLOCK,0.),('mist',sky17.CLOUD,WEATHER),('ev',EV,0.)]:
        a=d.variables.new();a.name=label;a.type='CONTEXT_PROP'
        q=a.targets[0];q.context_property='ACTIVE_SCENE';q.data_path='["'+key+'"]'
        q.use_fallback_value=True;q.fallback_value=default
    d.expression=expression
    assert d.is_simple_expression,(expression,'requires scripts')
    return f
def exposure(s):
    s.view_settings.view_transform='AgX';s.view_settings.look='None'
    wire(s.view_settings,'exposure','ev + (.36 + .14*mist if p < .5 else (.47 if p < 1.5 else 1.04))')
def baseday():
    day=datetime.datetime(2026,10,12,12)
    yr=math.tau/365*(day.timetuple().tm_yday-1)
    a,b=math.sin,math.cos
    eq=229.18*(.000075+.001868*b(yr)-.032077*a(yr)-.014615*b(2.*yr)-.040849*a(2.*yr))
    decl=.006918-.399912*b(yr)+.070257*a(yr)-.006758*b(2*yr)+.000907*a(2*yr)-.002697*b(3*yr)+.00148*a(3*yr)
    phi=math.radians(23.104)
    noon=12.-(eq+4.*113.294-480.)/60.
    return noon,decl,phi
def motion(s):
    noon,decl,phi=baseday();a,b=math.sin,math.cos
    t=f'(.2617993878*(h-{noon:.10f}))'
    xx=f'acos({a(phi)*a(decl):.9f}+{b(phi)*b(decl):.9f}*cos({t}))'
    zz=f'atan2(-sin({t}),{a(phi):.9f}*cos({t})+{-b(phi)*math.tan(decl):.9f})'
    sun=next(o for o in s.objects if o.get('component_id')=='R17/SUN')
    dusk=solar(10,12,17,39)
    wire(sun,'rotation_euler',f'{xx} if p<.5 else {dusk["x"]:.9f}',0)
    wire(sun,'rotation_euler',f'{zz} if p<.5 else {dusk["z"]:.9f}',2)
    wire(sun.data,'angle','(.024+.064*mist) if p<.5 else .032')
    sh=f'({a(phi)*a(decl):.9f}+{b(phi)*b(decl):.9f}*cos({t}))'
    wire(sun.data,'energy','3.05*(1.-mist)*(1.-mist)*(.42+.74*'+sh+') if p<.5 else (.735 if p<1.5 else 0.)')
    for j,formula in enumerate(['1.', '.872+.075*cos('+xx+')','.746+.143*cos('+xx+')']):
        wire(sun.data,'color',formula+(' if p<.5 else %.4f'%[1.,.564,.32][j]),j)
    w=s.world.node_tree
    bg=next(n for n in w.nodes if n.type=='BACKGROUND')
    wire(bg.inputs['Strength'],'default_value','1.18+mist*.106 if p<.5 else (1.02 if p<1.5 else .88)')
    k0=solar(10,12,9,51)['z']
    for tex in w.nodes:
        if tex.type!='TEX_ENVIRONMENT' or not any(x in tex.image.name.lower()for x in ['kloofendal','overcast_soil']):continue
        current=tex.inputs[0].links[0].from_node
        if current.bl_idname!='ShaderNodeVectorRotate':
            rots=[ln.from_node for ip in current.inputs for ln in ip.links if ln.from_node.bl_idname=='ShaderNodeVectorRotate']
            if not rots:continue
            current=rots[0]
        inp=current.inputs['Angle'];q=float(inp.default_value)
        wire(inp,'default_value',f'{q+k0:.9f}-{zz}')
    s['r171_noon']=noon
def audit(s):
    lamp=next(x for x in s.objects if x.type=='LIGHT'and x.data.type=='SUN'and x.get('component_id')=='R17/SUN')
    rec=[];start0=float(s.get(LOCAL,HOUR));stage=s.get(CLOCK,0);s0=s[sky17.CLOUD]
    for h in [8.,9.85,11.,12.,13.5,14.82,15.7,16.9]:
        s[LOCAL]=h
        energy=sky17.look(s,0,.19);expected=solar(10,12,int(h),round(60*(h-int(h))))
        err=np.degrees(np.abs(np.array([lamp.rotation_euler[i]for i in [0,2]])-np.array([expected[t]for t in ['x','z']])))
        rec.append(dict(h=h,energy=float(energy),angle_in_degrees=err,altitude=float(90-math.degrees(lamp.rotation_euler[0])),azimuth=float(180.-math.degrees(lamp.rotation_euler[2]))))
    night=sky17.look(s,2,.35);cloud=sky17.look(s,0,1.)
    s[LOCAL]=start0;sky17.look(s,stage,s0)
    worst=float(np.max([x['angle_in_degrees']for x in rec]))
    return dict(passed=worst<.18 and night<.01 and cloud<.01,display_time='10/12 测试，日间北京时间 UTC+8',samples=rec,peak_error_deg=worst,
                full_cloud_sun=float(cloud),night_sun=float(night),native=True)
def build():
    src=ROOT/'装配/日照与远岸.blend'
    assert digest(src)==read(QA/'天光与对岸.json')['sha256']
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    controls(s);motion(s);exposure(s);sky17.look(s,0,WEATHER)
    bpy.context.preferences.filepaths.save_version=0
    target=TEMP/'校时与漫射.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False,use_scripts=False)
    result=audit(bpy.context.scene)
    write(VER/'钟点姿态复验.json',result)
    print('times',result['passed'],result['peak_error_deg'],[round(x['energy'],3)for x in result['samples']],flush=True)
    assert result['passed']
    copy_verified(target,SKYFILE)
    record=read(QA/'天光与对岸.json')
    record.update(sha256=digest(SKYFILE),clock=result,source_display_sha=digest(src))
    write(VER/'天光与对岸.json',record)
if __name__=='__main__':build()
