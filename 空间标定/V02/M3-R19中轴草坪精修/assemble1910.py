import sys,bpy,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context1910 import *
import crown1910,under1910
from base19 import note,save
def run():
 args=sys.argv[sys.argv.index('--')+1:]
 assert sha(M9)==get10('原场地预审')['base']==s199
 s=openfile(M9)
 g=bpy.data.collections.new('R19.10 · 林下与附生枝叶');s.collection.children.link(g)
 crown1910.palms(s,g);crown1910.canopy(s,g)
 h=under1910.grow(s,g)
 if not args or args[0]!='greens':
    import street1910
    street1910.run(s,h)
 s.view_layers[0].update()
 if args:
    from photograph1910 import render10
    render10(s,args[1],args[4:],int(args[2]),int(args[3]),'trial');return
 s['source199']=s199;s['R19_stage']='R19.10 · 庭院与林荫校道';s.name='康乐园中轴 · R19.10';s['r193_review']='R19.10 · 108 个固定机位'
 for k in ['去中轴漫游.cmd','校园与入楼巡览.py','全区取景.py','漫游路线.csv','物件位置.csv','材质目录.csv']:
    if k.endswith('.csv'):shutil.copyfile(R9/k,R10/k);continue
    data=(R9/k).read_text('utf8').replace(M9.name,M10.name).replace('R19.9','R19.10')
    if k.endswith('.py'):
        compile(data,k,'exec');t=bpy.data.texts.get(k)or bpy.data.texts.new(k);t.clear();t.write(data)
    (R10/k).write_text(data,'utf8')
 # Preserve packed bytes, without the original absolute source directories.
 assert not bpy.data.libraries
 for i,img in enumerate(sorted(bpy.data.images,key=lambda t:t.name)):
    if img.source!='FILE':continue
    assert img.packed_file
    path='//packed/'+str(i).zfill(3)+'_'+Path(img.filepath).name
    img.filepath_raw=path
    for p in img.packed_files:
        if not p.is_property_readonly('filepath'):p.filepath=path
 s.render.filepath='//renders/'
 for t in bpy.data.texts:
    if t.filepath:t.filepath=''
 save(T10/'scene.blend')
if __name__=='__main__':run()
