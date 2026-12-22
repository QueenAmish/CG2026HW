"""Assemble the entire connected master. No objects culled here. The original work is read only."""
import bpy,sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
from compose162 import checkpoint,reload,execute
import tissue162,inhabited162,cinema162,held162,weather162
def cameras(s):
    assert digest(DATA/'盲验计划.json')=='d09fe563bee075070a3b17a71acf1eb18e347550dffc93ed6e1e50b6c65a3c36'
    sig=held162.attach(s)
    move=cinema162.camera(s,True)
    s.camera=move;s.frame_set(1)
    s['R16.2 · 坐标说明']='EPSG:32649 东 X 北 Y / 1 BU = 1 m / EGM2008 显示口径'
    s['R16.2 · 资料状态']='以 R16.1 原建筑为基础。新增景观、磨耗、灯位等按资料或场地推断。未改登记库。'
    s['R16.2 · 选择时段']='照明 · 00 时段 = 0 日间、1 黄昏、2 夜间。日间云量在 0 与 1 之间调节。'
    s['R16.2 · 天际参照']='远景分开存放，仅作视觉衔接。对岸含 OpenStreetMap contributors 的 ODbL 数据。'
    s['R16.2 · 路线']='伍沾德堂首层 → 东阶 → 逸仙路 → 北湖南岸 / 1–1488 帧'
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!='VIEW_3D':continue
            v=area.spaces.active;v.clip_start=.04;v.clip_end=3000.
            v.shading.type='SOLID';v.shading.color_type='MATERIAL'
            if v.region_3d:
                v.region_3d.view_perspective="CAMERA";v.region_3d.view_camera_zoom=9.
            v.overlay.show_overlays=False
    note=bpy.data.texts.new('请先读 · R16.2')
    note.write("""中山大学南校园 · 北湖至松园湖
已建连片景观 / 可编辑母版

从伍沾德堂的纪念铜像厅开始，向外经过雨篷、东阶与逸仙路，沿北湖南岸看向牌坊。M162 为 24 fps 连续相机。时段只在场景属性选取，不由播放进度自动切换。
照明 · 00 时段    0 日间    1 黄昏    2 夜间
R16.2 · 云量          0 晴至 1 阴
R16.2 · 林风          0 至 1，只绕叶簇自身的枝柄改变方向
R16.2 · 路面雨后      地面湿度响应
R16.2 · 水面风力      涟漪与岸边细波
超泉 · 水柱演示        可独立开启，默认保留安静水面

在大纲视图选择已有相机，例如 B12、C02、F01、45、H10、J03 或 J15。按数字键盘 Ctrl+0 切换。
微距素材和地被有按观察距离计算的细节层级，切换相机后再渲染。
场景采用米制。所有真实建筑继续使用归档部件、场地与构件标识。
园路灯、室内活动布置、叶形、树龄和风化强度均为展示推断。不得当作现场测量。
背景可在 R16.2 · 周边参照 集合中独立关闭。© OpenStreetMap contributors / ODbL 1.0 / openstreetmap.org/copyright
完整资料出处、许可与操作见随附交付文件。无需启用未受信任的脚本。
""")
    return dict(blind=sig,master_camera=move.name,track=digest(cinema162.TRACK),range=[1,cinema162.COUNT],fps=cinema162.FPS)
def go():
    s=reload(WORK/'样板五修.blend',"样板五修")
    report={}
    execute('surface',report,lambda:tissue162.apply(s))
    execute('rooms',report,lambda:inhabited162.apply(s))
    execute('cameras',report,lambda:cameras(s))
    s.name='中山大学 · 北湖至松园湖 R16.2'
    s['active_display_profile_status']='none selected; display revision only'
    # Match the preflight and allow offline Cycles inspection with no later scripts.
    weather162.set_state(s,0)
    checkpoint(s,OUT,report,"完整母版")
if __name__=="__main__":go()
