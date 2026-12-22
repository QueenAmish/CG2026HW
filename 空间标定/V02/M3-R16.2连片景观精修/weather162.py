"""Photometric daylight / overcast / dusk / late-evening controls. No Python driver expressions."""
from project162 import *
import bpy,math,datetime
from math import radians as rad,degrees as deg,sin,cos,pi,tau,atan2,acos
from earth162 import create,assign,scalar,fade,rv,vector,scale,mix,tidy
CLOUD="R16.2 · 云量";STAGE="照明 · 00 时段"
def solar(month,day,hour,minute):
    st=datetime.datetime(2026,month,day,hour,minute)
    # NOAA fractional year approximation, local time +08:00, climate test angles only.
    year=tau/365*(st.timetuple().tm_yday-1+(hour-12+minute/60)/24)
    eql=229.18*(.000075+.001868*cos(year)-.032077*sin(year)-.014615*cos(2*year)-.040849*sin(2*year))
    dec=(.006918-.399912*cos(year)+.070257*sin(year)-.006758*cos(2*year)+.000907*sin(2*year)-.002697*cos(3*year)+.00148*sin(3*year))
    phi=rad(23.104)
    ang=rad((hour*60+minute+eql+4*113.294-480)/4-180)
    zenith=acos(sin(phi)*sin(dec)+cos(phi)*cos(dec)*cos(ang))
    bearing=(atan2(sin(ang),cos(ang)*sin(phi)-math.tan(dec)*cos(phi))+pi)%tau
    return dict(local=st.strftime("%m-%d %H:%M UTC+8"),elevation_deg=90-deg(zenith),azimuth_deg=deg(bearing),x=zenith,z=pi-bearing)
def driver(s,param,attr,rule,i=None):
    if i is None:
        param.driver_remove(attr);f=param.driver_add(attr)
    else:
        param.driver_remove(attr,i);f=param.driver_add(attr,i)
    d=f.driver;d.type='SCRIPTED'
    for a,k in [('ph',STAGE),('cloud',CLOUD)]:
        v=d.variables.new();v.name=a;v.type="SINGLE_PROP";tar=v.targets[0];tar.id_type="SCENE";tar.id=s;tar.data_path=f'["{k}"]'
    d.expression=rule
def flag(s,t,label,rule):
    node=create(t,'ShaderNodeValue',label);driver(s,node.outputs[0],"default_value",rule);return node.outputs[0]
def light(s):
    points=[solar(10,12,9,51),solar(10,12,17,39),solar(10,12,20,13)]
    sun=next(x for x in s.objects if x.type=='LIGHT' and x.data.type=='SUN' and not x.hide_render)
    sun.rotation_mode='XYZ';sun.rotation_euler[1]=0.
    for j,k in ((0,'x'),(2,'z')):
        driver(s,sun,"rotation_euler",f"{points[0][k]:.9f} if ph<0.5 else {points[1][k]:.9f}",j)
    driver(s,sun.data,"energy","(5.05*(1.-cloud)**2 if ph<0.5 else (0.91 if ph<1.5 else 0.))")
    driver(s,sun.data,"angle","0.0174 + 0.049*cloud if ph<0.5 else 0.020")
    for i,(c0,c1,c2) in enumerate(zip([1.,.918,.817],[1.,.53,.248],[.68,.80,1.])):
        driver(s,sun.data,"color",f"{c0} if ph<0.5 else ({c1} if ph<1.5 else {c2})",i)
    sun["r162_solar_model"]="NOAA fractional year, UTC+8, 23.104 N / 113.294 E"
    sun["r162_attribution"]="inferred daylight situations, evening artificial light only"
    return points
