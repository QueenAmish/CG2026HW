from base19 import *
import subprocess,time
app=Path('C:/Program Files/Blender Foundation/Blender 5.2/blender.exe')
def task(script,cmd,file):
 with (D/(file+'.log')).open('wb')as f:
    run=subprocess.run([str(app),'-b','--factory-startup','--disable-autoexec','-t','10','--python-exit-code','1','-P',script+'.py','--',*cmd.split()],cwd=D,stdout=f,stderr=subprocess.STDOUT)
 print(file,run.returncode,flush=True)
 return run.returncode
if __name__=='__main__':
 task('verify19','','finalQA')
 task('visual19','color final 1120 4 wide','wideFinal')
 task('visual19','color final 960 8 walk pavilion north','eyeFinal')
