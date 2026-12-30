import sys,glob,math
from PIL import Image
out,w,n=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); F=[f for a in sys.argv[4:] for f in sorted(glob.glob(a))]
I=[Image.open(f).convert('RGB') for f in F]; h=int(w*I[0].height/I[0].width); im=Image.new('RGB',(w*min(n,len(I)),h*math.ceil(len(I)/n)))
for i,x in enumerate(I): im.paste(x.resize((w,h)),(i%n*w,i//n*h))
im.save(out,quality=92)
