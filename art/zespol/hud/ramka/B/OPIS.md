# Ramka gracza B: „Szyld”

- **Pomysł:** szyld ze średniowiecznego miasta. Dwie ciosane deski ze starego dębu o zmierzchu (chłodny,
ciemny brąz), okute granatową stalą na krawędziach i na prawym końcu: długa (nick, życie) i krótsza (mana).
Po lewej postać w pionowym obrazie w ramie z kutymi narożnikami, poziom na tabliczce pod obrazem. Zwierzak wisi na
łańcuszkach pod szyldem i ma własny mały obraz na jasnym tle, więc widać pyszczek. Bez zwierzaka szyld jest pełny.
- **Zmiana decyzji:** ramka gracza jest z drewna, choć „HUD żelazny” (2026-12-09). Dotyczy to TYLKO tej ramki; łączą ją
z resztą HUD-u granatowa stal okuć i mosiężne listwy.
- **Wymiary (1:1):** całość 270 x 104 (pole 28 080, limit 28 200). Obraz postaci 48 x 72. Życie 182 x 22, liczba 15 px.
Mana / energia 105 x 14, liczba 12 px. Nick 15 px, przy długim 13 px i wielokropek
(TextTruncate AtEnd); między plakietką VIP a tarczą PvP 6 px. Znaczek klasy 26. Auto 36.
PvP: rysunek 28 x 30, pole kliknięcia 32 x 34. Zwierzak 44 x 49, pole dotyku 44 x 49, obrazek 34 x 22, pasek PD 35 x 5,4,
poziom 12 px na tabliczce 11 x 13 (dwie cyfry 17 x 13) w lewym dolnym rogu obrazka.
- **Stany:** mało życia = ta sama grafika z czerwonym ImageColor3 + czerwona nakładka na obrazie postaci. Tarcza = jasny
odcinek za życiem (przy pełnym życiu na jego końcu). PvP = niebieska tarcza z mieczem w dół / czerwona ze skrzyżowanymi.
- **Z czego w Roblox:** jeden obraz `atlas.png` 1024 x 256 (prostokąty w `rects.json`: x, y, szer., wys. w atlasie, rozmiar
źródłowy w px): szyld, szyldzik, guzik Auto, dwie tarcze, plakietka VIP. Rysuje go `maluj.py` (Pillow + numpy).
Reszta to żywe elementy: ViewportFrame w prostokącie, paski = Frame + UICorner + UIGradient, teksty z UIStroke, strzałki
Auto = mały biały obraz do dorysowania do wolnego miejsca w atlasie, kropki = Frame. Nic nie działa co klatkę.
- **NAJSŁABSZY PUNKT:** zwierzak jest mały: tabliczka poziomu zasłania róg obrazka, a na telefonie (x0,75) pyszczek ma
ok. 25 x 16 px i cyfra 9 px, więc czyta się go z trudem.
- **Uwagi:** telefon x0,75 daje tekst 9–11 px. Z VIP mieści się ok. 15 znaków nicku, reszta to wielokropek.
Zwierzak patrzy w prawo, od tabliczki; wilk jest odbity (ujemny ImageRectSize.X). `popiersie.png` = wycinek `postac_ostra.png`.
Render: `czysta.html`, `ramka.html` (Chrome z `--allow-file-access-from-files`, inaczej znika szyld przy małym życiu).
