from night25 import *
for k in [15,13,14]:
 if not task('streetsview27',[k],'west-street'+str(k),620):
    note('街景需检查',k=k);break
note('本轮街景结束')
