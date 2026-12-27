# Ramka gracza, wersja A „Bez tła” (po poprawkach)

**Pomysł.** Bez panelu i klina. Na obrazie gry unoszą się tylko: portret w cienkim pierścieniu, dwa paski wychodzące
spod portretu i jeden rząd okrągłych znaczków. Wszystko trzyma ciemny kontur 2 px, nie tło. Klasa i poziom to kapsułka
pod portretem; zwierzak to mała kopia ramki gracza: krążek z pyszczkiem, pierścień PD i kółko z poziomem.

**Wymiary 1:1 (całość 280 x 104).** Portret 88 · życie 182 widoczne x 22 + mosiężne zakończenie 9 x 26 · zasób 150 x 14
ze szpicem, liczba 12 px na pasku · kapsułka klasa + poziom 58 x 22 · krążki PvP / Auto 36, zwierzak 40 (pole dotyku 44) ·
pierścień PD 3 px · kółko poziomu zwierzaka 16 (z konturem 18) · nick 15,5 px (długi maleje do 12) · VIP 30 x 16.
Teksty min. 12 px; wyjątek: dwucyfrowy poziom zwierzaka 11 px, bo kółko ma 16 px.

**Stany.** Mało życia: czerwony pierścień, obwódka paska, winieta portretu i jaśniejszy kamień w zakończeniu paska.
Tarcza: jasny odcinek za życiem. PvP: niebieska z ptaszkiem / czerwona z krzyżykiem. Auto: bursztynowe strzałki, 3 kropki.
PD: pierścień ma przerwę tam, gdzie siedzi kółko poziomu, więc 0–100% zawsze widać w całości.
Bez zwierzaka: rząd kończy się na Auto.

**W Roblox.** Jeden malowany atlas (9-slice): tory i wypełnienia pasków, mosiężne zakończenie, symbole PvP i Auto, czerwona
poświata, pierścień PD. Wypełnienie = Frame z ClipsDescendants; pierścień PD = dwie połówki z obracanym UIGradient.
Krążki i kapsułka = UICorner + UIGradient + UIStroke; portret = ViewportFrame. Zmiany tylko przy zmianie wartości.

**W makiecie.** Portret: `_wspolne/postac_ostra.png` bez dolnych przycisków, kadr 340 x 340, rozjaśniony o 14%
(`zrodla/portret_ostry.png`; `postac_jasna.png` już nieużywany). Ta sama postać we wszystkich stanach. Render: `zrodla/render.sh`.

**NAJSŁABSZY PUNKT.** Na telefonie (x0,75) poziom zwierzaka ma ok. 8–9 px, a liczba zasobu 9 px: da się odczytać, ale nie kątem oka.
