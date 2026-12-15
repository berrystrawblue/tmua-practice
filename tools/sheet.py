import sys,os
from PIL import Image
base=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def sheet(key,qs,out):
    cols=[]
    for n in qs:
        d=f'{base}/img/{key}'
        ims=[Image.open(f'{d}/q{n:02d}_stem.png')]
        for L in 'abcdef':
            f=f'{d}/q{n:02d}_{L}.png'
            if os.path.exists(f): ims.append(Image.open(f))
        W=max(i.width for i in ims); H=sum(i.height+8 for i in ims)
        c=Image.new('RGB',(W,H),'white'); y=0
        for i in ims: c.paste(i,(0,y)); y+=i.height+8
        cols.append(c)
    W=sum(c.width+30 for c in cols); H=max(c.height for c in cols)
    s=Image.new('RGB',(W,H),(230,230,230)); x=0
    for c in cols: s.paste(c,(x,0)); x+=c.width+30
    s.thumbnail((1800,1800)); s.save(out)
key=sys.argv[1]; sheet(key,[int(a) for a in sys.argv[2:]],f'/private/tmp/claude-501/s/827231421950/scratchpad/sheet_{key}.png')
