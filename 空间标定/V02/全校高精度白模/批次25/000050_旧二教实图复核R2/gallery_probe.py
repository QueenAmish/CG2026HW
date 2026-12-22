"""A lighter oblique companion to the back-lit entry shot, from the exact same appearance library."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from render import *
def review():
 s=open_for('gallery',True);views.settings(s,9,True);views.lights(s,False,True,(31,-2,19))
 views.lamp(s,(4.72,-12.02,4.788),(0,-12.003,1.193),276.,2.97,(.90,.953,1.),name='review courtyard bounce')
 views.lamp(s,(-4.418,-12.139,3.912),(0,-11.961,1.407),145.,2.39,(1.,.924,.792),name='review west bounce')
 views.lamp(s,(0.,-11.988,3.599),(0,-11.988,1.198),41.,.538,(1.,.925,.837),name='review lantern')
 views.seteye(s,'gallery_cross',(4.541,-11.689,1.36),(-.236,-12.003,1.706),22,size=(1120,892))
 s.view_settings.exposure=.734
 views.paint(s,HERE/'visual/彩色_接廊转入.png')
if __name__=='__main__':review()

