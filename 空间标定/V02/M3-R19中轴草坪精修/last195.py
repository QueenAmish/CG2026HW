"""Queue these after the larger camera groups on memory-limited workstations."""
from center195 import *
from checkrun19 import task
import time
if __name__=='__main__':
 for j in range(480):
    p=D/'gallery195_west.log'
    if p.exists()and 'Blender quit'in p.read_text('utf8',errors='replace'):break
    time.sleep(2)
 else:raise RuntimeError('Check earlier jobs')
 for tag,ids in [('S','10e 10f'),('E','11a 11h 11c 11f'),('W','07f')]:
    if task('shoot195','before 824 5 '+ids,'same195'+tag):raise RuntimeError(tag)
