"""Produce the occupied-room key from true mesh sections and footprint projections.

Run in background Blender first, then in the system Python with matplotlib + shapely.
No model-building module is imported. No reference or rendering is edited.
"""
from pathlib import Path
import os,sys,json,gzip,hashlib,math
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
sys.dont_write_bytecode=True
import numpy as np
root=Path(__file__).resolve().parent;sys.path.insert(0,str(root))
cache=root/'取证暂存'/'324剖切投影.json.gz'
def snap():
    from readback import read_all,meta,local,bpy
    d,info=read_all('model.blend')
    from window324 import inspect as check_sills
    check_sills(d,info,'内窗台复查.json')
    objs={o['component_id']:o for o in bpy.data.collections['Campus_Model'].all_objects}
    book=dict(source=info['sha256'],rows=[])
    for level,z in [('L1',1.8038),('L2',5.1638)]:
        sections=[];floor=0 if level=='L1'else 3.36
        for key,(pts,face)in d.items():
            role=objs[key]['role']
            if role not in ('floor','wall','door','window','chimney','furniture','equipment','stair','rail'):continue
            if pts[:,2].max()<floor-.0008 and role!='stair':continue
            if pts[:,2].min()>z:continue
            if level=='L2' and pts[:,0].max()<-7.56:continue
            if level=='L2' and any(key.startswith(v)for v in ('W1-','wing.','part.kitchen','west.four','roof.','north.','south.','kitchen.')):continue
            if role in ('furniture','equipment')and '.pendant'in key:continue
            if key.startswith('glass.'):continue
            if role in ('wall','door','window','chimney'):
                if pts[:,2].max()<=z:continue
                tr=pts[face];above=tr[:,:,2]>z;count=above.sum(1)
                tr=tr[(count>0)&(count<3)]
                if not len(tr):continue
                nxt=np.roll(tr,-1,axis=1)
                cut=(tr[:,:,2]>z)!=(nxt[:,:,2]>z)
                p=tr[cut];q=nxt[cut]
                fraction=(z-p[:,2])/(q[:,2]-p[:,2])
                pairs=(p+(q-p)*fraction[:,None])[:,:2].reshape(-1,2,2)
                sections.append([role,key,'section',pairs.round(4).tolist()])
            else:
                if role=='stair' and level=='L2'and not key.startswith(('flight.','return.')):continue
                if role=='rail':continue
                tr=pts[face]
                mask=tr[:,:,2].min(1)<z
                if not np.any(mask):continue
                tri_h=tr[mask,:,2]
                tr=tr[mask,:,:2]
                a=tr[:,1]-tr[:,0];b=tr[:,2]-tr[:,0]
                good=a[:,0]*b[:,1]-a[:,1]*b[:,0]>.000015
                if np.any(good):sections.append([role,key,'projection',tr[good].round(4).tolist()])
                if role=='stair':
                    face_levels=tri_h.mean(1).round(4)
                    for h in np.unique(face_levels[good]):
                        selected=good&(face_levels==h)&(np.ptp(tri_h,axis=1)<.00015)
                        if np.any(selected):sections.append(['tread',key,'projection',tr[selected].round(4).tolist()])
        paths=[]
        for p in meta['paths']:
            uv=local(p['points'])
            if p['id']=='return_to_upper':
                uv=uv[:15]if level=='L1'else uv[14:]
            elif p['level']!=level:continue
            paths.append([p['id'],uv[:,:2].round(5).tolist()])
        book['rows'].append(dict(level=level,cut_m=z,objects=sections,paths=paths))
    cache.parent.mkdir(exist_ok=True)
    with gzip.GzipFile(filename=str(cache),mode='wb',mtime=0)as f:f.write(json.dumps(book,separators=(',',':')).encode())
    print('saved sections',cache)

