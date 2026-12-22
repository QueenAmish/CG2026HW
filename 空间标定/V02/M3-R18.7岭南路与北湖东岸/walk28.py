"""Update the campus inspection panel with measured portal paths and controls."""
from sites28 import *
import itertools
def route(code,label,keys):
 f=next(SCHOOLS.glob('批次*/'+code+'_*'))
 d=read(f/'model.json');bank={r['id']:r for r in d['paths']};points=[]
 for k in keys:
    a=bank[k]['points']
    if points:
        assert np.linalg.norm(np.array(points[-1])-a[0])<.005
        a=a[1:]
    points.extend(a)
 p=np.asarray(points,float)
 keep=np.r_[True,np.linalg.norm(np.diff(p,axis=0),axis=1)>1.e-5];p=p[keep]
 t=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
 return dict(title=label,pts=p.round(6).tolist(),cum=t.round(7).tolist(),step=0,way=code,route_keys=keys,inside=True)
def run():
 current=[dict(x)for x in paths]
 # Adaptive roads are regenerated whenever floor corrections affect the current public route.
 zrev=SR/'沿途复位.json'
 if zrev.exists():
    for row in read(zrev):
        q=current[row['route']]['pts'][row['idx']]
        assert abs(q[0]-row['x'])<.001 and abs(q[1]-row['y'])<.001 and abs(q[2]-row['old'])<.002
        q[2]=row['z']
 for code,label,keys in [
    ('000133','园东路 · 顺客隆前坪与卖场',['yuandong_to_supermarket_L1']),
    ('000133','松园路 · 校园快递站',['songyuan_to_post_B1']),
    ('000133','351 · 南门到宿舍门厅',['songyuan_to_residence_L1']),
    ('000275','园东商街 · 上楼到北廊',['street_to_L2_gallery','gallery_to_L2-01']),
    ('000275','园东商街 · 上楼到南廊',['street_to_L2_gallery','gallery_to_L2-08']),
    ('000103','英东南 · 拖曳水池长廊',['east-campus-road-north-deck-control']),
    ('000103','英东南 · 浅水工作台',['east-campus-road-to-shallow-working-platform']),
    ('000286','北湖东岸 · 林护堂湖侧门',['linhu.lake.approach']),
    ('000286','北湖庭院 · 池边石阶',['mba.pool.approach']),
    ('000005','史达理堂 · 东门长廊',['east.door']),
    ('000005','史达理堂 · 北门厅',['northern.landing']),
    ('000014','十友堂 · 北门校道',['road.N']),
    ('000014','十友堂 · 东梯',['road.E'])]:
    current.append(route(code,label,keys))
 newpack=base64.b85encode(zlib.compress(json.dumps(current,ensure_ascii=False,separators=(',',':')).encode('utf8'),8)).decode('ascii')
 s=l.replace('R18.6','R18.9')
 s=s.replace(re.search(r'^PACK=(.*)$',s,flags=re.M).group(0),'PACK='+repr(newpack))
 a=s.index('ITEMS=[');b=s.index('ID=',a)
 s=s[:a]+"""def distance_of(q):
    return q['cum'][-1] if 'cum'in q else (len(q['pts'])-1)*.5
def along(q,m):
    c=q.get('cum')
    if not c:return at(q['pts'],m*2.)
    if m<=0:return Vector(q['pts'][0])
    if m>=c[-1]:return Vector(q['pts'][-1])
    i=bisect.bisect_right(c,m)-1
    return at(q['pts'],i+(m-c[i])/(c[i+1]-c[i]))
ITEMS=[(str(i),r['title']+'   '+str(round(distance_of(r)))+' m','')for i,r in enumerate(ROADS)]
"""+s[b:]
 a=s.index("    q=route['pts'];j=");b=s.index('def tmp(',a)
 s=s[:a]+"""    t=max(0.,min(m,distance_of(route)))
    reach=(4.4 if route.get('inside')else 9.4) if fly else (.79 if route.get('inside')else 3.2)
    ahead=along(route,t+reach);behind=along(route,t-reach)
    v=ahead-behind
    if v.xy.length<.042:v=along(route,t+.32)-along(route,t-.32)
    if reverse:v=-v
    forward=math.atan2(v.y,v.x)+turn
    # Stair rises should not force the observer to look into the ceiling.
    pitch=max(-.18,min(.18,math.atan2(v.z,max(.01,v.xy.length))*.52))-.037
    theta=max(-1.504,min((-math.radians(40) if fly else pitch)+tilt,1.45))
    p=along(route,t);p.z+=above if fly else eye
    d=Vector((math.cos(forward)*math.cos(theta),math.sin(forward)*math.cos(theta),math.sin(theta)))
    return p,d
"""+s[b:]
 s=s.replace("length=(len(route['pts'])-1)*.5","length=distance_of(route)")
 s=s.replace("self.metres*(-1 if p.reverse else 1)*200./(len(q['pts'])-1)","self.metres*(-1 if p.reverse else 1)*100./distance_of(q)")
 s=s.replace("prop.reverse=False\n    refresh", "prop.reverse=False\n    if ROADS[int(prop.route)].get('inside'):prop.mode='FOOT'\n    refresh")
 s=s.replace("p=ctx.window_manager.sysu186;box=self.layout.column(align=True)","p=ctx.window_manager.sysu186;box=self.layout.column(align=True)\n        r=ROADS[int(p.route)]\n        box.label(text='校道与楼内实走' if r.get('inside') else '校道与低空视角',icon='VIEW_CAMERA')")
 s=s.replace("        box.separator();box.prop(p,'along',slider=True)","""        box.separator();box.prop(p,'along',slider=True)
        box.label(text=f'{distance_of(r)*p.along/100:.1f}  /  {distance_of(r):.1f} m')
        if r.get('inside') and not any(c.name=='R172_In_'+r['way']for c in ctx.scene.collection.children_recursive):
            box.label(text='此分区可能未启用室内，请打开总图',icon='INFO')""")
 s=s.replace("steps=[-10,-1,1,10]if p.mode=='FOOT'else [-40,-5,5,40]","steps=([-2,-.25,.25,2]if r.get('inside') else [-10,-1,1,10])if p.mode=='FOOT'else [-40,-5,5,40]")
 s=s.replace("('%+d'%d)","('%+g'%d)")
 s=s.replace("        box.separator();box.operator('view3d.sysu186_reset'", """        box.separator()
        for prop,name in [('照明 · 00 时段','时段  日／昏／夜'),('照明 · 351 商服','园东商服'),('照明 · 219 工作灯','水池工作灯'),('照明 · 网球场','网球场'),('照明 · 松涛南门','松涛园南门')]:
            if prop in ctx.scene:box.prop(ctx.scene,'["'+prop+'"]',text=name,slider=True)
        box.separator();box.operator('view3d.sysu186_reset'""")
 t=RELEASE/'校园巡览.py';assert not t.exists()or t.stat().st_nlink==1
 compile(s,str(t),'exec');t.write_text(s,'utf8')
 notes=[]
 for i,q in enumerate(current):
    length=q['cum'][-1]if 'cum'in q else (len(q['pts'])-1)*.5
    notes.append(dict(id=i,title=q['title'],metres=length,points=len(q['pts']),source=q.get('way'),type='进楼'if q.get('inside')else '校道'))
 write(TALK/'巡览路线.json',notes)
 print(len(current),sum(r['metres']for r in notes),flush=True)
 for f in ['去校园漫游.cmd','林下视点.py','归档核验.py']:
    src=PREV/f;dst=RELEASE/f;assert not dst.exists()or dst.stat().st_nlink==1
    dst.write_text(src.read_text('utf8').replace(SOURCES[0].name,MASTER.name),'utf8')
if __name__=='__main__':run()
