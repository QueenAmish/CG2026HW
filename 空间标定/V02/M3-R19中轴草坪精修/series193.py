from checkrun19 import *
import sys
batches=[('W','06 07 08'),('E','10 11 12'),('L','04 05'),('N','01 02 03'),('C','09 13 14')]
def run(batch,params):
 for tag,keys in batch:
    err=task('shoot193',params+' '+keys,params.split()[0]+tag+'193')
    if err:print('review error',tag,flush=True)
if __name__=='__main__':run(batches,'before 704 4')
