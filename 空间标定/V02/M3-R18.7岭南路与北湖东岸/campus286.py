"""Wings laid out using the separate 56563 and 56564 profiles of the 2021 CAD sheet."""
from objects286 import *
def shape(n,j):
 return (shape392 if n==392 else shape394)(j)
def walls392(j,p,q,z):
 # Explicit arrangements on each run of the building. x and y increase along the 2021 design grid.
 level=floorid(392,j);H=3.412
 x,y=p;X,Y=q;w=max(abs(X-x),abs(Y-y));clad='shell';cells=[];d=.224;indent=0.
 s='%.2f.%.2f.%.2f.%.2f'%(x,y,X,Y)
 def convert(cs):
    return [(abs(v-(y if x==X else x)),u,a,b,c)for v,u,a,b,c in cs]
 if x==X==0:
    # Linhu west elevation. The tall north staircase has a different upper landing rhythm.
    spans=[2.98,8.43,13.89,19.34,24.79,30.24,35.69,41.14]
    cells=seq(spans,3.735,.815,1.997,'wide')+seq([47.83,51.95],1.47,1.04,1.46)
    if j==1:
        cells=[r for r in cells if r[0]!=19.34]+[(19.34,0,3.82,3.135,'main')]
    if j==5:
        cells=seq(spans,4.43,.565,2.54,'studio')+seq([47.83,51.95],1.47,1.04,1.46)
        d=.395
 elif y==Y==0:
    # The south entrance and the two lower courses of the arcade face the east-west public road.
    xs=[2.93,8.19,14.6,21.47,26.72,31.97,37.22,42.47]+([50.64]if j<=3 else [])
    cells=seq(xs,2.93,.929,1.831)
    if j==1:cells=[q for q in cells if q[0]!=14.6]+[(14.6,0,4.34,3.016,'main')]
 elif y==Y==54.85:
    if j==6:cells=seq([15.2,17.75],1.13,1.015,1.49)
    else:
        cells=seq([3.33,6.23],1.164,.964,1.46)+seq([11.11],.866,.717,1.796,'slot')+seq([15.86],1.462,.967,1.56)
 elif y==Y==10.:
    cells=seq([22.1,26.13,29.79,33.69,37.3],2.546,.901,1.83)
    if j==1:cells=[q for q in cells if q[0]!=29.79]+[(29.79,0,2.82,2.813,'exit')]
 elif x==X==14.5:
    cells=seq([23.77,28.45,33.03,37.61,42.24],2.68,1.14,1.48)
    if j==1:cells=[q for q in cells if q[0]!=28.45]+[(28.45,0,2.742,2.915,'exit')]
 elif x==X==20.15:
    cells=seq([12.82,18.45],3.02)
 elif x==X==39.25:
    cells=seq([14.23,19.7,24.84],2.051,.96,1.676)
    if j==1:cells=[r for r in cells if r[0]!=24.84]+[(24.84,0,2.05,2.71,'exit')]
 elif x==X==47.5:
    cells=seq([r for r in [2.12,6.92,11.71,16.5,21.28,26.1]if min(y,Y)+1.3<r<max(y,Y)-1.3],1.7,.86,1.841)
 elif x==X==53.85:cells=seq([2.86,8.37],1.86,.98,1.72)
 elif y==Y==21.38:cells=seq([17.31],2.98)
 elif y==Y==28.5:cells=seq([41.21,45.23],1.88,.93,1.657)
 elif y==Y==44.56 and w>=4.5:cells=seq([17.37],1.36,.79,1.98)
 elif x==X==19.65:cells=seq([46.88,51.32],1.35,.87,1.94)
 elif y==Y==11.85:
    cells=seq([56.54,61.64,66.75,71.84],3.411,.913,1.807)
    if j==1:cells=[r for r in cells if r[0]!=56.54]+[(56.54,0,2.95,2.814,'exit')]
 elif y==Y==27.35:
    cells=seq([51.12,56.54,61.64,66.75,71.84],3.34,1.026,1.68)
    if j==1:cells=[r for r in cells if r[0]!=51.12]+[(51.12,0,2.878,2.807,'exit')]
 elif x==X==74.64:
    cells=seq([14.37,19.67,24.87],1.68,1.25,1.326,'slot');clad='rose'
 elif x==X==12.28:cells=seq([49.8],1.967)
 elif y==Y==12.7:cells=seq([41.28,45.38],1.963)
 wall(level+'.outside.'+s,level,p,q,z,H,convert(cells),clad,d,indent=indent)
