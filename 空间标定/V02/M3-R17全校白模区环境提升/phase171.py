"""R17.1 independent campus presentation. Retain provenance and component IDs."""
from project17 import *
import os,shutil
REV=ROOT/'实景精修'
SITE17=ROOT/'装配/校园连续地表.blend'
EXPORT=REV/'装配'
PANEL=REV/'分区'
SHAPES=EXPORT/'构件定位'
VER=REV/'复核'
TAGS=REV/'台账'
STATIC=REV/'检查图'
LIBS=EXPORT/'实网格'
SURF=EXPORT/'南校园地表与景观.blend'
OBJECTS=REV/'建筑/材质库'
OVERVIEW=REV/'中山大学南校园_实景精修R17.1.blend'
TEMP=WORK/'精修'
PLAN=TEMP/'显示计算'
for p in (REV,EXPORT,VER,TAGS,STATIC,LIBS,OBJECTS,PANEL,TEMP,PLAN,SHAPES):p.mkdir(parents=True,exist_ok=True)
def copy_verified(src,dst):
    src=Path(src);dst=Path(dst)
    assert dst.resolve().is_relative_to(REV) and dst.resolve()!=src.resolve()
    dst.parent.mkdir(exist_ok=True,parents=True)
    checksum=digest(src)
    if dst.is_file() and digest(dst)==checksum:return checksum
    candidate=dst.with_suffix(dst.suffix+'.copying')
    shutil.copy2(src,candidate)
    assert digest(candidate)==checksum
    candidate.replace(dst)
    return checksum
def spec():
    current=read(SCOPE/'当前目标.json')
    current.update(state='active',updated='2026-12-15',
        visual_target='按同址实景照片与步行观察方向核对，追求普通观察者在近看和换视角时也难以识别建模痕迹。效果需经人眼判断，未做盲测的场景不得写成已通过盲测。',revision='R17.1',
        text='继续校区整体质量改进。视频、合成成片、全片输出暂停。',acceptance=['实景资料吻合度与时间范围','近看建筑识别细部','室内外通行、门洞和接地','硬铺、草土、水面、年岁及季节特征','同一场地不同视线、天气与昼夜表现','保存重开与交付恢复'])
    write(TAGS/'目标与边界.json',current)
if __name__=='__main__':spec()
