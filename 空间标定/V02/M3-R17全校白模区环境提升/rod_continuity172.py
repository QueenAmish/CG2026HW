"""Reconstruct right circular tubes from the actual saved centre lines.

Only unambiguous, same-identity bends with complete source topology are considered. The
original solids are retained in place and switched by a reversible GN selection on their parent.
Never paint over an open butt join or hide a gap by placing a ball at the junction.
"""
from rod_survey172 import *
from collections import defaultdict,Counter
import itertools,math
from math import sin,cos,pi,tan,sqrt,acos
from scipy.spatial import cKDTree
OUT=PLAN/'圆管实体与机械接口'
OUT.mkdir(exist_ok=True)
STAMP=PROBE/'线形修订总表.json'
def unit(a):return a/max(1.e-13,np.linalg.norm(a))
def rotate(a,axis,r):return cos(r)*a+sin(r)*np.cross(axis,a)+(1-cos(r))*np.dot(a,axis)*axis
def components(rods,links):
    nxt={};used=set()
    for a,b in links:
        assert a not in nxt and b not in nxt
        nxt[a]=b;nxt[b]=a
    for end in sorted(nxt):
        if end//2 in used:continue
        hd=end
        seen=set()
        while hd in nxt and hd not in seen:seen.add(hd);hd=nxt[hd]^1
        loop=hd in seen;seg=[];points=[]
        while hd//2 not in used:
            j=hd//2;k=hd%2
            used.add(j);seg.append(j);line=rods[j]['c']
            if not points:points.append(line[k])
            else:points[-1]=((np.asarray(points[-1])+line[k])*.5).tolist()
            points.append(line[k^1])
            ht=hd^1
            if ht not in nxt:break
            hd=nxt[ht]
        if loop:points=[((np.array(points[-1])+points[0])*.5).tolist(),*points[1:-1]]
        yield seg,np.asarray(points,'d'),loop
def transition(line,r,loop,fillet=1.83,steps=7,audio=False):
    """Tangent fillets with shared rings, mitred intersections only where a radius cannot fit."""
    assert len(line)>2
    count=len(line);poses=[];turns=[]
    if not loop:poses.append([line[0],unit(line[1]-line[0]),None])
    for j in (range(count)if loop else range(1,count-1)):
        a,p,b=line[j-1],line[j],line[(j+1)%count]
        u=unit(p-a);v=unit(b-p);ang=acos(np.clip(u@v,-1.,1.))
        bl=min(np.linalg.norm(p-a),np.linalg.norm(b-p))
        if ang<math.radians(.66):poses.append([p,unit(u+v),None]);turns.append(('straight',0.));continue
        if ang>math.radians(145):raise ValueError('hub')
        radius=min(max(1.28*r,fillet*r),.37*bl/tan(ang/2.))
        if audio:radius=min(max(4.9*r,.029),.368*bl/tan(ang*.5))
        if radius<r*1.16:
            # A cap terminates a run. No neighbouring bend requires space on its far side.
            max_a=(.89 if not loop and j==1 else .42)*np.linalg.norm(p-a)
            max_b=(.89 if not loop and j==count-2 else .42)*np.linalg.norm(b-p)
            if tan(ang/2.)*r>min(max_a,max_b):raise ValueError('short')
            poses.append([p,unit(u+v),(unit(v-u),1./cos(ang*.5))]);turns.append(('bisector',0.))
            continue
        tangent=tan(ang*.5)*radius
        y=unit(v-u*(u@v));c=p-u*tangent+radius*y
        n=max(3,math.ceil(ang/(pi/2)*steps))
        for theta in np.linspace(0.,ang,n+1):
            poses.append([c+radius*(u*sin(theta)-y*cos(theta)),u*cos(theta)+y*sin(theta),None])
        turns.append(('arc',float(radius)))
    if not loop:poses.append([line[-1],unit(line[-1]-line[-2]),None])
    return poses,turns
