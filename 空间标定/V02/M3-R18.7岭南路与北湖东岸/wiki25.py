from sector25 import *
import assets24
from concurrent.futures import ThreadPoolExecutor
assets24.PHOTO=REF
names=['Lingnan MBA.JPG','Lingnan University College.JPG',"Lingnan University's building.jpg",'中山大学南校园 - 岭南学院 - 2026-05-12.jpg','岭南（大学）学院 - panoramio (1).jpg','岭南（大学）学院 - panoramio.jpg']
if __name__=='__main__':
 with ThreadPoolExecutor(2)as pool:r=list(pool.map(assets24.acquire,[('view%02d'%i,k)for i,k in enumerate(names)]))
 write(REPORT/'岭院公开照片.json',[q for q in r if q])
