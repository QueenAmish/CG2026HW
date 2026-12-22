from kit197 import *
from westwalk196 import split
# Boundary values in each facade's local frame. The planting mesh is separate from the soil mesh.
lots=[('501',1.38,3.446,7.99,9.706,5,5),('mt',-2.54,-.223,1.36,9.82,6,17),('mt',-5.61,-2.54,1.86,3.35,7,3)]
def field(s):
 out=[]
 for row in read(job/'field.json'):
    o=s.objects[row['name']];m=o.data;assert np.allclose(np.array(o.matrix_world),np.eye(4))
    for site,x1,x2,y1,y2,*_ in lots:
        x1-=.036;y1-=.036;x2+=.036;y2+=.036
        a,M=frame(site);v=xyz(o);v[:,:2]=(v[:,:2]-a)@M.T
        m.calc_loop_triangles();f=np.empty((len(m.loop_triangles),3),'i');p=np.empty(len(f),'i')
        m.loop_triangles.foreach_get('vertices',f.ravel());m.loop_triangles.foreach_get('polygon_index',p)
        q=v[f];k=np.flatnonzero((q[:,:,0].max(1)>x1)&(q[:,:,0].min(1)<x2)&(q[:,:,1].max(1)>y1)&(q[:,:,1].min(1)<y2))
        if not len(k):continue
        kill=np.unique(p[k]);bm=bmesh.new();bm.from_mesh(m);bm.faces.ensure_lookup_table()
        old={j:bm.faces[j]for j in kill}
        for i in np.flatnonzero(np.isin(p,kill)):
            rem=list(q[i]);keep=[]
            for axis,sign,z in [(0,1,x1),(0,-1,x2),(1,1,y1),(1,-1,y2)]:
                rem,l=split(rem,axis,sign,z)
                if len(l)>2:keep.append(l)
            for r in keep:
                pts=[]
                for u in r:
                    w=V((*(u[:2]@M+a),u[2]))
                    if not any((pt.co-w).length<.00003 for pt in pts):pts.append(bm.verts.new(w))
                if len(pts)>2:
                    face=bm.faces.new(pts);face.material_index=old[p[i]].material_index
                    for layer in bm.faces.layers.float.values():face[layer]=old[p[i]][layer]
        bmesh.ops.delete(bm,geom=list(old.values()),context='FACES');bm.normal_update();bm.to_mesh(m);bm.free();m.update()
        out.append((o.name,site,len(kill)))
 for ob in s.objects:
    if ob.type!='MESH'or ob.data.polygons or not len(ob.data.vertices):continue
    if not any(k in ob.data.attributes for k in ['plant_scale','ground_kind']):continue
    v=xyz(ob)[:,:2];mask=np.zeros(len(v),bool)
    for site,x1,x2,y1,y2,*_ in lots:
        a,M=frame(site);x,y=((v-a)@M.T).T;mask|=(x>x1-.079)&(x<x2+.079)&(y>y1-.079)&(y<y2+.079)
    if mask.any():
        if ob.data.users>1:ob.data=ob.data.copy()
        bm=bmesh.new();bm.from_mesh(ob.data);bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm,geom=[bm.verts[i]for i in np.flatnonzero(mask)],context='VERTS')
        bm.to_mesh(ob.data);bm.free();ob.data.update();out.append((ob.name,'scatter',int(mask.sum())))
 s.view_layers[0].update();return out
def paving(env):
 rng=random.Random(572);saved=[]
 for j,(k,x1,x2,y1,y2,n,m)in enumerate(lots):
    P=Kit(env,'G0'+str(j+1),'门侧停车面'if not j else '西墙停车带'if j==1 else '接路小径',k,x1,y1,0,'接地','MT-W1'if j else '501N')
    dx=(x2-x1)/n;dy=(y2-y1)/m
    def co(x,y):
        # Underlay from frozen soil, independent of any previously added tiles.
        w=P.at((x,y,0));ht=P.env.g.h.hit(w.x,w.y,27,10)[0]
        return V((x,y,ht-P.origin.z))
    tr=[]
    for u in range(n):
        for v in range(m):
            ring=[co(x*dx,y*dy)for x,y in [(u,v),(u+1,v),(u+1,v+1),(u,v+1)]]
            cen=sum(ring,V())/4
            P.loft([[z+V((0,0,h)) for z in ring]for h in (-.084,.012)],'地基')
            rim=[q.lerp(cen,.009)for q in ring];shade='花岗岩' if v in (0,m-1)and m>=5 else '砖'+str(rng.randint(1,4))
            P.loft([[z+V((0,0,h))for z in rim]for h in (.011,.021)],shade)
            tr.append(list(P.at(cen)))
    ob=P.end('随坡小板与灰缝',.0011,True);ob['walk_role']='support';P.finish()
    saved.append(dict(component=key(ob),points=tr))
 return saved
