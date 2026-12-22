import sys,bpy,numpy as np,math,random,bmesh
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from touch193 import *
from shoot191 import Geometry,Bark,leafmat,UP,flat,tau,pi,leaflet
from trees191 import shape_tree
from refine192 import isolate_wood,material
from avenue192 import bankof
def tag(o,zone,k,desc,ref):
 o['component_id']='R193/GARDEN/'+str(zone)+'/'+str(k)
 o['entity_id']='SYSU-AXIS-GARDEN';o['part_id']='R193-PLANT-'+str(zone);o['geometry_revision']='R19.3'
 o['source']=ref;o['r193_role']=desc;o['evidence']='inferred'
def plant(s,col,arr):
    mat=read(TMP/'field.json')
    patches=collections.defaultdict(list)
    for zone,p,i,scale,ang,var,kind in arr:patches[(zone,i)].append([p,scale,ang,var])
    for (zone,i),lst in patches.items():
        provider=s.objects[mat[i]['name']]
        tree=provider.modifiers[-1].node_group
        name='分区 '+zone+' · '+('上层林冠'if i<31 else '林下叶组')+' '+str(i)
        obj=make(col,zone+'/grove/'+str(i),name,[r[0]for r in lst],[],[])
        tag(obj,zone,'grove'+str(i),'anchor','R17 / local CHM neighborhood, ground, existing crowns and site photos')
        m=obj.data
        for label,ty,dat in [('plant_scale','FLOAT_VECTOR',[r[1]for r in lst]),('plant_rotation','FLOAT_VECTOR',[(0,0,r[2])for r in lst]),('plant_lod_bias','FLOAT',np.cos(np.arange(len(lst))*.173)*1.84),('plant_variant','INT',[r[3]for r in lst])]:
            attr=m.attributes.new(label,ty,'POINT')
            attr.data.foreach_set('vector'if ty=='FLOAT_VECTOR'else'value',np.array(dat,'i'if ty=='INT'else'f').ravel())
        obj.modifiers.new('逐株旋向与细节','NODES').node_group=tree;m.update()
    note('native',len(patches),len(arr))
def frond(g,path,widths,normal,slot,crease=.22):
    rows=[]
    for j,(pt,w) in enumerate(zip(path,widths)):
        axis=(path[min(j+1,len(path)-1)]-path[max(0,j-1)]).normalized()
        n=axis.cross(normal).normalized()
        row=[g.vertex(pt-normal*w*.5),g.vertex(pt+n*(w*crease)),g.vertex(pt+normal*w*.5)]
        rows.append(row)
    for a,b in zip(rows,rows[1:]):
        g.face((a[0],b[0],b[1],a[1]),slot)
        g.face((a[1],b[1],b[2],a[2]),slot)