def draw():
    import shapely as sh
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot as plt
    from matplotlib.collections import LineCollection
    with gzip.open(cache,'rt',encoding='utf8')as f:book=json.load(f)
    assert book['source']==hashlib.sha256((root/'model.blend').read_bytes()).hexdigest()
    model=json.loads((root/'model.json').read_text('utf8'))
    rooms={r['id']:r for r in model['rooms']}
    paper='#f8f7f2';dark='#213d42';mid='#476067';mint='#deebe6';oak='#cda875';rust='#a54525'
    plt.rcParams.update({'font.family':'Microsoft YaHei','axes.unicode_minus':False,'font.size':10,'text.color':dark})
    fig=plt.figure(figsize=(15.4,13.6),dpi=138,facecolor=paper)
    fig.text(.043,.947,'白德理屋    /    教员住宅各层陈设与通行',fontsize=22,weight='bold')
    fig.text(.044,.918,'剖面取自 R2.1 保存网格。门扇按开启位置绘制，家具按投影简化。房间布局及室内陈设均为推定。',color=mid,fontsize=11)
    locations=[
        [('L1-P',-2.05,-3.84),('L1-F',.73,-.435),('L1-W',-3.24,-.62),('L1-E',3.43,-1.934),
         ('L1-R',-4.038,2.541),('L1-B',-.52,3.716),('W1-K',-10.833,.25),('W1-U',-11.414,3.654)],
        [('L2-P',-2.05,-3.84),('L2-F',.73,-.435),('L2-W',-3.41,-.6),('L2-E',3.44,-.58),
         ('L2-R',-4.324,2.572),('L2-B',-.52,3.716)]]
    for ix,row in enumerate(book['rows']):
        yy=.492 if ix==0 else .072
        ax=fig.add_axes([.026,yy,.716,.365]);ax.axis('off');ax.set_aspect('equal')
        ax.set_xlim(-14.273,8.433)if ix==0 else ax.set_xlim(-11.03,11.676)
        ax.set_ylim(-5.77,5.78)
        level=row['level'];z=16.63+row['cut_m']
        desc='一层    /    南廊与西翼' if ix==0 else '二层    /    起居与卧室'
        fig.text(.042,yy+.38,desc,fontsize=14,weight='bold')
        fig.text(.313,yy+.381,f'剖切标高 {z:.3f} m',color=mid,fontsize=10)
        fig.text(.762,yy+.34,'空间与陈设组数',fontsize=13,weight='bold')
        for role,key,kind,data in row['objects']:
            if kind=='projection':
                tris=sh.polygons(np.array(data))
                g=sh.union_all(tris[sh.is_valid(tris)],grid_size=.001)
                tint={'floor':('#fff',mid,1),'stair':('#dae2e1',mid,2),'tread':('none','#638384',2.5),'equipment':('#c4dad4','#557b75',3),
                      'furniture':('#e8d6b9','#9d7b54',3)}[role]
                for p in sh.get_parts(g):
                    if p.geom_type!='Polygon' or p.area<.0002:continue
                    ax.fill(*p.exterior.xy,color=tint[0],ec=tint[1],lw=.63,zorder=tint[2])
            elif role in ('wall','chimney'):
                lines=sh.linestrings(np.array(data))
                poly=sh.polygonize(sh.get_parts(sh.union_all(lines,grid_size=.0001)))
                for p in sh.get_parts(poly):
                    if p.area>.00001:ax.fill(*p.exterior.xy,color=dark,lw=.4,zorder=4)
            else:
                line=LineCollection(data,linewidths=.55 if role=='window'else .85,colors='#466863'if role=='window'else '#775738',zorder=6)
                ax.add_collection(line)
        for key,uv in row['paths']:
            xx,yy0=np.array(uv).T
            ax.plot(xx,yy0,color=rust,lw=1.24,ls=(0,(3.6,2.7)),zorder=8)
            ax.scatter([xx[-1]],[yy0[-1]],s=10,c=rust,zorder=9)
        for j,(key,x,y) in enumerate(locations[ix]):
            obj=rooms[key];n=j+1+ix*8
            ax.scatter([x],[y],s=161,facecolor=dark,edgecolor=paper,linewidth=.8,zorder=9)
            ax.text(x,y,str(n),ha='center',va='center',color='#fff',size=8.5,zorder=10)
            fig.text(.76,yy+.308-j*.031,'%02d'%n,size=10,color=rust,weight='bold')
            fig.text(.792,yy+.308-j*.031,obj['name'],size=11.2)
            fig.text(.916,yy+.308-j*.031,str(len(obj['fixture_ids']))+' 组',color=mid,size=10)
        fig.text(.76,yy+.039,'南廊 16.630 m     西翼 17.261 m' if ix==0 else'平台 18.310 m     二层 19.990 m',size=10.3,weight='bold')
        fig.text(.76,yy+.009,'短梯 4 级     每级约 158 mm'if ix==0 else '东梯 2 跑     每跑 10 级，级高 168 mm',size=10,color=mid)
        x=7.899 if ix==0 else 9.08;unit=np.radians(model['angle_ccw'])
        ax.annotate('',(x+1.17*np.sin(unit),3.24+1.17*np.cos(unit)),(x,3.24),
            arrowprops={'arrowstyle':'-|>','color':dark,'lw':1.6})
        ax.text(x+1.31*np.sin(unit),4.693,'北',size=10,ha='center')
        for j in range(4):ax.plot([2.99+j,3.99+j],[-5.276]*2,color=dark if j%2==0 else '#aeb9b4',lw=2.8)
        ax.text(2.99,-5.088,'0',fontsize=8);ax.text(7,-5.088,'4 m',fontsize=8,ha='right')
    fig.text(.044,.033,'深色为实墙剖面，浅棕为家具，浅青为设施。赭色虚线沿路线登记点连接，门洞与净高另以保存版射线检查。',fontsize=10.5,color=mid)
    fig.savefig(root/'保存网格室内导览.png')

if __name__=='__main__':
    if 'bpy'in sys.modules:snap()
    else:draw()