def frames(poses,loop):
    # Parallel-transport the profile without Frenet normal flips.
    tangent=np.array([p[1] for p in poses])
    ax=np.eye(3)[np.argmin(abs(tangent[0]))];x=unit(np.cross(ax,tangent[0]))
    xx=[x];prev=tangent[0]
    for t in tangent[1:]:
        c=prev@t
        if c<-0.905:raise ValueError('sweep foldback')
        x=x-(x@t)/(1.+c)*(prev+t);x=unit(x)
        xx.append(x);prev=t
    if loop:
        t=tangent[0];c=prev@t
        x=unit(x-(x@t)/(1.+c)*(prev+t));delta=math.atan2(np.cross(x,xx[0])@t,x@xx[0])
        if abs(delta)>1.e-6:xx=[rotate(x,t,delta*j/len(xx))for j,(x,t)in enumerate(zip(xx,tangent))]
    xx=np.array(xx);yy=np.cross(tangent,xx)
    return xx,yy,tangent
def arclength(poses):
    return np.r_[0.,np.linalg.norm(np.diff([p[0] for p in poses],axis=0),axis=1).cumsum()]
def sample(poses,lengths,d):
    j=min(len(poses)-2,max(0,np.searchsorted(lengths,d)-1))
    t=np.clip((d-lengths[j])/max(1.e-10,lengths[j+1]-lengths[j]),0.,1.)
    p,a,_=poses[j];q,b,_=poses[j+1];return [p*(1.-t)+q*t,unit(a*(1.-t)+b*t),None]
def wrought(line,r):
    # The two historic balustrades are regular samples of an ellipse in a vertical plane.
    # Recover the fundamental coefficients, verify shape/phase and sweep in tangent space.
    t=np.arange(len(line))*math.tau/len(line);centroid=line.mean(0);rel=line-centroid
    x=2*np.cos(t)@rel/len(line);y=2*np.sin(t)@rel/len(line)
    residual=np.linalg.norm(rel-np.outer(np.cos(t),x)-np.outer(np.sin(t),y),axis=1).max()
    if residual>.00012:return
    ab=np.linalg.svd(np.array([x,y]),compute_uv=False)
    if ab[1]*ab[1]/ab[0]<r*1.24:return
    n=10*len(t)
    poses=[[centroid+cos(a)*x+sin(a)*y,unit(-sin(a)*x+cos(a)*y),None]for a in np.arange(n)*math.tau/n]
    return poses,[('ellipse',float(residual))]
