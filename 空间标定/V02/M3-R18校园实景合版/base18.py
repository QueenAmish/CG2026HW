from pathlib import Path
import sys,os,shutil,collections,math,numpy as np
E=Path(__file__).resolve().parent
sys.path.insert(0,str(E.parent/'M3-R17全校白模区环境提升'))
from phase171 import *
DST=E/'交付'
D=E/'工作'
LOG=E/'日志'
CHECK=DST/'复核'
VIEWS=DST/'检查图'
M4=V02/'M4-南校园三分钟宣传片'
PILOT=EXPORT/'新增入图库'
MAST=REV/'南校园_核心连续总图R17.2.blend'
TARGET=DST/'南校园_存量高模与运动场R18.blend'
TRACK=M4/'表演/英东/Field_Track.blend'
FILES=read(VER/'全图原位重开.json')['links']
R18LIB=DST/'装配'
LAB=TEMP/'总图签名复读'
def vpath(f):
    return Path(f.replace('\\','/').lstrip('/'))
def save(p):
    import bpy
    p.parent.mkdir(exist_ok=True,parents=True)
    bpy.context.preferences.filepaths.save_version=0
    assert p.resolve().is_relative_to(E)
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True,relative_remap=False)
def op(p):
    import bpy
    assert 'FINISHED' in bpy.ops.wm.open_mainfile(filepath=str(p),use_scripts=False,load_ui=False)
    return bpy.context.scene
