"""独立场景 R19.10 · 在 Blender 文本编辑器中运行，再按 N 进入校园面板。"""
import bpy
from bpy.types import Operator,Panel,PropertyGroup
from bpy.props import EnumProperty,IntProperty,PointerProperty
def list_views(scene):
 return sorted((o for o in scene.objects if o.type=='CAMERA' and o.get('r193_shot')),key=lambda o:o['r193_shot'])
prefix='r193_view_return'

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

def apply_view(ctx):
 s=ctx.scene
 views=list_views(s)
 if not views:return
 p=ctx.window_manager.r193_view
 if not s.get(prefix):s[prefix]=s.camera.name if s.camera else '-'
 cam=next((o for o in views if o['r193_shot']==p.index),views[0])
 s.camera=cam
 set_station(s,cam)
 for c in s.collection.children:
    if c.get('r19_borrow'):
        if 'r193_last_view' not in s:
            s['r193_last_view']=[int(c.hide_viewport),int(c.hide_render)]
        c.hide_viewport=cam.location.z>45;c.hide_render=c.hide_viewport
 for a in ctx.screen.areas if ctx.screen else []:
    if a.type=='VIEW_3D':
        sp=a.spaces.active;sp.camera=cam;sp.region_3d.view_perspective='CAMERA';sp.region_3d.view_camera_zoom=5
def update(self,ctx):
 if ctx and ctx.scene and ctx.scene.get(prefix):apply_view(ctx)
items=[(o['r193_shot'],o.name,'')for o in list_views(bpy.context.scene)]
class SYSU193_View(PropertyGroup):
 index:EnumProperty(name='相机',items=items,update=update)
class SYSU193_OT_choose(Operator):
 bl_idname='view3d.r193_choose';bl_label='进入定点观察'
 step:IntProperty(default=0)
 def execute(self,ctx):
    p=ctx.window_manager.r193_view
    ids=[k[0] for k in items]
    if not ids:return {'CANCELLED'}
    if self.step:p.index=ids[(ids.index(p.index)+self.step)%len(ids)]
    apply_view(ctx);return {'FINISHED'}
class SYSU193_OT_leave(Operator):
 bl_idname='view3d.r193_leave';bl_label='还原相机'
 def execute(self,ctx):
    s=ctx.scene
    regain(s)
    if "r197_ev0" in s:
        s.view_settings.exposure=s["r197_ev0"];del s["r197_ev0"]
    if prefix in s:
        old=s.objects.get(s[prefix]);del s[prefix]
        if old:s.camera=old
        for a in ctx.screen.areas if ctx.screen else []:
            if a.type=='VIEW_3D':a.spaces.active.camera=s.camera
        if 'r193_last_view'in s:
            for c in s.collection.children:
                if c.get('r19_borrow'):c.hide_viewport,c.hide_render=map(bool,s['r193_last_view'])
            del s['r193_last_view']
    return {'FINISHED'}
class SYSU193_PT_view(Panel):
 bl_space_type='VIEW_3D';bl_region_type='UI';bl_category='校园';bl_label='全区定点观察'
 @classmethod
 def poll(cls,ctx):return bool(ctx.scene.get('r193_review'))
 def draw(self,ctx):
    p=ctx.window_manager.r193_view
    if '室内灯光' in ctx.scene:self.layout.prop(ctx.scene,'[\"室内灯光\"]',slider=True)
    self.layout.prop(p,'index',text='')
    self.layout.operator('view3d.r193_choose',text='进入定点观察')
    row=self.layout.row(align=True)
    for i,t in [(-1,'上一处'),(1,'下一处')]:row.operator('view3d.r193_choose',text=t).step=i
    self.layout.operator('view3d.r193_leave')
classes=(SYSU193_View,SYSU193_OT_choose,SYSU193_OT_leave,SYSU193_PT_view)
def unregister():
 if hasattr(bpy.types.WindowManager,'r193_view'):del bpy.types.WindowManager.r193_view
 for c in classes[::-1]:
    old=getattr(bpy.types,c.__name__,None)
    if old:bpy.utils.unregister_class(old)
def register():
 unregister()
 for c in classes:bpy.utils.register_class(c)
 bpy.types.WindowManager.r193_view=PointerProperty(type=SYSU193_View)
if __name__=='__main__':register()
