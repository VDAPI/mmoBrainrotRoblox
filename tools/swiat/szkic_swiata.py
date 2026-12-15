import math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
random.seed(7)
W,H=1600,1760
# world bounds (studs)
X0,X1,Z0,Z1=-4000,4000,-4600,3000
def P(x,z): return ((x-X0)/(X1-X0)*W, (z-Z0)/(Z1-Z0)*H)
S=W/(X1-X0)
img=Image.new("RGB",(W,H),(46,52,58))
d=ImageDraw.Draw(img,"RGBA")
F=lambda s,b=False: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf"%("-Bold" if b else ""),s)
FS=lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",s)
def blob(cx,cz,rx,rz,seed,n=90,j=0.13):
    r=random.Random(seed); ph=[r.uniform(0,6.28) for _ in range(4)]
    pts=[]
    for i in range(n):
        a=i/n*2*math.pi
        k=1+j*(math.sin(3*a+ph[0])*.6+math.sin(5*a+ph[1])*.3+math.sin(9*a+ph[2])*.15)
        pts.append(P(cx+math.cos(a)*rx*k, cz+math.sin(a)*rz*k))
    return pts
regions=[
 ("frost",(0,-3450),(3500,1050),(214,226,236),11),
 ("dusk",(-1900,-1350),(1550,1250),(52,92,62),12),
 ("ashen",(1950,-1300),(1550,1250),(150,96,62),13),
 ("mead",(0,1250),(2500,1500),(118,160,82),14),
]
# mountain mass under everything
for nm,(cx,cz),(rx,rz),col,sd in regions:
    d.polygon(blob(cx,cz,rx*1.12,rz*1.14,sd+50,j=.1),fill=(92,94,100))
d.polygon([P(-900,-2700),P(900,-2700),P(900,-200),P(-900,-200)],fill=(92,94,100))
for nm,(cx,cz),(rx,rz),col,sd in regions:
    d.polygon(blob(cx,cz,rx,rz,sd),fill=col)
# texture dots
r=random.Random(3)
for nm,(cx,cz),(rx,rz),col,sd in regions:
    for _ in range(900):
        a=r.uniform(0,6.28); t=math.sqrt(r.random())*.92
        x,y=P(cx+math.cos(a)*rx*t, cz+math.sin(a)*rz*t)
        c=tuple(max(0,min(255,v+r.randint(-22,22))) for v in col)
        if nm=="dusk": d.ellipse([x-4,y-4,x+4,y+4],fill=c+(255,))
        elif nm=="frost": d.ellipse([x-2,y-2,x+2,y+2],fill=(240,246,252,180))
        else: d.ellipse([x-2,y-2,x+2,y+2],fill=c+(200,))
# impassable ridges (mountain chains) between regions
def ridge(pts,col=(70,70,78),w=34,peaks=True,snow=False):
    q=[P(*p) for p in pts]
    d.line(q,fill=col,width=w,joint="curve")
    if peaks:
        for (a,b) in zip(q,q[1:]):
            L=math.dist(a,b); n=max(1,int(L/26))
            for i in range(n):
                t=(i+.5)/n; x=a[0]+(b[0]-a[0])*t; y=a[1]+(b[1]-a[1])*t
                h=r.randint(14,24)
                d.polygon([(x-12,y+9),(x,y-h),(x+12,y+9)],fill=(58,58,66))
                d.polygon([(x-4,y-h+8),(x,y-h),(x+4,y-h+8)],fill=(235,240,245) if snow else (120,120,128))
