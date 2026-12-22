from pathlib import Path
import sys,math,random,numpy as np,bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from touch193 import *
def tint(name,rgb,rough=.6,metal=0,amount=.23,scale=1.12,bump=.0009):
    m=bpy.data.materials.new('R193 · '+name);m.use_nodes=True;m.diffuse_color=(*rgb,1)
    g=m.node_tree;bs=g.nodes.get('Principled BSDF');bs.inputs['Metallic'].default_value=metal
    def node(t,x,y):
        n=g.nodes.new('ShaderNode'+t);n.location=(x,y);return n
    pos=node('NewGeometry',-1280,210).outputs['Position'];link=g.links.new
    def noise(n,x,y):
        t=node('TexNoise',x,y);t.inputs['Scale'].default_value=n;t.inputs['Detail'].default_value=4.1;t.inputs['Roughness'].default_value=.68;link(pos,t.inputs['Vector']);return t.outputs['Fac']
    pat=noise(scale,-1030,430);grain=noise(124,-1030,10)
    mix=node('MixRGB',-650,380);mix.inputs[1].default_value=(*np.array(rgb)*(1.-amount),1);mix.inputs[2].default_value=(*np.array(rgb)*(1.+amount),1);link(pat,mix.inputs[0])
    col=node('MixRGB',-317,320);col.blend_type='MULTIPLY';col.inputs[0].default_value=.188;link(grain,col.inputs[2]);link(mix.outputs[0],col.inputs[1]);link(col.outputs[0],bs.inputs[0])
    q=node('MapRange',-393,30);q.inputs['To Min'].default_value=rough-.106;q.inputs['To Max'].default_value=min(.98,rough+.106);link(grain,q.inputs[0]);link(q.outputs[0],bs.inputs['Roughness'])
    b=node('Bump',-312,-181);b.inputs['Strength'].default_value=.26;b.inputs['Distance'].default_value=bump;link(grain,b.inputs['Height']);link(b.outputs[0],bs.inputs['Normal'])
    m['source']='R19.3 appearance estimate';return m
def palette():
 p=dict(sign=tint('庭院 · 红色说明牌',(.248,.023,.014),.51,.19),script=tint('梁銶琚堂 · 铜字',(.103,.059,.025),.43,.59),bed=tint('石缝',(.093,.084,.069),.85),border=tint('压边石',(.364,.341,.302),.72),patina=tint('铜像旧铜',(.184,.145,.094),.46,.62,.71,4.7,.00046),plinth=tint('铜像基板',(.145,.126,.105),.54,.45),umber=tint('玻璃边料',(.108,.081,.054),.47,.33),frame=tint('铝灰框',(.25,.242,.202),.43,.49),sill=tint('旧窗台',(.43,.363,.273),.74),lint=tint('石阶立面',(.24,.216,.187),.77),light=tint('石阶磨面',(.405,.383,.349),.69),metal=tint('字牌 · 哑金',(.48,.295,.108),.43,.56))
 for code,rgb in [('brick',(.27,.127,.082)),('ash',(.265,.252,.221)),('perforated',(.242,.247,.216)),('heritage',(.347,.294,.24)),('granite',(.334,.328,.316))]:
    for j in range(3):p[code+str(j)]=tint(code+str(j),tuple(np.array(rgb)*[.92,1.,1.065][j]),.72,0.,.274,1.99,.002)
 return p
def wear(m,coef,color,freq):
 if not m or not m.node_tree:return False
 g=m.node_tree
 bs=next((n for n in g.nodes if n.type=='BSDF_PRINCIPLED'and n.outputs[0].is_linked),None)
 if not bs:return False
 link=g.links.new
 def add(t,dx,dy):
    n=g.nodes.new('ShaderNode'+t);n.location=(bs.location.x+dx,bs.location.y+dy);n.label='R19.3 · 细部色差';return n
 def put(n,p):
    if hasattr(n,'node'):link(n,p)
    else:p.default_value=n
 pos=add('NewGeometry',-1410,1300).outputs['Position']
 v=add('VectorMath',-1210,1290);v.operation='MULTIPLY';v.inputs[1].default_value=(1.,1.,.152);link(pos,v.inputs[0])
 t=add('TexNoise',-963,1270);link(v.outputs[0],t.inputs['Vector']);t.inputs['Scale'].default_value=freq;t.inputs['Detail'].default_value=4.4;t.inputs['Roughness'].default_value=.712
 result=add('ValToRGB',-706,1220);link(t.outputs[0],result.inputs[0]);pal=result.color_ramp
 pal.elements[0].position=.25;pal.elements[0].color=(*np.asarray(color)*(1.-coef),1)
 pal.elements[1].position=.72;pal.elements[1].color=(*np.asarray(color)*(1.+coef*.79),1)
 blend=add('MixRGB',-295,1160);blend.blend_type='MULTIPLY';blend.inputs[0].default_value=1
 base=bs.inputs[0]
 put(base.links[0].from_socket if base.is_linked else tuple(base.default_value),blend.inputs[1])
 link(result.outputs[0],blend.inputs[2]);link(blend.outputs[0],base)
 m['r193_wear']='inferred display only';return True
