"""Final picture prep: fade white-ground renders into the page, crop the close-ups, build the full-bleed cover."""
import numpy as np, glob, os, shutil
from PIL import Image
os.makedirs('raw',exist_ok=True)
for f in glob.glob('fig/*.jpg'):
    if not os.path.exists('raw/'+os.path.basename(f)) : shutil.copy(f,'raw/')
def fade(n,m=.07):
    a=np.asarray(Image.open(f'raw/{n}.jpg')).astype(np.float32); h,w=a.shape[:2]; s=lambda k:np.clip(np.minimum(np.arange(k),np.arange(k)[::-1])/(k*m),0,1); f=lambda t:t*t*(3-2*t); k=(f(s(w))[None,:]*f(s(h))[:,None])[...,None]
    a=np.where(a>250,255,a); Image.fromarray((255+(a-255)*k+.5).clip(0,255).astype(np.uint8)).save(f'fig/{n}.jpg',quality=90,subsampling=0)
for n in 'uniform cells final tent noclump k0 k8 sh1 sh2 sh3 pet1 pet2 pet3 pet4 painted wolf_fur wolf_cells cat_fur cat_cells tetra_fur tetra_cells comb0 comb1 comb2'.split(): fade(n)
for i in range(3):
    im=Image.open(f'raw/flick{i}.jpg'); w=im.width; im.crop((int(.37*w),int(.09*w),int(.97*w),int(.69*w))).save(f'raw/ear{i}.jpg',quality=95,subsampling=0); shutil.copy(f'raw/ear{i}.jpg',f'fig/ear{i}.jpg')
c=Image.open('raw/cover.jpg').crop((200,0,2360,2160)); W=c.width; H=round(W*297/210); o=Image.new('RGB',(W,H),(242,182,50)); o.paste(c,(0,H-2160)); o.save('fig/cover.jpg',quality=93,subsampling=0); print('cover',o.size)
for n in('flick0','flick1','flick2','tail0','tail1','tent'):
    if os.path.exists(f'fig/{n}.jpg'): os.remove(f'fig/{n}.jpg')
