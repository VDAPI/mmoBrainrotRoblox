from PIL import Image, ImageDraw, ImageFont
import sys
W,H=1280,720
img=Image.new("RGB",(W,H),"#141a28")
d=ImageDraw.Draw(img)
F="/usr/share/fonts/opentype/inter/Inter-Bold.otf"
FM="/usr/share/fonts/opentype/inter/Inter-Medium.otf"
DJ="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def f(sz,p=F): return ImageFont.truetype(p,sz)
RAR={1:("#9AA0A8",2.5),2:("#E8C547",3),3:("#4F8DFF",3.5),4:("#FF9A2E",4),5:("#FF4F7A",4.5)}
def panel(x,y,w,h,title):
    d.rounded_rectangle((x,y,x+w,y+h),10,fill="#2a1d12",outline="#B98A4A",width=3)
    d.rounded_rectangle((x+8,y+8,x+w-8,y+h-8),6,fill="#1E2230")
    d.text((x+20,y+16),title,font=f(20),fill="#F3D9A0")
def icon(x,y,s,kind):
    c="#EDE3CC"
    if kind=="sword":
        d.line((x+s*0.25,y+s*0.75,x+s*0.75,y+s*0.25),fill=c,width=max(3,s//12))
        d.line((x+s*0.3,y+s*0.55,x+s*0.45,y+s*0.7),fill=c,width=max(3,s//14))
    elif kind=="shield":
        d.polygon([(x+s*.3,y+s*.25),(x+s*.7,y+s*.25),(x+s*.7,y+s*.5),(x+s*.5,y+s*.78),(x+s*.3,y+s*.5)],outline=c,width=3)
    elif kind=="potion":
        d.ellipse((x+s*.3,y+s*.38,x+s*.7,y+s*.78),fill="#B8333A",outline=c,width=2); d.rectangle((x+s*.44,y+s*.22,x+s*.56,y+s*.4),outline=c,width=2)
    elif kind=="ring":
        d.ellipse((x+s*.3,y+s*.35,x+s*.7,y+s*.75),outline=c,width=4); d.polygon([(x+s*.5,y+s*.18),(x+s*.6,y+s*.3),(x+s*.5,y+s*.38),(x+s*.4,y+s*.3)],fill="#6FB6FF")
    elif kind=="axe":
        d.line((x+s*.35,y+s*.8,x+s*.6,y+s*.2),fill=c,width=4); d.pieslice((x+s*.45,y+s*.15,x+s*.85,y+s*.55),200,340,fill=c)
def slot(x,y,s,r,kind=None,state=None,new=False,better=False,up=0,lv=None,count=None,check=False):
    if state:
        col={"hover":"#F4EEE2","selected":"#FFF2D2","ok":"#7DE06A","bad":"#FF6A5E"}[state]
        o=5 if s>44 else 4
        d.rounded_rectangle((x-o,y-o,x+s+o,y+s+o),6+o,outline=col,width=2)
    d.rounded_rectangle((x,y,x+s,y+s),6,fill="#283048")
    if r:
        c,wd=RAR[r]; d.rounded_rectangle((x,y,x+s,y+s),6,outline=c,width=round(wd))
        if r>=4:
            a=max(8,s//4)
            for cx,cy,dx,dy in((x,y,1,1),(x+s,y,-1,1),(x,y+s,1,-1),(x+s,y+s,-1,-1)):
                d.line((cx,cy+dy*2,cx+dx*a,cy+dy*2),fill="#FFD36A",width=3); d.line((cx+dx*2,cy,cx+dx*2,cy+dy*a),fill="#FFD36A",width=3)
        elif r>=2:
            pts=[(x+5,y+5),(x+s-5,y+s-5)] if r==2 else [(x+5,y+5),(x+s-5,y+5),(x+5,y+s-5),(x+s-5,y+s-5)]
            for px,py in pts: d.ellipse((px-3,py-3,px+3,py+3),fill=c)
    else:
        d.rounded_rectangle((x,y,x+s,y+s),6,outline="#3a4560",width=2)
    if kind: icon(x,y,s,kind)
    if lv:
        d.rounded_rectangle((x,y,x+s,y+s),6,fill=None); 
        ov=Image.new("RGBA",(s,s),(10,12,18,140)); img.paste(ov,(x,y),ov)
        h=max(16,int(s*.24)); d.rounded_rectangle((x,y+s-h,x+s,y+s),4,fill="#7A1E18")
        d.text((x+s/2,y+s-h/2),lv,font=f(13),fill="#FFB4A8",anchor="mm")
    if up:
        col="#EDE3CC" if up<4 else ("#FFD36A" if up<7 else "#FFF1C4"); fill="#7A4A12" if up>=7 else "#141a28"
        t=f"+{up}"; w=d.textlength(t,font=f(13))+6
        d.rounded_rectangle((x+2,y+2,x+2+w,y+18),3,fill=fill); d.text((x+5,y+3),t,font=f(13),fill=col)
    if new:
        d.text((x+s-3,y+1),"✽",font=f(17,DJ),fill="#FFC46E",anchor="ra",stroke_width=1,stroke_fill="#0b0d14")
    if better:
        m=max(12,int(s*.3)); d.rounded_rectangle((x+2,y+s-2-m,x+2+m,y+s-2),3,fill="#3E9A2E",outline="#0b0d14")
        d.text((x+2+m/2,y+s-2-m/2),"▲",font=f(11,DJ),fill="#FFFFFF",anchor="mm")
    if count:
        t=str(count); w=d.textlength(t,font=f(13))+6
        d.rounded_rectangle((x+s-2-w,y+s-18,x+s-2,y+s-2),3,fill="#141a28"); d.text((x+s-2-w/2,y+s-10),t,font=f(13),fill="#EDE3CC",anchor="mm")
    if check:
        ov=Image.new("RGBA",(s,s),(232,194,90,46)); img.paste(ov,(x,y),ov)
        b=max(16,int(s*.3)); cx,cy=x+s-b/2+3,y+b/2-3
        d.ellipse((cx-b/2,cy-b/2,cx+b/2,cy+b/2),fill="#B98A4A",outline="#4E3416")
        d.text((cx,cy),"✓",font=f(12,DJ),fill="#1B2230",anchor="mm")
# title
_x=32
for _t,_fnt in [("Sloty R02: stany na zewnątrz, nowy ",f(26)),("✽",f(26,DJ)),(", lepszy ",f(26)),("▲",f(26,DJ)),(", cena na plakietce",f(26))]:
    d.text((_x,22),_t,font=_fnt,fill="#F3D9A0"); _x+=d.textlength(_t,font=_fnt)
d.text((32,58),"Rysunek kodem wg zmian w kodzie (rozmiary 1:1 przy 1080p → ×0,67 na 720p). Bez Studio.",font=f(15,FM),fill="#9aa3b8")
# backpack panel
panel(32,92,560,440,"Plecak (64 px, odstęp 6, margines siatki 5)")
gx,gy,S,G=52,140,64,6
cells=[(4,"sword",dict(new=True,better=True,up=8)),(3,"shield",dict(better=True,up=2)),(1,"potion",dict(count=10)),(5,"ring",dict(new=True)),
       (2,"axe",dict(lv="Lv 42")),(3,"sword",dict(state="selected")),(1,"axe",dict(state="hover")),(2,"shield",dict(up=5)),
       (None,None,{}),(None,None,{}),(None,None,{}),(None,None,{}),(None,None,{}),(None,None,{})]
for i,(r,k,kw) in enumerate(cells):
    c,rr=i%7,i//7
    slot(gx+c*(S+G),gy+rr*(S+G),S,r,k,**kw)
ly=gy+2*(S+G)+18
for t,col in [("✽ nowy: znika po najechaniu / stuknięciu / zamknięciu plecaka","#FFC46E"),("▲ lepszy od założonego (ItemScore, jak dymek)","#7DE06A"),
              ("obwód 5 px na zewnątrz: najechanie / zaznaczenie / upuszczenie","#F4EEE2"),("Lv 42: za wysoki poziom (listwa + przyciemnienie)","#FFB4A8")]:
    _g,_r=t[0],t[1:]
    if _g in "✽▲":
        d.text((52,ly),_g,font=f(15,DJ),fill=col); d.text((52+d.textlength(_g,font=f(15,DJ)),ly),_r,font=f(15,FM),fill=col)
    else:
        d.text((52,ly),t,font=f(15,FM),fill=col)
    ly+=26
# selectable
d.text((52,ly+12),"Wybór (sprzedaż, rozbiórka): obwód + ✓, ramka rzadkości zostaje",font=f(15,FM),fill="#EDE3CC")
for i,(r,k) in enumerate([(4,"sword"),(2,"ring"),(3,"shield")]):
    slot(52+i*(S+G),ly+42,S,r,k,state="selected" if i<2 else None,check=i<2)
# vendor
panel(616,92,632,440,"Sklep: kafelki 84×98, cena na plakietce")
V=60; cw,ch=84,98
cards=[(1,"sword","120",False),(3,"shield","1 480",False),(4,"axe","2 400",True),(2,"ring","900",False),(1,"potion","35",False)]
for i,(r,k,p,shortp) in enumerate(cards):
    cx,cy=636+i*(cw+6),140
    d.rounded_rectangle((cx,cy,cx+cw,cy+ch),6,fill="#262c3c")
    slot(cx+(cw-V)//2,cy+6,V,r,k,better=(i==1),count=(10 if k=="potion" else None))
    tw=d.textlength(p,font=f(17)); pw=min(cw-4,15+3+tw+2*max(2,min(6,(cw-4-15-3-tw)//2)))
    px=cx+cw/2-pw/2; py=cy+6+V-4
    d.rounded_rectangle((px,py,px+pw,py+22),11,fill="#121726",outline="#7A1E18" if shortp else "#4E3416")
    d.ellipse((px+6,py+4,px+20,py+18),fill="#E8C25A",outline="#7A5A1A")
    d.text((px+23,py+11),p,font=f(17),fill="#FFA196" if shortp else "#EDE3CC",anchor="lm")
d.text((636,250),"czerwona cena = portfel nie pokrywa 1 sztuki",font=f(15,FM),fill="#FFA196")
# bar
bx,by,bw=636,290,592
d.rounded_rectangle((bx,by,bx+bw,by+64),6,fill="#2a3042")
d.text((bx+10,by+8),"Tarcza strażnika",font=f(20),fill="#6FA8FF")
d.text((bx+10,by+38),"Poziom 18 · limit 2/tydz.",font=f(17,FM),fill="#9aa3b8")
# amount
ax=bx+bw-8-150-6-190
for j,t in enumerate(["−","2","+","Max"]):
    ww=[44,52,44,40][j]; xx=ax+[0,48,104,152][j]
    d.rounded_rectangle((xx,by+10,xx+ww,by+54),5,fill="#3a4152" if j!=1 else "#121726",outline="#4E3416")
    d.text((xx+ww/2,by+32),t,font=f(17 if j==3 else 20),fill="#EDE3CC",anchor="mm")
# price button
pbx=bx+bw-8-150
d.rounded_rectangle((pbx,by+8,pbx+150,by+56),6,fill="#C9862F",outline="#F3D9A0",width=2)
d.text((pbx+10,by+32),"Kup",font=f(17),fill="#1B1206",anchor="lm")
d.rounded_rectangle((pbx+60,by+12,pbx+146,by+52),5,fill="#7A4A12")
d.ellipse((pbx+66,by+23,pbx+82,by+39),fill="#E8C25A",outline="#4E3416")
d.text((pbx+86,by+32),"2 960",font=f(17),fill="#FFF1C4",anchor="lm")
d.text((636,372),"Przycisk ceny (Button price): cena × ilość; czerwona przy braku złota.",font=f(15,FM),fill="#EDE3CC")
d.text((636,396),"Gdy etykieta + cena nie mieszczą się (np. „Kup i załóż”), zostaje zwykły",font=f(15,FM),fill="#9aa3b8")
d.text((636,418),"przycisk, a cena wraca do linii pod nazwą.",font=f(15,FM),fill="#9aa3b8")
# equipment glyphs
d.text((32,556),"Puste miejsca ekwipunku do wgrania sylwetek: proste znaki zamiast emoji",font=f(17),fill="#F3D9A0")
for i,(g,n) in enumerate([("▽","naszyjnik"),("∩","hełm"),("☆","talizman"),("↑","broń"),("■","zbroja"),("◊","tarcza"),("○","pierścień"),("∏","rękawice"),("∟","buty"),("▣","plecak")]):
    x=32+i*92; slot(x,592,64,None)
    d.text((x+32,624),g,font=f(30,DJ),fill="#5d6780",anchor="mm")
    d.text((x+32,668),n,font=f(13,FM),fill="#9aa3b8",anchor="mm")
img.save(sys.argv[1])
