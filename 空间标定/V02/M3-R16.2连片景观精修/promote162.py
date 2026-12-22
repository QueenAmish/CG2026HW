"""Preserve prior checkpoints and publish the separately measured curb rework locally."""
from project162 import *
from shutil import copyfile
def promote():
    rec=read(CHECK/"完整母版.json");fix=read(CHECK/"压边修订.json");f=WORK/"压边修订.blend"
    if digest(OUT)==fix['sha']==rec['sha']:return
    assert digest(OUT)==rec['sha']==fix['prior'] and digest(f)==fix['sha']
    backup=WORK/"初封母版.blend"
    assert not backup.exists() or digest(backup)==rec['sha']
    if not backup.exists():copyfile(OUT,backup)
    assert digest(backup)==rec['sha']
    write(CHECK/'初封母版.json',rec)
    for k in ('主审回读','路线与细件'):
        if (CHECK/(k+'.json')).is_file():copyfile(CHECK/(k+'.json'),CHECK/("初封"+k+".json"))
    rec.update({k:fix[k] for k in ('objects','packed','sha','bytes')})
    rec.update(earlier_master=fix['prior'],blind_rework=digest(CHECK/"压边修订.json"),file=OUT.name)
    copyfile(f,OUT);assert digest(OUT)==rec['sha']
    write(CHECK/"完整母版.json",rec)
    print('verified',rec['sha'],rec['objects'])
if __name__=="__main__":promote()
