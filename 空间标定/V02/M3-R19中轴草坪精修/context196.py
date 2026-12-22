from pathlib import Path
import sys,hashlib,math,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from center195 import *
prior195=delivery
parentSig='a08932e66b58d2a3807275a3f029771911cfdc1b8f8982e5f7eaef3436a0e23d'
root196=D/'中轴草坪R19.6';temp196=TMP/'R196';qa196=root196/'核验'
private196=D/'私有取证'/'多向196'
target196=root196/'南校园_中轴多向对照R19.6.blend'
for p in (root196,temp196,qa196,private196):p.mkdir(exist_ok=True,parents=True)
def journal(code,r):dump(qa196/(code+'.json'),r)
def readback(code):return read(qa196/(code+'.json'))
def ident(i):return {80:'279',81:'501',89:'304',91:'305',115:'306',124:'277',288:'335'}[i]