def exterior(s,pal):
 by={o.name:o for o in s.objects};changes=collections.Counter();mat_copies={};bronze={}
 for o in s.objects:
    i=pid(o)
    if not i or o.type!='MESH' or o.name.startswith('R17_In_'):continue
    m=o.data
    if i==139 and o.name.startswith('R17_Out_000139'):
        n=len(m.polygons);q=np.empty(n,'i');m.polygons.foreach_get('material_index',q)
        centre=np.empty((n,3),'f');m.polygons.foreach_get('center',centre.ravel())
        a=np.array(o.matrix_world);x,y,z=(centre@a[:3,:3].T+a[:3,3]).T
        local=(x>167.02)&(x<169.99)&(y>-30.8)&(y<-28.7)&(z>22.852)&(z<24.43)
        if local.any():
            k=len(m.materials);m.materials.append(pal['patina']);m.materials.append(pal['plinth']);m.materials.append(pal['sign']);q[local]=k;q[local&(z<22.8873)]=k+1
            q[local&(x<167.86)&(y>-29.44)&(z<23.141)]=k+2
            m.polygons.foreach_set('material_index',q)
            bronze[o.name]=int(local.sum());changes[i]+=1
    if i in (4,7,43,67,91,96,98,135,136,288,129,3,139):
        vdata={4:(115.,17.83,3.3,1.86,19.76,20.966),7:(16.35,121.78,3.99,2.58,17.1,18.18),43:(126.7,103.93,4.,1.37,19.85,20.77),67:(-44.,-20.22,2.4,1.9,17.28,18.02),91:(148.27,-103.4,1.7,2.,20.66,21.9),96:(78.1,-127.64,2.35,1.72,19.11,20.25),98:(-92.39,-20.8,3.42,1.8,16.37,17.6),135:(-30.65,-206.4,7.3,15.,17.,18.46),136:(-94.24,-63.68,3.15,13.,15.13,15.81),288:(160,64,10.5,6.7,21.21,25.66),129:(29.15,-129.93,3.25,2.56,17.07,19.61),3:(175.1,5.1,12.,3.94,22.7,25.2),139:(173.1,-37.82,1.52,.86,22.38,22.75)}
        if i==135 and o.name=='R17_Out_000135_000':
            a=np.empty(len(m.polygons),'i');m.polygons.foreach_get('material_index',a)
            c=np.empty((len(m.polygons),3),'f');m.polygons.foreach_get('center',c.ravel())
            mat=np.array(o.matrix_world);v=c@mat[:3,:3].T+mat[:3,3]
            trans=(v[:,:2]-[-64.172514,-200.036779])@np.array([.18353837,.98301255])
            region=(a==20)&(abs(trans)<3.06)&(v[:,2]>25.08)&(v[:,2]<26.14)
            if region.any():
                a[region]=len(m.materials);m.materials.append(pal['script']);m.polygons.foreach_set('material_index',a)
                note('east plaque',int(region.sum()))
        if i in vdata and i not in (288,)and o.name.startswith('R17_Out_'):
            cx,cy,rx,ry,z0,z1=vdata[i]
            n=len(m.polygons);q=np.empty(n,'i');m.polygons.foreach_get('material_index',q)
            cen=np.empty((n,3),'f');normal=np.empty((n,3),'f');m.polygons.foreach_get('center',cen.ravel());m.polygons.foreach_get('normal',normal.ravel())
            a=np.array(o.matrix_world);x,y,z=(cen@a[:3,:3].T+a[:3,3]).T;nx,ny,nz=(normal@a[:3,:3].T).T
            u=(x-cx)*.984-(y-cy)*.178;v=(x-cx)*.178+(y-cy)*.984
            ok=(abs(u)<rx)&(abs(v)<ry)&(z>=z0)&(z<=z1)
            if i==136:ok=(abs(u)<1.06)&(abs(v)<12.2)&(z>=15.17)&(z<15.805)
            if i==4:ok=(abs(u)<2.0)&(abs(v)<1.52)&(z>=19.79)&(z<20.956)
            skin=[j for j,mt in enumerate(m.materials)if mt and any(a in mt.name.lower()for a in ['stone','tread','granite','阶','台面'])]
            ok&=np.isin(q,skin)
            if ok.any():
                k=len(m.materials);m.materials.append(pal['light']);m.materials.append(pal['lint'])
                q[ok&(nz>.98)]=k;q[ok&(abs(nz)<.045)]=k+1;m.polygons.foreach_set('material_index',q)
                changes[i]+=int(ok.sum())
    if not o.name.startswith(('R17_Out_','体量 · ')):continue
    for j,mat in enumerate(list(m.materials)):
        if mat is None or mat.name.startswith('R193'):continue
        n=mat.name.lower()
        if i in (80,81,89,115,124)and '退暗窗区'in n:
            k=('pane',i,j)
            if k not in mat_copies:
                color=[(.10,.152,.166),(.146,.16,.151),(.084,.113,.124),(.162,.192,.204)][(i+j*3)%4]
                mat_copies[k]=tint('玻璃 %d-%d'%(i,j),color,.226,.41,.29,1.16,.00002)
            m.materials[j]=mat_copies[k];changes[i]+=1;continue
        if not any(w in n for w in ['brick','paint','墙身','屋面','stone','roof','tile','灰泥','饰面'])or any(w in n for w in ['glass','clear','transparent','bronze','letter']):continue
        k=(i,mat)
        if k not in mat_copies:
            dup=mat.copy();dup.name='R193 '+str(i)+' '+mat.name[:43]
            coef=.264 if i in [4,7,98,139,91,67,96]else .206
            if 'roof'in n or 'tile'in n:coef=.291
            if not wear(dup,coef,(.99,.967,.942)if i not in (135,43,288)else (.965,.98,.986),1.83 if i not in (43,135,288) else .88):
                mat_copies[k]=mat;continue
            mat_copies[k]=dup
        m.materials[j]=mat_copies[k];changes[i]+=1
    m.update()
 log('建筑饰面与铜像.json',dict(edited=changes,sculpture=bronze,materials=len(mat_copies)));note('bronze',bronze)
