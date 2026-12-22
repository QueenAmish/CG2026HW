"""R18.3 · 可选视口检查工具。用 Blender 文本编辑器手动运行本文件，回到 3D 视图按 N，打开「校园」。
在透视视图里点「在此查看草层」。移动到别处后再点一次即可。
不改动原相机、不写入磁盘、不安装后台定时器。结束时点「恢复原相机」。
"""
import bpy
from bpy.types import Operator, Panel
from mathutils import Matrix
TOKEN = "r183_viewpoint_helper"
BACK = "r183_previous_camera"
def owned(scene):
    return next((o for o in scene.objects if o.get(TOKEN) and o.type=='CAMERA' and not o.library),None)
def inspect_at(scene,world,lens):
    if not scene.get("r183_edition"):
        raise ValueError("请先打开 R18.3 总图或分区")
    obj=owned(scene)
    if not obj:
        data=bpy.data.cameras.new('林下视点 · 临时')
        data.clip_start=.015;data.clip_end=4800
        obj=bpy.data.objects.new(data.name,data)
        obj[TOKEN]=True
        obj[BACK]=scene.camera.name if scene.camera else ''
        scene.collection.objects.link(obj)
    obj.matrix_world=world.copy()
    obj.data.lens=lens
    scene.camera=obj
    return obj
def reset(scene):
    obj=owned(scene)
    if not obj:return
    prev=scene.objects.get(obj.get(BACK,''));data=obj.data
    if scene.camera==obj:scene.camera=prev if prev and prev.type=='CAMERA' else None
    if obj.name in scene.collection.objects:scene.collection.objects.unlink(obj)
    if obj.users==0:bpy.data.objects.remove(obj)
    if data.users==0:bpy.data.cameras.remove(data)
class VIEW3D_OT_r183_look(Operator):
    bl_idname='view3d.r183_look'
    bl_label='在此查看草层'
    bl_description='将活动相机临时设在当前眼睛位置，重复点击可更新位置'
    bl_options={'REGISTER','UNDO'}
    def execute(self,ctx):
        area=ctx.space_data
        view=getattr(area,'region_3d',None)
        if view is None or view.view_perspective!='PERSP':
            self.report({'WARNING'},'请先切换到自由透视视图，靠近地面')
            return {'CANCELLED'}
        inspect_at(ctx.scene,view.view_matrix.inverted_safe(),area.lens)
        ctx.view_layer.update()
        self.report({'INFO'},'已在当前视点刷新草层。移动后请再次点击。')
        return {'FINISHED'}
class VIEW3D_OT_r183_reset(Operator):
    bl_idname='view3d.r183_reset'
    bl_label='恢复原相机'
    bl_options={'REGISTER','UNDO'}
    def execute(self,ctx):
        reset(ctx.scene)
        ctx.view_layer.update()
        return {'FINISHED'}
class R183_PT_ground(Panel):
    bl_idname='R183_PT_ground'
    bl_label='林下视点 · R18.3'
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category='校园'
    @classmethod
    def poll(cls,ctx):return bool(ctx.scene.get('r183_edition'))
    def draw(self,ctx):
        box=self.layout.column(align=True)
        box.label(text='自由透视，靠近草地后刷新')
        box.operator('view3d.r183_look',icon='HIDE_OFF')
        box.operator('view3d.r183_reset',icon='LOOP_BACK')
        box.label(text='建议用材质预览或渲染视图')
classes=(VIEW3D_OT_r183_look,VIEW3D_OT_r183_reset,R183_PT_ground)
def register():
    for cls in classes:
        prev=getattr(bpy.types,cls.__name__,None)
        if prev:bpy.utils.unregister_class(prev)
        bpy.utils.register_class(cls)
def unregister():
    for cls in reversed(classes):bpy.utils.unregister_class(cls)
if __name__=="__main__":register()
