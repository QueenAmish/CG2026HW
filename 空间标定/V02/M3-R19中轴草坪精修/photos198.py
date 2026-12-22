import sys,bpy,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context198 import *
from shoot193 import trim
from shoot195 import setup
from base19 import note
def detail():
    q=views197()
    for k,name,z,eye,aim,mm,ev,ref in [
        ('T01','长凳 · 沿木条看纤维与接缝','04',(135.46,93.39,21.876),(135.225,92.444,21.459),46,2.31,'reading'),
        ('T02','501 · 窗下的砖皮与砂浆','07',world('501',(.52,7.37,16.786)),world('501',(2.51,5.36,16.82)),49,2.49,'501N'),
        ('T03','逸仙路 · 根颈与石缘','13',(66.44,-66.753,18.923),(68.563,-65.071,18.705),38,2.34,'axisN'),
        ('T04','马丁堂 · 车架、停车带与道边','05',world('mt',(-4.39,2.71,19.81)),world('mt',(-1.53,3.33,19.62)),40,2.28,'MT-W1'),
        ('T05','501 · 踏面与门前的旧石','07',world('501',(-1.17,10.27,16.514)),world('501',(.46,7.682,15.699)),37,2.25,'501N'),
        ('T06','门诊部 · 绿篷布和金属架','10',world('277',(22.632,16.293,21.194)),world('277',(24.46,14.964,21.62)),42,2.175,'277NW')]:
        q[k]=dict(id=k,name=name,zone=z,eye=eye,aim=aim,mm=mm,ev=ev,ref=ref)
    for code,src,zone in [('T07','31f','11'),('T08','31e','07'),('T09','31b','11')]:
        _,title,p,a,mm,_=load197('全部相机')[src]
        q[code]=dict(id=code,name=title,eye=p,aim=a,mm=mm,ev=1.515,zone=zone,ref='room')
    q['T10']=dict(id='T10',name='501 · 北面山花与瓦垄',eye=world('501',(-8.16,16.4,29.21)),aim=world('501',(.18,3.82,26.96)),mm=46,ev=1.06,zone='07',ref='501N')
    return q
def shoot(s,tag,w,n,keys,sig):
    qs=detail();rows=[qs[k]for k in keys]
    out=I8/tag if tag in ('对照','定稿') else T8/tag
    out.mkdir(parents=True,exist_ok=True)
    trim(s,set(r['zone']for r in rows),[[r[k]for k in ('id','name','eye','aim','mm')]+['eye']for r in rows])
    cam=setup(s,w,n);s.render.resolution_y=round(w*2/3)
    for r in rows:
        point(cam,r);s.view_settings.exposure=r['ev'];s.view_layers[0].update()
        f=out/(r['id']+'.png');s.render.filepath=str(f);note(tag,r['id'])
        bpy.ops.render.render(write_still=True)
        dump(f.with_suffix('.json'),dict(r,stage=tag,width=w,samples=n,sha=sig,hash=sha(f),matrix=np.array(cam.matrix_world)))
if __name__=='__main__':
    tag,w,n,*keys=sys.argv[sys.argv.index('--')+1:]
    src=target197 if tag=='prior'else M8;sig=sha(src)
    if tag=='prior':assert sig==s197
    shoot(openfile(src),'对照' if tag=='prior'else '定稿',int(w),int(n),keys,sig)
