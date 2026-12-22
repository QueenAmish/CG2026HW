from campus286 import *
def rail(add,line,base,r=.026):
 # Bent tube with quadratic junctions; posts terminate in the tube, shod at the stair cheek.
 pts=[np.array(p,float)for p in line];path0=[pts[0]]
 for a,b,c in zip(pts,pts[1:],pts[2:]):
    l=b-a;t=c-b;d=min(.092,.35*np.linalg.norm(l),.35*np.linalg.norm(t))
    p=b-l*d/np.linalg.norm(l);q=b+t*d/np.linalg.norm(t)
    for u in np.linspace(0.,1.,9):path0.append((1-u)**2*p+2*u*(1-u)*b+u*u*q)
 path0.append(pts[-1])
 add('alloy',kit.rod(path0,r,12),True)
 for (x,y,z),g in zip(pts,base):
    add('silver',kit.revolve(x,y,[(g-.034,.032),(g+.047,.032),(g+.048,.0185),(z-.007,.0185)],14),True)
def ascent(n,j,k,x,y):
 L=floorid(n,j);key=L+'.flight'+str(k)
 b=part(key,'对跑楼梯与转台','stair',L,True,'both')
 g=part(key+'.handrail','双跑内侧弯管和踏步插脚','rail',L,True,'obstacle')
 z0=altitude(n,j);z1=altitude(n,j+1);m=11 if n==392 else 13
 rise=(z1-z0)/(2*m);d=3.55/m;zmid=z0+rise*m;points=[]
 a=y+.208;bnd=a+d*m
 addbox(b,'floor',x+1.66,bnd+.768,zmid-.213,3.336,1.54,.213)
 points.append((x+.789,a-.146,z0))
 for sign,cx in [(1,x+.789),(-1,x+2.52)]:
    trace=[]
    for r in range(m):
        u=a+d*(r+.5);ztop=z0+(r+1)*rise if sign==1 else z1-r*rise
        # Connect the risers to a continuous stepped waist and finish each tread.
        addbox(b,'floor',cx,u,ztop-.35,1.598,d+.0006,.326)
        addbox(b,'nose',cx,u-.006*sign,ztop-.025,1.599,d+.014,.025,.0022)
        trace.append((cx,u,ztop))
    if sign==1:
        points.extend(trace);points.extend([(cx,bnd+.57,zmid),(x+2.52,bnd+.57,zmid)])
    else:points.extend(trace[::-1])
    for side in [-1.,1.]:
        seq0=[trace[a1]for a1 in range(0,m,3)]
        if seq0[-1]!=trace[-1]:seq0.append(trace[-1])
        rail(g,[(cx+side*.719,v,h+.963) for u,v,h in seq0],[h for u,v,h in seq0])
 points.append((x+2.52,a-.134,z1))
 path(key,L,points,.185)
 path(key+'.up',floorid(n,j+1),points[-2:],.185)
 reg.room(key+'.stairwell',L,'疏散楼梯与中间平台','stairwell','inferred',())
 for j1,p0 in enumerate([points[1],points[-2]]):mark(key+'-'+str(j1),p0)
def street():
 a=altitude(392,1);b=altitude(394,1)
 steps('linhu.lake','LH1',[.0,19.34],[-1,0],4.26,a,6.13)
 steps('linhu.south','LH1',[14.6,0],[0,-1],4.58,a,4.16)
 steps('linhu.inner','LH1',[14.5,28.45],[1,0],3.72,a,5.05)
 steps('linhu.middle','LH1',[29.79,12.76],[0,1],3.32,a,3.85)
 steps('linhu.stair','LH1',[39.25,24.84],[-1,0],2.75,a,3.68)
 steps('east.south','LH1',[56.54,9.311],[0,-1],3.75,a,2.3)
 steps('east.north','LH1',[51.12,27.35],[0,1],3.3,a,3.8)
 steps('mba.north','YP1',[39.985,71.78],[0,1],8.66,b,4.29)
 steps('mba.pool','YP1',[39.985,44.62],[0,-1],4.815,b,4.319)
 steps('mba.west','YP1',[21.15,59.219],[-1,0],2.244,b,4.94)
 for n in (392,394):
    for j in range(1,6 if n==392 else 3):
        for k,(x,y)in enumerate(stairs(n,j)):ascent(n,j,k,x,y)
def gutters():
 for n in [392,394]:
    if n==392:t=[(-.404,11.15),(-.404,32.97),(34.56,-.085),(11.4,-.085),(14.589,30.8),(39.165,17.01)]
    else:t=[(21.06,45.55),(58.92,58.41),(27.1,44.54),(47.41,44.54)]
    L=floorid(n,1);b=part(L+'.pipes','立面雨水管与管箍','pipe',L,ref=['DESIGN'])
    for x,y in t:
        z0=zz(x,y)-.08;z1=altitude(n,6 if n==392 else 4)+.124
        direction=(1,0) if x<0 or (n==392 and x>35)or(n==394 and x<22)else(-1,0)if n==394 and x>58 else(0,1)
        tx,ty=direction
        # A top shoe ties the projecting pipe to the parapet, with clamps against every floor band.
        seat=.448 if x<0 else .149
        addbox(b,'alu',x+tx*seat*.5,y+ty*seat*.5,z1-.146,.172+tx*seat if tx>0 else .172+abs(tx)*seat,.172+ty*seat,.163,.011)
        b('alu',kit.revolve(x,y,[(z0,.072),(z0+.27,.072),(z0+.317,.061),(z1-.312,.061),(z1-.21,.087),(z1,.087)],18),True)
        for h in np.arange(z0+.418,z1-.15,2.18):
            b('silver',kit.revolve(x,y,[(h,.069),(h+.042,.069)],18))
            addbox(b,'silver',x+.056*tx,y+.056*ty,h+.003,.069+abs(tx)*.084,.069+abs(ty)*.084,.036)
if __name__=='__main__':
 build_shell();street();gutters()
 for row in sections:print(row['key'],row['steps'],round(row['rise'],4),row['toe'].round(2))
