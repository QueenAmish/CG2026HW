from night25 import *
from sites28 import *
from packshops27 import local
def main():
 if not local('renew28')or not task('court28',[],'chgTitle'):return False
 if not task('entry27',[0],'mainFinal',720):return False
 if not task('check27',[0],'testfinal',720):return False
 for j,k in enumerate(['8_160_-57','BME','BW','BE']):task('patrol28',['redo',k],'finalS359_'+str(j),710)
 return True
if __name__=='__main__':
 ok=main();note('门前定稿反馈',ok=ok)
