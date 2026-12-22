from checkrun19 import *
assert not task('support192','','support192b')
subprocess.run([sys.executable,'-B','-X','utf8','western192.py'],check=True)
assert not task('grounds192','','grounds192b')