def fenestration(s,pal):
    col=group(s,'中轴 · 沿街窗洞细件')
    out={}
    for n,rows in read(cache/'panes.json').items():
        v=[];f=[];j=[]
        for row in rows:
            center=np.array(row['centre']);nx,ny=row['axis']
            a=np.array([ny,-nx,0]);b=np.array([nx,ny,0]);up=np.array([0,0,1.])
            w=row['width'];h=row['height']
            def box(x,y,z,r,d,t,kind):
                start=len(v);c=center+a*x+b*y+up*z
                for dz in (-.5,.5):
                    for dx,dy in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]:v.append(tuple(c+a*(dx*r)+b*(dy*d)+up*(dz*t)))
                f.extend([tuple(start+q for q in poly)for poly in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]]);j.extend([kind]*6)
            oak=0 if int(n)in [80,115,89]else 1
            k=3 if w>1.83 else 2
            for i in range(1,k):box(w*(i/k-.5),.026,0,.037,.054,h-.016,oak)
            for side in [-1,1]:
                box(side*(w*.5-.014),.014,0,.042,.081,h+.032,oak)
                box(0,.022,side*(h*.5-.018),w-.051,.08,.045,oak)
            box(0,.026,h*.252,w-.047,.058,.039,oak)
            if h>2.235:box(0,.026,-h*.243,w-.047,.058,.041,oak)
            box(0,.049,-h*.5-.039,w+.146,.183,.079,2)
            box(0,.065,h*.5+.046,w+.12,.198,.062,2)
        o=make(col,n+'/panes','原有窗洞 · '+n+' · 窗棂与滴水',v,f,[pal['umber'],pal['frame'],pal['sill']],j)
        o['part_id']='SYSU-SC-DRAFT-PART-'+str(n).zfill(6);o['entity_id']='SYSU-SC-DRAFT-BLDG-'+str(n).zfill(6);o['source']='original pane mesh / inferred stops and rails';out[n]=len(rows)
    log('既有体量窗格.json',out)
