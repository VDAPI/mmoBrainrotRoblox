import sys, math
from PIL import Image, ImageDraw, ImageFont
OUT=sys.argv[1]
F="/usr/share/fonts/truetype/dejavu/"
def f(n,b=False,serif=False):
    name=("DejaVuSerif-Bold.ttf" if serif else ("DejaVuSans-Bold.ttf" if b else "DejaVuSans.ttf"))
    return ImageFont.truetype(F+name,n)
BG=(27,29,36);PANEL=(34,37,46);GOLD=(214,178,90);TXT=(232,228,215);DIM=(160,160,170)
BLUE=(90,160,230);GREEN=(110,190,120);RED=(220,100,90);ORANGE=(230,140,60);ICE=(150,210,240);PURP=(170,130,220);SEA=(70,170,190)
def board(title,sub,tag,tagcol):
    im=Image.new("RGB",(1600,1000),BG);d=ImageDraw.Draw(im)
    d.text((36,18),title,font=f(46,serif=True),fill=GOLD)
    d.text((38,78),sub,font=f(22),fill=TXT)
    w=d.textlength(tag,font=f(21,True))+40
    d.rounded_rectangle((1565-w,30,1565,72),20,fill=(30,60,40) if tagcol==GREEN else (60,40,30),outline=tagcol,width=2)
    d.text((1565-w+20,38),tag,font=f(21,True),fill=tagcol)
    d.line((0,112,1600,112),fill=GOLD,width=3)
    return im,d
def wrap(d,text,font,width):
    out=[];
    for para in text.split("\n"):
        line=""
        for w in para.split(" "):
            t=(line+" "+w).strip()
            if d.textlength(t,font=font)<=width: line=t
            else: out.append(line); line=w
        out.append(line)
    return out
def box(d,x,y,w,h,col,title,lines,sub=None,icon=None):
    d.rounded_rectangle((x,y,x+w,y+h),14,fill=PANEL,outline=col,width=2)
    tx=x+20
    if icon:
        cx,cy=x+44,y+42; d.ellipse((cx-26,cy-26,cx+26,cy+26),outline=col,width=3,fill=(20,22,28))
        icon(d,cx,cy,col); tx=x+84
    d.text((tx,y+14),title,font=f(26,True),fill=col)
    yy=y+50
    if sub:
        d.text((tx,yy),sub,font=f(17),fill=DIM); yy+=30
    yy=max(yy,y+82) if icon else yy
    for ln in lines:
        bold=ln.startswith("*"); ln=ln.lstrip("*")
        for l in wrap(d,ln,f(19,bold),w-40):
            d.text((x+20,yy),l,font=f(19,bold),fill=TXT if not bold else GOLD); yy+=27
        yy+=4
def i_fish(d,cx,cy,c):
    d.ellipse((cx-16,cy-8,cx+8,cy+8),fill=c); d.polygon([(cx+6,cy),(cx+18,cy-10),(cx+18,cy+10)],fill=c); d.ellipse((cx-10,cy-3,cx-6,cy+1),fill=BG)
def i_pearl(d,cx,cy,c):
    d.ellipse((cx-13,cy-13,cx+13,cy+13),fill=c); d.ellipse((cx-7,cy-8,cx-2,cy-3),fill=(255,255,255))
def i_drop(d,cx,cy,c):
    d.polygon([(cx,cy-18),(cx-12,cy+2),(cx+12,cy+2)],fill=c); d.ellipse((cx-12,cy-8,cx+12,cy+16),fill=c)
def i_flake(d,cx,cy,c):
    for a in range(0,180,60):
        r=math.radians(a); d.line((cx-17*math.cos(r),cy-17*math.sin(r),cx+17*math.cos(r),cy+17*math.sin(r)),fill=c,width=4)
def i_chest(d,cx,cy,c):
    d.rectangle((cx-16,cy-6,cx+16,cy+12),fill=c); d.pieslice((cx-16,cy-18,cx+16,cy+6),180,360,fill=c); d.rectangle((cx-3,cy-2,cx+3,cy+6),fill=BG)
def i_mag(d,cx,cy,c):
    d.arc((cx-15,cy-16,cx+15,cy+14),180,360,fill=c,width=7); d.line((cx-12,cy,cx-12,cy+14),fill=c,width=7); d.line((cx+12,cy,cx+12,cy+14),fill=c,width=7)
