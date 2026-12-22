"""Blender 5.2   |   南校园  ·  R18.6
在 Blender 文本编辑器打开并运行一次，再回到 3D 视图按 N，展开「校园」。
此工具不安装扩展，不写入文件，不添加动画。退出巡览会删除工具创建的相机。
"""
import bpy, json, base64, zlib, math, bisect
from mathutils import Vector, Quaternion, Matrix
from bpy.props import FloatProperty, BoolProperty, EnumProperty, PointerProperty
from bpy.types import Operator, Panel, PropertyGroup
PACK='__PACK__'
ROADS=json.loads(zlib.decompress(base64.b85decode(PACK)).decode('utf8'))
ITEMS=[(str(i),r['title']+'   '+str(round((len(r['pts'])-1)*.5))+' m','')for i,r in enumerate(ROADS)]
ID='sysu_r186_temp_camera'
PREV='sysu_r186_previous'
def at(q,t):
    t=max(0,min(t,len(q)-1));i=int(t)
    return Vector(q[i]).lerp(Vector(q[min(i+1,len(q)-1)]),t-i)
def pose(route,m,reverse=False,fly=False,turn=0,tilt=0,eye=1.63,above=43.):
    q=route['pts'];j=min(max(0,m*2),len(q)-1);k=18 if fly else 6
    v=at(q,j+k)-at(q,j-k)
    if reverse:v=-v
    forward=math.atan2(v.y,v.x)+turn
    theta=(math.radians(-35)if fly else math.atan2(v.z,max(.01,v.xy.length))-.021)+tilt
    theta=max(-1.504,min(theta,1.45))
    p=at(q,j);p.z+=above if fly else eye
    d=Vector((math.cos(forward)*math.cos(theta),math.sin(forward)*math.cos(theta),math.sin(theta)))
    return p,d
def tmp(scene):return next((o for o in scene.objects if o.type=='CAMERA' and not o.library and o.get(ID)),None)
def leave(scene):
    ob=tmp(scene)
    if ob:
        data=ob.data;prior=scene.objects.get(ob.get(PREV,''))
        if scene.camera==ob:scene.camera=prior if prior and prior.type=='CAMERA' else None
        if ob.name in scene.collection.objects:scene.collection.objects.unlink(ob)
        if not ob.users:bpy.data.objects.remove(ob)
        if not data.users:bpy.data.cameras.remove(data)
def camera(scene):
    o=tmp(scene)
    if not o:
        c=bpy.data.cameras.new('巡览 · 临时');c.clip_start=.028;c.clip_end=3500
        o=bpy.data.objects.new('巡览 · 临时',c);o[ID]=True;o[PREV]=scene.camera.name if scene.camera else ''
        scene.collection.objects.link(o)
    scene.camera=o
    return o
def station(scene,prop):
    route=ROADS[int(prop.route)];length=(len(route['pts'])-1)*.5
    p,d=pose(route,prop.along*length/100,prop.reverse,prop.mode=='AIR',prop.turn,prop.tilt,prop.eye,prop.above)
    o=camera(scene);o.location=p;o.rotation_euler=d.to_track_quat('-Z','Y').to_euler();o.data.lens=prop.lens
    return o
def refresh(prop,ctx):
    if not ctx or not ctx.scene or not ctx.scene.get('r186_edition'):return
    if tmp(ctx.scene):station(ctx.scene,prop)
def change(prop,ctx):
    prop.along=0.;prop.turn=0.;prop.tilt=0.;prop.reverse=False
    refresh(prop,ctx)
