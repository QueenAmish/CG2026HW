from checkrun19 import *
for j in range(50):
 if 'Blender quit'in (D/'verify192.log').read_text('utf8'):break
 time.sleep(2.)
for lab,shots,size,samples in [('key','eNorth stoneCorner eSouth eCrown',900,7),('plaza','round median walk xingSide statBack statSide',900,7),('study','westLawn westHall redCorner',800,5),('overview','overhead wide',1024,4)]:
 if task('views192',f'color v192done {size} {samples} {shots}',lab+'192final'):break