def microphone(line,radii,kind):
    # The last section is the sound head. Keep its end exactly where it was, blend both shoulders.
    line=line.copy()
    if line[0,2]>line[-1,2]:line=line[::-1].copy();radii=radii[::-1]
    pickup=min(.022,max(.0113,radii[-1]))
    neck=float(np.clip(min(radii)*.686,.0053,.00725))
    if len(line)==2:
        v=line[1]-line[0];q=line[0]+v*.42
        m=q.copy();m[:2]=line[0,:2]+.14*v[:2]
        line=np.array([line[0],m,line[1]-.18*v,line[1]])
        pickup=max(pickup,.0144)
    elif len(line)==3:
        # Short two-part microphones keep the measured pivot. No synthetic second hinge.
        pickup=min(.0155,pickup)
    stem=unit(line[1]-line[0]);original_count=len(line)
    # Signed top faces read back from each original desk console.
    offset={'000289':.008,'000067':.007,'000287':.001,'000050':0.}[kind]
    plate=line[0]+stem*(offset/stem[2])
    line[0]=plate-[0,0,.0048]
    if stem[2]<.99999:line=np.insert(line,1,plate+[0,0,.032],axis=0)
    controls,turns=transition(line,neck,False,steps=26,audio=True)
    length=arclength(controls);size=length[-1];head=max(.024,min(.078,size*.267,np.linalg.norm(line[-1]-line[-2])*(.56 if original_count==3 else .94)))
    start=size-head;foot=min(.035,size*.136)
    # The lower flex sleeve has continuous corrugation, a crimped ferrule and an inserted heel.
    profile=[(0,neck*1.83),(.00459,neck*1.83),(.0048,neck*2.31),(.0055,neck*2.48),(.0072,neck*2.48),(.00781,neck*2.4),(.0084,neck*2.04),(.0092,neck*2.04),(.0098,neck*2.11),(.0118,neck*2.11),(.0122,neck*1.73),(.0138,neck*1.71),(.0156,neck*1.43),(.0168,neck*1.51),(.018,neck*1.54),(.019,neck*1.38),(foot*.78,neck*1.22),(foot,neck)]
    dmax=min(.096,.455*size,start*.79)
    count=max(8,min(26,int((dmax-foot)/.0025)))
    for j in range(count):
        step=(dmax-foot)/count
        for t,amp in [(0.,1.),(.28,1.074),(.52,1.086),(.87,1.005)]:profile.append((foot+(j+t)*step,neck*amp))
    profile+=[(dmax,neck),(start-.010,neck),(start-.006,neck*1.055),(start,neck*1.20)]
    for t,r in [(.052,.662),(.078,.763),(.095,.78),(.112,.669),(.126,.66),(.147,.78),(.164,.837),(.183,.816),(.202,.80),(.221,.884),(.246,.99),(.34,1.),(.65,1.),(.77,.983),(.841,.952),(.883,.894),(.939,.766),(.978,.458),(1.,.096)]:
        profile.append((start+head*t,r*pickup))
    dd=sorted(profile)
    skel=sorted(set([float(d)for d in length]+[float(d)for d,r in dd]))
    keep=[skel[0]]
    for d in skel[1:]:
        if d-keep[-1]>.000105:keep.append(d)
    poses=[sample(controls,length,d)for d in keep];rads=np.interp(keep,*np.asarray(dd).T)
    return poses,rads,turns
def sweep(poses,radii,n,loop):
    xx,yy,ts=frames(poses,loop);c=np.array([p[0] for p in poses])
    angles=np.arange(n)*math.tau/n
    radial=xx[:,None,:]*np.cos(angles)[None,:,None]+yy[:,None,:]*np.sin(angles)[None,:,None]
    for j,(_,_,special)in enumerate(poses):
        if special:
            axis,factor=special
            radial[j]+=np.outer(radial[j]@axis,axis)*(factor-1.)
    v=radial*np.asarray(radii)[:,None,None]+c[:,None]
    steps=len(v)if loop else len(v)-1
    nxt=np.roll(v,-1,axis=0)[:steps]
    forward=ts[:steps]+np.roll(ts,-1,axis=0)[:steps]
    clear=np.einsum('ijk,ik->ij',nxt-v[:steps],forward*.5)
    if clear.min()<-.0000001:raise ValueError('inverted generator')
    start=np.arange(steps*n).reshape(-1,n);end=(start+n)%(len(v)*n)
    faces=np.stack([start,np.roll(start,-1,axis=1),np.roll(end,-1,axis=1),end],-1).reshape(-1,4)
    xyz=v.reshape(-1,3);smooth=np.ones(len(faces),'?')
    if not loop:
        first=start[0];last=end[-1]
        f=np.stack([np.full(n,len(xyz)),np.roll(first,-1),first,np.full(n,-1)],1)
        b=np.stack([np.full(n,len(xyz)+1),last,np.roll(last,-1),np.full(n,-1)],1)
        xyz=np.vstack([xyz,c[0],c[-1]]);faces=np.vstack([faces,f,b]);smooth=np.r_[smooth,np.zeros(2*n,'?')]
    # Independent combinatoric check for a closed two-sided manifold and consistent normals.
    corner=faces[faces>=0];starts=np.r_[0,(faces>=0).sum(1).cumsum()];to=np.roll(corner,-1);to[starts[1:]-1]=corner[starts[:-1]]
    pair=corner.astype('i8')*len(xyz)+to
    dual=to.astype('i8')*len(xyz)+corner
    assert np.array_equal(np.sort(pair),np.sort(dual)) and len(np.unique(pair))==len(pair)
    return xyz,faces,smooth,float(clear.min())