class SYSU186_State(PropertyGroup):
    route:EnumProperty(name='校道',items=ITEMS,default='0',update=change)
    mode:EnumProperty(name='方式',items=[('FOOT','步行','沿原路面取高'),('AIR','低空','按相对路面高度取景')],update=refresh)
    along:FloatProperty(name='进度',min=0,max=100,default=0,precision=2,subtype='PERCENTAGE',update=refresh)
    turn:FloatProperty(name='转头',min=-math.pi,max=math.pi,default=0,subtype='ANGLE',update=refresh)
    tilt:FloatProperty(name='抬头',min=-1.17,max=1.17,default=0,subtype='ANGLE',update=refresh)
    eye:FloatProperty(name='眼高',min=1.2,max=1.93,default=1.63,subtype='DISTANCE',update=refresh)
    above:FloatProperty(name='相对高度',min=32,max=110,default=43,subtype='DISTANCE',update=refresh)
    lens:FloatProperty(name='焦距 mm',min=19,max=65,default=29,update=refresh)
    reverse:BoolProperty(name='反向观察',update=refresh)
class SYSU186_OT_camera(Operator):
    bl_idname='view3d.sysu186_camera';bl_label='进入巡览';bl_description='在当前区域切换至临时相机，地被随相机更新'
    def execute(self,ctx):
        o=station(ctx.scene,ctx.window_manager.sysu186);ctx.view_layer.update()
        if ctx.area and ctx.area.type=='VIEW_3D':
            v=ctx.space_data
            v.camera=o;v.region_3d.view_perspective='CAMERA';v.region_3d.view_camera_zoom=10
        return {'FINISHED'}
class SYSU186_OT_move(Operator):
    bl_idname='view3d.sysu186_move';bl_label='沿路面移动'
    metres:FloatProperty()
    def execute(self,ctx):
        p=ctx.window_manager.sysu186;q=ROADS[int(p.route)]
        p.along=max(0,min(100,p.along+self.metres*(-1 if p.reverse else 1)*200./(len(q['pts'])-1)))
        return {'FINISHED'}
class SYSU186_OT_reset(Operator):
    bl_idname='view3d.sysu186_reset';bl_label='退出并还原原相机'
    def execute(self,ctx):
        leave(ctx.scene)
        if ctx.area and ctx.area.type=='VIEW_3D':
            v=ctx.space_data;v.camera=ctx.scene.camera
            if ctx.scene.camera is None:v.region_3d.view_perspective='PERSP'
        return {'FINISHED'}
class SYSU186_PT_panel(Panel):
    bl_idname='SYSU186_PT_panel';bl_label='南校园 · 沿路巡览'
    bl_space_type='VIEW_3D';bl_region_type='UI';bl_category='校园'
    @classmethod
    def poll(cls,ctx):return bool(ctx.scene.get('r186_edition'))
    def draw(self,ctx):
        p=ctx.window_manager.sysu186;box=self.layout.column(align=True);box.prop(p,'route',text='')
        box.prop(p,'mode',expand=True)
        box.operator('view3d.sysu186_camera',icon='VIEW_CAMERA')
        if not tmp(ctx.scene):return
        box.separator();box.prop(p,'along',slider=True)
        steps=[-10,-1,1,10]if p.mode=='FOOT'else [-40,-5,5,40]
        row=box.row(align=True)
        for d in steps:row.operator('view3d.sysu186_move',text=('%+d'%d)+' m').metres=d
        box.prop(p,'reverse');box.prop(p,'turn',slider=True);box.prop(p,'tilt',slider=True)
        box.prop(p,'eye'if p.mode=='FOOT'else 'above');box.prop(p,'lens')
        box.separator();box.operator('view3d.sysu186_reset',icon='LOOP_BACK')
CLASSES=(SYSU186_State,SYSU186_OT_camera,SYSU186_OT_move,SYSU186_OT_reset,SYSU186_PT_panel)
def unregister():
    if hasattr(bpy.types.WindowManager,'sysu186'):del bpy.types.WindowManager.sysu186
    for x in CLASSES[::-1]:
        v=getattr(bpy.types,x.__name__,None)
        if v:bpy.utils.unregister_class(v)
def register():
    unregister()
    for x in CLASSES:bpy.utils.register_class(x)
    bpy.types.WindowManager.sysu186=PointerProperty(type=SYSU186_State)
if __name__=='__main__':register()
