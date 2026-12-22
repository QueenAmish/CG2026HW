from series193 import *
for j in range(115):
 if 'Blender quit'in (D/'beforeL193.log').read_text('utf8'):break
 time.sleep(4)
if not 'Blender quit'in (D/'beforeL193.log').read_text('utf8'):raise TimeoutError()
task('surfaces193','','surf193')
run(batches[3:],'before 704 4')