def lake_details(j,z):
 L=floorid(392,j)
 b=part(L+'.lake_trim','临湖八跨分隔柱与开窗内槛','pier',L,ref=['AIR24','AIR21'])
 for i,y in enumerate([.28,5.69,11.15,16.6,22.08,27.5,32.97,38.43,43.93]):
    addbox(b,'rim',-.138,y,z-.217,.371,.435,3.626)
    addbox(b,'shell',-.215,y,z+3.135,.264,.511,.252,.008)
    if j==1:
        g=zz(-.2,y)-.135;addbox(b,'basecap',-.138,y,g,.387,.451,z-.216-g)
 for i,x in enumerate([2.98,8.43,13.89,19.34,24.79,30.24,35.69,41.14]):
    if j==1 and i==3:continue
    addbox(b,'rim',-.084,x,z+.472,.209,4.95,.218,.012)
    addbox(b,'shade',-.112,x,z+2.93,.274,4.856,.125)
    addbox(b,'shell',-.152,x,z+3.055,.37,4.856,.066)
 if j<6:
    addbox(b,'limestone',-.127,22.,z+3.23,.306,44.018,.393,.008)
def walls394(j,z):
 L=floorid(394,j);H=4.112;x0=21.15;x1=58.82;v0=44.62;v1=68.83 if j==1 else 71.78
 # Width and alignment of both dark bands taken independently from 2021, t=3s.
 if j==1:
    north=[(1.86,.66,2.217,2.48,'normal'),(7.45,.763,6.45,2.38,'glass'),(13.6,.763,4.98,2.38,'glass'),(18.835,0,4.497,3.4,'main'),(24.01,.763,4.79,2.38,'glass'),(30.05,.763,6.09,2.38,'glass'),(35.327,.77,2.36,2.36,'normal')]
 elif j==2:north=[(18.53,.634,14.02,2.433,'bar')]
 else:north=[(18.458,.328,20.073,3.115,'bar')]
 wall(L+'.gate',L,(x1,v1),(x0,v1),z,H,north,'chalk',.293)
 west=seq([4.826,9.611,14.464,19.38],2.374,1.07,1.757,'wide') if j!=2 else []
 if j==2:west=seq([7.32,12.71,18.2,23.3],2.23,1.06,1.801)
 if j==1:west=[q for q in west if q[0]!=9.611]+[(9.611,0,2.6,3.05,'exit')]
 wall(L+'.west',L,(x0,v1),(x0,v0),z,H,west,'chalk')
 east=seq([2.3,6.95,11.6,16.26,20.92],2.247,.994,2.12)
 if j!=1:east+=seq([25.1],1.907,1.,2.111)
 wall(L+'.east',L,(x1,v0),(x1,v1),z,H,east,'chalk')
 south=seq([3.7,8.9,14.07,18.835,23.59,28.82,34.12],3.57,.984,2.223)
 if j==1:south=[q for q in south if q[0]!=18.835]+[(18.835,0,3.96,3.105,'main')]
 wall(L+'.pool',L,(x0,v0),(x1,v0),z,H,south,'chalk')
 b=part(L+'.joint','白色带窗墙分缝及退进门廊','trim',L,ref=['AIR21','AIR24'])
 if j==1:
    for x in [21.44,25.99,31.12,36.,43.97,48.829,53.67,58.54]:
        addbox(b,'chalk',x,71.24,z,.393,.471,H,.011)
        addbox(b,'basecap',x,71.24,z,.455,.56,.321,.02)
    addbox(b,'shade',39.979,71.45,z+3.67,37.627,.62,.445)
    addbox(b,'chalk',39.979,71.67,z+3.734,37.669,.299,.587)
 else:
    addbox(b,'shade',39.98,71.783,z-.052,37.62,.012,.018)
    addbox(b,'shade',39.98,71.792,z+3.684,37.62,.016,.019)
    for y in (49.,58.,66.):addbox(b,'shade',21.137,y,z-.18,.027,.012,H+.18)
