from checkrun19 import *
for k in range(110):
 if 'Blender quit' in (D/'beforeSE193.log').read_text('utf8'):break
 time.sleep(3)
task('shoot193','before 704 4 03d 06d 01c','beforeNW193')
