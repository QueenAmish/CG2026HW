"""Read the source drawing, confirm the registration, and inspect the public surface before choosing the 536 shell."""
import json,sys,hashlib,os,math
from pathlib import Path
for k in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS']:os.environ[k]='1'
sys.dont_write_bytecode=True
import numpy as np
P=Path(__file__).resolve().parent
S=P/'私有取证'
adj=P.parent/'000014_南校园建筑 014'
M=P.parents[2]/'M3-R17全校白模区环境提升'
def raw(f):return json.loads(f.read_text('utf8'))
def emit(f,d):f.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
def hashfile(f):
    with f.open('rb')as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
camp=raw(P/'campus_input.json')
frozen=np.array(camp['frozen_plan']['coordinates'][0][:4])
def cad():
    import fitz
    ctrl=raw(adj/'东邻陆达理堂CAD同坐标控制.json')
    cadfile=adj/'私有取证'/'cad21.pdf'
    assert hashfile(cadfile)==ctrl['sha256']
    doc=fitz.open(cadfile);page=doc[0]
    tx,ty,a,b=ctrl['tx_ty_a_b']
    def pix(pt):
        x,y=pt*page.rotation_matrix;return np.array([(x-835)*12,(y-828)*12])
    def world(pt):
        x,y=pix(pt);return np.array([tx+a*x+b*y,ty+b*x-a*y])
    draw=page.get_drawings()
    def segments(path):
        return np.array([[world(e[1]),world(e[2])]for e in path['items']if e[0]=='l'])
    # Re-extract the three red outlines as new vectors from the actual PDF.
    match={}
    for i in ['56634','56671','56673']:
        direct=segments(draw[int(i)])
        expected=np.asarray(ctrl['lines'][i])
        print(i,direct.shape,expected.shape,direct[:1])
        assert np.allclose(direct,expected,atol=.001)
        match[i]=direct.tolist()
    points=np.array(match['56634'])[:,0,:]
    cen=points[[0,2,6,7]].mean(0)
    u=points[7]-points[6];u/=np.linalg.norm(u)
    basis=np.array([u,[-u[1],u[0]]])
    def loc(x):return (x-cen)@basis.T
    print('center',cen,'frozen',frozen.mean(0),'basis',basis,'width',loc(points))
    extract={}
    for j,thing in enumerate(draw):
        if not thing.get('color'):continue
        z=world(thing['rect'].tl);x,y=loc(z)
        if not -34.5<x<33.4 or not -11.5<y<13.4:continue
        seg=segments(thing)
        if seg.size==0:continue
        q=loc(seg)
        if np.abs(q).max()>36.:continue
        if np.max(np.ptp(q.reshape(-1,2),axis=0))<.26:continue
        extract[str(j)]=dict(rgb=thing['color'],local=q.round(4).tolist())
    reg=dict(source=ctrl['source'],hash=ctrl['sha256'],affine=[tx,ty,a,b],five_anchor_rms_m=ctrl['five_anchor_RMS_m'],
             red=match,centre=cen.tolist(),axes=basis.tolist(),local=loc(points).tolist(),frozen_center=frozen.mean(0).tolist(),
             projected_paths=extract)
    emit(P/'底图实读.json',reg)
    xp,yp=((cen-[tx,ty])@np.array([[a,b],[b,-a]]))/(a*a+b*b)/12+[835,828]
    page.get_pixmap(matrix=fitz.Matrix(21,21),clip=fitz.Rect(xp-42,yp-21,xp+42,yp+21)).save(S/'536施工图.png')
def terrain():
    r=raw(P/'底图实读.json')
    sys.path.insert(0,str(M));sys.argv+=['current']
    import floor_after171 as ref
    ref.set_mode(False)
    g=ref.Ground([[-56,15],[62,86]])
    print('ground',ref.probe.INDEXED['parent'])
    for c in [np.array(r['centre']),frozen.mean(0)]:
        m=np.array(r['axes'])
        print('pivot',c)
        for k in sorted(set(g.obj)):
            print(k,ref.probe.INDEXED['objects'][k]['slots'][:2])
        for name,x0,x1,y0,y1,n in [('N',0,0,8,18,21),('E',26,41,0,0,31),('W',-26,-41,0,0,31),('S',0,0,-8,-19,23)]:
            pos=np.linspace([x0,y0],[x1,y1],n);z,ix=g.sample(pos@m+c)
            print(name,' '.join('%g:%s/%s'%(max(abs(x),abs(y)),round(h,2),g.obj[i])for (x,y),h,i in zip(pos,z,ix)))
        for y in [-8.2,0,8.2]:
            xs=np.arange(-26,27,4);p=np.c_[xs,np.full_like(xs,y,dtype=float)];h,j=g.sample(p@m+c)
            print(y,[(int(x),round(float(a),2),int(g.obj[i]))for x,a,i in zip(xs,h,j)])
        trees=np.load(M/'全图推进/乔冠与场地过渡/现行实例树位.npz')
        for ident,t in zip(trees['id'],trees['plants']):
            x,y=(t[:2]-c)@m.T
            if abs(x)<27.4 and abs(y)<9.4 or (abs(x)<5 and 9<y<16)or(abs(y)<2 and 25<abs(x)<40):
                print('tree',ident,round(x,3),round(y,3))
if __name__=='__main__':cad();terrain()
