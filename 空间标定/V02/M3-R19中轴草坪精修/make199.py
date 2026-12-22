from pathlib import Path
import sys,bpy,shutil
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context199 import *
import habitat199
from base19 import note,save
def run():
 args=sys.argv[sys.argv.index('--')+1:]
 assert sha(M8)==s198==check9('原位预审')['base']
 s=openfile(M8);note('opened baseline')
 habitat199.install(s);note('connected masks')
 if not args or args[0]!='base':
    from herb199 import populate
    populate(s);note('planted')
 if args:
    from shoot199 import capture
    capture(s,args[1],int(args[2]),int(args[3]),args[4:],'pilot')
    return
 s['source198']=s198;s['R19_stage']='R19.9 · 林下生境、散水与墙脚';s.name='康乐园中轴 · R19.9';s['r193_review']='R19.9 · 108 个固定机位'
 for k in ['去中轴漫游.cmd','校园与入楼巡览.py','全区取景.py','漫游路线.csv','物件位置.csv','材质目录.csv']:
    if k.endswith('.csv'):shutil.copyfile(R8/k,R9/k);continue
    src=(R8/k).read_text('utf8').replace(M8.name,M9.name).replace('R19.8','R19.9')
    if k.endswith('.py'):
        compile(src,k,'exec');txt=bpy.data.texts.get(k)or bpy.data.texts.new(k);txt.clear();txt.write(src)
    (R9/k).write_text(src,'utf8')
 assert not bpy.data.libraries
 save(M9);note('final',sha(M9))
if __name__=='__main__':run()