ridge([(-3200,-2400),(-2000,-2550),(-700,-2500)],snow=True)        # dusk|frost
ridge([(400,-2550),(1200,-2500)],snow=True)                        # frost|ashen west part
ridge([(2050,-2550),(3300,-2400)],snow=True)                       # frost|ashen east part
ridge([(-150,-1250),(0,-700),(250,-350),(700,-150),(1600,-40),(2900,-120)])   # mead|ashen (lava cliffs)
ridge([(-3100,-120),(-2000,-40),(-1650,-90)])                     # mead|dusk west
ridge([(-950,-160),(-450,-300),(-150,-700)])                       # mead|dusk east
ridge([(-150,-2400),(-100,-1850)])                                 # dusk|ashen north
# lava glow on mead|ashen ridge
d.line([P(250,-420),P(700,-230),P(1600,-120)],fill=(255,110,30,120),width=6)
# river between dusk/ashen at the ford
d.line([P(-60,-2300),P(-20,-1700),P(40,-1350),P(-60,-1000)],fill=(80,140,200),width=9)
# roads
def road(pts,col=(240,214,150),w=7):
    q=[P(*p) for p in pts]
    d.line(q,fill=(60,45,30),width=w+4,joint="curve"); d.line(q,fill=col,width=w,joint="curve")
city=(0,650)
road([(0,950),(-400,1300),(-1100,1500),(-1700,1300)])            # south-west loop meadows
road([(0,950),(500,1500),(1300,1700),(1900,1300),(1500,700)])     # south-east
road([(330,650),(900,500),(1500,700)])                            # east gate
road([(-330,650),(-900,500),(-1300,-120)])                        # west gate -> wolf pass
road([(-1300,-120),(-1500,-700),(-1900,-1100),(-2300,-1500)])     # dusk main
road([(-1900,-1100),(-1100,-1500),(-400,-1550),(-40,-1550)])      # to ford
road([(-40,-1550),(500,-1500),(1300,-1300),(2000,-1000),(2500,-1500)])  # ashen main
road([(1300,-1300),(1500,-2000),(1600,-2550)])                    # to stairs
road([(1600,-2550),(1200,-3100),(300,-3500),(-900,-3600),(-2000,-3300)])  # frost main
road([(300,-3500),(800,-4000)])
# city
cx,cy=P(*city)
rr=400*S
d.ellipse([cx-rr-6,cy-rr-6,cx+rr+6,cy+rr+6],fill=(70,62,55))
d.ellipse([cx-rr,cy-rr,cx+rr,cy+rr],fill=(176,162,140))
for i in range(40):
    a=r.uniform(0,6.28); t=r.uniform(0,.8)
    x=cx+math.cos(a)*rr*t; y=cy+math.sin(a)*rr*t
    d.rectangle([x-5,y-4,x+5,y+4],fill=(140,70,55))
d.polygon([(cx-10,cy+8),(cx-10,cy-14),(cx-4,cy-22),(cx+2,cy-14),(cx+2,cy-24),(cx+8,cy-32),(cx+14,cy-24),(cx+14,cy+8)],fill=(90,90,105))
# passes
def pas(x,z,label,sub,dx=16,dy=-30):
    px,py=P(x,z)
    d.ellipse([px-15,py-15,px+15,py+15],fill=(255,206,70),outline=(60,40,10),width=3)
    d.text((px+dx,py+dy),label,font=F(25,True),fill=(255,226,120),stroke_width=3,stroke_fill=(20,20,20))
    d.text((px+dx,py+dy+29),sub,font=F(17),fill=(240,240,240),stroke_width=3,stroke_fill=(20,20,20))
pas(-1300,-120,"1 Wilczy Wąwóz","Łąki → Mroczny Bór (lvl 20)",dx=-330,dy=8)
pas(-40,-1550,"2 Spalony Bród","Bór → Pustkowia (lvl 45)",dx=-105,dy=26)
pas(1600,-2550,"3 Popielne Schody","Pustkowia → Szczyty (lvl 70)",dx=24,dy=-12)
# landmarks
vx,vy=P(2350,-1650)
d.polygon([(vx-60,vy+40),(vx-14,vy-40),(vx+14,vy-40),(vx+60,vy+40)],fill=(70,50,45))
d.ellipse([vx-14,vy-48,vx+14,vy-34],fill=(255,120,40))
for i in range(6): d.ellipse([vx-18-i*6,vy-80-i*30,vx+18+i*8,vy-56-i*30],fill=(90,90,90,140))
d.text((vx-70,vy+44),"wulkan widać z miasta",font=F(16),fill=(255,230,200),stroke_width=3,stroke_fill=(20,20,20))
tx,ty=P(-200,-4050)
d.text((tx-80,ty),"Iglica Wyrmów (cel końcowy)",font=F(17),fill=(255,255,255),stroke_width=3,stroke_fill=(20,20,20))
# region names
def name(x,z,t,lv,col=(255,255,255)):
    px,py=P(x,z)
    d.text((px,py),t,font=FS(38),fill=col,anchor="mm",stroke_width=4,stroke_fill=(20,20,20))
    d.text((px,py+34),lv,font=F(20,True),fill=(255,240,200),anchor="mm",stroke_width=3,stroke_fill=(20,20,20))
