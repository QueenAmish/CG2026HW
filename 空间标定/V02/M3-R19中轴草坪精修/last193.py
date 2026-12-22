from checkrun19 import *
for i in range(440):
 if 'Blender quit'in (D/'meterE193.log').read_text('utf8'):break
 time.sleep(3)
assert 'Blender quit'in (D/'meterE193.log').read_text('utf8')
task('seams193','','checkSeams193')