def chain_spec(key,data):
    rods=data['rods'];links=data['joins'];by=defaultdict(list);used=set()
    for j in links:
        a=rods[j['i']//2];b=rods[j['j']//2]
        if a['group']!=b['group']or not a['single']or not b['single']:continue
        if not a['closed']or not b['closed']:continue
        if j['score']in ('unresolved_mitre','butt') and j['category']=='rail' and a['material']==b['material']:
            if min(a['length'],b['length'])>min(a['r']+b['r'])*.88:by['rail'].append((j['i'],j['j']))
        elif j['score']=='unresolved_mitre'and key in ('000045','000053','000054','000055','000056','000057','000058')and j['angle']<=105.:
            if any(n in a['component'] for n in ('window.','OutdoorAC','Power','bracket','pipe.','railing.')):
                by['detail'].append((j['i'],j['j']))
        elif j['category']=='audio'and key in ('000067','000289')and j['gap']<.00024:by['audio'].append((j['i'],j['j']))
    for category,pairs in by.items():
        index=Counter(x for e in pairs for x in e)
        permitted=[(x,y)for x,y in pairs if index[x]==index[y]==1]
        for seg,line,loop in components(rods,permitted):
            if len(seg)<2 or (loop and len(seg)<3):continue
            if category=='audio'and len(seg)not in (2,3):continue
            if any(i in used for i in seg):continue
            used.update(seg);yield seg,line,loop,category
    if key=='000287':
        for j,r in enumerate(rods):
            if r['kind']=='audio'and 'gooseneck'in r['component']and .19<r['length']<.31:
                yield [j],np.asarray(r['c']),False,'audio'
    if key=='000050':
        eq=[(i,r)for i,r in enumerate(rods)if r['component']=='teaching.av']
        a=[(i,r)for i,r in eq if abs(r['length']-.089)<.0015];b=[(i,r)for i,r in eq if abs(r['length']-.2757)<.002];c=[(i,r)for i,r in eq if abs(r['length']-.0733)<.0005]
        if a and b and c:
            assert len(a)==len(b)==len(c)==1
            (ai,ar),(bi,br),(ci,cr)=a[0],b[0],c[0]
            assert np.linalg.norm(np.array(ar['c'][1])-br['c'][0])<.00015
            assert np.linalg.norm(np.array(br['c'][1])-cr['c'][0])<.002
            yield [ai,bi,ci],np.array([*ar['c'],br['c'][1],cr['c'][1]]),False,'audio'
def packets(k):
    d=survey(k);ref,raw=pull_input(k);rods=d['rods']
    assert d['hash']==ref['hash']
    blocks=defaultdict(lambda:dict(v=[],f=[],sm=[],slot=[],cut=[],pieces=[],indices=[],owners=[],count=0,total=0))
    lost=[];stats=Counter()
    for seg,line,loop,category in chain_spec(k,d):
        branch=[rods[j]for j in seg]
        x=branch[0];obj=ref['objects'][x['owner']]
        m=x['material'];q=ref['items'][x['group']]
        r=float(np.mean([min(b['r'])for b in branch]))
        if not loop and len(line)<2:continue
        if category!='audio'and max(abs(r-u)for b in branch for u in b['r'])>.00032:continue
        try:
            if category=='audio':
                poses,rads,turns=microphone(line,[min(b['r'])for b in branch],k);sides=24
            else:
                sides=max(16 if category=='rail'else 12,x['n'])
                shaped=wrought(line,r)if loop and k=='000288'and len(line)in (11,12)else None
                if shaped:poses,turns=shaped
                else:poses,turns=transition(line,r,loop,fillet=(1.225 if category=='rail'and r>.015 else 1.88),steps=14)
                rads=np.full(len(poses),r)
            v,f,sm,run=sweep(poses,rads,sides,loop)
        except ValueError as reason:
            lost.append(dict(component=x['component'],reason=str(reason),chain=seg));continue
        block=blocks[obj['name']]
        removed=np.concatenate([b['v']for b in branch])-q['vertex']+q['old_start']
        assert removed.min()>=0 and removed.max()<obj['q']
        block['cut'].extend(removed.tolist())
        e=block['count'];block['v'].append(v)
        block['f'].append(np.where(f<0,f,f+e));block['sm'].append(sm)
        slots=np.full(len(f),m,'i')
        if category=='audio':
            # Set the rubber, metal and grille ranges by length, also both end-caps.
            d=arclength(poses)
            ix=np.repeat(d[:-1],sides)
            stemslot={'000050':2,'000289':3,'000287':4,'000067':2}[k]
            headslot={'000050':0,'000289':4,'000287':9,'000067':3}[k]
            head_ix=max(0,len(poses)-20)
            slots[:-2*sides]=np.where((ix>=d[head_ix])|((ix>.019)&(ix<min(.094,.41*d[-1]))),headslot,stemslot)
            slots[-2*sides:-sides]=stemslot;slots[-sides:]=headslot
        
        block['slot'].append(slots)
        block['owners'].append(np.full(len(f),len(block['pieces']),'i'))
        block['pieces'].append(dict(raw_source=x['component'],case=category,original=seg,frames=len(poses),sides=sides,loop=loop,
                     origin=poses[0][0],finish=poses[-1][0],near=line[1],minimum_strip_m=run,
                     count=len(v),start=e,face=block['total'],nfaces=len(f),turns=turns,radius_m=r,first_normal=poses[0][1],last_normal=poses[-1][1]))
        block['count']+=len(v);block['total']+=len(f)
        stats[category]+=1;stats['turns']+=len(turns);stats['arcs']+=sum(t[0]=='arc'for t in turns);stats['source_segments']+=len(branch)
    if not blocks:return dict(key=k,stats=stats,lost=lost,targets=[])
    cache={};targets=[]
    for n,(name,b)in enumerate(blocks.items()):
        spec=next(o for o in ref['objects']if o['name']==name)
        assert len(b['cut'])==len(set(b['cut']))
        prefix='x%04d'%n
        for k1 in ['v','f','sm','slot','owners']:
            cache[prefix+k1]=np.concatenate(b[k1])
        cache[prefix+'cut']=np.array(b['cut'],'i')
        mat=np.asarray(spec['matrix']);xyz=cache[prefix+'v']
        local=(xyz-mat[:3,3])@np.linalg.inv(mat[:3,:3]).T
        cache[prefix+'local']=local.astype('f')
        targets.append(dict(name=name,spec=spec,range=prefix,cut=len(b['cut']),added=b['count'],faces=b['total'],items=b['pieces']))
    fn=OUT/(k+'.npz');np.savez_compressed(fn,**cache)
    detail=OUT/(k+'.json.gz');write(detail,dict(key=k,targets=targets,source=ref['hash'],file=fn.name,sha=digest(fn)))
    return dict(key=k,stats=stats,lost=lost,targets=[v['name']for v in targets],file=fn.name,source=ref['hash'],sha=digest(fn),record=digest(detail))
def main():
    rates=Counter();rows={};start=time.time()
    for root in sorted(RAD.glob('*/survey.json.gz')):
        k=root.parent.name
        i=packets(k)
        if i['targets']or i['lost']:
            rows[k]=i;rates.update(i['stats']);print(k,i['stats'],len(i['lost']),flush=True)
    stamp=dict(per_object=rows,totals=rates,method='只替换可由实面闭合圆截面和关联 ID 共同识别的折线件。保留上版及未判定构造。',review='待重开、截面与正反侧近景复核。')
    write(STAMP,stamp);print('tally',rates,len(rows),round(time.time()-start,1),flush=True)
if __name__=='__main__':main()
