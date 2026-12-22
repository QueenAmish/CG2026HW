from pathlib import Path
import sys,bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit197 import *
from ground197 import field,paving,street,scatter
from vehicles197 import vehicles
from base19 import note,openfile,save
import shutil
class World:
 def __init__(self,s):
    self.s=s;self.g=Ground(s);self.groups={};self.items=[]
    self.top=bpy.data.collections.new('R19.7 · 校园日常');s.collection.children.link(self.top)
    for k in ('停车','接地','沿街设施','临时服务棚','阅读与雨具','庭园管护'):
        a=bpy.data.collections.new('日常 · '+k);self.top.children.link(a);self.groups[k]=a
 def finish(self):
    s=self.s;s.view_layers[0].update()
    names=readback('全部相机');cs=next(c for c in s.collection.children_recursive if any(ob.get('r193_shot')for ob in c.objects))
    for k,r in views197().items():
        cam=bpy.data.cameras.new('日常 · '+k);o=bpy.data.objects.new(k+' · '+r['name'],cam);cs.objects.link(o);point(o,r);o['r193_shot']=k;o['r197_ev']=r['ev']
        names[k]=[k,r['name'],r['eye'],r['aim'],r['mm'],'eye']
    assert len(names)==108
    cs.name='核对 · 14区 108机位';s['r193_review']='R19.7 · 108 个固定机位';s.name='康乐园中轴 · R19.7';s['source196']=basehash;s['R19_stage']='R19.7 · 校园日常'
    for fn in ['全区取景.py','校园与入楼巡览.py','去中轴漫游.cmd','漫游路线.csv']:
        if fn.endswith('.csv'):shutil.copyfile(root196/fn,root197/fn);continue
        src=(root196/fn).read_text('utf8').replace(target196.name,target197.name).replace('独立场景 R19.3','独立场景 R19.7').replace('中轴 R19.6','中轴 R19.7')
        if fn=='全区取景.py':
            src=src.replace(' s.camera=cam\n',' if "r197_ev0" not in s:s["r197_ev0"]=s.view_settings.exposure\n s.view_settings.exposure=cam.get("r197_ev",s["r197_ev0"])\n s.camera=cam\n').replace('    if prefix in s:\n','    if "r197_ev0" in s:\n        s.view_settings.exposure=s["r197_ev0"];del s["r197_ev0"]\n    if prefix in s:\n')
        if fn.endswith('.py'):
            compile(src,fn,'exec');t=bpy.data.texts.get(fn)or bpy.data.texts.new(fn);t.clear();t.write(src)
        (root197/fn).write_text(src,'utf8')
    log197('全部相机',names)
    log197('物件台账',self.items)
    log197('生活机位',views197())
    for font in fontbank.values():
        if not font.users:bpy.data.fonts.remove(font)
    s.view_layers[0].update()
def run():
 opts=sys.argv[sys.argv.index('--')+1:];pilot='pilot'in opts
 assert sha(target196)==basehash==read(root197/'evidence.json')['source']
 s=openfile(target196);note('grass cuts');L=field(s)
 env=World(s);pads=paving(env);note('pads',len(pads),len(L));street(env)
 vehicles(env);note('transport',len(env.items))
 if not pilot:
    from daily197 import service,signs,garden
    from study197 import study
    signs(env);service(env);study(env);garden(env);note('daily',len(env.items))
 scatter(env);env.finish()
 log197('铺面落点',dict(pads=pads,trim=L))
 it={k for r in env.items for k in r['components']};assert len(it)==len(env.top.all_objects)
 note('built',len(it))
 if 'preview'in opts:
    import photos197
    photos197.openfile=lambda p:s
    sys.argv=['photos197','--','pilot'if pilot else 'trial','655','4',*opts[opts.index('preview')+1:]]
    photos197.target197=target196
    photos197.run()
 else:
    assert not pilot
    save(target197);note('final',sha(target197))
if __name__=='__main__':run()
