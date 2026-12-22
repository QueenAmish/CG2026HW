from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from views199 import *
s199='0d2737082b23f11b127f691449cb34b2cc5f4a6b3871b7a12435beaec959a21a'
R10=D/'中轴草坪R19.10';Q10=R10/'核验';T10=TMP/'R1910';I10=R10/'近景'
M10=R10/'南校园_中轴草坪R19.10.blend'
for p in [R10,T10,Q10,I10]:p.mkdir(exist_ok=True,parents=True)
def keep10(k,v):dump(Q10/(k+'.json'),v)
def get10(k):return read(Q10/(k+'.json'))
def views10():
 x=stations()
 q={k:x[k]for k in ['N01','N02','N04','N05','L01','L02','L05','L09','L12','N03']}
 for i,z,title,p,aim,f,ev,r in [
 ('P01','11','希伦高屋 · 两株棕榈与北廊',world('305',(-12.94,15.16,22.38)),world('305',(-3.62,5.57,24.24)),24,1.72,'305NW'),
 ('P02','11','希伦高屋 · 阴生花带',world('305',(-5.76,10.18,21.35)),world('305',(-4.39,6.87,20.81)),43,2.42,'305NW'),
 ('P03','07','501 · 砖窗与北门',world('501',(-.82,16.46,17.14)),world('501',(-.14,5.33,20.151)),27,1.78,'501N'),
 ('P04','13','逸仙路 · 榕荫北望',(64.914,-71.23,19.98),(70.4,-37.3,24.55),29,1.85,'axisN'),
 ('P05','13','逸仙路 · 仰看横枝',(65.19,-66.38,19.83),(68.99,-62.2,22.75),28,1.65,'axisN'),
 ('P06','13','逸仙路 · 过街口与灯座',(64.02,-75.59,20.055),(66.83,-50.17,20.62),28,1.62,'axisN')]:
    q[i]=dict(id=i,zone=z,name=title,eye=list(p),aim=list(aim),mm=f,ev=ev,ref=r)
 return q
