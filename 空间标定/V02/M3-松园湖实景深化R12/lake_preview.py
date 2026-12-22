"""Use the project's fixed 8 s optical test, rendered from the current master."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from site_io import ROOT,FINAL
import water_preview

water_preview.ROOT=ROOT
water_preview.SCENE=FINAL
if __name__=="__main__":
    water_preview.main()
