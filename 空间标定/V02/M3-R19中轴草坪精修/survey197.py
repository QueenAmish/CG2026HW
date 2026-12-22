import bpy,sys,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe19 import *
from context197 import *
from origin196 import camlog
assert sha(target196)==basehash==readback('总图独立回读')['sha']==readback('室内漫游核验')['sha']
s=openfile(target196);h=Surface(s);g=groups(s)
inv=[];put=[];pieces=[]
for ob in s.objects:
    if ob.type!='MESH' or ob.hide_render:continue
    b=bounds(ob);name=ob.name;c=key(ob)
    if any(w in name.lower()for w in ['垃圾','桶','指示','牌','单车','椅','树干','树木','长凳','管井','停车','路标','报栏','栏板','井盖','水栓','水龙头','骑行','车架','废物','树穴','自行车','火栓','配电箱','路灯','灯杆','bike','bench','trash','自行','旗杆','导向','座凳','排水','停放','路桩'])or ob.get('r194_role')=='trunk':
        inv.append((name,c,pid(ob),b,g.get(ob,'')))
    if pid(ob) in (81,89,91,124,80,115,4,288,129,139) and b[2]<24.6:
        n=pid(ob);p=xyz(ob)
        if not len(p):continue
        if n in frames:p=frames[n].inv(p)
        pieces.append([n,name,c,p.min(0),p.max(0),ob.get('role','')])
    if not len(ob.data.polygons)and len(ob.data.vertices)and '林木' in g.get(ob,''):
        p=xyz(ob);put.append(p)
dump(tmp197/'inventory.json',inv);dump(tmp197/'pieces.json',pieces)
if put:np.save(tmp197/'trees.npy',np.vstack(put))
t=[];index={}
for k,(part,(x1,y1,x2,y2))in sites.items():
    o,M=frame(k);step=.25 if not part else .16;z=[];a=[]
    for y in np.arange(y1,y2,step):
        for x in np.arange(x1,x2,step):
            u,v=np.array([x,y])@M+o
            ht,ty,title,_,slot=h.hit(u,v,27,8)
            tag=ty+'/'+title.split(' · ')[-1]+'/'+str(slot)
            if tag not in index:index[tag]=len(index)
            z.append([x,y,ht,index[tag]])
    np.save(tmp197/(k+'.npy'),np.array(z));note(k,len(z))
    t.append([k,part,len(z),sum(p[2]<0 for p in z)])
dump(tmp197/'legend.json',list(index))
orig=readback('总图独立回读')
for b in orig['bodies'].values():
    assert not b['indoor_ground_high'] and not b['missing_paths'] and not b['blockers']
assert len(routes())==29 and camlog(s)['unique']==96 and not orig['crossings'] and not any(q[2]for q in orig['walk'])
log197('原场地预审',dict(sha=basehash,areas=t,baseline=readback('交付统计'),traces=orig['walk'],unpacked=orig['unpacked'],trees=sum(len(a)for a in put),sites=sites))
note('done',len(inv))