def palm(s,col,placements):
    tones=[(.037,.112,.039),(.088,.198,.046),(.129,.232,.075),(.19,.265,.092),(.224,.172,.067),(.119,.084,.038)]
    mats=[leafmat('棕榈叶 · '+str(i),rgb)for i,rgb in enumerate(tones)]
    trunk=[bpy.data.materials['R17 · CC0 扫描树皮 · pale'],bpy.data.materials['R17 · CC0 扫描树皮 · rough']]
    green=leafmat('掌状叶柄',(.132,.185,.049));trunk.append(green)
    for j,(zone,p,H,form,dx,dy)in enumerate(placements):
        rng=random.Random(1930137+j*29);U=rng.uniform
        o=Vector(p);a=Vector((dx,dy,0));g=Geometry();b=Bark()
        fan=form=='fan'
        radius=(.115 if fan else .205)*U(.90,1.13)
        def at(t):return o+UP*H*t+a*(t+.095*math.sin(t*pi))+flat(.55*j)*(.088*math.sin(t*pi))
        levels=[-.014,0,.021,.056,.122,.20,.32,.46,.62,.74,.82,.89,.948,.966,1.]
        b.bough([at(t)for t in levels],radius,radius*.775,14,rng,0,1.36,.036)
        for i,t in enumerate(np.arange(.031,.93,.123/H if fan else .187/H)):
            r=radius*(1.-.20*t+.34*math.exp(-7.5*t))
            b.bough([at(t),at(t+.011/H)],r*.999,r*.978,12,rng,1,1.02,.027)
        if not fan:b.bough([at(.892),at(.949),at(1.005)],radius*.974,radius*.764,15,rng,2,1.04,.03)
        phase=U(0,tau)
        if fan:
            # Folded crown of fan palms at the 309 forecourt. The lowest fronds retain drooping dead points.
            for i in range(42):
                f=i/41.;az=phase+i*2.39996+U(-.16,.16);side=flat(az+pi/2);u=flat(az)
                tip=at(.898+.102*f);angle=-1.08+f*2.29+U(-.16,.12)
                axis=u*math.cos(angle)+UP*math.sin(angle)
                handle=tip+axis*U(.77,1.3);bend=UP*(.125+.11*f)
                b.bough([tip,(tip+handle)*.5+bend,handle],.028,.012,6,rng,1 if i<6 else 2)
                w=U(.87,1.27);count=rng.randint(21,28)
                for v in range(count):
                    theta=(v/(count-1)-.5)*2.23
                    d=axis*math.cos(theta)+side*math.sin(theta)
                    across=side*math.cos(theta)-axis*math.sin(theta)
                    L=w*U(.85,1.12);sag=(1.1-f*.59)*U(.42,.96)
                    path=[handle+d*(L*t)+UP*((.042 if v%2 else 0.)*math.sin(t*pi)-sag*t**3)for t in [0.,.34,.64,.85,1.]]
                    mat=rng.choice([4,5])if i<6 else rng.choice([0,0,1,1,1,2,3])
                    frond(g,path,[.002,L*.043,L*.071,L*.062,.003],across,mat,.19)
        else:
            # Distinct arching pinnate form along the library steps and behind 492.
            for i in range(18):
                f=i/17;az=phase+i*2.399963+U(-.18,.18);side=flat(az+pi/2);u=flat(az)
                crown=at(.981+.017*f);L=U(2.73,3.82);rise=U(.54,1.08)+2.85*f
                def branch(t):return crown+u*(t*L*(1.07-.45*f))+UP*(t*rise-(3.24-f*1.37)*t*t)
                b.bough([branch(t)for t in np.linspace(0,1,11)],.048,.009,7,rng,2)
                for first in [-1,1]:
                    for t in np.arange(.131,.984,.0203):
                        v=t+U(-.006,.006);start=branch(v);ls=U(.74,1.07)*(.27+.73*math.sin(v*pi)**.64)
                        path=[start+(side*first*.73+u*U(.27,.39))*ls*a0+UP*ls*(.05*math.sin(pi*a0)-.67*a0*a0)for a0 in (0.,.39,.68,1.)]
                        frond(g,path,[.019,.072,.063,.004],u,rng.choice(([4,5]if i<1 else [0,0,1,2,3])),.116)
        for kind,m in [('干与托叶',b.materialize('棕榈 · 环痕',trunk)),('叶冠',g.mesh('棕榈 · 叶脉',mats))]:
            o1=bpy.data.objects.new('分区 '+zone+' · '+str(j+1)+' '+kind,m);col.objects.link(o1)
            tag(o1,zone,'palm'+str(j)+kind,'palm','CY-03 / hs193_10'if fan else 'lib193_7' if zone=='04'else 'school192_9')
