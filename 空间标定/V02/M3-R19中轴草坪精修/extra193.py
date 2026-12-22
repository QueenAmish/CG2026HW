from series193 import *
for i in range(120):
 if (D/'beforeC193.log').exists()and 'Blender quit'in (D/'beforeC193.log').read_text('utf8'):break
 time.sleep(5)
assert 'Blender quit'in (D/'beforeC193.log').read_text('utf8')
run([('XW','07d 08c'),('XE','04c 04d 05d 11d 12d')],'before 704 4')
run([('QW','07d 08c'),('QE','04d 05d 11d 12d')],'clay 632 3')
