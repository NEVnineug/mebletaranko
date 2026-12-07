import sys
sys.path.insert(0,'/tmp/claude-0/s/724127726297/scratchpad/pylib')
import numpy as np, potrace
from PIL import Image, ImageFilter
src=Image.open(sys.argv[1]).convert('RGBA')
S=4
big=src.resize((src.width*S,src.height*S),Image.LANCZOS)
a=np.asarray(big).astype(float)
r,g,b,al=a[...,0],a[...,1],a[...,2],a[...,3]
# blue-ness: dark & blue
blue=(al>128)&(b>r+60)&(r<120)&(g<140)
from PIL import ImageDraw
bm_img=Image.fromarray(((blue)*255).astype('uint8')).filter(ImageFilter.MaxFilter(5))
pad=Image.new('L',(bm_img.width+2,bm_img.height+2),0); pad.paste(bm_img,(1,1))
ImageDraw.floodfill(pad,(0,0),128)
outside=(np.asarray(pad)[1:-1,1:-1]==128)
yy=np.arange(a.shape[0])[:,None]*np.ones((1,a.shape[1]))
light=(al>100)&outside&(yy>a.shape[0]*0.6)
print('rim px',light.sum(), 'opaque', (al>100).sum())
def trace(mask):
    m=Image.fromarray((mask*255).astype('uint8')).filter(ImageFilter.GaussianBlur(1.2))
    m=np.asarray(m)>127
    bm=potrace.Bitmap(~m)
    p=bm.trace(turdsize=20,alphamax=1.0,opticurve=True,opttolerance=0.3)
    d=[]
    for c in p:
        s=c.start_point; d.append(f'M{s.x/S:.2f} {s.y/S:.2f}')
        for seg in c.segments:
            if seg.is_corner:
                d.append(f'L{seg.c.x/S:.2f} {seg.c.y/S:.2f}L{seg.end_point.x/S:.2f} {seg.end_point.y/S:.2f}')
            else:
                d.append(f'C{seg.c1.x/S:.2f} {seg.c1.y/S:.2f} {seg.c2.x/S:.2f} {seg.c2.y/S:.2f} {seg.end_point.x/S:.2f} {seg.end_point.y/S:.2f}')
        d.append('Z')
    return ''.join(d)
W,H=src.size
svg=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="Meble Taranko"><defs><linearGradient id="lg" x1="0" y1="0" x2="1" y2="0.35"><stop offset="0" stop-color="#2d58a3"/><stop offset=".45" stop-color="#8ea6cf"/><stop offset=".7" stop-color="#eef2f8"/><stop offset="1" stop-color="#6f88bb"/></linearGradient></defs><path fill="url(#lg)" d="{trace(light)}"/><path fill="#034493" fill-rule="evenodd" d="{trace(blue)}"/></svg>'''
open(sys.argv[2],'w').write(svg)
print(len(svg))
