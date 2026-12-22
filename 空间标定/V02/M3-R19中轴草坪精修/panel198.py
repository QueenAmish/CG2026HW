"""Use local review EV while inspecting L cameras. Keep the original sky controller intact."""
from context198 import *
extra='''
def sky_driver(scene):
 anim=scene.animation_data
 if anim:
    return next((f for f in anim.drivers if f.data_path=="view_settings.exposure"),None)
def regain(scene):
 drv=sky_driver(scene)
 if "r198_sky_live" in scene:
    if drv:drv.mute=not bool(scene["r198_sky_live"])
    del scene["r198_sky_live"]
    scene.update_tag()
def set_station(scene,cam):
 if "r197_ev0" not in scene:scene["r197_ev0"]=scene.view_settings.exposure
 drv=sky_driver(scene)
 if "r197_ev" in cam:
    if drv:
        if "r198_sky_live" not in scene:scene["r198_sky_live"]=not drv.mute
        if not drv.mute:drv.mute=True
    scene.view_settings.exposure=cam["r197_ev"]
 else:
    regain(scene)
    scene.view_settings.exposure=scene["r197_ev0"]
'''
def deploy():
 orig=(root197/'全区取景.py').read_text('utf8').replace('R19.7','R19.8')
 old=' if "r197_ev0" not in s:s["r197_ev0"]=s.view_settings.exposure\n s.view_settings.exposure=cam.get("r197_ev",s["r197_ev0"])\n s.camera=cam'
 assert old in orig
 newer=orig.replace('def apply_view(ctx):',extra+'\ndef apply_view(ctx):').replace(old,' s.camera=cam\n set_station(s,cam)').replace('    if "r197_ev0" in s:', '    regain(s)\n    if "r197_ev0" in s:')
 compile(newer,'全区取景.py','exec')
 (R8/'全区取景.py').write_text(newer,'utf8')
if __name__=='__main__':deploy()