def broad(s,col,h,individuals):
    banks={f:bankof(f)for f in ['fork','lime','silver','dark']}
    params=[(10.8,5.8,2.15,2.84,1.83),(9.76,5.64,1.83,2.13,1.7),(12.64,6.65,2.71,1.54,2.22),(13.1,5.6,3.33,1.15,1.68),(10.17,5.4,2.61,3.15,1.91),(11.7,5.84,2.74,.64,2.03),(10.1,5.67,2.9,1.86,1.38),(8.5,4.19,2.4,-1.15,1.18)]
    names=['fork','dark','fork','silver','dark','fork','fork','lime']
    pool={};report=[]
    for j,(zone,pt,scale,form)in enumerate(individuals):
        if zone=='11' and j==0:continue # Existing south-side specimen at 141.0, -107.5
        base=Vector(pt);H,W,F,angle,drift=params[j];data=[]
        for a in np.arange(14)*tau/14:
            row=[]
            for d in [.24,.4,.61,.84,1.1,1.51,1.84,2.16]:
                x=pt[0]+d*math.cos(a);y=pt[1]+d*math.sin(a)
                z,k,*_=h.hit(x,y,pt[2]+.5,pt[2]-.45)
                if k!='soil'or abs(z-pt[2])>.34:break
                row.append((x,y,z))
            data.append(row)
        row=dict(type=names[j],point=pt,height=H,spread=W,fork=F,az=angle,bias=drift,roots=data,ref='同址平视和树冠层约束 '+zone,field=-1)
        note0=shape_tree(row,230+j,banks,col)
        timber,leaves=list(col.objects)[-2:]
        assert timber.get('r191_role')=='wood'
        for ob,kind in [(timber,'wood'),(leaves,'shoots')]:
            ob.name='分区 '+zone+' · 近景树 '+str(j)+' '+kind
            del ob['r191_tree'];del ob['r191_role']
            tag(ob,zone,'bole'+str(j)+'/'+kind,kind,row['ref'])
            # Constrain the crowns to the courtyard, keeping limbs clear of known facades.
            v=xyz(ob);delta=v-np.array(pt)
            if j<2:v[:,0]=pt[0]+np.minimum(delta[:,0],.98+np.maximum(0.,delta[:,0])*.117)
            if j in (2,3):v[:,1]=pt[1]+np.maximum(delta[:,1],-3.0+np.minimum(0.,delta[:,1])*.15)
            if j==4:v[:,1]=pt[1]+np.minimum(delta[:,1],1.68+np.maximum(0.,delta[:,1])*.085)
            ob.data.vertices.foreach_set('co',v.astype('f').ravel());ob.data.update()
        fine=timber.copy();fine.data=timber.data.copy();col.objects.link(fine);fine.name=timber.name+' · 细枝'
        tag(fine,zone,'bole'+str(j)+'/twigs','twigs',row['ref']);isolate_wood(fine)
        m=timber.data;bm=bmesh.new();bm.from_mesh(m);t=set();q=set()
        for f in bm.faces:
            if len(f.verts)>=8:q.update(f.verts)
        while q:
            v=q.pop()
            if v in t:continue
            t.add(v)
            for e in v.link_edges:
                u=e.other_vert(v)
                if u not in t:q.add(u)
        bmesh.ops.delete(bm,geom=[v for v in bm.verts if v not in t],context='VERTS')
        bm.to_mesh(m);bm.free();m.update()
        if m.materials[0]not in pool:pool[m.materials[0]]=material(m.materials[0])
        m.materials[0]=pool[m.materials[0]]
        s.view_layers[0].update();bpy.context.view_layer.objects.active=timber;timber.select_set(True)
        m.remesh_voxel_size=.047;m.remesh_voxel_adaptivity=0.
        assert 'FINISHED'in bpy.ops.object.voxel_remesh()
        mod=timber.modifiers.new('枝干衔接','SMOOTH');mod.factor=.75;mod.iterations=14
        bpy.ops.object.modifier_apply(modifier=mod.name);timber.select_set(False)
        m=timber.data
        bm=bmesh.new();bm.from_mesh(m)
        q={min(bm.verts,key=lambda v:(v.co-base).length)};shell=set()
        while q:
            v=q.pop()
            if v in shell:continue
            shell.add(v)
            for e in v.link_edges:
                u=e.other_vert(v)
                if u not in shell:q.add(u)
        bad=[v for v in bm.verts if v not in shell]
        if bad:bmesh.ops.delete(bm,geom=bad,context='VERTS')
        open_edges=sum(not e.is_manifold for e in bm.edges)
        bm.normal_update();bm.to_mesh(m);bm.free();m.update()
        m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),'?'))
        att=m.uv_layers.new(name='肌理沿干轴');vi=np.empty(len(m.loops),'i');m.loops.foreach_get('vertex_index',vi)
        x,y,z=(xyz(timber)-np.asarray(pt)).T
        att.data.foreach_set('uv',np.c_[np.arctan2(y,x)*.55,z*.64][vi].astype('f').ravel())
        report.append(dict(id=key(timber),anchor=pt,fork=F,spread=W,nonmanifold=open_edges,removed=len(bad),components=1,sprays=note0['sprays']))
        note('bole',j,len(m.vertices),open_edges)
    log('近景主枝复验.json',report)
def install(s):
 col=group(s,'中轴 · 片区林缘与新增植被')
 z=rec('新增原位植被.json')
 h=Surface(s)
 plant(s,col,z['anchors']);palm(s,col,z['palms']);broad(s,col,h,z['individuals'])
 s.view_layers[0].update()
if __name__=='__main__':
 s=openfile(prev);add_paving(s,collections.defaultdict(lambda:bpy.data.materials.new('n')));install(s)
 note('done')