def street(env):
 # Sill-side plumbing in 501N, with two flanges and a fluted cap.
 P=Kit(env,'B03','砖墙边立管','501',-1.825,5.706,0,'沿街设施','501N')
 P.lathe((0,0,0),[(-.09,.087),(.076,.087),(.09,.056),(.51,.056),(.522,.087),(.545,.087),(.56,.049),(.708,.049),(.731,.048),(.754,.037),(.766,.018)],'旧红')
 for z in (.1,.42,.67):P.ring((0,0,z),.054,.008,'枣红')
 P.rod((-.14,0,.53),(.162,0,.53),.042,'旧红')
 for e in (-1,1):
    P.rod((.132*e,0,.53),(.16*e,0,.53),.058,'枣红');P.rod((.16*e,0,.53),(.18*e,0,.53),.047,'铝',8)
 P.rod((0,.012,.392),(0,-.351,.392),.016,'墨铁')
 P.test(0,0,0,'管根');P.finish()
 # Drain covers recessed into their metal rim, directly on the existing edge strip.
 for j,(x,y)in enumerate([(63.981,-63.68),(65.337,-56.81)]):
    P=Kit(env,'A1'+str(j),'侧沟铸铁箅','axis',x,y,-.189,'沿街设施','axisN')
    def plate(x,y,w,d,h,t):
        r=[(i,k,P.floor(i,k))for i,k in [(x-w,y-d),(x+w,y-d),(x+w,y+d),(x-w,y+d)]]
        P.loft([[(i,k,z+a)for i,k,z in r]for a in (-.035,h)],t)
    plate(0,0,.154,.304,.002,'墨铁')
    for e in (-1,1):
        plate(.143*e,0,.012,.307,.007,'钢蓝');plate(0,.296*e,.132,.011,.007,'钢蓝')
    for i in range(15):plate(0,(i-7)*.039,.133,.009,.0065,'铝')
    plate(0,0,.009,.291,.0068,'墨铁');P.test(0,0,.007,'框');P.finish()
def scatter(env):
 rng=random.Random(7759)
 for tag,k,x,y,ang,ref in [('A','axis',67.39,-62.31,-.184,'axisN'),('B','501',3.22,9,.015,'501N'),('M','mt',-1.51,4.03,0,'MT-W1'),('H','277',25.83,16.86,0,'277NW'),('G','305',-3.7,6.38,0,'305NW')]:
    P=Kit(env,'F'+tag,'树下落叶',k,x,y,ang,'沿街设施',ref)
    for _ in range(76):
        u=rng.gauss(0,.23);v=rng.gauss(0,1.18)
        if k=='277'and v<-.2:continue
        if k=='501'and (v<-.84 or v>1.32):continue
        if k=='axis'and u>.13:continue
        a=rng.random()*tau;l=rng.uniform(.037,.108);w=rng.uniform(.010,.019);t=rng.choice(['叶2','枯叶','革','落黄','深叶','叶2'])
        orig=P.floor(u,v);ps=[]
        for i in range(7):
            prev=ps;ps=[]
            for e in (-1,0,1):
                xx=u+cos(a)*l*(i/6-.5)-sin(a)*e*w*sin(.02+3.10*i/6);yy=v+sin(a)*l*(i/6-.5)+cos(a)*e*w*sin(.02+3.10*i/6)
                z=P.floor(xx,yy);z=min(orig+.018,max(orig-.018,z))+.0016+.0038*(e**2)+.0047*((i-3)/3)**2
                ps.append(P.poly((xx,yy,z)))
            if prev:P.bridge(ps,prev,t,True,False)
    P.finish()
