# Ramka gracza, wersja C „Łuki wokół portretu”
Portret jest środkiem okrągłego medalionu, bliźniaka minimapy. Życie to gruby łuk nad nim, od lewego dołu do prawego.
Ubywa z prawej do lewej, jak zwykły pasek; kreski co 25%, jasna kreska na końcu. Mana albo energia to cienki łuk pod nim.

Wymiary (1:1, z cieniem): zwykle 199 x 121 (nick „Boo”, życie 317), najwyżej 235 x 121 w każdym stanie, z poświatą.
- medalion 113, portret 59; łuk życia 15 gruby, 182 długi (po środku); łuk zasobu 5,4
- tarcza PvP 32, klasa 26, Auto 36, zwierzak 44, poziom 24 (kółka na obrzeżu medalionu, zwierzak wisi pod tabliczką)
- nick 14, długi schodzi do 12, potem wielokropek (z 20 znaków widać 6–12); VIP 28 x 16 wisi pod tabliczką obok zwierzaka
- życie 16,5 i 12, zasób 12,5; przy skali telefonu 0,75 najmniejszy napis ma ok. 9 px

Tarcza PvP: wyłączone = niebieska, jeden miecz ostrzem w dół; włączone = czerwona, dwa skrzyżowane miecze.
Stany: niskie życie (do 30%) = czerwona obwódka, tło łuku, liczba i brzeg portretu. Tarcza = biały odcinek za życiem;
gdy życie + tarcza > maksimum, pełny łuk oznacza ich sumę. Bez zwierzaka znika samo kółko z zawieszką, reszta bez zmian.

Z czego w Roblox:
- `atlas.png` 1024 x 256 (propozycja): podstawa, biały łuk życia, biały łuk zasobu, wstęga (9-slice), kółka
- łuk = dwie połówki z ClipsDescendants, w każdej ten sam obraz (ImageColor3) i UIGradient przezroczystości z ostrym
  progiem; zmiana życia obraca gradient jednej połówki; tarcza to trzeci taki łuk pod życiem, postęp PD czwarty
- kreski i koniec życia = obrócone Frame; portret i zwierzak = UICorner 1,0; tabliczka = Frame + UIStroke
- blask przy niskim życiu = jeden obraz koła z gradientem, stały, bez animacji (do dorysowania, nie ma go w atlasie)

Uwagi: portret to ostry zrzut z gry, przycięty i lekko rozjaśniony (`portret.png`); w tle „w grze” starą ramkę zamalowano kopią nieba.
Kod makiety: `ramka.js`, `styl.css`; `ramka.html`, `czysta.html`, `atlas.html`.
NAJSŁABSZY PUNKT: łuk czyta się wolniej niż prosty pasek, więc dokładną ilość życia podaje dopiero liczba obok, a na
telefonie łuk ma 11 px grubości i drobne napisy ok. 9 px.
