import bpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
from compose162 import execute,reload,checkpoint
import vascular162,junction162
def build():
    s=reload(WORK/"样板四修.blend","样板四修");rec={}
    execute('curb',rec,lambda:junction162.apply(s))
    execute('witness',rec,lambda:junction162.review(s))
    execute('botany',rec,lambda:vascular162.apply(s))
    checkpoint(s,WORK/'林下细叶.blend',rec,"林下细叶")
if __name__=="__main__":build()
