import cv2,numpy as np
from mix import load, agx, glare
import skies, sys
from roadlook import view
L,m=load('inside'); h,w=L['a'].shape; c=L['day']*np.array((.12,.13,.17),np.float32)+L['main']*.8+L['board']*.8; a=np.clip(L['a'],0,1)[...,None]
im=agx(glare(c,.06),2.15); s=view(sys.argv[1] if len(sys.argv)>1 else 'field',int(sys.argv[2]) if len(sys.argv)>2 else 0); y0,y1,x0,x1=int(skies.Y0*h),int(skies.Y1*h),int(skies.X0*w),int(skies.X1*w); o=np.zeros_like(im); o[y0:y1,x0:x1]=cv2.resize(s,(x1-x0,y1-y0)); im=im*a+o*(1-a)
q=(im[...,::-1]*255).clip(0,255).astype(np.uint8); k=1280/w; q=cv2.resize(q,(1280,680),interpolation=cv2.INTER_CUBIC); cv2.imwrite('out/il.jpg',q[40:460,340:940]); f=L['flap'][...,0]; print('flap max',f.max(), np.percentile(f[a[...,0]>.9],(50,90,99))); cv2.imwrite('out/ilf.jpg',cv2.resize((np.clip(f/max(f.max(),1e-6),0,1)*255).astype(np.uint8),(1280,680))[40:460,340:940])
