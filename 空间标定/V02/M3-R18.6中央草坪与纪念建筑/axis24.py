from pathlib import Path
import sys
ROOT24=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT24.parent/'M3-R18.5东区院落与中轴草坪'))
from base23 import *
WD24=ROOT24/'工作';PHOTO=ROOT24/'资料核对';CHECK24=ROOT24/'复验';PIC=ROOT24/'对照'

OUT24=ROOT24/'交付'
CAMPUS=OUT24/'南校园_中央草坪与纪念建筑R18.6.blend'
def active24(path):return CAMPUS if path==MAIN else OUT24/path.relative_to(DELIVERY)
def input24(path):return MAIN if path==CAMPUS else DELIVERY/path.relative_to(OUT24)
def save24(path):
 import bpy
 assert path.resolve().is_relative_to(OUT24.resolve())
 bpy.context.preferences.filepaths.save_version=0
 assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