def i_star(d,cx,cy,c):
    pts=[];
    for k in range(10):
        r=17 if k%2==0 else 7; a=math.radians(-90+36*k); pts.append((cx+r*math.cos(a),cy+r*math.sin(a)))
    d.polygon(pts,fill=c)
def i_board(d,cx,cy,c):
    d.rectangle((cx-16,cy-13,cx+16,cy+11),outline=c,width=3)
    for k in range(3): d.line((cx-10,cy-6+k*7,cx+10,cy-6+k*7),fill=c,width=2)
def rod(d,x,y,L,col,reel=True):
    d.line((x,y,x+L,y-L*0.55),fill=(110,80,50),width=7); d.line((x+L*0.35,y-L*0.19,x+L,y-L*0.55),fill=col,width=5)
    d.line((x+L,y-L*0.55,x+L+8,y+30),fill=(200,200,210),width=1)
    d.ellipse((x+L+2,y+28,x+L+16,y+42),fill=col)
    if reel: d.ellipse((x+L*0.18-9,y-L*0.1-2,x+L*0.18+9,y-L*0.1+16),outline=(200,200,210),width=3)

# --- Board 0: shared base
im,d=board("Wspólna podstawa · Wędki i port","Wędki zmieniają tylko łowienie (zero statystyk walki). Nie ma ich za Robuxy ani za Odłamki.","we wszystkich wariantach",GOLD)
rods=[("Prosta wędka","miasto · poz. 1 · 300 zł","22 st. · strefa ×1,0 · branie 2,5–6 s","słodka woda",(150,120,80)),
("Wędka Dębowa","Port Mgieł · poz. 10 · 3 000 zł","26 st. · ×1,1 · 2,3–5,5 s · szczęście +2","+ przybrzeżna",(170,130,70)),
("Wędka Morska","Port Mgieł · poz. 20 · 15 000 zł","30 st. · ×1,2 · 2,0–5,0 s · +4","+ głębokie morze",SEA),
("Wędka Mistrzowska","Port Mgieł · poz. 45 · 120 000 zł","34 st. · ×1,3 · 1,8–4,5 s · +6","+ lawa, przerębel",ORANGE),
("Wędka Lewiatana","poz. 75 · 500 000 zł + trofeum","38 st. · ×1,4 · 1,5–4,0 s · +8","każda woda",PURP)]
y=135
for i,(n,w,s,wat,c) in enumerate(rods):
    d.rounded_rectangle((30,y,990,y+150),14,fill=PANEL,outline=c,width=2)
    rod(d,60,y+118,110,c)
    d.text((240,y+16),n,font=f(28,True,serif=True),fill=c)
    d.text((240,y+56),w,font=f(19),fill=DIM)
    d.text((240,y+88),s,font=f(20),fill=TXT)
    tw=d.textlength(wat,font=f(19,True))+28
    d.rounded_rectangle((970-tw,y+16,970,y+50),16,outline=c,width=2); d.text((970-tw+14,y+22),wat,font=f(19,True),fill=c)
    y+=165
    if i==4: break
# right: upgrade window mock
x0=1020; d.rounded_rectangle((x0,135,1570,640),16,fill=(70,48,30),outline=GOLD,width=4)
for k in range(8): d.line((x0+8,170+k*58,1562,170+k*58),fill=(60,40,25),width=2)
d.rounded_rectangle((x0+150,120,x0+400,165),10,fill=(40,28,18),outline=GOLD,width=3)
d.text((x0+175,127),"Mistrz Wędkarski",font=f(22,serif=True),fill=GOLD)
rod(d,x0+40,330,120,SEA)
d.text((x0+230,200),"Wędka Morska +3",font=f(30,True,serif=True),fill=TXT)
d.text((x0+230,245),"ulepsz do +4",font=f(20),fill=DIM)
for k,(a,b) in enumerate([("strefa","+3%"),("branie","−3%"),("szczęście","+1")]):
    d.rounded_rectangle((x0+230+k*105,285,x0+325+k*105,345),12,outline=GREEN,width=2,fill=(30,40,30))
    d.text((x0+240+k*105,290),a,font=f(15),fill=DIM); d.text((x0+245+k*105,312),b,font=f(22,True),fill=GREEN)
