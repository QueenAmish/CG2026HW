from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from room195 import *
from shoot195 import shoot,views
import ground195,lining195
s=openfile(baseline)
ground195.run(s)
decorate(s);lining195.apply_sides(s)
note='full'
if (D/'gates195.py').exists():
 import gates195
 gates195.run(s)
shoot(s,'pilot-out',[views()[k]for k in ['10f','10e','32a','32b']],720,5,sig0)
