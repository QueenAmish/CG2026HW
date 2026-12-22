"""White geometry after soil ownership and bank fixes, still frames only."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project17 import *
import white_views17 as w
from ground17 import PROJ
from views17 import steps
from collections import defaultdict
if __name__=='__main__':
    w.STAGE=PROJ
    info=read(PRE/'接合地表重开.json')
    assert digest(PROJ)==info['ground_white_sha256']
    keys=sys.argv[sys.argv.index('--')+1:] or ['W01','W02','W03','L01','L02','L06','N01','N05','E03','E04','E07']
    cases=defaultdict(list)
    for k in keys:cases[steps()[k]['group']].append(k)
    for g,v in cases.items():w.inspect(g,v,'接合后白模近查')
