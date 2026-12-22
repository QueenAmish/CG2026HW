from grass21 import *
BASE22=BASE21.parent/'M3-R18.4球场与林荫校道'
WD=BASE22/'工作'
OUT=BASE22/'交付'
VIEWS=OUT/'检查图/近景'
NOTES=OUT/'复核/近景'
HOST=OUT/'南校园_球场与林荫校道R18.4.blend'
for p in [WD,OUT,VIEWS,NOTES]:p.mkdir(parents=True,exist_ok=True)
def target(path):return HOST if path==SCENE else OUT/path.relative_to(DIST)
def save(p):
 import bpy
 assert p.resolve().is_relative_to(BASE22)
 bpy.context.preferences.filepaths.save_version=0
 assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True,relative_remap=False)
def stage():
 for p in (DIST/'装配',DIST/'公共设施'):
    for x in p.rglob('*'):
        if x.is_file():
            y=target(x)
            if y.exists():continue
            y.parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(x,y)
 for i in range(9):
    if not (QC21/f'装配{i}.json').exists():continue
    p=dest(i);q=target(p);q.parent.mkdir(exist_ok=True,parents=True)
    if not q.exists():shutil.copyfile(p,q)
if __name__=='__main__':stage()
