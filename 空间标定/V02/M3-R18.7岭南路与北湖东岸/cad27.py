from sector27 import *
from eastern25 import geo,P
import fitz
from shapely.geometry import LineString,Polygon,shape,Point
import shapely as sh
def cad():
 doc=fitz.open(P);page=doc[0];rot=page.rotation_matrix
 rows=[];draw=page.get_drawings()
 for i,r in enumerate(draw):
    bounds=r['rect']*rot
    if not (bounds.width>3 and bounds.height>3 and bounds.width*bounds.height<23000):continue
    if not r['color'] or not(r['color'][0]>.86 and r['color'][1]<.19 and r['color'][2]<.19):continue
    vs=[]
    for it in r['items']:
        if it[0]=='l':vs.extend([tuple(it[1]*rot),tuple(it[2]*rot)])
        if it[0]=='re':
            a=it[1]*rot;vs.extend([tuple(t)for t in [a.tl,a.tr,a.br,a.bl]])
    if len(vs)<3:continue
    raw=geo(vs);g=Polygon(raw).buffer(0)
    if g.area<45:continue
    rows.append(dict(i=i,ring=sh.to_wkt(g,rounding_precision=5),rect=list(bounds)))
 return rows
def run():
 p=TEMP/'cad21.json'
 if not p.exists():write(p,cad())
 data=read(p);gs=[sh.from_wkt(r['ring'])for r in data]
 doc=fitz.open(P);page=doc[0]
 results=[]
 for k in [*focus,'000103']:
    g=shape(bodies[k]['shape']);best=[]
    for s,r in zip(gs,data):
        if g.distance(s)>7:continue
        ratio=s.intersection(g).area/s.union(g).area
        best.append((float(ratio),r['i'],s,r['rect']))
    best.sort(reverse=True)
    print(k,[(idx,round(v,2))for v,idx,q,r in best[:2]],flush=True)
    if not best:continue
    ratio,i,t,b=best[0]
    a=fitz.Rect(b)+(-5,-6,5,6)
    page.get_pixmap(matrix=fitz.Matrix(7.25,7.25),clip=a).save(REF/('校道_'+k+'.png'))
    results.append(dict(code=k,shape=bodies[k]['shape'],source='CAD21',cad=sh.to_wkt(t),index=i,match=ratio,extent=b,area=t.area))
 write(TRACE/'西片核对.json',results)
if __name__=='__main__':run()