def stairs(n,j):
 if n==392:return [(14.112,45.375),(40.745,14.036)]
 return [(23.23,47.587),(53.397,47.587)]
def plate_floor(n,j,z):
 L=floorid(n,j);g=shape(n,j)
 if n==394 and j==1:g=rect(21.15,44.62,58.82,71.78)
 if n==392 and j<=3:g=g.union(rect(53.85,9.311,74.64,30.42))
 if n==392 and j<=5:g=g.union(rect(20.15,10,39.25,12.76))
 if j>1:
    for x,y in stairs(n,j):g=g.difference(rect(x-.041,y+.21,x+3.371,y+5.291))
 plate(L+'.floor',L,g,z,.211,'floor','floor')
 if j==1:
    add=part(L+'.foot','连续基座与外端收口','site',L,walk='both',ref=['GROUND'])
    base=g.buffer(-.045,join_style=2)
    add('basecap',kit.prism(base,2.281,z-.205))
    add('limestone',kit.prism(g.buffer(.016,join_style=2).difference(g.buffer(-.105,join_style=2)),z-.302,z-.202))
def roof(n,j,z):
 level=floorid(n,j);outline=shape(n,j)
 if n==392 and j==3:outline=outline.difference(shape392(4))
 if n==392 and j==5:outline=outline.difference(shape392(6))
 for i,f in enumerate(sh.get_parts(outline)):
    if f.area<.001:continue
    b=part(level+'.roof%d'%i,'分段平屋面与女儿墙','roof',level,ref=['AIR21','AIR24','ORTHO'])
    b('concrete',kit.prism(f,z-.212,z+.034))
    inner=f.buffer(-.27,join_style=2)
    b('chalk',kit.prism(f.difference(inner),z+.03,z+.614))
    b('limestone',kit.prism(f.buffer(.034,join_style=2).difference(inner.buffer(-.034,join_style=2)),z+.614,z+.692))
    b('membrane',kit.prism(inner,z+.031,z+.075))
    # Metal flashings and sheet seams terminate on the inside return.
    xa,ya,xb,yb=f.bounds
    for x in np.arange(xa+1.32,xb,1.32):
        for s in sh.get_parts(inner.intersection(box(x,ya-.5,x+.017,yb+.5))):
            if s.area>.0001:b('joint',kit.prism(s,z+.074,z+.082))
def build_shell():
 for n in (392,394):
    for j in range(1,7 if n==392 else 4):
        level=floorid(n,j);z=altitude(n,j);f=shape(n,j)
        levels.append(dict(id=level,floor_z_m=z,state='inferred'))
        plate_floor(n,j,z)
        if n==392:
            for g in sh.get_parts(sh.orient_polygons(f.simplify(.001))):
                p=list(g.exterior.coords)
                for start,end in zip(p,p[1:]):walls392(j,start,end,z)
            if j<=5:lake_details(j,z)
        else:walls394(j,z)
        if n==392 and j in [3,5,6]or n==394 and j==3:roof(n,j,altitude(n,j+1))
if __name__=='__main__':
 build_shell()
 print('shell',len(reg.rows),'apertures',len(openings))
