from checkrun19 import *
if __name__=='__main__':
 assert not task('verify192','','verifyFinal192')
 for label,args in [('roadsFinal','960 8 eNorth eSouth stoneCorner eCrown'),('studyFinal','800 5 westLawn westHall redCorner'),('aerialFinal','1024 4 overhead wide')]:
    task('views192','color v192latest '+args,label+'192')