def apply(s):
    s[CLOUD]=0.;s.id_properties_ui(CLOUD).update(min=0.,max=1.,default=0.,description='日间由晴至阴，原来的时段控制切黄昏和夜间')
    s[STAGE]=0
    points=light(s)
    w=s.world
    orig=next(n.image for n in w.node_tree.nodes if n.type=='TEX_ENVIRONMENT')
    w.use_fake_user=True
    nw=bpy.data.worlds.new('R16.2 · 珠江上空 / 广州太阳方位');s.world=nw;nw.use_nodes=True
    nw.color=(.1,.14,.18)
    t=nw.node_tree;t.nodes.clear()
    controls=read(DATA/'HDR辐亮度统计.json')
    drive=flag(s,t,"日间云量","cloud")
    dusk=flag(s,t,"日落","1. if ph>=0.5 else 0.")
    night=flag(s,t,"夜间","1. if ph>=1.5 else 0.")
    coord=create(t,'ShaderNodeTexCoord');v=coord.outputs["Generated"]
    up=create(t,'ShaderNodeSeparateXYZ');assign(t,up.inputs[0],v)
    h=up.outputs[2]
    colors=[];log=[]
    for j,(target,lum,clipping,minangle) in enumerate([('day',.886,5.3,.018),('overcast_soil',.704,2.75,.077),
              ('qwantani_dusk_2_puresky',.206,1.44,.016),('satara_night',.030,.124,.120)]):
        row=next(k for k in controls if k['name']==target)
        im=orig
        if j:
            f=ROOT/'天空'/row['file']
            assert digest(f)==row['sha']
            im=bpy.data.images.load(str(f));im.pack();im['license']='CC0';im["source"]="https://polyhaven.com/a/"+target
        # Rotate the bright patch to the same azimuth as the disk. Sample the sky only.
        a=rad(points[(0 if j<2 else 1)]['azimuth_deg'])
        turn=(.5-row['disc_xy'][0])*tau-(pi/2-a)
        rot=create(t,'ShaderNodeVectorRotate');rot.rotation_type="Z_AXIS"
        assign(t,rot.inputs["Vector"],v);rot.inputs["Angle"].default_value=turn
        V=rot.outputs[0]
        if minangle>.026:
            xyz=create(t,'ShaderNodeCombineXYZ')
            assign(t,xyz.inputs[2],scalar(t,'MAXIMUM',0.,rv(t,h,-1.,minangle)))
            V=vector(t,'ADD',V,xyz.outputs[0])
        tex=create(t,'ShaderNodeTexEnvironment',target);tex.image=im;assign(t,tex.inputs["Vector"],V)
        c=scale(t,tex.outputs[0],lum/row['diffuse_mean'])
        # Avoid a second solar disk. The actual direct light is the scene sun.
        c=vector(t,"MINIMUM",c,(clipping,clipping,clipping))
        if j==3:
            c=vector(t,"MULTIPLY",c,(.515,.774,1.38))
        colors.append(c)
        log.append(dict(index=j,role=target,rotation=turn,luminance_target=lum,upper_gain=lum/row['diffuse_mean'],sha256=row["sha"]))
    horizon=fade(t,h,-.13,.028)
    sky=mix(t,night,mix(t,dusk,mix(t,drive,colors[0],colors[1]),colors[2]),colors[3])
    # Below-horizon albedo is independent of an HDRI's foreign landscape.
    c=mix(t,horizon,scale(t,sky,.114),sky)
    world=create(t,'ShaderNodeBackground','广州天光 · 太阳由独立面光源计算')
    assign(t,world.inputs[0],c);world.inputs['Strength'].default_value=1.
    end=create(t,'ShaderNodeOutputWorld')
    assign(t,end.inputs['Surface'],world.outputs[0]);tidy(t)
    if hasattr(nw,'cycles'):
        nw.cycles.sampling_method='AUTOMATIC'
    s.frame_set(1);s.update_tag();s.view_layers[0].update()
    return dict(sun=points,sky_maps=log,lamp_banks=len([x for x in s.keys() if x.startswith('照明 · ')]),
        note="10月12日为光照测试日期，静态渲染的能量为艺术校准，气象与实际开灯状态未测。")
def set_state(s,stage,cloud=0.,rain=0.):
    s[STAGE]=int(stage)
    if CLOUD in s:s[CLOUD]=float(cloud)
    if "R16.2 · 路面雨后" in s:s["R16.2 · 路面雨后"]=float(rain)
    s.update_tag();s.frame_set(s.frame_current);s.view_layers[0].update()
    if not s.get('R16.2 · 曝光自动'):
        s.view_settings.exposure=(.20,.39,.76)[stage]
    sun=next(o.data for o in s.objects if o.type=='LIGHT' and o.data.type=='SUN' and not o.hide_render)
    print("sky",stage,"cloud",cloud,"sun",sun.energy,'exposure',s.view_settings.exposure,flush=True)
    return sun.energy
