from sector25 import *
import fitz
import shapely as sh
from shapely.geometry import Polygon,Point,shape,box,LineString
P=H['000014']/'私有取证/cad21.pdf'
reg=read(H['000014']/'施工图量读.json')['registration']
tx,ty,a,b=reg
def geo(points):
 u=(np.asarray(points,float)-np.array([835,828]))*12
 return u@np.array([[a,b],[b,-a]])+[tx,ty]
def extract():
 doc=fitz.open(P);page=doc[0];rect=fitz.Rect(937,398,1055,505);rot=page.rotation_matrix;d=page.get_drawings()
 out=[]
 for i,o in enumerate(d):
    bb=o['rect']*rot
    if not rect.intersects(bb)or bb.width+bb.height<2.7:continue
    edges=[]
    for item in o['items']:
        if item[0]=='l':edges.append([tuple(item[1]*rot),tuple(item[2]*rot)])
        if item[0]=='re':
            r=item[1]*rot
            edges.extend([(tuple(x),tuple(y))for x,y in zip([r.tl,r.tr,r.br,r.bl],[r.tr,r.br,r.bl,r.tl])])
    if not edges:continue
    ar=np.array(edges);xyz=geo(ar)
    out.append(dict(id=i,color=o['color'],edges=ar.tolist(),world=xyz.tolist()))
    if max(bb.width,bb.height)>15 and rect.contains(bb):print(i,o['color'],len(edges),np.round(xyz.min((0,1)),1),np.round(xyz.max((0,1)),1),flush=True)
 write(SCR/'cad286.json.gz',out);print('lines',len(out),flush=True)
if __name__=='__main__':extract()
