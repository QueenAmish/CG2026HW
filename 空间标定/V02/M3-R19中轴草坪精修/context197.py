from context196 import *
root197=D/'中轴草坪R19.7';tmp197=TMP/'R197';qa197=root197/'核验';shots197=root197/'近景'
target197=root197/'南校园_中轴日常R19.7.blend'
basehash='4abb18ff1d48ecc0bce950f8c70669d9c7524797bc2ddbb3443bb75e6bbcbff6'
for p in (root197,tmp197,qa197,shots197):p.mkdir(exist_ok=True,parents=True)
def log197(code,obj):dump(qa197/(code+'.json'),obj)
def load197(code):return read(qa197/(code+'.json'))
sites={'501':(81,(-10,2,9,19)),'279':(80,(-17,-10,2,12)),'277':(124,(-5,6,23,27)),'305':(91,(-12,3,8,15)),'304':(89,(-11,3,9,16)),'306':(115,(-21,-11,-4,10)),'axis':(0,(58,-81,78,-40)),'lib':(0,(136,50,177,87)),'martin':(0,(83,-4,134,27)),'hs':(0,(6,-118,48,-91)),'chen':(0,(149,-49,185,-16)),'statue':(0,(43,-12,65,12))}
def frame(k):
 if k=='mt':
    v=np.asarray(ids[4]['shape']['coordinates'][0]);u=v[1]-v[2];u=u/np.linalg.norm(u)
    return v[2],np.array([u,[-u[1],u[0]]])
 n=sites[k][0];return (frames[n].o,frames[n].T) if n else (np.zeros(2),np.eye(2))
def xy(k,x,y):
 o,M=frame(k);return np.array([x,y])@M+o
def routes():
 import ast,base64,zlib
 src=(root196/'校园与入楼巡览.py').read_text('utf8')
 for a in ast.parse(src).body:
    if isinstance(a,ast.Assign)and isinstance(a.targets[0],ast.Name)and a.targets[0].id=='PACK':
        return json.loads(zlib.decompress(base64.b85decode(ast.literal_eval(a.value))))
 raise RuntimeError('routes')
