from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from views197 import *
s197='aa7c8fb4824d793fe14f8c0c5cfe381f3c0083304e3104eb71f8ad16a3d34b1e'
R8=D/'中轴草坪R19.8';T8=TMP/'R198';Q8=R8/'核验';I8=R8/'材质近景'
M8=R8/'南校园_中轴材质R19.8.blend'
for p in [R8,T8,Q8,I8]:p.mkdir(exist_ok=True,parents=True)
def record(k,obj):dump(Q8/(k+'.json'),obj)
def read8(k):return read(Q8/(k+'.json'))
def inv8(k):return read(T8/(k+'.json'))
