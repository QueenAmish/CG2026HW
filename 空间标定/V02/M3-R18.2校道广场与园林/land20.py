from pathlib import Path
import sys,os,math,csv,shutil,re,json,collections
import numpy as np
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'M3-R18.1存量建筑饰面'))
from scope19 import *
REL=H/'交付'
TMP=H/'工作'
QC=REL/'复核/环境'
VIEW20=REL/'检查图/环境'
MASTER20=REL/'南校园_校道广场与园林R18.2.blend'
ROAD20=REL/'装配/道路收口.blend'
GROVE20=REL/'装配/岭南林下.blend'
GROUND20=REL/'装配/南校园地表与景观.blend'
LOCK=read(QA19/'合版指纹.json')
GIS=read(R09/'冻结空间索引.json')
GRID=read(LAB/'受检场景.json')['fields']
def save20(p):
 import bpy
 assert p.resolve().is_relative_to(H)
 bpy.context.preferences.filepaths.save_version=0
 assert 'FINISHED'in bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True,relative_remap=False)
def terrains():
 return sorted(q for q in GRID if q['key'].startswith('CAMPUS/TERRAIN/'))