d.text((x0+40,400),"Koszt: 7 000 zł · 10 dorszy · 1 Smolna Żyłka",font=f(20,True),fill=TXT)
d.text((x0+40,435),"Bez porażek (to nie broń). Max +5.",font=f(19),fill=DIM)
d.text((x0+40,465),"Połowa ulepszeń przechodzi na lepszą wędkę.",font=f(19),fill=DIM)
d.rounded_rectangle((x0+40,520,x0+250,580),12,fill=(110,80,40),outline=GOLD,width=3); d.text((x0+82,535),"Ulepsz",font=f(26,True),fill=TXT)
d.rounded_rectangle((x0+270,520,x0+510,580),12,fill=(110,80,40),outline=GOLD,width=3); d.text((x0+300,535),"Kup wędkę",font=f(26,True),fill=TXT)
box(d,1020,665,550,305,GOLD,"Zasady",["Dzisiejsze ryby i skrzynie zostają dla każdej wędki na każdym łowisku.","Nowe znaleziska tylko do kucia (nie sprzedasz u NPC).","Odłamki rzadkich materiałów max 3/dzień, Gwiezdny Metal nigdy.","Każdy połów to minigra: bez auto-łowienia."])
im.save(f"{OUT}/podstawa.png")

# --- Variant A
im,d=board("Wariant A · Przynęty","Przynęta przed rzutem decyduje, co bierze. Tanie w porcie, najlepsza z części potworów.","Koszt: średni",ORANGE)
box(d,30,135,500,330,DIM,"Robak (bez przynęty)",["Ryby i dzisiejsze skrzynie.","10% + szczęście: znalezisko ogólne: pył esencji, zioło."],"zawsze",i_fish)
box(d,550,135,500,330,(190,190,200),"Magnes na linie",["Ruda poziomu wody: miedź, żelazo, srebro.","Max 20 rud dziennie, żeby kopanie miało sens.","Do kucia u Brannoca i Heddy."],"port · 150 zł",i_mag)
box(d,1070,135,500,330,PURP,"Świecący wabik",["Głębina, lawa, przerębel.","Perły, atrament mątwy, odłamki rzadkich materiałów (max 3/dzień)."],"1 ektoplazma + 1 pióro harpii",i_star)
box(d,30,490,760,480,GOLD,"Do czego to w grze",["*Perły → jubiler Orsino",
"Heroiczne pierścienie i naszyjniki: perła zamiast połowy części potwora (tier 30: 4 z 8).",
"*Atrament mątwy → alchemik","Zwój Ochrony: 1 atrament + 1 Księżycowy Płatek zamiast 2 płatków.",
"*Ruda → kowale","Druga droga do rudy obok kopania.",
"*Odłamki → kucie Legendarne","5 odłamków = 1 Serce Żaru / Rdzeń Mrozu."])
box(d,810,490,760,230,GREEN,"Plus",["Najwięcej kontroli: łowisz to, czego potrzebujesz.","Przynęta z części potworów łączy łowienie z polowaniem."])
box(d,810,740,760,230,RED,"Minus",["Nowe okienko przynęty przy wędce.","Więcej do wytłumaczenia nowemu graczowi. Ok. 12 nowych przedmiotów."])
im.save(f"{OUT}/wariant_A.png")

# --- Variant B
im,d=board("Wariant B · Żywe łowiska","Każda woda daje swoje znalezisko (10% + szczęście wędki). Idziesz łowić tam, gdzie leży to, czego potrzebujesz.","Koszt: średni · polecany",GREEN)
rows=[("Łąki · staw","kłącze tataraku, pył esencji","błogosławieństwa Zwykłe, ulepszanie",GREEN,i_fish),
("Wybrzeże · zatoka","perła, muszla ostrygi","jubiler Orsino, morski barwnik (kosmetyk)",SEA,i_pearl),
("Wybrzeże · głębina","czarna perła, atrament, skrzynia z wraku","Legendarne pierścienie, Zwój Ochrony, esencje",BLUE,i_chest),
("Bór · moczary","utopiony amulet, ektoplazma","rzadko pierścień Unikatowy, część do kucia",PURP,i_drop),
("Pustkowia · lawa","odłamek żaru (5 = Serce Żaru)","kucie Legendarne",ORANGE,i_drop),
("Szczyt · przerębel","odłamek mrozu, zamarznięta skrzynia","kucie Legendarne, esencje",ICE,i_flake)]
y=135
for n,fnd,use,c,ic in rows:
    d.rounded_rectangle((30,y,990,y+100),12,fill=PANEL,outline=c,width=2)
    cx,cy=74,y+50; d.ellipse((cx-28,cy-28,cx+28,cy+28),outline=c,width=3,fill=(20,22,28)); ic(d,cx,cy,c)
    d.text((120,y+14),n,font=f(24,True),fill=c)
    d.text((120,y+54),fnd,font=f(19),fill=TXT)
    d.text((560,y+18),"do czego:",font=f(16),fill=DIM)
    for k,l in enumerate(wrap(d,use,f(19,True),410)): d.text((560,y+42+k*25),l,font=f(19,True),fill=GOLD)
    y+=113
