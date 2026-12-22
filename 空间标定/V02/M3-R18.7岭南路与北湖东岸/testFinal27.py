from night25 import *
limit=time.time()+1540
while time.time()<limit:
 current=read(state)
 if current['job']in ['两栋和周边初检完毕','装配待查']or current.get('worker')!=31280:break
 time.sleep(12)
if task('check27',[0],'reopenMarket',750):
 note('总图园东验证通过')
else:note('园东总图复验须修正')