name(-200,-3250,"Lodowe Szczyty","lvl 70–100")
name(-2100,-1650,"Mroczny Bór","lvl 20–45")
name(2050,-900,"Spalone Pustkowia","lvl 45–70")
name(0,1900,"Szepczące Łąki","lvl 1–20 (dolina wokół miasta)")
d.text((cx,cy+rr+24),"MIASTO",font=FS(30),fill=(255,255,255),anchor="mm",stroke_width=4,stroke_fill=(20,20,20))
# blocked labels
for (x,z,t) in [(1300,-60,"klify i lawa: nie przejdziesz"),(-2600,-2530,"wysokie szczyty: nie przejdziesz"),(-2600,-60,"grzbiet gór")]:
    px,py=P(x,z); d.text((px,py-34),t,font=F(16),fill=(230,230,230),anchor="mm",stroke_width=3,stroke_fill=(20,20,20))
# cave/dungeon dots
for (x,z) in [(-1200,1700),(1500,1500),(900,1050),(-2600,-900),(-1500,-1900),(1200,-800),(2700,-1100),(-1800,-3300),(1000,-3700)]:
    px,py=P(x,z); d.ellipse([px-8,py-8,px+8,py+8],fill=(25,20,30),outline=(200,180,255),width=3)
# legend
lx,ly=40,H-210
d.rounded_rectangle([lx-14,ly-14,lx+520,ly+190],12,fill=(20,24,28,220))
d.line([(lx,ly+12),(lx+50,ly+12)],fill=(60,45,30),width=11); d.line([(lx,ly+12),(lx+50,ly+12)],fill=(240,214,150),width=7)
d.text((lx+64,ly),"główna droga (prowadzi gracza)",font=F(19),fill="white")
d.ellipse([lx+12,ly+42,lx+38,ly+68],fill=(255,206,70),outline=(60,40,10),width=3)
d.text((lx+64,ly+44),"przełęcz: jedyne przejście między krainami",font=F(19),fill="white")
d.line([(lx,ly+100),(lx+50,ly+100)],fill=(70,70,78),width=20)
d.text((lx+64,ly+88),"góry / klify: zamknięta granica",font=F(19),fill="white")
d.ellipse([lx+17,ly+128,lx+33,ly+144],fill=(25,20,30),outline=(200,180,255),width=3)
d.text((lx+64,ly+124),"wejście do jaskini (tunel, portal w środku)",font=F(19),fill="white")
# scale
sx,sy=W-380,H-70
L=1000*S
d.line([(sx,sy),(sx+L,sy)],fill="white",width=4); d.line([(sx,sy-8),(sx,sy+8)],fill="white",width=3); d.line([(sx+L,sy-8),(sx+L,sy+8)],fill="white",width=3)
d.text((sx,sy-34),"1000 studów ≈ 1 min pieszo",font=F(18),fill="white")
d.text((30,24),"Vaelthorn: szkic otwartego świata (v1)",font=FS(40),fill="white",stroke_width=3,stroke_fill=(10,10,10))
d.text((32,74),"Północ u góry. Krainy stykają się, przechodzisz pieszo przełęczą. Jaskinie, bossy i arena zostają osobno.",font=F(19),fill=(235,235,235),stroke_width=3,stroke_fill=(10,10,10))
img.save("docs/zespol/swiat/img/szkic-swiata-v1.png")
print(img.size)
