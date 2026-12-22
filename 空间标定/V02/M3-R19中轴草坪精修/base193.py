from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base19 import *
OLD=D/'中轴草坪R19.2'
prev=next(OLD.glob('*.blend'))
NEW=D/'中轴草坪R19.3'
dest=NEW/'南校园_全区巡检R19.3.blend'
qdir=QA/'R193';cache=TMP/'R193';ref=D/'私有取证/全片193'
for p in [NEW,qdir,cache,ref]:p.mkdir(exist_ok=True,parents=True)
def rec(p):return read(qdir/p)
def log(name,obj):return dump(qdir/name,obj)
ids={int(r['id'][-3:]):r for r in read(D/'evidence.json')['parts']}
zones=[
 ('01','十友堂与北庭',[14]),('02','史达理堂与西林',[5]),('03','北缘红楼与数学楼',[7,43]),
 ('04','图书馆西阶与两翼',[288]),('05','马丁堂与格兰堂',[4,3]),('06','政管楼与法学院',[67,98]),
 ('07','永芳堂与西南林地',[136,81]),('08','梁銶琚堂与南缘',[135]),('09','怀士堂与东西前坪',[129]),
 ('10','校工会与康乐路',[96,80,124]),('11','黑石屋与东南林地',[91,89,115]),('12','陈寅恪故居与东林',[139]),
 ('13','铜像与草坪南段',[]),('14','惺亭与花坛',[])]