# right: shoal on minimap
x0=1020; d.rounded_rectangle((x0,135,1570,620),16,fill=PANEL,outline=SEA,width=2)
d.text((x0+20,150),"Ławica (wydarzenie)",font=f(26,True),fill=SEA)
d.ellipse((x0+105,215,x0+445,555),fill=(40,70,60),outline=GOLD,width=4)
d.polygon([(x0+160,420),(x0+300,380),(x0+420,470),(x0+330,540),(x0+190,520)],fill=(40,90,130))
for r in (20,34,48):
    d.ellipse((x0+300-r,460-r*0.6,x0+300+r,460+r*0.6),outline=(200,240,255),width=2)
d.ellipse((x0+288,448,x0+312,472),fill=GOLD)
d.text((x0+205,250),"Wybrzeże Mgieł",font=f(18,True),fill=TXT)
d.rounded_rectangle((x0+60,570,x0+490,605),10,fill=(30,50,60),outline=SEA,width=2)
d.text((x0+76,576),"Ławica przy latarni! Jeszcze 8 min",font=f(18,True),fill=TXT)
box(d,30,815,960,155,GREEN,"Polecane: B + z C Tablica Zleceń i Atlas Ryb",["3 zlecenia dziennie u Mistrza Wędkarskiego (złoto, EXP jak 1 zadanie dzienne, znalezisko tej wody), Atlas Ryb bez poziomów, nagrody kosmetyczne. Bez nowej waluty."])
box(d,1020,640,550,330,GOLD,"Jak działa ławica",["Co 40–60 min na serwerze, na losowym łowisku, przez 8 min.","Branie 2× szybciej, znaleziska 2× częściej.","Szansa na rybę legendarną tej wody (trofeum do Atlasu).","Kilku graczy łowi razem, każdy dostaje swoje."])
im.save(f"{OUT}/wariant_B.png")

# --- Variant C
im,d=board("Wariant C · Port i zlecenia","Łowienie jako ekonomia portu: zlecenia, skup za Muszle, sklep portowy, trofea i Atlas Ryb.","Koszt: wysoki",RED)
x0=30; d.rounded_rectangle((x0,135,620,640),16,fill=(70,48,30),outline=GOLD,width=4)
d.text((x0+25,150),"Tablica Zleceń Portu",font=f(28,serif=True),fill=GOLD)
for k,(t,r) in enumerate([("Złów 5 dorszy","40 Muszli · złoto · EXP"),("2 ryby z lawy","70 Muszli · złoto · EXP"),("Ryba ≥ 80 cm","50 Muszli · złoto")]):
    yy=210+k*135
    d.polygon([(x0+30,yy),(x0+560,yy+6),(x0+555,yy+115),(x0+35,yy+110)],fill=(225,210,170))
    d.text((x0+55,yy+18),t,font=f(26,True),fill=(50,35,20)); d.text((x0+55,yy+62),r,font=f(19),fill=(90,65,40))
box(d,640,135,460,505,SEA,"Sklep za Muszle",["Odłamki esencji (max 10 na tydzień)","Jednorazowe kamienie teleportu","Smolna Żyłka do ulepszeń","Karma dla petów (jeśli wejdą poziomy petów)","Wygląd łódki, kapelusz rybaka, wygląd wędki","Tytuł „Wilk Morski”"],"Muszle tylko z łowienia",i_pearl)
box(d,1120,135,450,505,GOLD,"Trofea i Atlas",["Każda ryba ma rozmiar.","Ranking tygodnia „Największy połów”: top 3 dostaje tytuł i kosmetyk na tydzień, nic do mocy.","Atlas Ryb: nowy gatunek = mała nagroda, komplet krainy = kosmetyk."],None,i_star)
box(d,30,665,760,305,GREEN,"Plus",["Jasny cel na każdy dzień.","Ranking i kolekcja dla zbieraczy.","Port żyje, jest po co wracać."])
box(d,810,665,760,305,RED,"Minus",["Nowa waluta: kolejny licznik w UI.","Przydatność tylko pośrednio, przez sklep.","Mniej przygody w świecie niż w B."])
im.save(f"{OUT}/wariant_C.png")
