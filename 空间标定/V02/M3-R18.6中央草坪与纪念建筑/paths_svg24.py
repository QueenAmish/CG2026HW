from routes24 import *
from html import escape
from math import sin,cos,pi
def path(g):
 def data(x):
    return 'M'+' '.join('%.1f,%.1f'%(a,-b)for a,b in x)
 if g.is_empty:return ''
 if g.geom_type=='Polygon':return data(g.exterior.coords)+'Z'+''.join(data(a.coords)+'Z'for a in g.interiors)
 if g.geom_type=='LineString':return data(g.coords)
 return ''.join(path(x)for x in sh.get_parts(g))
def svg():
 out=['<svg role="img" aria-label="南校园步行线路图，北朝上" viewBox="-869 -794 1744 1494" xmlns="http://www.w3.org/2000/svg" id="plan">']
 def add(g,city):
    out.append('<path d="'+path(g.simplify(.59))+'" '+city+' fill-rule="evenodd"/>')
 add(BOUND,'fill="#d3dfc8" stroke="#869e8c" stroke-width="1.25"')
 add(WATER,'fill="#7daeba"')
 add(BLOCKS,'fill="#a49b8b"')
 for row in read(WD24/'routes.json.gz'):
    add(LineString(row['x']),'fill="none" stroke="#fbfaf1" stroke-linecap="round" stroke-width="%.2f"'%max(2.4,row['w']))
 for i,row in enumerate(read(WD24/'finaltour.json')):
    add(LineString(np.array(row['pts'])[:,:2]),'data-number="%s" class="route" fill="none" stroke="#468176" stroke-width="4.7" stroke-linecap="round"'%i)
 for cx,cy,label in [(53.6,-1.35,'铜像'),(28.93,-132.,'怀士堂'),(66.86,80.353,'惺亭'),(370,-190,'英东'),(225,358,'松园湖'),(-280,-168,'西区')]:
    out.append(f'<circle cx="{cx}" cy="{-cy}" r="5.8" fill="#352f22"/><text x="{cx+13}" y="{-cy+5}" stroke-width="6" paint-order="stroke" stroke="#eff2e6" font-size="22" font-weight="600" fill="#254536">{label}</text>')
 out.append('<g transform="translate(-742,-544)" fill="#264d43"><path d="M0 -60L14 -9L0 -19L-14 -9Z"/><text x="0" y="-74" font-size="28" text-anchor="middle">N</text><path d="M0 38H100" stroke="#264d43" stroke-width="5"/><text x="0" y="71" font-size="24">100 m</text></g><path id="line" fill="none" stroke-linecap="round" stroke-width="8" stroke="#cd5636"/><circle id="dot" r="13" fill="#113f36" stroke="white" stroke-width="5"/></svg>')
 (WD24/'plan.svg').write_text(''.join(out),'utf8');print('done',len(out))
if __name__=='__main__':svg()
