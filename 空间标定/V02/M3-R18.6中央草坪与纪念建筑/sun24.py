from axis24 import *
import struct,json
sys.path.insert(0,str(WD24/'lib'))
def geom():
 p=WD24/'0594eb1f.glb'
 with p.open('rb') as f:
    a,b,c,n,t=struct.unpack('<5I',f.read(20));j=json.loads(f.read(n));f.read(8);offset=f.tell()
    def ar(i,dtype):
        el=j['accessors'][i];view=j['bufferViews'][el['bufferView']]
        f.seek(offset+view.get('byteOffset',0)+el.get('byteOffset',0));return np.fromfile(f,dtype,view['byteLength']//4).reshape(-1,3)
    v=ar(0,'f').astype(float);fcs=ar(2,'i')
 return v[:,[0,2,1]]*[-1,1,1],fcs
if __name__=='__main__':
 v,f=geom()
 print(len(v),len(f))
 for a,b in [(0,.001),(.001,.007),(.007,.018),(.018,.023),(.023,.03),(.03,.038),(.038,.047),(.047,.058),(.058,.07),(.14,.21),(.51,.68),(.81,.84),(.88,.955),(.972,1)]:
    t=v[(v[:,2]>=a)&(v[:,2]<b)];print(a,len(t),t.min(0).round(4),t.max(0).round(4),t[t[:,1].argmax()].round(3))
