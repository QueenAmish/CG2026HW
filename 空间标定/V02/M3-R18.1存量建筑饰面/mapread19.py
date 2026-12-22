from scope19 import *
from PIL import Image
def stats(im,owner,ref):
 img=np.asarray(Image.open(im).convert('RGB'))
 ow=np.load(owner)['owner'];lib=read(ref)
 assert img.shape[:2]==ow.shape
 found={}
 table=np.zeros(max(int(k)for k in lib)+1,'i')
 for k,v in lib.items():
    if v[1] and v[1].isdigit():table[int(k)]=int(v[1])
 col=table[ow]
 for i in np.unique(col):
    if not i:continue
    y,x=np.where(col==i)
    pix=img[y,x].astype(float)
    lum=pix.mean(1);chroma=np.ptp(pix,axis=1)
    clip=(lum>=182)&(chroma<26)
    found['%06d'%i]=dict(pixels=len(pix),pale=int(clip.sum()),neutral_pct=round(float(100*clip.mean()),1),rgb=np.median(pix,axis=0).astype(int).tolist(),xy=[int(x.mean()),int(y.mean())])
 return found
if __name__=='__main__':
 d=stats(VIEWS/'合版_校园总览.png',D/'合版_校园总览_id.npz',D/'合版_校园总览_owners.json.gz')
 write(DATA/'prior.json',d)
 for high in [True,False]:
    a=sorted([(v['pale'],k[3:],v['neutral_pct'],v['xy'],NAMES.get(k,''))for k,v in d.items()if (k in CODES)==high],reverse=True)
    print(len(a),sum(r[0]for r in a));print(*a[:(33 if high else 6)],sep='\n')
