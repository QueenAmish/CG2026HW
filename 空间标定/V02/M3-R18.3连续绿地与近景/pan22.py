import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from detail22 import *
import pan21
pan21.SAMPLE=VIEWS;pan21.TEMP=WD
pan21.run(HOST,'校园总览','R184',2)
