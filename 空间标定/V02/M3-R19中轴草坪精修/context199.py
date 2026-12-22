from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context198 import *
s198='09158f1c1bc68dafa1576ffbe54267d1dba7119349384cc286238b5a3f71116b'
R9=D/'中轴草坪R19.9';T9=TMP/'R199';Q9=R9/'核验';I9=R9/'林下近景'
M9=R9/'南校园_林下与墙脚R19.9.blend'
for p in [R9,T9,Q9,I9]:p.mkdir(exist_ok=True,parents=True)
def save9(k,data):dump(Q9/(k+'.json'),data)
def check9(k):return read(Q9/(k+'.json'))
def temp(k):return read(T9/(k+'.json'))
def stash(k,v):dump(T9/(k+'.json'),v)
