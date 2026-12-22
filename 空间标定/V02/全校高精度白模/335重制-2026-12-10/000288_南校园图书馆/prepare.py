"""No.335 production entry. Python 3.13 with shapely 2.1, scipy, numpy, fonttools, orjson.
Temporary mesh exchange is generated locally; build.py reads it in Blender.
"""
from fabric import *
import sys
quick='--preview' in sys.argv
if __name__=='__main__':
    import portal,ground335,shots335
    write_json(P/'palette.json',PALETTE)
    if '--gates' in sys.argv:
        Mesh('L1-plate','floor','P1 DESIGN',level='L1').plate(BASE,F-.27,.27)
        Mesh('L2-plate','floor','P2 DESIGN',level='L2').plate(BASE.difference(rect(73.5,A-3.62,80,A+3.62)),ZP[1]-.26,.26)
    else:
        import wings335,roofs335
        wings335.make(quick);roofs335.make(quick)
    portal.west();portal.east();print('Portals ready',flush=True)
    ground335.ground(quick);print('Grade ready',flush=True)
    if '--gates' not in sys.argv:
        import rooms335
        rooms335.make(quick)
    shots335.views();dump(quick)

