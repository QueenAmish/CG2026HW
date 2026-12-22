from night25 import *
for j,key in enumerate(['1_92_51','2_579_32','5_380_21','10_255_-6','20_22_54','22_8_17','8_160_-57']):
 if (W/'暂停抽样28').exists():break
 if not task('patrol28',[key],'add28_%02d'%j):note('画面待检查',name=key)
note('补充校道走查')
