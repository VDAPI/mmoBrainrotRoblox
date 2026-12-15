import math, random
from PIL import Image, ImageDraw, ImageFont
r=random.Random(5)
W,H=1600,1000
img=Image.new("RGB",(W,H),(112,150,78)); d=ImageDraw.Draw(img,"RGBA")
F=lambda s,b=False: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf"%("-Bold" if b else ""),s)
FS=lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",s)
for _ in range(3000):
    x,y=r.uniform(0,W),r.uniform(0,H); c=(112+r.randint(-15,15),150+r.randint(-15,15),78+r.randint(-12,12))
    d.ellipse([x-3,y-3,x+3,y+3],fill=c)
# cliffs top band
top=[(0,0)]+[(x, 150+60*math.sin(x/170)+r.randint(-15,15)) for x in range(0,W+1,40)]+[(W,0)]
d.polygon(top,fill=(105,100,98))
for x in range(0,W,46):
    y=150+60*math.sin(x/170)
    d.polygon([(x,y+10),(x+23,y-50),(x+46,y+10)],fill=(85,80,80)); d.polygon([(x+16,y-30),(x+23,y-50),(x+30,y-30)],fill=(150,145,140))
# dense forest bottom-left
for _ in range(700):
    x=r.uniform(0,800); y=r.uniform(720,H)
    if y> 760-0.15*x+40*math.sin(x/90):
        rad=r.randint(12,22); d.ellipse([x-rad,y-rad,x+rad,y+rad],fill=(40+r.randint(0,20),85+r.randint(0,25),45),outline=(25,55,30))
# river right-bottom
riv=[(1000,H),(1060,880),(1180,780),(1300,700),(1450,640),(W,600)]
d.line(riv,fill=(70,130,190),width=70,joint="curve"); d.line(riv,fill=(110,170,220),width=40,joint="curve")
# road
road=[(-10,560),(200,520),(420,560),(640,500),(900,520),(1120,600),(1240,700),(1400,760),(W+10,820)]
d.line(road,fill=(80,60,40),width=60,joint="curve"); d.line(road,fill=(214,188,135),width=48,joint="curve")
# bridge
bx,by=1290,725
d.rectangle([bx-40,by-50,bx+40,by+50],fill=(120,80,45),outline=(60,40,20),width=4)
# side path up into cliff -> treasure
side=[(640,500),(700,400),(760,300),(800,230)]
d.line(side,fill=(80,60,40),width=26,joint="curve"); d.line(side,fill=(200,175,125),width=18,joint="curve")
d.rectangle([780,200,830,240],fill=(170,120,30),outline=(70,40,10),width=4)
# rocks blockers scattered along
for (x,y) in [(300,640),(330,660),(1000,420),(1040,440),(520,420),(1500,560)]:
    d.ellipse([x-30,y-22,x+30,y+22],fill=(120,118,115),outline=(70,68,66),width=3)
# monster groups (red dots) beside the road in clearings
def grp(x,y,n,col=(200,50,50)):
    for i in range(n):
        a=i/n*6.28; d.ellipse([x+math.cos(a)*26-10,y+math.sin(a)*20-10,x+math.cos(a)*26+10,y+math.sin(a)*20+10],fill=col,outline=(60,10,10),width=2)
grp(330,300,4); grp(900,640,5); grp(1500,900,4); grp(760,330,1,(150,40,200))
# outpost
ox,oy=110,470
d.rectangle([ox-30,oy-50,ox+30,oy-6],fill=(150,90,60),outline=(60,30,20),width=3); d.polygon([(ox-36,oy-50),(ox,oy-80),(ox+36,oy-50)],fill=(120,50,40))
# labels
def lab(x,y,t,b=False,s=22):
    d.text((x,y),t,font=F(s,b),fill="white",stroke_width=4,stroke_fill=(20,20,20))
d.text((30,20),"Jak wygląda droga w krainie (przykład, widok z góry)",font=FS(36),fill="white",stroke_width=3,stroke_fill=(10,10,10))
lab(40,74,"Gracz idzie drogą; wszystko obok to ściany, które łatwo zobaczyć i których nie da się obejść.",s=20)
lab(1100,190,"klify: za stromo, nie wejdziesz",True)
lab(30,920,"gęsty las: drzewa z kolizją",True)
lab(1250,930,"rzeka: tylko przez most",True)
lab(60,500-110,"posterunek: NPC, odrodzenie,\nwóz do miasta",s=19)
lab(240,240,"expowisko przy drodze",s=19)
lab(860,680,"expowisko na polanie",s=19)
lab(845,250,"boczna ścieżka: elita + skrzynia",s=19)
lab(1350,480,"głazy zwężają drogę",s=19)
img.save("docs/zespol/swiat/img/przyklad-drogi.png")
