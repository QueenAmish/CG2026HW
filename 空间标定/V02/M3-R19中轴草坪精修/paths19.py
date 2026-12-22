import sys,ast,zlib,base64,math,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe19 import *
def interp(x,step=.135):
 a=np.array(x,float)[:,:2];delta=np.diff(a,axis=0)
 r=np.r_[0.,np.linalg.norm(delta,axis=1).cumsum()]
 st=np.linspace(0,r[-1],int(math.ceil(r[-1]/step))+1)
 return np.array([np.interp(st,r,z)for z in a.T]).T
def fillet(p,q,r,width=2):
 u=(p-q)/np.linalg.norm(p-q);v=(r-q)/np.linalg.norm(r-q)
 return [q+u*width*(1-t)**2+v*width*t*t for t in np.linspace(0,1,25)]
def tracks():
 old=read(TMP/'routes.json')
 def route(k):return np.array(old[k-1]['pts'])[:,:2]
 west=route(3)[::-1];east=route(4)
 mid=read('evidence.json')['links'][0]
 a=np.array(mid['start']);b=np.array(mid['end'])
 # Build a continuous physical itinerary using actual ground stations and rounded junctions.
 joint=pxy(0,21.05)
 c=route(6)
 i,j=unravel=np.unravel_index(np.argmin(np.linalg.norm(west[:350,None,:]-c[None,:,:],axis=2)),(350,len(c)))
 v=west[i];heading=west[i]-west[i-1];e=c[j+1]-c[j]
 k=np.argmin(np.linalg.norm(c-joint,axis=1));j0=np.argmin(np.linalg.norm(west-a,axis=1))
 front=np.array([29.3,-122.45])
 start=[front,*fillet(front,west[7],west[16],2.6)]
 park=[*start,*west[13:i-6],*fillet(west[i-8],v,c[j+8],3.05),*c[j+7:k-6],*fillet(c[k-9],joint,joint+N*5,3.1),P+N*26.6]
 hall=[*start,*west[13:j0-5],*fillet(west[j0-6],a,b,2.66),*route(33)]
 return [
    ('铜像北侧石径 · 穿惺亭至北阶',interp([S+3.25*N,P+N*26.6],.075),.47,False),
    ('怀士堂前坪 · 逸仙西路至惺亭',interp(park),.46,False),
    ('怀士堂前坪 · 史达理堂东阶与长廊',interp(hall),.44,True),
    ('红楼与东侧林荫道',interp(east[east[:,1]<111]),.53,False),
    ('铜像西阶至逸仙路',interp([S-6.95*E,S-21.6*E]),.40,False)]
def survey(s):
 surf=Surface(s);result=[];data={}
 for name,path,width,inside in tracks():
    cur={};norm=np.gradient(path,axis=0);norm/=np.linalg.norm(norm,axis=1)[:,None]
    norm=np.c_[norm[:,1],-norm[:,0]]
    for d in [0.,width,-width]:
        trace=[];last=18.
        for i,(x,y) in enumerate(path+d*norm):
            hit=surf.hit(x,y,top=last+1.55)
            z,k,o,idx,mi=hit
            if k!='missing':last=z
            trace.append([float(x),float(y),z,k,o])
        t=np.array([r[:3]for r in trace]);j=abs(np.diff(t[:,2]))
        cur[str(d)]=dict(samples=len(t),missing=sum(r[3]=='missing'for r in trace),soil=sum(r[3]=='soil'for r in trace),peak=j.max(),worst=trace[int(j.argmax())],trace=trace)
        if d==0:
            row=t;cum=np.r_[0.,np.linalg.norm(np.diff(t,axis=0),axis=1).cumsum()]
    result.append(dict(title=name,pts=row.round(5).tolist(),cum=cum.round(6).tolist(),step=.1,inside=inside,way='000005' if inside else 'axis'))
    data[name]=cur
    note(name,[(v['missing'],v['soil'],round(float(v['peak']),3))for v in cur.values()])
 dump(TMP/'route-probe.json',data)
 dump(TMP/'tour.json',result)
def deliver(s):
 data=read(TMP/'tour.json')
 code=(R/'校园巡览.py').read_text('utf8')
 pack=base64.b85encode(zlib.compress(json.dumps(data,ensure_ascii=False,separators=(',',':')).encode(),9)).decode()
 code=code.replace(next(l for l in code.splitlines()if l.startswith('PACK=')),'PACK='+repr(pack))
 code=code.replace('SYSU186','SYSU190').replace('sysu186','sysu190').replace('sysu_r186','sysu_r190').replace('r186_edition','r190_edition').replace('R18.6','R19').replace('南校园 · 沿路巡览','中央草坪 · 实走与俯览')
 code=code.replace("if r.get('inside') and not any(c.name=='R172_In_'+r['way']for c in ctx.scene.collection.children_recursive):","if r.get('inside') and not any(c.name.startswith('P000005') for c in ctx.scene.collection.children_recursive):")
 code=code.replace("if prop in ctx.scene:box.prop", "if prop in ('照明 · 00 时段','照明 · 园路与校道') and prop in ctx.scene:box.prop")
 code=code.replace('def leave(scene):',"""def backdrop(scene,mode):
    for c in scene.collection.children:
        if not c.get('r19_borrow'):continue
        if mode is None:
            c.hide_viewport=bool(scene.get('r190_prev_v',True))
            c.hide_render=bool(scene.get('r190_prev_r',True))
        else:
            if not tmp(scene):
                scene['r190_prev_v']=c.hide_viewport
                scene['r190_prev_r']=c.hide_render
            if c.hide_viewport==mode:c.hide_viewport=not mode
            if c.hide_render==mode:c.hide_render=not mode
def leave(scene):
    if tmp(scene):backdrop(scene,None)""")
 code=code.replace('    o=camera(scene);','    backdrop(scene,prop.mode=="FOOT")\n    o=camera(scene);')
 code=code.replace("if prop in ctx.scene:box.prop","if prop in ctx.scene:box.prop")
 compile(code,'中央草坪巡览.py','exec')
 (OUT/'中央草坪巡览.py').write_text(code,'utf8')
 t=bpy.data.texts.new('中央草坪巡览.py');t.write(code)
 s['r190_edition']='R19'
 with (OUT/'漫游路线.csv').open('w',encoding='utf-8-sig',newline='')as f:
    w=csv.writer(f);w.writerow(['路线','三维折线长 m','落地点数'])
    for r in data:w.writerow([r['title'],round(r['cum'][-1],2),len(r['pts'])])
 (OUT/'去中轴漫游.cmd').write_text((R/'去校园漫游.cmd').read_text('utf8').replace('南校园_生活区与英东R18.9.blend',final.name).replace('校园巡览.py','中央草坪巡览.py'),'utf8')
if __name__=='__main__':survey(openfile(TMP/'白模修正.blend'))
