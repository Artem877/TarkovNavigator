"""Generate original Navigator mark and tiny UI glyphs. Pillow is build-only."""
from pathlib import Path
from PIL import Image, ImageDraw
A=Path(__file__).parent/'assets';A.mkdir(exist_ok=True)
S=4
def poly(d,pts,fill): d.polygon([(int(x*S),int(y*S)) for x,y in pts],fill=fill)
def line(d,pts,fill,w=3):d.line([(int(x*S),int(y*S)) for x,y in pts],fill=fill,width=int(w*S),joint='curve')
def ellipse(d,box,fill=None,outline=None,w=1):d.ellipse(tuple(int(x*S) for x in box),fill=fill,outline=outline,width=int(w*S))
im=Image.new('RGBA',(256*S,256*S));d=ImageDraw.Draw(im)
d.rounded_rectangle((8*S,8*S,248*S,248*S),radius=54*S,fill='#172524',outline='#344c46',width=3*S)
# An open compass dial, with route nodes and asymmetric north-east arrow.
for box in [(42,42,214,214),(58,58,198,198)]:
    d.arc(tuple(int(x*S) for x in box),25,300,fill='#58746a' if box[0]==42 else '#344943',width=3*S)
for x,y,xx,yy in [(128,37,128,50),(128,206,128,219),(37,128,50,128),(206,128,219,128)]:
    line(d,[(x,y),(xx,yy)],'#aabcb1',5)
poly(d,[(197,59),(147,182),(123,136),(77,112)],'#dce7dc')
poly(d,[(197,59),(123,136),(77,112)],'#e5b775')
poly(d,[(197,59),(147,182),(123,136)],'#82b9a2')
line(d,[(66,177),(85,158),(105,175)],'#e5b775',5)
ellipse(d,(60,171,72,183),'#e5b775');ellipse(d,(99,169,111,181),'#e5b775')
im=im.resize((256,256),Image.Resampling.LANCZOS)
im.save(A/'navigator.png');im.save(A/'navigator.ico',sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
# Static glyphs: crisp at normal Qt scaling.
for name,pts,col in [('chevron',[(3,5),(8,10),(13,5)],'#aabcb1'),('check',[(3,8),(6,11),(13,4)],'#172524')]:
    p=Image.new('RGBA',(16*S,16*S));line(ImageDraw.Draw(p),pts,col,2);p.resize((16,16),Image.Resampling.LANCZOS).save(A/(name+'.png'))
