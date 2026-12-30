# sheet_type.py <type png dir> <cols> <out> [frames dir]: titles over render frames (or a mid tone)
import sys,glob,os
from PIL import Image
d,c,o=sys.argv[1],int(sys.argv[2]),sys.argv[3]; bg=sys.argv[4] if len(sys.argv)>4 else None
fs=sorted(glob.glob(d+'/t_*.png')); W,H=270,480; S=Image.new('RGB',(c*(W+4),((len(fs)+c-1)//c)*(H+4)))
for i,f in enumerate(fs):
    n=os.path.basename(f)[2:6]; b=bg and os.path.join(bg,f'f_{n}.png'); im=Image.open(b).convert('RGB').resize((1080,1920)) if b and os.path.exists(b) else Image.new('RGB',(1080,1920),(74,58,48))
    t=Image.open(f); im.paste(t,(0,0),t); S.paste(im.resize((W,H),Image.LANCZOS),((i%c)*(W+4),(i//c)*(H+4)))
S.save(o)
